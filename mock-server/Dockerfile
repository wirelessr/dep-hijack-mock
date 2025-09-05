# Mock HTTP Server Container - Node.js 18 with iptables port forwarding
FROM node:18-alpine

WORKDIR /app

# Install iptables for port forwarding
RUN apk add --no-cache iptables

# Copy package.json and install dependencies
COPY package.json .
RUN npm install --only=production

# Copy source code and startup script
COPY server.js .
COPY start-with-port-forwarding.sh .
RUN chmod +x start-with-port-forwarding.sh

# Expose only the actual HTTP port (8080)
# All other ports are handled by iptables forwarding internally
EXPOSE 8080

# Start with port forwarding setup
CMD ["./start-with-port-forwarding.sh"]
