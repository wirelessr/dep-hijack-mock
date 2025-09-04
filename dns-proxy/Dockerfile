# Placeholder Dockerfile for DNS Proxy
# This will be implemented in Task 2

FROM python:3.11-slim

WORKDIR /app

# Install required packages (placeholder)
RUN pip install --no-cache-dir dnslib

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash dns-proxy

# Copy source code (will be added in Task 2)
# COPY . .

# Switch to non-root user
USER dns-proxy

# Expose DNS port
EXPOSE 53/udp

# Start command (placeholder)
CMD ["echo", "DNS Proxy container - implementation pending"]
