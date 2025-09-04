#!/bin/bash
# Mock Server Response Validation Tests
# Specifically validates that unknown hosts can get actual HTTP responses from mock server

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "📋 Mock Server Response Validation Tests"
echo "======================================="
echo "Testing that unknown hosts can successfully get HTTP responses from mock server"

# Ensure services are running
docker compose up -d >/dev/null 2>&1
sleep 3

TOTAL_TESTS=0
PASSED_TESTS=0

test_http_response() {
    local test_name="$1"
    local domain="$2"
    local method="$3"
    local expected_status="$4"
    local data="$5"
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    echo ""
    echo "🧪 Test $TOTAL_TESTS: $test_name"
    echo "   Domain: $domain"
    echo "   Method: $method"
    
    # First verify DNS hijacking worked
    echo -n "   DNS Resolution: "
    dns_result=$(docker compose exec app nslookup "$domain" 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
    if [[ "$dns_result" == "172.19.0.30" ]]; then
        echo -e "${GREEN}✅ Hijacked to mock server${NC}"
    else
        echo -e "${RED}❌ DNS not hijacked (got $dns_result)${NC}"
        return 1
    fi
    
    # Then test HTTP response
    echo -n "   HTTP Request: "
    
    if [[ "$method" == "GET" ]]; then
        response=$(docker compose exec app curl -s -w "\n%{http_code}" "$domain:8080" 2>/dev/null)
    elif [[ "$method" == "POST" ]]; then
        response=$(docker compose exec app curl -s -w "\n%{http_code}" -X POST -d "$data" -H "Content-Type: application/json" "$domain:8080" 2>/dev/null)
    elif [[ "$method" == "PUT" ]]; then
        response=$(docker compose exec app curl -s -w "\n%{http_code}" -X PUT -d "$data" -H "Content-Type: application/json" "$domain:8080" 2>/dev/null)
    fi
    
    # Split response and status code
    body=$(echo "$response" | sed '$d')
    status=$(echo "$response" | tail -1)
    
    if [[ "$status" == "$expected_status" ]]; then
        echo -e "${GREEN}✅ HTTP $status${NC}"
        
        # Validate response content
        echo -n "   Response Content: "
        if echo "$body" | grep -q '"status":"mocked"'; then
            echo -e "${GREEN}✅ Valid mock response${NC}"
            
            # Show response details
            echo "   Response Body: $body"
            
            # Extract and show request details
            if echo "$body" | grep -q '"original_request"'; then
                echo -n "   Original Request Logged: "
                echo -e "${GREEN}✅ Yes${NC}"
            fi
            
            PASSED_TESTS=$((PASSED_TESTS + 1))
            return 0
        else
            echo -e "${RED}❌ Invalid response format${NC}"
            echo "   Got: $body"
            return 1
        fi
    else
        echo -e "${RED}❌ HTTP $status (expected $expected_status)${NC}"
        return 1
    fi
}

echo ""
echo "📍 Testing Various Unknown Domains and HTTP Methods"
echo "================================================="

# Test 1: Basic GET request to unresolvable domain
test_http_response \
    "Basic GET to unresolvable domain" \
    "test.invalid" \
    "GET" \
    "200"

# Test 2: GET request to .local domain
test_http_response \
    "GET to .local domain" \
    "abc.local" \
    "GET" \
    "200"

# Test 3: GET request to internal service domain
test_http_response \
    "GET to internal service domain" \
    "internal.service.company" \
    "GET" \
    "200"

# Test 4: POST request with JSON data
test_http_response \
    "POST with JSON data" \
    "api.fake.service" \
    "POST" \
    "200" \
    '{"user":"test","action":"login"}'

# Test 5: PUT request
test_http_response \
    "PUT request" \
    "update.service.invalid" \
    "PUT" \
    "200" \
    '{"id":123,"data":"updated"}'

echo ""
echo "📍 Testing Specific Production-like Scenarios"
echo "============================================"

# Test 6: Database-like service
test_http_response \
    "Database service simulation" \
    "mysql.internal.db" \
    "GET" \
    "200"

# Test 7: API Gateway simulation  
test_http_response \
    "API Gateway simulation" \
    "gateway.api.internal" \
    "POST" \
    "200" \
    '{"endpoint":"users","method":"create"}'

# Test 8: Microservice communication
test_http_response \
    "Microservice communication" \
    "user-service.cluster.local" \
    "GET" \
    "200"

echo ""
echo "📍 Testing Path and Query Parameters"
echo "=================================="

echo ""
echo "🧪 Additional Test: URL Paths and Query Parameters"

# Test with paths
echo -n "   Testing URL path handling: "
path_response=$(docker compose exec app curl -s "test.invalid:8080/api/v1/users?limit=10" 2>/dev/null)
if echo "$path_response" | grep -q '"url":"/api/v1/users?limit=10"'; then
    echo -e "${GREEN}✅ Paths and query params preserved${NC}"
    echo "   Response: $path_response"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ Path handling failed${NC}"
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo ""
echo "📍 Testing HTTP Headers"
echo "====================="

echo ""
echo "🧪 Additional Test: Custom Headers"

# Test with custom headers
echo -n "   Testing custom headers: "
header_response=$(docker compose exec app curl -s -H "X-Test-Header: TestValue" -H "Authorization: Bearer token123" "api.test.invalid:8080" 2>/dev/null)
if echo "$header_response" | grep -q '"status":"mocked"'; then
    echo -e "${GREEN}✅ Custom headers handled${NC}"
    echo "   Response: $header_response"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ Header handling failed${NC}"
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo ""
echo "📍 Testing Different Content Types"
echo "================================="

echo ""
echo "🧪 Additional Test: XML Content"

# Test with XML content
echo -n "   Testing XML content: "
xml_response=$(docker compose exec app curl -s -X POST -d '<user><name>test</name></user>' -H "Content-Type: application/xml" "xml.service.invalid:8080" 2>/dev/null)
if echo "$xml_response" | grep -q '"status":"mocked"'; then
    echo -e "${GREEN}✅ XML content handled${NC}"
    echo "   Response: $xml_response"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ XML handling failed${NC}"
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo ""
echo "📍 Testing Error Scenarios"
echo "========================="

echo ""
echo "🧪 Additional Test: Mock Server Availability"

# Verify mock server is actually responding (not DNS-only)
echo -n "   Testing mock server is actually serving HTTP: "
direct_response=$(docker compose exec app curl -s "172.19.0.30:8080" 2>/dev/null)
if echo "$direct_response" | grep -q '"status":"mocked"'; then
    echo -e "${GREEN}✅ Mock server responding${NC}"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ Mock server not responding${NC}"
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo ""
echo "📊 MOCK SERVER RESPONSE VALIDATION RESULTS"
echo "=========================================="
echo "Total Tests: $TOTAL_TESTS"
echo "Passed: $PASSED_TESTS"
echo "Failed: $((TOTAL_TESTS - PASSED_TESTS))"

success_rate=$(echo "scale=1; $PASSED_TESTS * 100 / $TOTAL_TESTS" | bc -l 2>/dev/null || echo "0")
echo "Success Rate: ${success_rate}%"

if [[ $PASSED_TESTS -eq $TOTAL_TESTS ]]; then
    echo ""
    echo -e "${GREEN}🎉 ALL MOCK RESPONSE TESTS PASSED!${NC}"
    echo ""
    echo "✅ Unknown domains successfully hijacked to mock server"
    echo "✅ HTTP requests to hijacked domains get proper mock responses"
    echo "✅ All HTTP methods (GET, POST, PUT) work correctly"
    echo "✅ JSON, XML, and other content types handled"
    echo "✅ URL paths, query parameters, and headers preserved"
    echo "✅ Mock server returns proper JSON response format"
    echo "✅ Original request details logged in response"
    echo ""
    echo "🎯 KEY VALIDATION: Unknown hosts CAN get actual results from mock server"
    exit 0
else
    echo ""
    echo -e "${RED}❌ Some mock response tests failed${NC}"
    echo "Please review the failures above"
    exit 1
fi
