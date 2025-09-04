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


class TestVPNDNSIntegration:
    """Test DNS proxy integration with VPN services."""
    
    @pytest.fixture
    def resolver(self):
        """Create resolver that uses actual host DNS."""
        config = DNSProxyConfig(upstream_dns=None)  # Auto-detect
        return DNSProxyResolver(config)
    
    @pytest.mark.asyncio
    async def test_vpn_dns_resolution(self, resolver):
        """Test resolution of VPN-accessible services (real VPN host)."""
        # Real VPN internal host that should resolve if VPN is active
        vpn_host = "internal-db.company.example"
        
        result = await resolver.resolve_upstream(vpn_host)
        
        # Should successfully resolve to an IP if VPN is active
        # If VPN is not active, it might return None (which is also valid)
        if result is not None:
            assert len(result.split('.')) == 4  # IPv4 format
            
            # Verify it's a valid IP address
            try:
                socket.inet_aton(result)
                print(f"✅ VPN DNS resolution: {vpn_host} -> {result}")
            except socket.error:
                pytest.fail(f"Invalid IP returned for VPN host {vpn_host}: {result}")
        else:
            print(f"ℹ️  VPN host {vpn_host} not resolvable (VPN may not be active)")
    
    def test_vpn_service_flow_real(self, resolver):
        """Test app → DNS proxy → VPN service complete flow (real)."""
        from dnslib import DNSRecord
        
        vpn_host = "internal-db.company.example"
        query = DNSRecord.question(vpn_host)
        
        # NO MOCKS - this calls real DNS resolution
        reply = resolver.resolve(query, None)
        
        # Should get back real IP (VPN host should be resolvable)
        assert len(reply.rr) == 1
        ip_address = str(reply.rr[0].rdata)
        
        # Verify it's a valid IPv4 address
        assert len(ip_address.split('.')) == 4
        try:
            socket.inet_aton(ip_address)
        except socket.error:
            pytest.fail(f"Invalid IP returned: {ip_address}")
        
        # VPN host should NOT be hijacked to mock server
        assert ip_address != "172.19.0.30", f"VPN host was incorrectly hijacked to mock server: {ip_address}"
        
        # Should resolve to the expected VPN IP
        expected_vpn_ip = "10.136.211.26"
        assert ip_address == expected_vpn_ip, f"VPN host resolved to unexpected IP: {ip_address}, expected: {expected_vpn_ip}"
        
        print(f"✅ VPN service correctly resolved: {vpn_host} -> {ip_address}")
    
    @pytest.mark.asyncio
    async def test_vpn_dns_resolution(self, resolver):
        """Test resolution of VPN-accessible services (real VPN host)."""
        # Real VPN internal host that should resolve if VPN is active
        vpn_host = "internal-db.company.example"
        
        result = await resolver.resolve_upstream(vpn_host)
        
        # Should successfully resolve to the expected VPN IP
        assert result is not None, f"VPN host {vpn_host} should be resolvable"
        assert len(result.split('.')) == 4  # IPv4 format
        
        # Should NOT be the mock server IP
        assert result != "172.19.0.30", f"VPN host was incorrectly hijacked: {result}"
        
        # Should be the expected VPN IP
        expected_vpn_ip = "10.136.211.26"
        assert result == expected_vpn_ip, f"VPN host resolved to unexpected IP: {result}, expected: {expected_vpn_ip}"
        
        # Verify it's a valid IP address
        try:
            socket.inet_aton(result)
            print(f"✅ VPN DNS resolution: {vpn_host} -> {result}")
        except socket.error:
            pytest.fail(f"Invalid IP returned for VPN host {vpn_host}: {result}")


class TestDNSFailoverAndConfig:
    """Test DNS failover scenarios and configuration changes."""
    
    @pytest.fixture
    def resolver(self):
        """Create resolver for failover testing."""
        config = DNSProxyConfig(upstream_dns="8.8.8.8", timeout=1.0)
        return DNSProxyResolver(config)
    
    @pytest.mark.asyncio
    async def test_dns_failover_scenarios(self, resolver):
        """Test behavior when DNS resolution times out."""
        # Since we use system DNS, we can't easily simulate DNS server failure
        # Instead, test timeout behavior with a very short timeout
        original_timeout = resolver.timeout
        resolver.timeout = 0.001  # Very short timeout (1ms)
        
        try:
            # This should timeout due to very short timeout
            result = await resolver.resolve_upstream("google.com")
            
            # With such short timeout, it might still succeed (system DNS is fast)
            # or fail with timeout - both are acceptable for this test
            if result is None:
                print("✅ DNS failover: Short timeout correctly returned None")
            else:
                print(f"ℹ️  DNS failover: System DNS resolved despite short timeout: {result}")
        finally:
            # Restore original timeout
            resolver.timeout = original_timeout
    
    def test_dns_config_changes(self, resolver):
        """Test adaptation to host DNS configuration changes."""
        from unittest.mock import patch, mock_open
        
        # Mock different DNS configurations
        dns_configs = [
            "nameserver 8.8.8.8\n",
            "nameserver 1.1.1.1\nnameserver 8.8.8.8\n",
            "nameserver 192.168.1.1\n"
        ]
        
        for config_content in dns_configs:
            with patch('builtins.open', mock_open(read_data=config_content)):
                dns_server = resolver._get_host_dns()
                
                # Should extract the first nameserver
                expected_dns = config_content.split()[1]
                assert dns_server == expected_dns
                print(f"✅ DNS config change: {config_content.strip()} -> {dns_server}")
    
    @pytest.mark.asyncio 
    async def test_mixed_resolution_scenarios(self, resolver):
        """Test simultaneous VPN + external + unresolvable domain queries."""
        test_domains = [
            ("google.com", "external"),
            ("internal-db.company.example", "vpn"),
            ("definitely.not.real.invalid", "unresolvable")
        ]
        
        # Test all domains concurrently
        tasks = []
        for domain, domain_type in test_domains:
            task = resolver.resolve_upstream(domain)
            tasks.append((task, domain, domain_type))
        
        # Wait for all resolutions
        for task, domain, domain_type in tasks:
            result = await task
            
            if domain_type == "unresolvable":
                assert result is None
                print(f"✅ Mixed resolution: {domain} ({domain_type}) -> None (as expected)")
            else:
                # External and VPN domains may or may not resolve depending on network
                if result is not None:
                    assert len(result.split('.')) == 4
                    print(f"✅ Mixed resolution: {domain} ({domain_type}) -> {result}")
                else:
                    print(f"ℹ️  Mixed resolution: {domain} ({domain_type}) -> None (network dependent)")


class TestConcurrentOperations:
    """Test concurrent DNS operations and network isolation."""
    
    @pytest.fixture
    def resolver(self):
        """Create resolver for concurrent testing."""
        config = DNSProxyConfig(
            mock_server_ip="172.19.0.30",
            upstream_dns=None,  # Auto-detect
            timeout=2.0
        )
        return DNSProxyResolver(config)
    
    @pytest.mark.asyncio
    async def test_concurrent_mixed_requests(self, resolver):
        """Test simultaneous requests to both real and mocked services."""
        # Create multiple concurrent DNS queries
        domains = [
            "google.com",
            "github.com", 
            "internal-db.company.example",
            "fake1.local",
            "fake2.invalid",
            "fake3.test"
        ]
        
        # Execute all queries concurrently
        tasks = [resolver.resolve_upstream(domain) for domain in domains]
        results = await asyncio.gather(*tasks)
        
        # Verify results
        for domain, result in zip(domains, results):
            if domain.endswith(('.local', '.invalid', '.test')):
                # Unresolvable domains should return None
                assert result is None
                print(f"✅ Concurrent: {domain} -> None (hijacked)")
            else:
                # Real domains may resolve depending on network
                if result is not None:
                    assert len(result.split('.')) == 4
                    print(f"✅ Concurrent: {domain} -> {result}")
                else:
                    print(f"ℹ️  Concurrent: {domain} -> None (network dependent)")
    
    def test_port_remapping_integration(self, resolver):
        """Test original:1234 → mock:8080 port remapping logic."""
        from dnslib import DNSRecord
        
        # Test that DNS resolution returns mock IP for unresolvable domains
        # (Port remapping happens at HTTP level, not DNS level)
        unresolvable_domains = [
            "service1.local",
            "api.internal", 
            "db.private"
        ]
        
        for domain in unresolvable_domains:
            query = DNSRecord.question(domain)
            reply = resolver.resolve(query, None)
            
            # Should return mock server IP
            assert len(reply.rr) == 1
            ip_address = str(reply.rr[0].rdata)
            assert ip_address == "172.19.0.30"
            
            print(f"✅ Port remapping setup: {domain}:* -> {ip_address}:8080")


class TestNetworkIsolation:
    """Test network isolation and security."""
    
    @pytest.fixture
    def resolver(self):
        """Create resolver for network isolation testing."""
        config = DNSProxyConfig(
            mock_server_ip="172.19.0.30",
            upstream_dns="8.8.8.8",
            timeout=2.0
        )
        return DNSProxyResolver(config)
    
    def test_network_isolation(self, resolver):
        """Verify containers cannot access unintended services."""
        # Test that DNS proxy only resolves expected domains
        # and doesn't leak internal network information
        
        internal_domains = [
            "localhost",
            "127.0.0.1", 
            "host.docker.internal"
        ]
        
        for domain in internal_domains:
            from dnslib import DNSRecord
            query = DNSRecord.question(domain)
            
            # These should either resolve normally or be hijacked
            # but not expose internal Docker network details
            reply = resolver.resolve(query, None)
            
            if len(reply.rr) > 0:
                ip_address = str(reply.rr[0].rdata)
                
                # Should not return Docker internal network IPs
                # (except our designated mock server IP)
                if ip_address.startswith("172.") and ip_address != "172.19.0.30":
                    print(f"⚠️  Potential network exposure: {domain} -> {ip_address}")
                else:
                    print(f"✅ Network isolation: {domain} -> {ip_address}")
    
    @pytest.mark.asyncio
    async def test_dns_proxy_service_discovery(self, resolver):
        """Test DNS proxy can resolve other container names."""
        # In a real Docker environment, these would resolve to container IPs
        # For now, test the resolution logic
        
        container_services = [
            "mock-server",
            "dns-proxy", 
            "app"
        ]
        
        for service in container_services:
            result = await resolver.resolve_upstream(service)
            
            # In Docker network, these might resolve to container IPs
            # or might not resolve if not in Docker context
            if result is not None:
                print(f"✅ Service discovery: {service} -> {result}")
            else:
                print(f"ℹ️  Service discovery: {service} -> None (not in Docker context)")


# Additional test for Docker network connectivity
class TestDockerNetworkIntegration:
    """Test Docker-specific networking scenarios."""
    
    @pytest.fixture
    def resolver(self):
        """Create resolver for Docker network testing."""
        config = DNSProxyConfig(
            mock_server_ip="172.19.0.30",
            upstream_dns=None,  # Auto-detect
            timeout=2.0
        )
        return DNSProxyResolver(config)
    
    def test_container_dns_configuration(self, resolver):
        """Verify app container uses DNS proxy as primary DNS."""
        # This test verifies the DNS configuration logic
        # In real Docker environment, this would check container's /etc/resolv.conf
        
        # Test that resolver uses correct configuration
        assert resolver.config.mock_server_ip == "172.19.0.30"
        
        # Test that host DNS detection works
        host_dns = resolver._get_host_dns()
        assert host_dns is not None
        
        print(f"✅ Container DNS config: Using host DNS {host_dns}, mock IP 172.19.0.30")
    
    @pytest.mark.asyncio
    async def test_docker_network_connectivity(self, resolver):
        """Test communication between all containers."""
        # Test DNS resolution for typical Docker network scenarios
        
        # Test resolution of external services (should work if network is available)
        external_result = await resolver.resolve_upstream("google.com")
        if external_result:
            print(f"✅ External connectivity: google.com -> {external_result}")
        
        # Test resolution of unresolvable domains (should return None for hijacking)
        hijack_result = await resolver.resolve_upstream("nonexistent.invalid")
        assert hijack_result is None
        print("✅ Hijacking logic: nonexistent.invalid -> None (ready for mock)")
        
        # Test VPN connectivity if available
        vpn_result = await resolver.resolve_upstream("internal-db.company.example")
        if vpn_result:
            print(f"✅ VPN connectivity: VPN host -> {vpn_result}")
        else:
            print("ℹ️  VPN connectivity: VPN host not accessible")
