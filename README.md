# DNS Hijack Solution for Local Testing

A non-invasive DNS hijacking mechanism for testing containerized applications locally when they depend on external services that are only accessible in production environments.

## Project Structure

```
dns-hijack/
├── docker-compose.yml          # Main orchestration file
├── dns-proxy/                  # DNS Proxy container (Python + uv)
│   ├── pyproject.toml         # Modern Python project config
│   ├── main.py                # DNS proxy entry point
│   ├── dns_proxy.py           # Core DNS proxy logic
│   ├── config.py              # Configuration management
│   └── tests/                 # Test suite
├── mock-server/                # Mock HTTP Server container source
├── logs/                       # Centralized logging directory
└── README.md                   # This file
```

## Quick Start

### Using Docker Compose
```bash
# Build and start all services
docker-compose up --build

# Stop services
docker-compose down
```

### Development

This project uses [uv](https://docs.astral.sh/uv/) for Python package management.

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Test DNS proxy individually
cd dns-proxy
uv pip install -e ".[test]"
uv run pytest

# Run DNS proxy directly
uv run python main.py
```

## Troubleshooting

### Network Segment Conflicts

When running `docker-compose up`, you might encounter network conflicts like:

```
ERROR: Pool overlaps with other one on this address space
ERROR: could not find an available, non-overlapping IPv4 address pool among the defaults to assign to the network
```

This happens when the Docker network segment conflicts with existing networks, VPN connections, or local subnets.

#### Common Conflicting Networks

- **VPN clients**: Often use 172.16.0.0/12 range
- **Docker Desktop**: Default bridge networks use 172.17.0.0/16  
- **Corporate networks**: May use 172.x.x.x ranges
- **Other Docker Compose projects**: May use similar IP ranges

#### Diagnosis Steps

1. **Check existing Docker networks:**
   ```bash
   docker network ls
   docker network inspect bridge
   docker network inspect $(docker network ls -q)
   ```

2. **Identify IP conflicts:**
   ```bash
   # Check which networks use similar IP ranges
   docker network ls -q | xargs docker network inspect | grep -A5 -B5 "172.19"
   
   # Check for any overlapping subnets
   docker network ls -q | xargs docker network inspect | grep "Subnet"
   ```

3. **Find available IP ranges:**
   ```bash
   # Check local route table for conflicts
   netstat -rn | grep 172          # macOS
   ip route | grep 172             # Linux
   route print | findstr 172      # Windows
   
   # Check VPN routes
   ifconfig | grep inet            # macOS/Linux
   ipconfig | findstr IPv4         # Windows
   ```

#### Resolution Steps

**Option 1: Use Different Network Range**

Choose an unused private IP range in `docker-compose.yml`:

```yaml
networks:
  dns-hijack-net:
    driver: bridge
    ipam:
      driver: default
      config:
        # Try different ranges until one works:
        - subnet: 172.25.0.0/16    # Alternative 1
        # - subnet: 172.30.0.0/16  # Alternative 2  
        # - subnet: 10.10.0.0/16   # Alternative 3
        # - subnet: 192.168.100.0/24 # Alternative 4
          gateway: 172.25.0.1
```

**Update container IPs accordingly:**
```yaml
services:
  app:
    networks:
      dns-hijack-net:
        ipv4_address: 172.25.0.10  # Updated base IP
  dns-proxy:
    networks:
      dns-hijack-net:
        ipv4_address: 172.25.0.20  # Updated base IP
    environment:
      - MOCK_SERVER_IP=172.25.0.30  # Update environment variable
  mock-server:
    networks:
      dns-hijack-net:
        ipv4_address: 172.25.0.30  # Updated base IP
```

**Option 2: Clean Up Conflicting Networks**

```bash
# Stop all containers first
docker-compose down

# Remove unused networks (CAUTION: Only if safe)
docker network prune -f

# Or remove specific conflicting network
docker network ls | grep 172.19
docker network rm <conflicting_network_name>

# Clean up any orphaned containers
docker container prune -f
```

**Option 3: Use Dynamic IP Assignment**

Remove static IP assignments and let Docker assign IPs automatically:

```yaml
networks:
  dns-hijack-net:
    driver: bridge
    ipam:
      driver: default
      config:
        - subnet: 172.25.0.0/16

services:
  app:
    networks:
      - dns-hijack-net  # No static IP
    dns:
      - dns-proxy       # Use service name instead of IP
```
### Port Conflicts

If you encounter port binding errors:

```
Error starting userland proxy: listen tcp4 0.0.0.0:8080: bind: address already in use
Error starting userland proxy: listen udp4 0.0.0.0:53: bind: address already in use
```

**Solution:**

1. **Find what's using the port:**
   ```bash
   # macOS/Linux
   lsof -i :8080
   lsof -i :53
   sudo lsof -i :53  # DNS port often requires sudo
   
   # Windows
   netstat -ano | findstr :8080
   netstat -ano | findstr :53
   ```

2. **Common port conflicts:**
   - **Port 53 (DNS)**: System resolver, VPN clients, other DNS services
   - **Port 8080**: Other web servers, development servers
   - **Port 8081**: Alternative web servers, Jenkins

3. **Resolution options:**
   ```yaml
   # Option 1: Change external ports in docker-compose.yml
   dns-proxy:
     ports:
       - "5353:53/udp"    # Use non-standard external port
   mock-server:
     ports:
       - "8082:8080"      # Use different external port
   
   # Option 2: Remove port mappings (for internal-only access)
   dns-proxy:
     # ports:
     #   - "53:53/udp"    # Comment out external exposure
   ```

4. **Stop conflicting services:**
   ```bash
   # Stop system DNS resolver (macOS)
   sudo launchctl unload /System/Library/LaunchDaemons/com.apple.mDNSResponder.plist
   # Restart it later with 'load' instead of 'unload'
   
   # Stop other Docker containers using the same ports
   docker ps | grep :53
   docker stop <container_id>
   ```

### DNS Resolution Testing

To verify DNS proxy functionality:

```bash
# Test from within DNS proxy container
docker exec -it dns-hijack-dns-proxy-1 nslookup google.com localhost
docker exec -it dns-hijack-dns-proxy-1 nslookup abc.local localhost

# Expected results:
# google.com -> Real IP (e.g., 142.250.198.78)
# abc.local -> Mock IP (172.19.0.30)
```

### Common Issues and Solutions

#### 1. DNS queries return empty results
**Symptoms:**
```bash
# App logs show DNS resolution errors
docker-compose logs app | grep -i dns
# Or see timeout errors
```

**Diagnosis:**
```bash
# Check DNS proxy logs
docker-compose logs dns-proxy

# Test DNS proxy directly
docker exec -it dns-hijack-dns-proxy nslookup google.com localhost
docker exec -it dns-hijack-dns-proxy nslookup unresolvable.local localhost
```

**Solutions:**
- Check DNS proxy container is running: `docker-compose ps`
- Verify upstream DNS is reachable from host
- Check firewall/VPN settings blocking DNS traffic
- Ensure `/etc/resolv.conf` is readable in DNS proxy container

#### 2. Mock server not responding
**Symptoms:**
```bash
# HTTP requests to unresolvable domains timeout or fail
curl: (7) Failed to connect to abc.local port 1234: Connection refused
```

**Diagnosis:**
```bash
# Check mock server logs
docker-compose logs mock-server

# Test mock server directly
docker exec -it dns-hijack-mock-server curl localhost:8080
```

**Solutions:**
- Verify mock server is implemented and running
- Check container logs for startup errors
- Verify port mappings in docker-compose.yml
- Test network connectivity between containers

#### 3. Container startup order issues
**Symptoms:**
```bash
# App container starts before DNS proxy is ready
Error: cannot resolve DNS server 172.19.0.20
```

**Solutions:**
```yaml
# Add healthchecks and depends_on in docker-compose.yml
dns-proxy:
  healthcheck:
    test: ["CMD", "nslookup", "google.com", "localhost"]
    interval: 10s
    timeout: 5s
    retries: 3

app:
  depends_on:
    dns-proxy:
      condition: service_healthy
```

#### 4. VPN services not accessible
**Symptoms:**
```bash
# Requests to VPN services fail even though they should work
Cannot connect to MySQL at vpn-db.company.local:3306
```

**Diagnosis:**
```bash
# Test DNS resolution from host
nslookup vpn-db.company.local

# Test from DNS proxy container
docker exec -it dns-hijack-dns-proxy nslookup vpn-db.company.local localhost
```

**Solutions:**
- Ensure VPN is connected on host machine
- Verify DNS proxy inherits host DNS configuration correctly
- Check VPN client doesn't block DNS forwarding
- Test with different upstream DNS servers

#### 5. Performance issues / slow DNS resolution
**Symptoms:**
- App startup is significantly slower
- HTTP requests have high latency

**Solutions:**
```yaml
# Optimize DNS proxy configuration
dns-proxy:
  environment:
    - DNS_TIMEOUT=1.0      # Reduce timeout
    - DNS_CACHE_TTL=300    # Add caching if implemented
```

#### 6. Log file permission issues
**Symptoms:**
```bash
# Permission denied errors in container logs
ERROR: cannot write to /var/log/dns-hijack/dns-proxy.log
```

**Solutions:**
```bash
# Fix log directory permissions on host
chmod 755 ./logs
chown -R $(id -u):$(id -g) ./logs

# Or use Docker volume instead of bind mount
```

## Configuration Reference

### Environment Variables

#### DNS Proxy Configuration
```bash
# Port configuration
DNS_PROXY_PORT=53                    # DNS server listening port
DNS_TIMEOUT=2.0                      # Upstream DNS query timeout (seconds)

# Network configuration  
MOCK_SERVER_IP=172.19.0.30          # Mock server container IP
# DNS_UPSTREAM=auto                  # Upstream DNS (auto-detect from host)

# Logging configuration
DNS_LOG_LEVEL=INFO                   # Log level: DEBUG, INFO, WARNING, ERROR
```

#### Mock Server Configuration
```bash
# Port configuration
MOCK_PORT=8080                       # Mock server listening port

# Response configuration (if extended)
# MOCK_RESPONSE_DELAY=0              # Response delay in milliseconds
# MOCK_LOG_LEVEL=INFO                # Log level for mock server
```

### Docker Compose Configuration

#### Network Settings
```yaml
networks:
  dns-hijack-net:
    driver: bridge
    ipam:
      driver: default
      config:
        - subnet: 172.19.0.0/16       # Choose non-conflicting subnet
          gateway: 172.19.0.1         # Network gateway
```

#### Container IP Assignments
```yaml
services:
  app:
    networks:
      dns-hijack-net:
        ipv4_address: 172.19.0.10     # Application container
    dns:
      - 172.19.0.20                   # DNS proxy IP
      
  dns-proxy:
    networks:
      dns-hijack-net:
        ipv4_address: 172.19.0.20     # DNS proxy container
        
  mock-server:
    networks:
      dns-hijack-net:
        ipv4_address: 172.19.0.30     # Mock server container
```

#### Volume Mounts
```yaml
volumes:
  # Centralized logging
  - ./logs:/var/log/dns-hijack:rw

  # Alternative: named volume for logs
  # logs:/var/log/dns-hijack:rw

# Named volume definition
# volumes:
#   logs:
#     driver: local
```

### Application Integration

#### Using with Your Application

Replace the placeholder `app` service with your actual application:

```yaml
services:
  # Replace this section with your application
  your-app-name:
    image: your-app:latest           # Your application image
    container_name: your-app
    networks:
      dns-hijack-net:
        ipv4_address: 172.19.0.10    # Keep this IP
    dns:
      - 172.19.0.20                  # Keep DNS proxy IP
    depends_on:
      - dns-proxy                    # Ensure DNS proxy starts first
    volumes:
      - ./logs:/var/log/dns-hijack:rw
    # Add your application-specific configuration:
    # ports:
    #   - "3000:3000"
    # environment:
    #   - NODE_ENV=development
    # volumes:
    #   - ./app-data:/data
```

#### Zero-Modification Guarantee

The application container requires NO changes:
- ✅ No code modifications
- ✅ No environment variable changes  
- ✅ No Dockerfile changes
- ✅ No application configuration changes
- ✅ Only Docker Compose network configuration

## E2E Testing as Demonstration

Instead of a separate demo application, use the comprehensive e2e tests:

```bash
# Run all e2e tests to see the system in action
cd tests/e2e
./run_e2e_tests.sh

# Run specific test scenarios
./test_mock_responses.sh           # Test DNS hijacking
./test_system_integration.py       # Test full integration
./realistic_e2e_tests.sh          # Test with real-world scenarios
```

## Architecture

- **dns-hijack-net**: Custom Docker network (172.19.0.0/16)
- **app**: Application container (172.19.0.10) - uses DNS proxy
- **dns-proxy**: DNS server (172.19.0.20) - Python-based DNS interceptor
- **mock-server**: HTTP mock (172.19.0.30) - Node.js-based HTTP responder

## Key Features

- ✅ Zero modifications required to application container
- ✅ Automatic DNS hijacking for unresolvable domains
- ✅ Preserves VPN DNS resolution for real services
- ✅ Port-agnostic request remapping
- ✅ Centralized logging for debugging
- ✅ Comprehensive test suite with e2e demonstrations

## Port Remapping Feature

This solution supports **arbitrary port remapping** using iptables rules inside the mock server container:

### How It Works
1. **DNS Hijacking**: Unknown domains → `172.19.0.30` (mock server IP)
2. **Port Forwarding**: Any port on mock server → port 8080 (internally)
3. **HTTP Response**: Mock server handles all requests on port 8080

### Examples
```bash
# All these requests work and return mock responses:
curl test.invalid:8080      # Direct port 8080
curl test.invalid:1234      # Port 1234 → forwarded to 8080
curl test.invalid:3000      # Port 3000 → forwarded to 8080
curl test.invalid:5000      # Port 5000 → forwarded to 8080
curl fake.domain:7777       # Any arbitrary port works
```

### Important Domain Name Considerations

⚠️ **Avoid `.local` domains** - Use `.invalid` or `.test` instead:

```bash
# ❌ DON'T USE - .local domains are reserved for mDNS/Bonjour
curl abc.local:1234         # May fail due to mDNS interference

# ✅ USE THESE - RFC reserved testing domains
curl test.invalid:1234      # Always works reliably
curl fake.test:1234         # Also works reliably
curl app.example:1234       # Works reliably
```

**Why `.local` fails:**
- `.local` domains are reserved for Multicast DNS (mDNS/Bonjour)
- Operating systems handle them specially and may bypass regular DNS
- Docker's internal DNS resolver may not forward them to custom DNS servers

**Recommended test domains:**
- `*.invalid` - RFC 6761 reserved for testing
- `*.test` - RFC 6761 reserved for testing  
- `*.example` - RFC 2606 reserved for examples
- Custom domains like `fake.domain`, `mock.service`, etc.

### Testing Port Remapping
```bash
# Run the port remapping test suite
./tests/e2e/test_port_remapping.sh

# Manual testing
docker-compose exec app curl -s test.invalid:1234
docker-compose exec app curl -s fake.domain:3000
docker-compose exec app curl -s app.test:9999
```

## Development Status

- [x] Project structure and Docker Compose foundation
- [x] DNS Proxy implementation with host DNS inheritance
- [x] Mock HTTP Server implementation
- [x] Docker containers and networking configuration
- [x] Application container integration
- [x] Comprehensive logging and monitoring
- [x] Unit tests for all core components
- [x] Integration tests for DNS and networking
- [x] System integration and e2e tests
- [x] Documentation and troubleshooting guides

## FAQ

**Q: Why not use /etc/hosts or DNS server configuration?**
A: Host file changes don't work across containers, and DNS server changes require application modifications. This solution is completely transparent.

**Q: What happens if the DNS proxy fails?**
A: Applications fall back to Docker's default DNS behavior. Add healthchecks and restart policies for production use.

**Q: Can I use this with multiple applications?**
A: Yes, just add more application containers to the same network with the DNS proxy configuration.

**Q: Does this work with HTTPS/TLS?**
A: The DNS hijacking works for any protocol. However, the mock server only provides HTTP 200 responses. For HTTPS testing, you'd need to extend the mock server with TLS support.

**Q: How do I know if a domain is being hijacked?**
A: Check the DNS proxy logs: `docker-compose logs dns-proxy | grep "HIJACKED"` or similar log messages.

**Q: Why doesn't `abc.local:1234` work but `test.invalid:1234` does?**
A: `.local` domains are reserved for mDNS (Multicast DNS/Bonjour) and are handled specially by operating systems. Use `.invalid`, `.test`, or `.example` domains for reliable testing instead.

**Q: Can I use any port number with the hijacked domains?**
A: Yes! The mock server uses iptables to forward any port (1234, 3000, 7777, etc.) to its internal port 8080. No need to predefine ports.

**Q: Do I need to expose all ports in docker-compose.yml?**
A: No. Port forwarding happens inside the mock server container via iptables. You only need to expose ports if you want external (host machine) access to specific ports.
