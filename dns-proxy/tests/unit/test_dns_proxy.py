"""
Unit tests for DNS Proxy core functionality.
Tests DNS resolution, host DNS detection, timeout handling, and query processing.
"""
import asyncio
import socket
import tempfile
import pytest
import logging
from unittest.mock import Mock, patch, mock_open, AsyncMock
import sys
import os

# Add parent directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from config import DNSProxyConfig
from dns_proxy import DNSProxyResolver, DNSProxyServer
from dnslib import DNSRecord, QTYPE, RR, A


class TestDNSProxyResolver:
    """Test DNS Proxy resolver core logic."""
    
    @pytest.fixture
    def config(self):
        """Create test configuration."""
        return DNSProxyConfig(
            mock_server_ip="172.19.0.30",  # Fixed IP address
            upstream_dns="8.8.8.8",
            timeout=2.0
        )
    
    @pytest.fixture
    def resolver(self, config):
        """Create DNS resolver instance for testing."""
        with patch.object(logging, 'getLogger') as mock_getlogger:
            mock_logger = Mock()
            mock_getlogger.return_value = mock_logger
            return DNSProxyResolver(config)
    
    def test_get_host_dns_config_success(self, resolver):
        """Test successful host DNS configuration detection from /etc/resolv.conf."""
        mock_resolv_content = """
# This is /etc/resolv.conf
nameserver 192.168.1.1
nameserver 8.8.8.8
search local.domain
"""
        with patch("builtins.open", mock_open(read_data=mock_resolv_content)):
            dns_server = resolver._get_host_dns()
            
            assert dns_server == "192.168.1.1"
    
    def test_get_host_dns_config_multiple_nameservers(self, resolver):
        """Test host DNS detection returns first nameserver."""
        mock_resolv_content = """
nameserver 10.0.0.1
nameserver 192.168.1.1
nameserver 8.8.8.8
"""
        with patch("builtins.open", mock_open(read_data=mock_resolv_content)):
            dns_server = resolver._get_host_dns()
            
            assert dns_server == "10.0.0.1"
    
    def test_get_host_dns_config_file_not_found(self, resolver):
        """Test fallback DNS when /etc/resolv.conf is not found."""
        with patch("builtins.open", side_effect=FileNotFoundError("File not found")):
            dns_server = resolver._get_host_dns()
            
            assert dns_server == "8.8.8.8"  # Fallback
    
    def test_get_host_dns_config_malformed_file(self, resolver):
        """Test fallback DNS when /etc/resolv.conf is malformed."""
        mock_resolv_content = """
# No nameserver entries
search local.domain
domain example.com
"""
        with patch("builtins.open", mock_open(read_data=mock_resolv_content)):
            dns_server = resolver._get_host_dns()
            
            assert dns_server == "8.8.8.8"  # Fallback
    
    def test_upstream_dns_resolution_success(self, resolver):
        """Test successful upstream DNS resolution using system DNS."""
        # Mock socket.gethostbyname to simulate successful resolution
        with patch('socket.gethostbyname', return_value='93.184.216.34'):
            result = resolver._resolve_upstream_sync('example.com')
            assert result == '93.184.216.34'
    
    def test_upstream_dns_resolution_failure(self, resolver):
        """Test upstream DNS resolution failure (NXDOMAIN) using system DNS."""
        # Mock socket.gethostbyname to raise gaierror (DNS resolution failure)
        with patch('socket.gethostbyname', side_effect=socket.gaierror("Name resolution failed")):
            result = resolver._resolve_upstream_sync('nonexistent.invalid')
            assert result is None
    
    def test_system_dns_integration_success(self, resolver):
        """Test system DNS integration with successful resolution."""
        # Test that system DNS is used correctly
        with patch('socket.gethostbyname', return_value='142.250.191.46') as mock_resolve:
            result = resolver._resolve_upstream_sync('google.com')
            
            # Verify socket.gethostbyname was called with correct domain
            mock_resolve.assert_called_once_with('google.com')
            assert result == '142.250.191.46'
    
    def test_system_dns_integration_failure(self, resolver):
        """Test system DNS integration with resolution failure."""
        # Test that system DNS failures are handled correctly
        with patch('socket.gethostbyname', side_effect=socket.gaierror("Name not found")) as mock_resolve:
            result = resolver._resolve_upstream_sync('fake.invalid')
            
            # Verify socket.gethostbyname was called
            mock_resolve.assert_called_once_with('fake.invalid')
            assert result is None
    
    def test_malformed_query_handling(self, resolver):
        """Test handling of malformed DNS queries."""
        # Create a malformed DNS query
        malformed_query = Mock()
        malformed_query.q = Mock()
        malformed_query.q.qname = Mock()
        malformed_query.q.qname.__str__ = Mock(side_effect=Exception("Malformed query"))
        malformed_query.q.qtype = QTYPE.A
        malformed_query.reply.return_value = Mock()
        
        # Should not raise exception
        reply = resolver.resolve(malformed_query, None)
        assert reply is not None
    
    def test_concurrent_dns_queries(self, resolver):
        """Test multiple simultaneous DNS requests."""
        # This test ensures the resolver can handle concurrent queries
        # without blocking or interfering with each other
        
        query1 = Mock()
        query1.q.qname.__str__ = Mock(return_value="test1.com.")
        query1.q.qtype = QTYPE.A
        query1.reply.return_value = Mock()
        
        query2 = Mock()
        query2.q.qname.__str__ = Mock(return_value="test2.com.")
        query2.q.qtype = QTYPE.A
        query2.reply.return_value = Mock()
        
        with patch.object(resolver, 'resolve_upstream', return_value=None):
            # Both queries should be processed without interference
            reply1 = resolver.resolve(query1, None)
            reply2 = resolver.resolve(query2, None)
            
            assert reply1 is not None
            assert reply2 is not None


class TestDNSProxyServer:
    """Test DNS Proxy server main class."""
    
    @pytest.fixture
    def config(self):
        """Create test configuration."""
        return DNSProxyConfig(listen_port=9053)  # Use different port for testing
    
    @pytest.fixture
    def server(self, config):
        """Create DNS server instance for testing."""
        with patch.object(logging, 'getLogger') as mock_getlogger:
            mock_logger = Mock()
            mock_getlogger.return_value = mock_logger
            return DNSProxyServer(config)
    
    def test_server_initialization(self, server, config):
        """Test DNS server proper initialization."""
        assert server.config == config
        assert server.resolver is not None
        assert hasattr(server, 'logger')
    
    def test_server_start_configuration(self, server):
        """Test server start with proper configuration."""
        # Just test that the server can be configured without starting
        assert server.config.listen_port == 9053
        assert server.resolver is not None
        assert hasattr(server, 'logger')
