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
```

This happens when the Docker network segment conflicts with existing networks.

#### Diagnosis Steps

1. **Check existing Docker networks:**
   ```bash
   docker network ls
   docker network inspect <network_name>
   ```

2. **Identify IP conflicts:**
   ```bash
   # Check which networks use similar IP ranges
   docker network ls -q | xargs docker network inspect | grep -A5 -B5 "172.20"
   ```

3. **Find available IP ranges:**
   ```bash
   # Check local route table for conflicts
   netstat -rn | grep 172
   ip route | grep 172  # On Linux
   ```

#### Resolution Steps

1. **Choose a different network segment** in `docker-compose.yml`:
   ```yaml
   networks:
     dns-hijack-net:
       driver: bridge
       ipam:
         config:
           - subnet: 172.19.0.0/16  # Changed from 172.20.0.0/16
   ```

2. **Update container IP assignments:**
   ```yaml
   services:
     app:
       networks:
         dns-hijack-net:
           ipv4_address: 172.19.0.10  # Updated IP
     dns-proxy:
       networks:
         dns-hijack-net:
           ipv4_address: 172.19.0.20  # Updated IP
     mock-server:
       networks:
         dns-hijack-net:
           ipv4_address: 172.19.0.30  # Updated IP
   ```

3. **Update DNS proxy configuration** to match new mock server IP:
   ```python
   # In dns-proxy/config.py
   mock_server_ip: str = "172.19.0.30"  # Updated to match
   ```

4. **Clean up conflicting networks (if safe):**
   ```bash
   # Remove unused networks
   docker network prune
   
   # Or remove specific conflicting network
   docker network rm <conflicting_network_name>
   ```

### Port Conflicts

If you encounter port binding errors:

```
Error starting userland proxy: listen tcp4 0.0.0.0:8080: bind: address already in use
```

**Solution:**
1. Find what's using the port:
   ```bash
   lsof -i :8080  # macOS/Linux
   netstat -ano | findstr :8080  # Windows
   ```

2. Either stop the conflicting service or change ports in `docker-compose.yml`:
   ```yaml
   mock-server:
     ports:
       - "8081:8080"  # Change external port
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

### Common Issues

1. **DNS queries return empty results:**
   - Check DNS proxy logs: `docker-compose logs dns-proxy`
   - Verify upstream DNS is reachable
   - Check firewall/VPN settings

2. **Mock server not responding:**
   - Ensure Mock server is implemented (Task 3)
   - Check container logs: `docker-compose logs mock-server`
   - Verify port mappings

3. **Container startup order issues:**
   - Use `depends_on` in docker-compose.yml
   - Add healthchecks for critical services
   - Consider startup delays with `sleep`

## Architecture

- **dns-hijack-net**: Custom Docker network (172.20.0.0/16)
- **app**: Application container (172.20.0.10) - uses DNS proxy
- **dns-proxy**: DNS server (172.20.0.20) - Python-based DNS interceptor
- **mock-server**: HTTP mock (172.20.0.30) - Node.js-based HTTP responder

## Key Features

- ✅ Zero modifications required to application container
- ✅ Automatic DNS hijacking for unresolvable domains
- ✅ Preserves VPN DNS resolution for real services
- ✅ Port-agnostic request remapping
- ✅ Centralized logging for debugging

## Development Status

- [x] Project structure and Docker Compose foundation
- [ ] DNS Proxy implementation
- [ ] Mock HTTP Server implementation
- [ ] Integration testing
- [ ] Documentation and examples
