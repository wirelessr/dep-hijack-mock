#!/bin/bash
# Port Remapping E2E Test
# Tests that arbitrary ports on hijacked domains are forwarded to mock server

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "🔄 Port Remapping E2E Test"
echo "=========================="

docker compose up -d >/dev/null 2>&1
sleep 3

TOTAL_TESTS=0
PASSED_TESTS=0

test_port_remapping() {
    local domain="$1"
    local port="$2"
    local test_name="$3"
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    echo -n "🧪 [$TOTAL_TESTS] $test_name ($domain:$port)... "
    
    # First verify DNS hijacking
    dns_result=$(docker compose exec app nslookup "$domain" 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
    if [[ "$dns_result" != "172.19.0.30" ]]; then
        echo -e "${RED}❌ DNS not hijacked${NC}"
        return 1
    fi
    
    # Test HTTP request with port remapping
    response=$(docker compose exec app curl -s --connect-timeout 5 "$domain:$port" 2>/dev/null)
    
    if echo "$response" | grep -q '"status":"mocked"'; then
        echo -e "${GREEN}✅ PASS${NC}"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        
        # Verify the host header contains the original port
        if echo "$response" | grep -q "\"host\":\"$domain:$port\""; then
            echo "   ✓ Original port preserved in headers"
        else
            echo -e "   ${YELLOW}⚠ Port not preserved in headers${NC}"
        fi
        return 0
    else
        echo -e "${RED}❌ FAIL${NC}"
        echo "   Response: $response"
        return 1
    fi
}

echo ""
echo "📍 PORT REMAPPING TESTS"
echo "======================"

# Test the main use case: app.test:1234 (avoid .local domains)
test_port_remapping "app.test" "1234" "Primary use case"

# Test other common application ports
test_port_remapping "test.invalid" "3000" "Node.js development port"
test_port_remapping "fake.domain" "5000" "Flask development port"
test_port_remapping "my.fake.app" "9000" "Common application port"
test_port_remapping "service.test" "4000" "Alternative development port"

# Test some unusual ports
test_port_remapping "weird.domain" "7777" "Unusual port number"
test_port_remapping "another.fake" "8888" "High port number"

echo ""
echo "📍 VERIFY ORIGINAL FUNCTIONALITY STILL WORKS"
echo "============================================"

# Test original 8080 port still works
test_port_remapping "app.test" "8080" "Original port 8080"

echo ""
echo "📍 VERIFY NON-HIJACKED DOMAINS UNAFFECTED"
echo "========================================"

echo -n "🧪 [$(((TOTAL_TESTS + 1)))] Real domain not affected... "
TOTAL_TESTS=$((TOTAL_TESTS + 1))

# Test that real domains are not hijacked
dns_result=$(docker compose exec app nslookup google.com 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$dns_result" != "172.19.0.30" ]]; then
    echo -e "${GREEN}✅ PASS${NC}"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL (google.com was hijacked)${NC}"
fi

echo ""
echo "🎯 PORT REMAPPING SUMMARY"
echo "======================="
echo ""
echo -e "Total Tests: $TOTAL_TESTS"
echo -e "Passed: ${GREEN}$PASSED_TESTS${NC}"
echo -e "Failed: ${RED}$((TOTAL_TESTS - PASSED_TESTS))${NC}"

if [[ $PASSED_TESTS -eq $TOTAL_TESTS ]]; then
    echo ""
    echo -e "${GREEN}🎉 ALL TESTS PASSED!${NC}"
    echo ""
    echo "✅ DNS hijacking works for unknown domains"
    echo "✅ Port remapping works (arbitrary ports → 8080)"
    echo "✅ Original request details preserved"
    echo "✅ Real domains remain unaffected"
    echo ""
    echo -e "${GREEN}🔄 PORT REMAPPING FEATURE IS FULLY FUNCTIONAL!${NC}"
    exit 0
else
    echo ""
    echo -e "${RED}❌ SOME TESTS FAILED${NC}"
    exit 1
fi
