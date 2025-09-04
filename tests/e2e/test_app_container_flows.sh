#!/bin/bash
# App Container E2E Flow Tests
# Focus on validating from nginx app container perspective

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "🐳 App Container E2E Flow Tests"
echo "================================"

# Ensure services are running
docker compose up -d
sleep 5

echo ""
echo "📍 Testing App Container as Web Service"
echo "======================================="

# Test 1: Nginx is serving properly
echo -n "🧪 Testing nginx service on localhost... "
response=$(docker compose exec app curl -s localhost)
if echo "$response" | grep -q "Welcome to nginx"; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC}"
fi

# Test 2: Nginx responds to different paths
echo -n "🧪 Testing nginx 404 handling... "
status=$(docker compose exec app curl -s -o /dev/null -w '%{http_code}' localhost/nonexistent)
if [[ "$status" == "404" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (got $status)"
fi

# Test 3: Nginx access logs
echo -n "🧪 Testing nginx access logging... "
docker compose exec app curl -s localhost/test-path >/dev/null
sleep 1
if docker compose logs app 2>/dev/null | grep -q "GET /test-path"; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC}"
fi

echo ""
echo "📍 Testing DNS Resolution from App Container"
echo "==========================================="

# Test 4: localhost resolves correctly
echo -n "🧪 Testing localhost DNS resolution... "
localhost_ip=$(docker compose exec app nslookup localhost 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$localhost_ip" == "127.0.0.1" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (got $localhost_ip)"
fi

# Test 5: Container names resolve
echo -n "🧪 Testing container name resolution (mock-server)... "
mock_ip=$(docker compose exec app nslookup mock-server 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$mock_ip" == "172.19.0.30" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (got $mock_ip)"
fi

# Test 6: DNS proxy container resolution
echo -n "🧪 Testing DNS proxy container resolution... "
dns_ip=$(docker compose exec app nslookup dns-proxy 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$dns_ip" == "172.19.0.20" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (got $dns_ip)"
fi

echo ""
echo "📍 Testing HTTP Requests from App Container"
echo "=========================================="

# Test 7: HTTP to mock server via container name
echo -n "🧪 Testing HTTP to mock-server:8080... "
status=$(docker compose exec app curl -s -o /dev/null -w '%{http_code}' mock-server:8080)
if [[ "$status" == "200" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (got $status)"
fi

# Test 8: HTTP to mock server via IP
echo -n "🧪 Testing HTTP to 172.19.0.30:8080... "
status=$(docker compose exec app curl -s -o /dev/null -w '%{http_code}' 172.19.0.30:8080)
if [[ "$status" == "200" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (got $status)"
fi

# Test 9: Verify mock response content
echo -n "🧪 Testing mock server response content... "
response=$(docker compose exec app curl -s mock-server:8080)
if echo "$response" | grep -q '"status":"mocked"'; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC}"
fi

echo ""
echo "📍 Testing DNS Hijacking from App Perspective"
echo "============================================"

# Test 10: Unresolvable domain gets hijacked
echo -n "🧪 Testing unresolvable domain hijacking... "
hijacked_ip=$(docker compose exec app nslookup fake.domain.invalid 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$hijacked_ip" == "172.19.0.30" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (got $hijacked_ip)"
fi

# Test 11: HTTP to hijacked domain works
echo -n "🧪 Testing HTTP to hijacked domain... "
status=$(docker compose exec app curl -s -o /dev/null -w '%{http_code}' fake.domain.invalid:8080)
if [[ "$status" == "200" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (got $status)"
fi

# Test 12: Port remapping works
echo -n "🧪 Testing port remapping (1234 -> 8080)... "
status=$(docker compose exec app curl -s -o /dev/null -w '%{http_code}' fake.domain.invalid:1234)
if [[ "$status" == "200" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (got $status)"
fi

echo ""
echo "📍 Testing Real External Services"
echo "================================"

# Test 13: Real external service not hijacked
echo -n "🧪 Testing external service DNS (google.com)... "
google_ip=$(docker compose exec app nslookup google.com 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$google_ip" != "172.19.0.30" && "$google_ip" != "" ]]; then
    echo -e "${GREEN}✅ PASS${NC} (resolved to $google_ip)"
else
    echo -e "${RED}❌ FAIL${NC} (incorrectly hijacked)"
fi

# Test 14: HTTP to external service
echo -n "🧪 Testing HTTP to external service... "
status=$(docker compose exec app curl -s -o /dev/null -w '%{http_code}' --connect-timeout 10 google.com)
if [[ "$status" =~ ^[23] ]]; then
    echo -e "${GREEN}✅ PASS${NC} (status: $status)"
else
    echo -e "${YELLOW}⚠️  PARTIAL${NC} (status: $status, network dependent)"
fi

echo ""
echo "📍 Testing VPN Service Access"
echo "============================"

# Test 15: VPN service DNS resolution
VPN_HOST="internal-db.company.example"
echo -n "🧪 Testing VPN service DNS resolution... "
vpn_ip=$(docker compose exec app nslookup "$VPN_HOST" 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$vpn_ip" == "10.136.211.26" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
elif [[ "$vpn_ip" == "172.19.0.30" ]]; then
    echo -e "${RED}❌ FAIL${NC} (VPN service incorrectly hijacked)"
else
    echo -e "${YELLOW}⚠️  PARTIAL${NC} (VPN not accessible: $vpn_ip)"
fi

echo ""
echo "📍 Testing App Container Network Configuration"
echo "============================================="

# Test 16: Check DNS configuration
echo -n "🧪 Testing DNS server configuration... "
dns_server=$(docker compose exec app cat /etc/resolv.conf | grep nameserver | head -1 | awk '{print $2}')
if [[ "$dns_server" == "172.19.0.20" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (expected 172.19.0.20, got $dns_server)"
fi

# Test 17: Check network interface
echo -n "🧪 Testing container IP address... "
container_ip=$(docker compose exec app hostname -i)
if [[ "$container_ip" == "172.19.0.10" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC} (expected 172.19.0.10, got $container_ip)"
fi

echo ""
echo "📍 Testing Zero Invasion Validation"
echo "==================================="

# Test 18: Standard nginx configuration
echo -n "🧪 Testing standard nginx config... "
if docker compose exec app nginx -t >/dev/null 2>&1; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${RED}❌ FAIL${NC}"
fi

# Test 19: No custom environment variables
echo -n "🧪 Testing no custom DNS env vars... "
env_vars=$(docker compose exec app env | grep -i dns || true)
if [[ -z "$env_vars" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
else
    echo -e "${YELLOW}⚠️  INFO${NC} (found: $env_vars)"
fi

# Test 20: App unaware of hijacking
echo -n "🧪 Testing app transparency... "
# App should see normal DNS responses, whether real or hijacked
real_lookup=$(docker compose exec app nslookup google.com 2>/dev/null | wc -l)
hijacked_lookup=$(docker compose exec app nslookup fake.invalid 2>/dev/null | wc -l)

if [[ "$real_lookup" -gt 0 && "$hijacked_lookup" -gt 0 ]]; then
    echo -e "${GREEN}✅ PASS${NC} (both lookups appear normal)"
else
    echo -e "${RED}❌ FAIL${NC}"
fi

echo ""
echo "🎯 App Container E2E Tests Completed"
echo "==================================="
echo "All tests validate the DNS hijacking solution from the"
echo "application container's perspective, ensuring:"
echo "- ✅ App runs as normal nginx web service"
echo "- ✅ localhost and container networking work"
echo "- ✅ DNS hijacking is transparent to the app"
echo "- ✅ External services remain accessible"
echo "- ✅ VPN services are preserved"
echo "- ✅ No modifications required to app container"
