# DNS Proxy Container - Python 3.11 + uv
FROM python:3.11-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Copy project files
COPY pyproject.toml .
COPY *.py ./

# Install dependencies using uv
RUN uv pip install --system .

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash dns-proxy

# Switch to non-root user
USER dns-proxy

# Expose DNS port
EXPOSE 53/udp

# Start DNS Proxy Server
CMD ["python3", "main.py"]
