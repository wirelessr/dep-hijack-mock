# System Integration and E2E Tests

This directory contains comprehensive end-to-end tests for the DNS Hijack Solution, all executed from the application container perspective to validate real-world usage scenarios.

## Test Files

### 1. `realistic_e2e_tests.sh` ⭐ **Primary E2E Test Suite**
Comprehensive system integration tests covering all achievable functionality:
- ✅ App container web service validation (nginx)
- ✅ DNS hijacking core functionality 
- ✅ HTTP mocking for hijacked domains
- ✅ Network integration and container connectivity
- ✅ External service preservation (VPN, internet)
- ✅ Failure recovery scenarios
- ✅ Zero invasion validation
- ✅ Performance testing

**Usage**: `./realistic_e2e_tests.sh`

### 2. `quick_mock_test.sh` ⭐ **Mock Response Validation**
Focused test validating that unknown hosts can get actual HTTP responses from mock server:
- ✅ DNS hijacking verification
- ✅ HTTP response content validation  
- ✅ Mock server JSON response format
- ✅ Original request details logging

**Usage**: `./quick_mock_test.sh`

### 3. `test_app_container_flows.sh`
Detailed tests from app container perspective:
- nginx web service functionality
- DNS resolution validation
- Container network connectivity
- Transparency verification

**Usage**: `./test_app_container_flows.sh`

### 4. `test_mock_responses.sh`
Comprehensive mock server response testing:
- Multiple HTTP methods (GET, POST, PUT)
- Different content types (JSON, XML)
- URL paths and query parameters
- Custom headers handling

**Usage**: `./test_mock_responses.sh`

### 5. `run_e2e_tests.sh`
Extended test suite including aspirational features:
- Includes port remapping tests (currently limited by architecture)
- More comprehensive failure scenarios
- Performance benchmarking

**Usage**: `./run_e2e_tests.sh`

### 6. `test_system_integration.py`
Python-based test framework (requires pytest):
- Programmatic test execution
- Detailed test reporting
- Extensible test structure

**Usage**: `python -m pytest test_system_integration.py -v`

## Test Execution Strategy

### Quick Mock Response Validation
```bash
cd /path/to/dns-hijack
./tests/e2e/quick_mock_test.sh
```

### Comprehensive Testing
```bash
cd /path/to/dns-hijack
./tests/e2e/test_app_container_flows.sh
./tests/e2e/realistic_e2e_tests.sh
./tests/e2e/run_e2e_tests.sh
```

## Key Test Scenarios

### ✅ Validated Functionality
1. **DNS Hijacking**: Unresolvable domains → Mock server IP (172.19.0.30)
2. **HTTP Mock Responses**: Unknown hosts can get actual HTTP responses from mock server ⭐
3. **VPN Preservation**: VPN services remain accessible via real IPs
4. **External Access**: Internet services (google.com) work normally
5. **App Container**: Nginx web service functions correctly
6. **Zero Invasion**: No modifications required to app container
7. **Transparency**: App unaware of DNS hijacking
8. **Network Integration**: Container networking and service discovery
9. **Failure Recovery**: DNS proxy restart and recovery
10. **Performance**: Sub-second DNS resolution

### ⚠️ Current Limitations
1. **Port Remapping**: Direct port remapping (e.g., :1234 → :8080) requires additional HTTP proxy layer
2. **HTTP-level Logic**: Current solution operates at DNS layer only

## Test Results Interpretation

- **100% Success Rate**: DNS hijacking solution working correctly
- **<100% Success Rate**: Check failed tests for specific issues
- **Network Dependent Tests**: Some external service tests may fail based on network connectivity

## Architecture Validation

These tests validate the core design principles:

1. **Zero Invasion**: App container uses standard nginx:alpine image without modifications
2. **DNS-Driven Logic**: Pure reliance on DNS resolution success/failure
3. **Fallback Support**: Graceful degradation when DNS proxy fails
4. **Port Agnostic**: Mock server handles all hijacked traffic on single port
5. **VPN Preservation**: Host DNS configuration including VPN settings inherited

## Future Enhancements

For complete port remapping functionality, consider adding:
- HTTP proxy layer (e.g., nginx, envoy, traefik)
- Reverse proxy configuration for port mapping
- Application-level request routing

## Troubleshooting

### Common Issues
1. **Docker Compose Not Running**: Ensure `docker compose up -d` has been executed
2. **Container Network Issues**: Check that custom bridge network is created
3. **DNS Proxy Logs**: Check `docker compose logs dns-proxy` for DNS resolution details
4. **Mock Server Logs**: Check `docker compose logs mock-server` for HTTP request handling

### Debug Commands
```bash
# Check container status
docker compose ps

# View DNS proxy logs
docker compose logs dns-proxy

# Test DNS resolution manually
docker compose exec app nslookup test.invalid

# Test HTTP mocking manually  
docker compose exec app curl -s mock-server:8080
```
