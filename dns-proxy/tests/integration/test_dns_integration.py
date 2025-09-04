"""
Integration tests for DNS functionality.
Tests host DNS inheritance, external DNS resolution, and end-to-end flows.
"""
import asyncio
import socket
import pytest
from unittest.mock import Mock, patch
import sys
import os

# Add parent directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from config import DNSProxyConfig
from dns_proxy import DNSProxyResolver


class TestHostDNSIntegration:
    """Test DNS proxy integration with host DNS configuration."""
    
    @pytest.fixture
    def resolver(self):
        """Create resolver that uses actual host DNS."""
        config = DNSProxyConfig(upstream_dns=None)  # Auto-detect
        return DNSProxyResolver(config)
    
    def test_host_dns_inheritance(self, resolver):
        """Test DNS proxy correctly inherits host DNS configuration."""
        # This test verifies the resolver can read actual host DNS config
        host_dns = resolver._get_host_dns()
        
        # Host DNS should be a valid IP address
        assert host_dns is not None
        assert len(host_dns.split('.')) == 4  # IPv4 format
        
        # Should not be the fallback unless host has no DNS config
        if os.path.exists('/etc/resolv.conf'):
            with open('/etc/resolv.conf', 'r') as f:
                content = f.read()
                if 'nameserver' in content:
                    # If host has DNS config, should not use fallback
                    assert host_dns != "8.8.8.8" or "8.8.8.8" in content
    
    @pytest.mark.asyncio
    async def test_external_dns_resolution(self, resolver):
        """Test resolution of public domains (google.com, etc.)."""
        # Test well-known public domains
        test_domains = ["google.com", "github.com"]
        
        for domain in test_domains:
            result = await resolver.resolve_upstream(domain)
            
            # Should successfully resolve to an IP or timeout gracefully
            if result is not None:
                assert len(result.split('.')) == 4  # IPv4 format
                
                # Verify it's a valid IP address
                try:
                    socket.inet_aton(result)
                except socket.error:
                    pytest.fail(f"Invalid IP returned for {domain}: {result}")
    
    @pytest.mark.asyncio
    async def test_unresolvable_domains(self, resolver):
        """Test handling of unresolvable domains."""
        # Test domains that should not resolve
        unresolvable_domains = [
            "definitely.not.a.real.domain.invalid",
            "abc.local"
        ]
        
        for domain in unresolvable_domains:
            result = await resolver.resolve_upstream(domain)
            
            # Should return None for unresolvable domains
            assert result is None


class TestEndToEndDNSFlow:
    """Test complete DNS flow from application to mock server."""
    
    @pytest.fixture
    def config(self):
        """Create configuration for end-to-end testing."""
        return DNSProxyConfig(
            mock_server_ip="172.19.0.30",
            upstream_dns="8.8.8.8",
            timeout=2.0
        )
    
    @pytest.fixture
    def resolver(self, config):
        """Create resolver for end-to-end testing."""
        return DNSProxyResolver(config)
    
    def test_app_to_mock_service_flow_mocked(self, resolver):
        """Test app → DNS proxy → mock server complete flow (mocked)."""
        from dnslib import DNSRecord
        
        # Create DNS query for unresolvable domain
        query = DNSRecord.question("abc.local")  # Default is A record
        
        with patch.object(resolver, '_resolve_upstream_sync', return_value=None):
            reply = resolver.resolve(query, None)
            
            # Should return mock server IP
            assert len(reply.rr) == 1
            assert str(reply.rr[0].rdata) == "172.19.0.30"
    
    def test_app_to_real_service_flow_mocked(self, resolver):
        """Test app → DNS proxy → real service complete flow (mocked)."""
        from dnslib import DNSRecord
        
        # Create DNS query for resolvable domain
        query = DNSRecord.question("google.com")  # Default is A record
        
        with patch.object(resolver, '_resolve_upstream_sync', return_value="8.8.8.8"):
            reply = resolver.resolve(query, None)
            
            # Should return real IP
            assert len(reply.rr) == 1
            assert str(reply.rr[0].rdata) == "8.8.8.8"

    def test_real_dns_resolution_end_to_end(self, resolver):
        """Test REAL end-to-end DNS resolution without mocks - known host."""
        from dnslib import DNSRecord
        
        # Test with a well-known domain that should resolve
        query = DNSRecord.question("google.com")
        
        # NO MOCKS - this calls real DNS resolution
        reply = resolver.resolve(query, None)
        
        # Should get back a real IP address
        assert len(reply.rr) == 1
        ip_address = str(reply.rr[0].rdata)
        
        # Verify it's a valid IPv4 address
        assert len(ip_address.split('.')) == 4
        try:
            socket.inet_aton(ip_address)
        except socket.error:
            pytest.fail(f"Invalid IP returned: {ip_address}")
        
        # Should not be the mock server IP
        assert ip_address != "172.19.0.30"
        
        print(f"✅ Real DNS resolution: google.com -> {ip_address}")

    def test_real_dns_hijacking_end_to_end(self, resolver):
        """Test REAL end-to-end DNS hijacking without mocks - unknown host."""
        from dnslib import DNSRecord
        
        # Test with a domain that definitely won't resolve
        query = DNSRecord.question("definitely.not.a.real.domain.invalid")
        
        # NO MOCKS - this calls real DNS resolution
        reply = resolver.resolve(query, None)
        
        # Should get back the mock server IP (hijacked)
        assert len(reply.rr) == 1
        ip_address = str(reply.rr[0].rdata)
        
        # Should be exactly the mock server IP
        assert ip_address == "172.19.0.30"
        
        print(f"✅ Real DNS hijacking: definitely.not.a.real.domain.invalid -> {ip_address}")

    def test_real_local_domain_hijacking(self, resolver):
        """Test REAL hijacking of .local domains without mocks."""
        from dnslib import DNSRecord
        
        # Test with .local domain that should be hijacked
        query = DNSRecord.question("test.local")
        
        # NO MOCKS - this calls real DNS resolution
        reply = resolver.resolve(query, None)
        
        # Should get back the mock server IP (hijacked)
        assert len(reply.rr) == 1
        ip_address = str(reply.rr[0].rdata)
        
        # Should be exactly the mock server IP
        assert ip_address == "172.19.0.30"
        
        print(f"✅ Real .local hijacking: test.local -> {ip_address}")
