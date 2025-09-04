#!/bin/bash
# Quick Mock Response Validation
# Tests that unknown hosts get HTTP responses from mock server

GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

echo "🎯 Mock Server Response Validation"
echo "================================="

docker compose up -d >/dev/null 2>&1
sleep 2

# Test domains that are guaranteed to not resolve
test_domains=(
    "test.invalid"
    "abc.local" 
    "fake.definitely.invalid"
    "nonexistent.domain.test"
    "mock.service.internal"
)

echo ""
echo "Testing that unknown domains get HTTP responses from mock server:"
echo ""

for domain in "${test_domains[@]}"; do
    echo "🧪 Testing: $domain"
    
    # Check DNS hijacking
    echo -n "   DNS: "
    dns_ip=$(docker compose exec app nslookup "$domain" 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
    if [[ "$dns_ip" == "172.19.0.30" ]]; then
        echo -e "${GREEN}✅ Hijacked${NC}"
        
        # Check HTTP response
        echo -n "   HTTP: "
        response=$(docker compose exec app curl -s "$domain:8080" 2>/dev/null)
        
        if echo "$response" | grep -q '"status":"mocked"'; then
            echo -e "${GREEN}✅ Mock response received${NC}"
            echo "   Response: $response"
            echo ""
        else
            echo -e "${RED}❌ No mock response${NC}"
            echo ""
        fi
    else
        echo -e "${RED}❌ Not hijacked (resolved to: $dns_ip)${NC}"
        echo ""
    fi
done

echo "🎯 KEY VALIDATION SUMMARY:"
echo "========================"
echo ""

# Final comprehensive test
echo "Testing complete unknown domain HTTP flow:"
unknown_domain="absolutely.fake.invalid.test"

echo "1. DNS Resolution Test:"
dns_result=$(docker compose exec app nslookup "$unknown_domain" 2>/dev/null | grep "Address:" | tail -1 | awk '{print $2}')
if [[ "$dns_result" == "172.19.0.30" ]]; then
    echo -e "   ✅ $unknown_domain → ${GREEN}172.19.0.30${NC} (mock server IP)"
else
    echo -e "   ❌ $unknown_domain → $dns_result (not hijacked)"
    exit 1
fi

echo ""
echo "2. HTTP Request Test:"
http_response=$(docker compose exec app curl -s "$unknown_domain:8080" 2>/dev/null)
if echo "$http_response" | grep -q '"status":"mocked"'; then
    echo -e "   ✅ HTTP request successful, got mock response"
    echo "   📋 Response content: $http_response"
else
    echo -e "   ❌ HTTP request failed or no mock response"
    exit 1
fi

echo ""
echo "3. Mock Server Content Validation:"
if echo "$http_response" | grep -q '"timestamp"' && echo "$http_response" | grep -q '"original_request"'; then
    echo -e "   ✅ Response contains timestamp and original request details"
else
    echo -e "   ❌ Response missing expected mock server fields"
    exit 1
fi

echo ""
echo -e "${GREEN}🎉 VALIDATION SUCCESSFUL!${NC}"
echo ""
echo "✅ Unknown domains are DNS hijacked to mock server"
echo "✅ HTTP requests to unknown domains get actual mock responses"
echo "✅ Mock server returns proper JSON with request details"
echo ""
echo "🎯 ANSWER: YES, unknown hosts CAN get actual results from mock server!"
