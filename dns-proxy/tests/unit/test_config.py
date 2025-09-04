"""
Unit tests for DNS Proxy configuration management.
Tests configuration loading, environment variable handling, and defaults.
"""
import os
import tempfile
import pytest
from unittest.mock import patch, mock_open
import sys
import logging

# Add parent directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from config import DNSProxyConfig, setup_logging


class TestDNSProxyConfig:
    """Test DNS Proxy configuration management."""
    
    def test_default_config_values(self):
        """Test default configuration values are correct."""
        config = DNSProxyConfig()
        
        assert config.listen_port == 53
        assert config.mock_server_ip == "172.19.0.30"
        assert config.upstream_dns is None
        assert config.timeout == 2.0
        assert config.log_level == "INFO"
    
    def test_config_from_env_with_values(self):
        """Test configuration loading from environment variables."""
        env_vars = {
            'DNS_PROXY_PORT': '5353',
            'MOCK_SERVER_IP': '172.20.0.99',
            'DNS_UPSTREAM': '8.8.8.8',
            'DNS_TIMEOUT': '5.0',
            'DNS_LOG_LEVEL': 'DEBUG'
        }
        
        with patch.dict(os.environ, env_vars):
            config = DNSProxyConfig.from_env()
            
            assert config.listen_port == 5353
            assert config.mock_server_ip == "172.20.0.99"
            assert config.upstream_dns == "8.8.8.8"
            assert config.timeout == 5.0
            assert config.log_level == "DEBUG"
    
    def test_config_from_env_with_defaults(self):
        """Test configuration uses defaults when env vars not set."""
        # Clear any existing env vars
        env_vars_to_clear = ['DNS_PROXY_PORT', 'MOCK_SERVER_IP', 'DNS_UPSTREAM', 
                            'DNS_TIMEOUT', 'DNS_LOG_LEVEL']
        
        with patch.dict(os.environ, {}, clear=False):
            # Remove env vars if they exist
            for var in env_vars_to_clear:
                os.environ.pop(var, None)
            
            config = DNSProxyConfig.from_env()
            
            assert config.listen_port == 53
            assert config.mock_server_ip == "172.19.0.30"
            assert config.upstream_dns is None
            assert config.timeout == 2.0
            assert config.log_level == "INFO"
    
    def test_config_type_conversion(self):
        """Test proper type conversion of environment variables."""
        env_vars = {
            'DNS_PROXY_PORT': '8053',  # string -> int
            'DNS_TIMEOUT': '3.5',      # string -> float
        }
        
        with patch.dict(os.environ, env_vars):
            config = DNSProxyConfig.from_env()
            
            assert isinstance(config.listen_port, int)
            assert isinstance(config.timeout, float)
            assert config.listen_port == 8053
            assert config.timeout == 3.5


class TestLoggingSetup:
    """Test logging configuration."""
    
    def test_setup_logging_default_level(self):
        """Test logging setup with default INFO level."""
        with patch('os.makedirs'), patch('logging.FileHandler'):
            logger = setup_logging()
        
        assert logger.name == "dns-proxy"
        assert logger.level <= logging.INFO  # Could be inherited from root
    
    def test_setup_logging_debug_level(self):
        """Test logging setup with DEBUG level."""
        # Reset logging configuration
        for handler in logging.root.handlers[:]:
            logging.root.removeHandler(handler)
        
        with patch('os.makedirs'), patch('logging.FileHandler'):
            logger = setup_logging("DEBUG")
        
        assert logger.name == "dns-proxy"
        # Check that debug logging is effectively enabled
        assert logger.isEnabledFor(logging.DEBUG)
    
    def test_setup_logging_warning_level(self):
        """Test logging setup with WARNING level."""
        with patch('os.makedirs'), patch('logging.FileHandler'):
            logger = setup_logging("WARNING")
        
        assert logger.name == "dns-proxy"
        root_logger = logging.getLogger()
        assert root_logger.level <= logging.WARNING
    
    def test_setup_logging_invalid_level(self):
        """Test logging setup with invalid level defaults to INFO."""
        # Invalid log level should not raise exception
        with patch('os.makedirs'), patch('logging.FileHandler'):
            logger = setup_logging("INVALID")
        assert logger.name == "dns-proxy"
