# Placeholder Dockerfile for Mock Server
# This will be implemented in Task 3

FROM node:18-alpine

WORKDIR /app

# Install express (placeholder)
RUN npm init -y && npm install express

# Create non-root user for security
RUN adduser -D -s /bin/sh mock-server

# Copy source code (will be added in Task 3)
# COPY . .

# Switch to non-root user
USER mock-server

# Expose HTTP port
EXPOSE 8080

# Start command (placeholder)
CMD ["echo", "Mock Server container - implementation pending"]
