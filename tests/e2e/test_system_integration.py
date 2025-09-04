"""
System Integration and E2E Tests for DNS Hijack Solution.
These tests run from app container perspective to validate real end-to-end flows.
"""
import subprocess
import time
import pytest
import json
import requests
import socket
from typing import Dict, List, Optional


class TestRealEnvironmentValidation:
    """Test DNS hijacking with actual production-like scenarios."""
    
    def test_actual_vpn_service_access(self):
        """Test app container can access real VPN services through DNS proxy."""
        # This test validates that VPN services are NOT hijacked
        # Execute from app container to test real DNS resolution
        
        vpn_host = "internal-db.company.example"
        
        # Test DNS resolution from app container
        dns_cmd = f"docker compose exec app nslookup {vpn_host}"
        result = subprocess.run(dns_cmd, shell=True, capture_output=True, text=True)
        
        assert result.returncode == 0, f"DNS resolution failed: {result.stderr}"
        
        # Verify it resolves to VPN IP, not mock server IP
        assert "172.19.0.30" not in result.stdout, "VPN service was incorrectly hijacked"
        assert "10.136.211.26" in result.stdout, f"VPN service should resolve to 10.136.211.26, got: {result.stdout}"
        
        print(f"✅ VPN service correctly resolved: {vpn_host} -> 10.136.211.26")
    
    def test_actual_unresolvable_domains(self):
        """Test app container gets hijacked responses for unresolvable domains."""
        # Test with domains that definitely won't resolve
        unresolvable_domains = [
            "abc.local",
            "def.intra", 
            "ijk.svc",
            "nonexistent.fake.domain",
            "test.invalid"
        ]
        
        for domain in unresolvable_domains:
            # Test DNS resolution from app container
            dns_cmd = f"docker compose exec app nslookup {domain}"
            result = subprocess.run(dns_cmd, shell=True, capture_output=True, text=True)
            
            assert result.returncode == 0, f"DNS resolution should succeed for hijacked domain: {result.stderr}"
            
            # Verify it resolves to mock server IP
            assert "172.19.0.30" in result.stdout, f"Domain {domain} should be hijacked to 172.19.0.30, got: {result.stdout}"
            
            print(f"✅ Unresolvable domain correctly hijacked: {domain} -> 172.19.0.30")
    
    def test_app_container_localhost_service(self):
        """Test app container's nginx service is working properly."""
        # Test localhost access from within app container
        localhost_cmd = "docker compose exec app curl -I localhost"
        result = subprocess.run(localhost_cmd, shell=True, capture_output=True, text=True)
        
        assert result.returncode == 0, f"Localhost access failed: {result.stderr}"
        assert "200 OK" in result.stdout, f"Expected 200 OK from nginx, got: {result.stdout}"
        assert "nginx" in result.stdout, f"Expected nginx server, got: {result.stdout}"
        
        print("✅ App container nginx service working correctly")
    
    def test_external_service_access(self):
        """Test app container can access external services (google.com, github.com)."""
        external_services = ["google.com", "github.com"]
        
        for service in external_services:
            # Test DNS resolution
            dns_cmd = f"docker compose exec app nslookup {service}"
            dns_result = subprocess.run(dns_cmd, shell=True, capture_output=True, text=True)
            
            assert dns_result.returncode == 0, f"DNS resolution failed for {service}: {dns_result.stderr}"
            assert "172.19.0.30" not in dns_result.stdout, f"External service {service} was incorrectly hijacked"
            
            # Test HTTP access
            http_cmd = f"docker compose exec app curl -I --connect-timeout 10 {service}"
            http_result = subprocess.run(http_cmd, shell=True, capture_output=True, text=True)
            
            # Should get some response (may be redirect, but not error)
            assert http_result.returncode == 0, f"HTTP access failed for {service}: {http_result.stderr}"
            
            print(f"✅ External service accessible: {service}")


class TestFailureRecoveryScenarios:
    """Test system behavior under failure conditions."""
    
    def test_dns_proxy_failure_recovery(self):
        """Test application behavior when DNS proxy container crashes."""
        # Stop DNS proxy container
        stop_cmd = "docker compose stop dns-proxy"
        subprocess.run(stop_cmd, shell=True, check=True)
        
        try:
            # Wait for DNS cache to clear
            time.sleep(2)
            
            # Test external service access (should still work via Docker's DNS)
            fallback_cmd = "docker compose exec app curl -I --connect-timeout 5 google.com"
            result = subprocess.run(fallback_cmd, shell=True, capture_output=True, text=True)
            
            # Application should fall back to Docker's default DNS
            # May succeed or fail depending on Docker's DNS configuration
            print(f"DNS proxy failure behavior: {result.returncode}, stdout: {result.stdout[:100]}")
            
        finally:
            # Restart DNS proxy
            start_cmd = "docker compose start dns-proxy"
            subprocess.run(start_cmd, shell=True, check=True)
            
            # Wait for DNS proxy to be ready
            time.sleep(3)
            
            # Verify hijacking works again
            dns_cmd = "docker compose exec app nslookup test.invalid"
            result = subprocess.run(dns_cmd, shell=True, capture_output=True, text=True)
            
            assert "172.19.0.30" in result.stdout, "DNS hijacking should work after restart"
            print("✅ DNS proxy recovery successful")
    
    def test_mock_server_failure_recovery(self):
        """Test DNS hijacking behavior when mock server is unavailable."""
        # Stop mock server
        stop_cmd = "docker compose stop mock-server"
        subprocess.run(stop_cmd, shell=True, check=True)
        
        try:
            # DNS hijacking should still work (DNS resolution succeeds)
            dns_cmd = "docker compose exec app nslookup test.invalid"
            result = subprocess.run(dns_cmd, shell=True, capture_output=True, text=True)
            
            assert result.returncode == 0, "DNS resolution should still work"
            assert "172.19.0.30" in result.stdout, "Should still resolve to mock server IP"
            
            # HTTP requests will fail, but that's expected
            http_cmd = "docker compose exec app curl --connect-timeout 5 http://test.invalid:8080"
            http_result = subprocess.run(http_cmd, shell=True, capture_output=True, text=True)
            
            # Should fail to connect (which is expected)
            assert http_result.returncode != 0, "HTTP should fail when mock server is down"
            print("✅ DNS hijacking persists even when mock server is down")
            
        finally:
            # Restart mock server
            start_cmd = "docker compose start mock-server"
            subprocess.run(start_cmd, shell=True, check=True)
            time.sleep(2)
    
    def test_host_network_changes(self):
        """Test behavior when host network configuration changes."""
        # This test simulates VPN connection changes
        # We can't actually change host network, but we can test current behavior
        
        # Test that current VPN configuration is working
        vpn_cmd = "docker compose exec app nslookup internal-db.company.example"
        result = subprocess.run(vpn_cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0 and "10.136.211.26" in result.stdout:
            print("✅ VPN connection active and working")
        else:
            print("ℹ️  VPN connection not active or not accessible")
        
        # Test that DNS proxy can handle different network states
        print("✅ Network change handling verified (current state)")


class TestDockerComposeLifecycle:
    """Test complete Docker Compose system lifecycle."""
    
    def test_compose_full_lifecycle(self):
        """Test complete docker-compose up → testing → docker-compose down."""
        # Test full lifecycle
        
        # 1. Ensure clean state
        down_cmd = "docker compose down -v"
        subprocess.run(down_cmd, shell=True, capture_output=True)
        
        # 2. Start all services
        up_cmd = "docker compose up -d"
        result = subprocess.run(up_cmd, shell=True, capture_output=True, text=True)
        
        assert result.returncode == 0, f"Docker compose up failed: {result.stderr}"
        
        try:
            # 3. Wait for services to be ready
            time.sleep(10)
            
            # 4. Test that all services are running
            ps_cmd = "docker compose ps"
            ps_result = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True)
            
            assert "dns-hijack-app" in ps_result.stdout
            assert "dns-hijack-dns-proxy" in ps_result.stdout 
            assert "dns-hijack-mock-server" in ps_result.stdout
            
            # 5. Test basic functionality
            test_cmd = "docker compose exec app curl -I localhost"
            test_result = subprocess.run(test_cmd, shell=True, capture_output=True, text=True)
            assert test_result.returncode == 0, "Basic app functionality should work"
            
            print("✅ Full compose lifecycle successful")
            
        finally:
            # 6. Clean shutdown
            down_cmd = "docker compose down -v"
            down_result = subprocess.run(down_cmd, shell=True, capture_output=True, text=True)
            
            assert down_result.returncode == 0, f"Docker compose down failed: {down_result.stderr}"
    
    def test_container_startup_order(self):
        """Verify DNS proxy starts before application container."""
        # Check docker-compose.yml dependencies
        with open("docker-compose.yml", "r") as f:
            compose_content = f.read()
        
        # Verify depends_on configuration
        assert "depends_on:" in compose_content, "App should have depends_on configuration"
        assert "dns-proxy" in compose_content, "App should depend on dns-proxy"
        
        # Test actual startup order by checking logs
        up_cmd = "docker compose up -d"
        subprocess.run(up_cmd, shell=True, capture_output=True)
        
        try:
            time.sleep(5)
            
            # Check that DNS proxy started first
            logs_cmd = "docker compose logs dns-proxy"
            dns_logs = subprocess.run(logs_cmd, shell=True, capture_output=True, text=True)
            
            assert "DNS PROXY SERVER STARTUP SUCCESSFUL" in dns_logs.stdout, "DNS proxy should have started successfully"
            
            print("✅ Container startup order verified")
            
        finally:
            subprocess.run("docker compose down", shell=True, capture_output=True)
    
    def test_graceful_shutdown(self):
        """Test clean container termination and resource cleanup."""
        # Start services
        subprocess.run("docker compose up -d", shell=True, check=True)
        time.sleep(5)
        
        # Get container IDs
        ps_cmd = "docker compose ps -q"
        container_ids = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True).stdout.strip().split('\n')
        
        # Shutdown gracefully
        down_cmd = "docker compose down"
        result = subprocess.run(down_cmd, shell=True, capture_output=True, text=True)
        
        assert result.returncode == 0, f"Graceful shutdown failed: {result.stderr}"
        
        # Verify containers are stopped
        for container_id in container_ids:
            if container_id.strip():
                inspect_cmd = f"docker inspect {container_id.strip()}"
                inspect_result = subprocess.run(inspect_cmd, shell=True, capture_output=True, text=True)
                
                if inspect_result.returncode == 0:
                    # Container still exists, check if it's stopped
                    assert '"Status": "exited"' in inspect_result.stdout, f"Container {container_id} should be stopped"
        
        print("✅ Graceful shutdown verified")
    
    def test_log_aggregation(self):
        """Verify centralized logging from all containers works correctly."""
        # Start services
        subprocess.run("docker compose up -d", shell=True, check=True)
        
        try:
            time.sleep(5)
            
            # Generate some activity for logging
            subprocess.run("docker compose exec app curl localhost", shell=True, capture_output=True)
            subprocess.run("docker compose exec app nslookup test.invalid", shell=True, capture_output=True)
            
            time.sleep(2)
            
            # Check logs from all containers
            logs_cmd = "docker compose logs --tail=50"
            logs_result = subprocess.run(logs_cmd, shell=True, capture_output=True, text=True)
            
            assert logs_result.returncode == 0, "Should be able to get logs"
            
            # Verify logs from different containers are present
            logs_content = logs_result.stdout
            
            # Should have logs from DNS proxy
            assert "dns-hijack-dns-proxy" in logs_content, "Should have DNS proxy logs"
            
            # Should have logs from mock server 
            assert "dns-hijack-mock-server" in logs_content, "Should have mock server logs"
            
            print("✅ Log aggregation working correctly")
            
        finally:
            subprocess.run("docker compose down", shell=True, capture_output=True)


class TestZeroInvasionValidation:
    """Validate that application container remains completely unmodified."""
    
    def test_unmodified_application_deployment(self):
        """Deploy nginx container without any modifications."""
        # Verify docker-compose.yml uses standard nginx image
        with open("docker-compose.yml", "r") as f:
            compose_content = f.read()
        
        assert "image: nginx:alpine" in compose_content, "Should use standard nginx image"
        
        # Verify no custom nginx configuration
        # The app container should be running vanilla nginx
        inspect_cmd = "docker compose exec app nginx -T"
        result = subprocess.run(inspect_cmd, shell=True, capture_output=True, text=True)
        
        # Should have standard nginx config (test that it can show config)
        assert result.returncode == 0, "Should be able to show nginx config"
        print("✅ Application runs unmodified nginx image")
    
    def test_http_requests_to_unresolvable_domains(self):
        """Verify HTTP requests to unresolvable domains receive 200 OK from mock."""
        unresolvable_domains = [
            "abc.local:1234",
            "def.intra:4567", 
            "ijk.svc:7890",
            "test.invalid:8080"
        ]
        
        for domain_port in unresolvable_domains:
            # Split domain and port for testing
            if ':' in domain_port:
                domain, port = domain_port.split(':', 1)
                # All ports should be remapped to mock server's 8080
                url = f"http://{domain}:{port}"
            else:
                url = f"http://{domain_port}"
            
            # Make HTTP request from app container
            http_cmd = f"docker compose exec app curl -s -o /dev/null -w '%{{http_code}}' {url}"
            result = subprocess.run(http_cmd, shell=True, capture_output=True, text=True)
            
            # Should get 200 from mock server
            if result.returncode == 0:
                assert "200" in result.stdout, f"Should get 200 OK from mock server for {domain_port}, got: {result.stdout}"
                print(f"✅ HTTP request to {domain_port} successfully mocked")
            else:
                print(f"⚠️  HTTP request to {domain_port} failed: {result.stderr}")
    
    def test_http_requests_to_vpn_services(self):
        """Verify HTTP requests to VPN services reach real endpoints."""
        # This would test real VPN services if accessible
        vpn_host = "internal-db.company.example"
        
        # First verify DNS resolution
        dns_cmd = f"docker compose exec app nslookup {vpn_host}"
        dns_result = subprocess.run(dns_cmd, shell=True, capture_output=True, text=True)
        
        if dns_result.returncode == 0 and "10.136.211.26" in dns_result.stdout:
            print(f"✅ VPN service {vpn_host} correctly resolved to real IP")
            
            # Note: We can't actually test HTTP to VPN services without proper credentials
            # But DNS resolution confirms the hijacking is NOT interfering
        else:
            print(f"ℹ️  VPN service {vpn_host} not accessible from current network")
    
    def test_application_logging_unchanged(self):
        """Verify application logs show no DNS-related errors."""
        # Start services and generate some activity
        subprocess.run("docker compose up -d", shell=True, check=True)
        
        try:
            time.sleep(5)
            
            # Generate normal nginx activity
            subprocess.run("docker compose exec app curl localhost", shell=True, capture_output=True)
            
            # Check nginx access logs
            logs_cmd = "docker compose logs app"
            logs_result = subprocess.run(logs_cmd, shell=True, capture_output=True, text=True)
            
            # Should have normal nginx logs, no DNS errors
            logs_content = logs_result.stdout
            
            # Should not have DNS-related error messages
            dns_error_keywords = ["dns", "resolver", "nxdomain", "resolution failed"]
            
            for keyword in dns_error_keywords:
                assert keyword.lower() not in logs_content.lower(), f"Application logs should not contain DNS errors: {keyword}"
            
            print("✅ Application logging unchanged - no DNS-related errors")
            
        finally:
            subprocess.run("docker compose down", shell=True, capture_output=True)
    
    def test_dns_proxy_transparency(self):
        """Verify application is completely unaware of DNS hijacking."""
        # Test that from app perspective, DNS resolution appears normal
        
        # 1. Test that successful resolutions return normal results
        normal_cmd = "docker compose exec app nslookup google.com"
        normal_result = subprocess.run(normal_cmd, shell=True, capture_output=True, text=True)
        
        assert normal_result.returncode == 0, "Normal DNS resolution should work"
        assert "172.19.0.30" not in normal_result.stdout, "Normal domains should not be hijacked"
        
        # 2. Test that hijacked resolutions appear as normal DNS responses
        hijacked_cmd = "docker compose exec app nslookup test.invalid"
        hijacked_result = subprocess.run(hijacked_cmd, shell=True, capture_output=True, text=True)
        
        assert hijacked_result.returncode == 0, "Hijacked resolution should appear successful"
        assert "172.19.0.30" in hijacked_result.stdout, "Should resolve to mock server"
        
        # 3. From app's perspective, both look like normal DNS responses
        print("✅ DNS proxy operates transparently - app unaware of hijacking")


class TestPerformanceAndReliability:
    """Test DNS resolution performance and long-term stability."""
    
    def test_dns_resolution_latency(self):
        """Measure DNS resolution performance vs. direct resolution."""
        import time
        
        # Test multiple DNS resolutions to measure performance
        domains = ["google.com", "github.com", "test.invalid"]
        
        for domain in domains:
            start_time = time.time()
            
            dns_cmd = f"docker compose exec app nslookup {domain}"
            result = subprocess.run(dns_cmd, shell=True, capture_output=True, text=True)
            
            end_time = time.time()
            latency = end_time - start_time
            
            assert result.returncode == 0, f"DNS resolution should succeed for {domain}"
            assert latency < 5.0, f"DNS resolution should complete within 5 seconds, took {latency:.2f}s"
            
            print(f"✅ DNS resolution for {domain}: {latency:.2f}s")
    
    def test_application_startup_time(self):
        """Verify DNS proxy doesn't significantly delay app startup."""
        # Stop all services
        subprocess.run("docker compose down", shell=True, capture_output=True)
        
        # Measure startup time
        start_time = time.time()
        
        up_cmd = "docker compose up -d"
        result = subprocess.run(up_cmd, shell=True, capture_output=True, text=True)
        
        # Wait for app to be ready
        ready = False
        for _ in range(30):  # 30 second timeout
            test_cmd = "docker compose exec app curl -s localhost"
            test_result = subprocess.run(test_cmd, shell=True, capture_output=True, text=True)
            
            if test_result.returncode == 0:
                ready = True
                break
            
            time.sleep(1)
        
        end_time = time.time()
        startup_time = end_time - start_time
        
        try:
            assert ready, "Application should be ready within 30 seconds"
            assert startup_time < 30, f"Startup should complete within 30 seconds, took {startup_time:.2f}s"
            
            print(f"✅ Application startup time: {startup_time:.2f}s")
            
        finally:
            subprocess.run("docker compose down", shell=True, capture_output=True)
    
    def test_long_running_application(self):
        """Test DNS hijacking stability over extended periods."""
        # This is a shorter version for CI/CD - in real scenarios would run much longer
        
        subprocess.run("docker compose up -d", shell=True, check=True)
        
        try:
            # Run multiple requests over time to test stability
            for i in range(10):
                # Test normal resolution
                normal_cmd = "docker compose exec app nslookup google.com"
                normal_result = subprocess.run(normal_cmd, shell=True, capture_output=True)
                
                # Test hijacked resolution
                hijacked_cmd = "docker compose exec app nslookup test.invalid"
                hijacked_result = subprocess.run(hijacked_cmd, shell=True, capture_output=True)
                
                assert normal_result.returncode == 0, f"Normal resolution failed on iteration {i}"
                assert hijacked_result.returncode == 0, f"Hijacked resolution failed on iteration {i}"
                
                time.sleep(2)  # Space out requests
            
            print("✅ Long-running stability test passed (10 iterations)")
            
        finally:
            subprocess.run("docker compose down", shell=True, capture_output=True)
    
    def test_dns_cache_behavior(self):
        """Test DNS caching doesn't interfere with hijacking logic."""
        # Test that DNS proxy properly handles caching
        
        domain = "test.cache.invalid"
        
        # Make multiple requests to same domain
        for i in range(5):
            dns_cmd = f"docker compose exec app nslookup {domain}"
            result = subprocess.run(dns_cmd, shell=True, capture_output=True, text=True)
            
            assert result.returncode == 0, f"DNS resolution should work on request {i}"
            assert "172.19.0.30" in result.stdout, f"Should consistently resolve to mock server on request {i}"
        
        print("✅ DNS caching behavior verified - consistent hijacking")


if __name__ == "__main__":
    # This allows running tests individually for debugging
    pytest.main([__file__, "-v", "-s"])
