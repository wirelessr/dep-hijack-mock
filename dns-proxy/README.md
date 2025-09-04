# DNS Proxy

A DNS proxy server that hijacks unresolvable domains and redirects them to a mock server.

## Development

This project uses [uv](https://docs.astral.sh/uv/) for Python package management.

### Installation

```bash
# Install uv if you haven't already
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv pip install -e .

# Install with test dependencies
uv pip install -e ".[test]"
```

### Running Tests

```bash
# Run all tests
uv run pytest

# Run unit tests only
uv run pytest tests/unit/

# Run integration tests only
uv run pytest tests/integration/

# Run with coverage
uv run pytest --cov

# Run specific test
uv run pytest tests/unit/test_config.py::TestDNSProxyConfig::test_default_config_values
```

### Running the Server

```bash
# Run directly
uv run python main.py

# Or install and run as script
uv pip install -e .
dns-proxy
```

### Docker

```bash
# Build image
docker build -t dns-proxy .

# Run container
docker run -p 53:53/udp dns-proxy
```

## Configuration

Environment variables:
- `DNS_PROXY_PORT`: Listen port (default: 53)
- `MOCK_SERVER_IP`: Mock server IP (default: 172.19.0.30)
- `DNS_UPSTREAM`: Upstream DNS server (default: auto-detect)
- `DNS_TIMEOUT`: DNS timeout in seconds (default: 2.0)
- `DNS_LOG_LEVEL`: Log level (default: INFO)

## Verification

### Manual Testing

Test DNS resolution manually to verify functionality:

```bash
# Start the server
uv run python main.py

# In another terminal, test real domain resolution
dig @localhost google.com

# Test hijacked domain resolution  
dig @localhost abc.local

# Expected results:
# google.com -> Real IP (e.g., 142.250.198.78)
# abc.local -> Mock Server IP (172.19.0.30)
```

### Docker Testing

```bash
# Build and run in Docker
docker build -t dns-proxy .
docker run -p 53:53/udp dns-proxy

# Test from host
dig @localhost -p 53 google.com
dig @localhost -p 53 abc.local
```

### Python Testing

```python
import asyncio
from config import DNSProxyConfig
from dns_proxy import DNSProxyResolver

async def test_resolution():
    config = DNSProxyConfig()
    resolver = DNSProxyResolver(config)
    
    # Test known domain
    real_ip = await resolver.resolve_upstream("google.com")
    print(f"google.com -> {real_ip}")  # Should return real IP
    
    # Test unknown domain
    fake_ip = await resolver.resolve_upstream("abc.local") 
    print(f"abc.local -> {fake_ip}")   # Should return None

asyncio.run(test_resolution())
```
