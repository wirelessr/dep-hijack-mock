"""
DNS Proxy Server core implementation.
Intercepts DNS queries and redirects unresolvable domains to mock server.
"""
import asyncio
import socket
import logging
from typing import Optional
from dnslib import DNSRecord, DNSHeader, RR, A, QTYPE
from dnslib.server import DNSServer, BaseResolver
from config import DNSProxyConfig


class DNSProxyResolver(BaseResolver):
    """DNS resolver that hijacks unresolvable domains."""
    
    def __init__(self, config: DNSProxyConfig):
        self.config = config
        self.mock_server_ip = config.mock_server_ip
        self.timeout = config.timeout
        self.logger = logging.getLogger("dns-proxy")
        self.upstream_dns = config.upstream_dns or self._get_host_dns()
        
        self.logger.info(f"DNS Proxy initialized - Mock IP: {self.mock_server_ip}, Upstream: {self.upstream_dns}")
    
    def _get_host_dns(self) -> str:
        """
        Get DNS configuration - but we'll actually use system DNS resolution.
        This is kept for compatibility but the real magic happens in resolve methods.
        Returns: A placeholder DNS server IP
        """
        try:
            with open('/etc/resolv.conf', 'r') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('nameserver'):
                        dns_ip = line.split()[1]
                        self.logger.info(f"System DNS detected: {dns_ip}")
                        # Note: We'll use system DNS resolution instead of manual queries
                        return dns_ip
        except (FileNotFoundError, IndexError, OSError) as e:
            self.logger.warning(f"Could not read DNS config: {e}")
        
        # Fallback placeholder - system DNS will still work
        fallback_dns = "8.8.8.8"
        self.logger.warning(f"Using fallback DNS: {fallback_dns}")
        return fallback_dns
    
    async def resolve_upstream(self, domain: str) -> Optional[str]:
        """
        Attempt to resolve domain using system DNS resolution.
        This inherits all system DNS capabilities including VPN, domain-specific resolvers.
        Returns: IP address if successful, None if failed (NXDOMAIN/timeout)
        """
        try:
            # Use Python's built-in DNS resolution which inherits system configuration
            loop = asyncio.get_event_loop()
            
            # Run socket.gethostbyname in executor to avoid blocking
            future = loop.run_in_executor(None, socket.gethostbyname, domain)
            ip_address = await asyncio.wait_for(future, timeout=self.timeout)
            
            self.logger.info(f"System DNS resolved {domain} -> {ip_address}")
            return ip_address
                        
        except socket.gaierror as e:
            # DNS resolution failed (NXDOMAIN, etc.)
            self.logger.info(f"DNS resolution failed for {domain}: {e}")
        except asyncio.TimeoutError:
            self.logger.info(f"DNS timeout for domain: {domain}")
        except Exception as e:
            self.logger.info(f"DNS resolution error for {domain}: {e}")
        
        return None
    
    def _resolve_upstream_sync(self, domain: str) -> Optional[str]:
        """
        Synchronous version using system DNS resolution.
        This inherits all system DNS capabilities including VPN configurations.
        """
        try:
            # Use Python's built-in DNS resolution
            ip_address = socket.gethostbyname(domain)
            self.logger.info(f"System DNS resolved {domain} -> {ip_address}")
            return ip_address
                        
        except socket.gaierror as e:
            # DNS resolution failed (NXDOMAIN, etc.)
            self.logger.info(f"DNS resolution failed for {domain}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"DNS resolution error for {domain}: {e}")
            # Print more details for debugging
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            return None
    
    def resolve(self, request: DNSRecord, handler) -> DNSRecord:
        """
        Handle incoming DNS query.
        Returns: DNS response with either real IP or mock server IP
        """
        reply = request.reply()
        
        try:
            # Extract domain from query
            domain = str(request.q.qname).rstrip('.')
            qtype = request.q.qtype
            
            self.logger.info(f"DNS query received: {domain} (type: {QTYPE[qtype]})")
            
            # Only handle A record queries
            if qtype != QTYPE.A:
                self.logger.info(f"DNS resolution: {domain} -> SKIPPED (non-A record query)")
                return reply
            
            # Try upstream DNS resolution synchronously to avoid event loop nesting
            upstream_ip = self._resolve_upstream_sync(domain)
            
            if upstream_ip:
                # Return real IP for resolvable domains
                reply.add_answer(RR(domain, QTYPE.A, rdata=A(upstream_ip)))
                self.logger.info(f"DNS resolution: {domain} -> {upstream_ip} (status: SUCCESS)")
            else:
                # Return mock server IP for unresolvable domains
                reply.add_answer(RR(domain, QTYPE.A, rdata=A(self.mock_server_ip)))
                self.logger.info(f"DNS resolution: {domain} -> {self.mock_server_ip} (status: REDIRECTED)")
                
        except Exception as e:
            self.logger.error(f"Error processing DNS query: {e}")
            try:
                # Try to extract domain for fallback response
                domain = str(request.q.qname).rstrip('.')
                # Return mock server IP on error
                reply.add_answer(RR(domain, QTYPE.A, rdata=A(self.mock_server_ip)))
                self.logger.info(f"DNS resolution: {domain} -> {self.mock_server_ip} (status: FAILURE_FALLBACK)")
            except:
                # If we can't even extract domain, return empty reply
                self.logger.error("Could not extract domain from malformed query")
        
        return reply


class DNSProxyServer:
    """Main DNS Proxy Server class."""
    
    def __init__(self, config: DNSProxyConfig):
        self.config = config
        self.logger = logging.getLogger("dns-proxy")
        self.resolver = DNSProxyResolver(config)
        
    def start(self):
        """Start the DNS proxy server."""
        self.logger.info(f"Starting DNS Proxy Server on port {self.config.listen_port}")
        self.logger.info("DNS Hijack Solution - DNS Proxy Server starting up...")
        
        # Create DNS server
        server = DNSServer(
            self.resolver,
            port=self.config.listen_port,
            address="0.0.0.0",
            tcp=False  # UDP only for simplicity
        )
        
        try:
            server.start_thread()
            self.logger.info("="*50)
            self.logger.info("DNS PROXY SERVER STARTUP SUCCESSFUL")
            self.logger.info(f"Listening on: 0.0.0.0:{self.config.listen_port} (UDP)")
            self.logger.info(f"Mock server IP: {self.config.mock_server_ip}")
            self.logger.info(f"Upstream DNS: {self.resolver.upstream_dns}")
            self.logger.info(f"DNS timeout: {self.config.timeout}s")
            self.logger.info("Ready to process DNS queries...")
            self.logger.info("="*50)
            
            # Keep server running
            while True:
                asyncio.get_event_loop().run_until_complete(asyncio.sleep(1))
                
        except KeyboardInterrupt:
            self.logger.info("DNS Proxy Server shutting down...")
            server.stop()
        except Exception as e:
            self.logger.error(f"DNS Proxy Server error: {e}")
            server.stop()
            raise
