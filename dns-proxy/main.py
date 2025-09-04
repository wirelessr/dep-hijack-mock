#!/usr/bin/env python3
"""
DNS Proxy Server Main Entry Point.
Starts the DNS proxy server with configuration from environment variables.
"""
import signal
import sys
from config import DNSProxyConfig, setup_logging
from dns_proxy import DNSProxyServer


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    print("\nReceived shutdown signal, stopping DNS Proxy Server...")
    sys.exit(0)


def main():
    """Main entry point for DNS Proxy Server."""
    # Load configuration from environment
    config = DNSProxyConfig.from_env()
    
    # Set up logging
    logger = setup_logging(config.log_level)
    
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("=" * 50)
    logger.info("DNS Hijack Solution - DNS Proxy Server")
    logger.info("=" * 50)
    logger.info(f"Configuration:")
    logger.info(f"  Listen Port: {config.listen_port}")
    logger.info(f"  Mock Server IP: {config.mock_server_ip}")
    logger.info(f"  Upstream DNS: {config.upstream_dns or 'auto-detect'}")
    logger.info(f"  Timeout: {config.timeout}s")
    logger.info(f"  Log Level: {config.log_level}")
    logger.info("=" * 50)
    
    try:
        # Create and start DNS proxy server
        server = DNSProxyServer(config)
        server.start()
        
    except Exception as e:
        logger.error(f"Failed to start DNS Proxy Server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
