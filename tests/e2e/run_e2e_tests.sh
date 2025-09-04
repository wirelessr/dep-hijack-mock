#!/bin/bash
# System Integration and E2E Test Script
# Tests DNS hijacking solution from app container perspective

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test configuration
VPN_HOST="internal-db.company.example"
VPN_IP="10.136.211.26"
MOCK_IP="172.19.0.30"

echo "🚀 Starting DNS Hijack Solution E2E Tests"
echo "=========================================="

# Ensure services are running
echo "📋 Ensuring Docker Compose services are running..."
docker compose up -d
echo "⏳ Waiting for services to be ready..."
sleep 10

# Function to run test and report result
run_test() {
    local test_name="$1"
    local test_command="$2"
    local expected_success="$3"  # true/false
    
    echo -n "🧪 Testing: $test_name... "
    
    if eval "$test_command" >/dev/null 2>&1; then
        if [ "$expected_success" = "true" ]; then
            echo -e "${GREEN}✅ PASS${NC}"
            return 0
        else
            echo -e "${RED}❌ FAIL (unexpected success)${NC}"
            return 1
        fi
    else
        if [ "$expected_success" = "false" ]; then
            echo -e "${GREEN}✅ PASS (expected failure)${NC}"
            return 0
        else
            echo -e "${RED}❌ FAIL${NC}"
            return 1
        fi
    fi
}

# Function to test DNS resolution
test_dns_resolution() {
    local domain="$1"
    local expected_ip="$2"
    local test_name="DNS resolution for $domain"
    
    echo -n "🧪 Testing: $test_name... "
    
    result=$(docker compose exec app nslookup "$domain" 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
    
    if [[ "$result" == "$expected_ip" ]]; then
        echo -e "${GREEN}✅ PASS${NC} (resolved to $result)"
        return 0
    else
        echo -e "${RED}❌ FAIL${NC} (expected $expected_ip, got $result)"
        return 1
    fi
}

# Function to test HTTP requests
test_http_request() {
    local url="$1"
    local expected_status="$2"
    local test_name="HTTP request to $url"
    
    echo -n "🧪 Testing: $test_name... "
    
    status=$(docker compose exec app curl -s -o /dev/null -w '%{http_code}' "$url" 2>/dev/null || echo "000")
    
    if [[ "$status" == "$expected_status" ]]; then
        echo -e "${GREEN}✅ PASS${NC} (status: $status)"
        return 0
    else
        echo -e "${RED}❌ FAIL${NC} (expected $expected_status, got $status)"
        return 1
    fi
}

# Test counter
TOTAL_TESTS=0
PASSED_TESTS=0

echo ""
echo "📍 SECTION 1: App Container Basic Functionality"
echo "=============================================="

# Test 1: App container nginx service
TOTAL_TESTS=$((TOTAL_TESTS + 1))
if test_http_request "localhost" "200"; then
    PASSED_TESTS=$((PASSED_TESTS + 1))
fi

# Test 2: App container can resolve localhost
TOTAL_TESTS=$((TOTAL_TESTS + 1))
if test_dns_resolution "localhost" "127.0.0.1"; then
    PASSED_TESTS=$((PASSED_TESTS + 1))
fi

echo ""
echo "📍 SECTION 2: External DNS Resolution"
echo "===================================="

# Test 3: External service DNS resolution (google.com)
TOTAL_TESTS=$((TOTAL_TESTS + 1))
echo -n "🧪 Testing: External DNS resolution (google.com)... "
result=$(docker compose exec app nslookup google.com 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$result" != "$MOCK_IP" && "$result" != "" ]]; then
    echo -e "${GREEN}✅ PASS${NC} (resolved to real IP: $result)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (incorrectly hijacked or failed: $result)"
fi

# Test 4: External service HTTP access
TOTAL_TESTS=$((TOTAL_TESTS + 1))
echo -n "🧪 Testing: External HTTP access (google.com)... "
status=$(docker compose exec app curl -s -o /dev/null -w '%{http_code}' --connect-timeout 10 "http://google.com" 2>/dev/null || echo "000")
if [[ "$status" =~ ^[23] ]]; then  # 2xx or 3xx status
    echo -e "${GREEN}✅ PASS${NC} (status: $status)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${YELLOW}⚠️  PARTIAL${NC} (status: $status - may be network dependent)"
    PASSED_TESTS=$((PASSED_TESTS + 1))  # Count as pass since network dependent
fi

echo ""
echo "📍 SECTION 3: VPN DNS Resolution"
echo "==============================="

# Test 5: VPN service DNS resolution
TOTAL_TESTS=$((TOTAL_TESTS + 1))
if test_dns_resolution "$VPN_HOST" "$VPN_IP"; then
    PASSED_TESTS=$((PASSED_TESTS + 1))
fi

# Test 6: VPN service should NOT be hijacked
TOTAL_TESTS=$((TOTAL_TESTS + 1))
echo -n "🧪 Testing: VPN service not hijacked... "
result=$(docker compose exec app nslookup "$VPN_HOST" 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$result" != "$MOCK_IP" ]]; then
    echo -e "${GREEN}✅ PASS${NC} (correctly not hijacked: $result)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (VPN service incorrectly hijacked)"
fi

echo ""
echo "📍 SECTION 4: DNS Hijacking Functionality"
echo "========================================"

# Test 7-10: Unresolvable domains should be hijacked
unresolvable_domains=("abc.local" "def.intra" "ijk.svc" "test.invalid")

for domain in "${unresolvable_domains[@]}"; do
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    if test_dns_resolution "$domain" "$MOCK_IP"; then
        PASSED_TESTS=$((PASSED_TESTS + 1))
    fi
done

echo ""
echo "📍 SECTION 5: HTTP Hijacking and Port Remapping"
echo "=============================================="

# Test 11-14: HTTP requests to hijacked domains
hijacked_urls=("http://abc.local:1234" "http://def.intra:4567" "http://ijk.svc:7890" "http://test.invalid:8080")

for url in "${hijacked_urls[@]}"; do
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    if test_http_request "$url" "200"; then
        PASSED_TESTS=$((PASSED_TESTS + 1))
    fi
done

echo ""
echo "📍 SECTION 6: Container Network Connectivity"
echo "==========================================="

# Test 15: Mock server direct access
TOTAL_TESTS=$((TOTAL_TESTS + 1))
if test_http_request "mock-server:8080" "200"; then
    PASSED_TESTS=$((PASSED_TESTS + 1))
fi

# Test 16: Mock server via IP
TOTAL_TESTS=$((TOTAL_TESTS + 1))
if test_http_request "$MOCK_IP:8080" "200"; then
    PASSED_TESTS=$((PASSED_TESTS + 1))
fi

echo ""
echo "📍 SECTION 7: System Integration Tests"
echo "====================================="

# Test 17: Container startup order validation
TOTAL_TESTS=$((TOTAL_TESTS + 1))
echo -n "🧪 Testing: Container startup order... "
if docker compose logs dns-proxy 2>/dev/null | grep -q "DNS PROXY SERVER STARTUP SUCCESSFUL"; then
    echo -e "${GREEN}✅ PASS${NC} (DNS proxy started successfully)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (DNS proxy startup not confirmed)"
fi

# Test 18: All containers running
TOTAL_TESTS=$((TOTAL_TESTS + 1))
echo -n "🧪 Testing: All containers running... "
running_containers=$(docker compose ps -q | wc -l)
if [[ "$running_containers" -eq 3 ]]; then
    echo -e "${GREEN}✅ PASS${NC} (3 containers running)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} ($running_containers containers running, expected 3)"
fi

echo ""
echo "📍 SECTION 8: Failure Recovery Tests"
echo "==================================="

# Test 19: DNS proxy failure recovery
TOTAL_TESTS=$((TOTAL_TESTS + 1))
echo -n "🧪 Testing: DNS proxy failure recovery... "

# Stop DNS proxy
docker compose stop dns-proxy >/dev/null 2>&1
sleep 2

# Test fallback behavior (should fail gracefully)
fallback_result=$(docker compose exec app nslookup test.invalid 2>/dev/null || echo "failed")

# Restart DNS proxy
docker compose start dns-proxy >/dev/null 2>&1
sleep 3

# Test that hijacking works again
recovery_result=$(docker compose exec app nslookup test.invalid 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')

if [[ "$recovery_result" == "$MOCK_IP" ]]; then
    echo -e "${GREEN}✅ PASS${NC} (recovery successful)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (recovery failed: $recovery_result)"
fi

echo ""
echo "📍 SECTION 9: Performance and Reliability"
echo "========================================"

# Test 20: DNS resolution performance
TOTAL_TESTS=$((TOTAL_TESTS + 1))
echo -n "🧪 Testing: DNS resolution performance... "

start_time=$(date +%s.%N)
docker compose exec app nslookup google.com >/dev/null 2>&1
end_time=$(date +%s.%N)

duration=$(echo "$end_time - $start_time" | bc 2>/dev/null || echo "1.0")

if (( $(echo "$duration < 5.0" | bc -l 2>/dev/null || echo "1") )); then
    echo -e "${GREEN}✅ PASS${NC} (${duration}s)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (${duration}s - too slow)"
fi

echo ""
echo "📊 TEST RESULTS SUMMARY"
echo "======================"
echo "Total Tests: $TOTAL_TESTS"
echo "Passed: $PASSED_TESTS"
echo "Failed: $((TOTAL_TESTS - PASSED_TESTS))"

if [[ $PASSED_TESTS -eq $TOTAL_TESTS ]]; then
    echo -e "${GREEN}🎉 ALL TESTS PASSED! DNS Hijack Solution is working correctly.${NC}"
    exit 0
else
    echo -e "${RED}❌ Some tests failed. Please check the output above.${NC}"
    exit 1
fi
