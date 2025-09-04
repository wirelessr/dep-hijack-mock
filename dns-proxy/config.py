"""
Configuration management for DNS Proxy Server.
"""
import os
import logging
from dataclasses import dataclass
from typing import Optional


@dataclass
class DNSProxyConfig:
    """Configuration settings for DNS Proxy Server."""
    listen_port: int = 53
    mock_server_ip: str = "172.19.0.30"  # Static IP of mock server
    upstream_dns: Optional[str] = None  # Auto-detect from host
    timeout: float = 2.0
    log_level: str = "INFO"
    
    @classmethod
    def from_env(cls) -> 'DNSProxyConfig':
        """Create configuration from environment variables."""
        return cls(
            listen_port=int(os.getenv('DNS_PROXY_PORT', '53')),
            mock_server_ip=os.getenv('MOCK_SERVER_IP', '172.20.0.30'),
            upstream_dns=os.getenv('DNS_UPSTREAM', None),
            timeout=float(os.getenv('DNS_TIMEOUT', '2.0')),
            log_level=os.getenv('DNS_LOG_LEVEL', 'INFO')
        )


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """Set up logging configuration."""
    # Validate log level
    valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
    if log_level.upper() not in valid_levels:
        log_level = 'INFO'
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    return logging.getLogger("dns-proxy")
