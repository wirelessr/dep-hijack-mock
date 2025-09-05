#!/bin/sh
# Mock Server Startup Script with Port Forwarding
# This script sets up iptables rules to forward ANY port to 8080

echo "Setting up universal port forwarding rules..."

# Enable IP forwarding
echo 1 > /proc/sys/net/ipv4/ip_forward

# Universal rule: Forward ANY TCP port except 8080 to port 8080
echo "Forwarding ALL ports (except 8080) -> 8080"

# PREROUTING rule for incoming traffic from other containers
iptables -t nat -A PREROUTING -p tcp ! --dport 8080 -j REDIRECT --to-port 8080

# OUTPUT rule for localhost traffic (when container makes requests to itself)
iptables -t nat -A OUTPUT -p tcp ! --dport 8080 -d 127.0.0.1 -j REDIRECT --to-port 8080

# Also handle traffic to the container's own IP
CONTAINER_IP=$(hostname -i)
iptables -t nat -A OUTPUT -p tcp ! --dport 8080 -d $CONTAINER_IP -j REDIRECT --to-port 8080

echo "Universal port forwarding configured for container IP: $CONTAINER_IP"

echo "Port forwarding rules configured:"
iptables -t nat -L -n

echo "Starting Mock HTTP Server on port 8080..."
echo "All other ports will be forwarded to 8080"

# Start the Node.js server
exec node server.js
