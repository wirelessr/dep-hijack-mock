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
            mock_server_ip=os.getenv('MOCK_SERVER_IP', '172.19.0.30'),
            upstream_dns=os.getenv('DNS_UPSTREAM', None),
            timeout=float(os.getenv('DNS_TIMEOUT', '2.0')),
            log_level=os.getenv('DNS_LOG_LEVEL', 'INFO')
        )


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """Set up logging configuration with centralized logging."""
    # Validate log level
    valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
    if log_level.upper() not in valid_levels:
        log_level = 'INFO'
    
    # Create logs directory if it doesn't exist
    log_dir = '/var/log/dns-hijack'
    os.makedirs(log_dir, exist_ok=True)
    
    # Set up formatters
    formatter = logging.Formatter(
        '%(asctime)s - [DNS-PROXY] - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Set up handlers
    handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    handlers.append(console_handler)
    
    # File handler for centralized logging
    try:
        file_handler = logging.FileHandler(f'{log_dir}/dns-proxy.log')
        file_handler.setFormatter(formatter)
        handlers.append(file_handler)
    except (OSError, PermissionError) as e:
        print(f"Warning: Could not set up file logging: {e}")
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        handlers=handlers,
        format='%(asctime)s - [DNS-PROXY] - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    return logging.getLogger("dns-proxy")
