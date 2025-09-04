# Development Environment Setup

## Required Tools
### Network Configuration

- **Network**: dns-hijack-net (172.19.0.0/16)
- **Gateway**: 172.19.0.1
- **Application**: 172.19.0.10
- **DNS Proxy**: 172.19.0.20
- **Mock Server**: 172.19.0.30thon 3.11
```bash
# macOS with Homebrew
brew install python@3.11

# Verify installation
python3.11 --version
```

### Node.js 18
```bash
# macOS with Homebrew
brew install node@18

# Verify installation
node --version
npm --version
```

### Docker and Docker Compose
```bash
# macOS with Homebrew
brew install docker docker-compose

# Verify installation
docker --version
docker-compose --version
```

## Development Workflow

1. **Install dependencies**: Each container builds its own dependencies
2. **Local development**: Modify source code in respective directories
3. **Testing**: Use `docker-compose up --build` to rebuild and test
4. **Debugging**: Check logs with `docker-compose logs <service-name>`

## Environment Variables

### DNS Proxy
- `DNS_PROXY_PORT`: DNS listening port (default: 53)
- `DNS_TIMEOUT`: DNS resolution timeout (default: 2.0)
- `DNS_LOG_LEVEL`: Logging level (default: INFO)
- `MOCK_SERVER_IP`: IP address of mock server (default: 172.19.0.30)

### Mock Server
- `MOCK_PORT`: HTTP listening port (default: 8080)

## Network Configuration

- **Network**: dns-hijack-net (172.20.0.0/16)
- **Gateway**: 172.20.0.1
- **Application**: 172.20.0.10
- **DNS Proxy**: 172.20.0.20
- **Mock Server**: 172.20.0.30
