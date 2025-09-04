# Mock HTTP Server Container - Node.js 18
FROM node:18-alpine

WORKDIR /app

# Copy package.json and install dependencies
COPY package.json .
RUN npm install --only=production

# Create non-root user for security
RUN adduser -D -s /bin/sh mock-server

# Copy source code
COPY server.js .

# Switch to non-root user
USER mock-server

# Expose HTTP port
EXPOSE 8080

# Start mock HTTP server
CMD ["node", "server.js"]
