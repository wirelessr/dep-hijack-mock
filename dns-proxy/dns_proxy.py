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
        Get DNS configuration from host system.
        Reads /etc/resolv.conf to inherit host DNS settings including VPN.
        Returns: Host's primary DNS server IP
        """
        try:
            with open('/etc/resolv.conf', 'r') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('nameserver'):
                        dns_ip = line.split()[1]
                        self.logger.info(f"Detected host DNS server: {dns_ip}")
                        return dns_ip
        except (FileNotFoundError, IndexError, OSError) as e:
            self.logger.warning(f"Could not read host DNS config: {e}")
        
        # Fallback to Google DNS if host detection fails
        fallback_dns = "8.8.8.8"
        self.logger.warning(f"Using fallback DNS: {fallback_dns}")
        return fallback_dns
    
    async def resolve_upstream(self, domain: str) -> Optional[str]:
        """
        Attempt to resolve domain via upstream DNS with timeout.
        Returns: IP address if successful, None if failed (NXDOMAIN/timeout)
        """
        try:
            # Create DNS query - use string for qtype, not enum
            query = DNSRecord.question(domain, qtype="A")
            
            # Send query to upstream DNS with timeout
            loop = asyncio.get_event_loop()
            future = loop.run_in_executor(
                None, 
                self._sync_dns_query, 
                query.pack(), 
                self.upstream_dns
            )
            
            response_data = await asyncio.wait_for(future, timeout=self.timeout)
            
            if response_data:
                response = DNSRecord.parse(response_data)
                # Extract A record if present
                for rr in response.rr:
                    if rr.rtype == QTYPE.A:
                        ip = str(rr.rdata)
                        self.logger.info(f"Upstream DNS resolved {domain} -> {ip}")
                        return ip
                        
        except asyncio.TimeoutError:
            self.logger.info(f"DNS timeout for domain: {domain}")
        except Exception as e:
            self.logger.info(f"DNS resolution failed for {domain}: {e}")
        
        return None
    
    def _sync_dns_query(self, query_data: bytes, dns_server: str) -> Optional[bytes]:
        """Synchronous DNS query for use with executor."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(self.timeout)
            sock.sendto(query_data, (dns_server, 53))
            response_data, _ = sock.recvfrom(512)
            sock.close()
            return response_data
        except Exception:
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
    
    def _resolve_upstream_sync(self, domain: str) -> Optional[str]:
        """
        Synchronous version of upstream DNS resolution to avoid event loop nesting.
        """
        try:
            # Create DNS query
            query = DNSRecord.question(domain, qtype="A")
            
            # Send query to upstream DNS with timeout
            response_data = self._sync_dns_query(query.pack(), self.upstream_dns)
            
            if response_data:
                response = DNSRecord.parse(response_data)
                # Extract A record if present
                for rr in response.rr:
                    if rr.rtype == QTYPE.A:
                        ip = str(rr.rdata)
                        self.logger.info(f"Upstream DNS resolved {domain} -> {ip}")
                        return ip
                        
        except Exception as e:
            self.logger.info(f"DNS resolution failed for {domain}: {e}")
        
        return None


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
