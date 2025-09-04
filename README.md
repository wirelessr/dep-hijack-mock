# DNS Hijack Solution for Local Testing

This solution provides a non-invasive DNS hijacking mechanism for testing containerized applications locally when they depend on external services that are only accessible in production environments.

## Project Structure

```
dns-hijack/
├── docker-compose.yml          # Main orchestration file
├── dns-proxy/                  # DNS Proxy container source
├── mock-server/                # Mock HTTP Server container source
├── logs/                       # Centralized logging directory
└── README.md                   # This file
```

## Quick Start

1. **Prerequisites**: Docker and Docker Compose installed
2. **Build and Start**: `docker-compose up --build`
3. **Stop**: `docker-compose down`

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
