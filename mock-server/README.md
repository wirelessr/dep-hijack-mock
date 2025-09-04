# Mock HTTP Server

A minimal HTTP server that responds with HTTP 200 OK to all requests, designed for DNS hijacking scenarios in local testing environments.

## Features

- **Universal Handler**: Accepts ALL HTTP methods (GET, POST, PUT, DELETE, etc.) on ALL paths
- **Simple Response**: Returns HTTP 200 OK with JSON response indicating mock status
- **Basic Logging**: Logs request method and URL for debugging
- **Configurable Port**: Defaults to 8080, configurable via `MOCK_PORT` environment variable
- **Lightweight**: Minimal dependencies and resource usage

## Usage

### Local Development
```bash
npm install
npm start
```

### Testing
```bash
npm install
npm test          # Run all tests
npm run test:watch # Run tests in watch mode
```

### Docker Container
```bash
docker build -t mock-server .
docker run -p 8080:8080 mock-server
```

### Configuration
- `MOCK_PORT`: Port to listen on (default: 8080)

## Response Format

All requests receive the same response:

```json
{
  "status": "mocked",
  "timestamp": "2025-09-04T10:30:00.000Z"
}
```

## Examples

```bash
# All of these return HTTP 200 OK with the same JSON response
curl http://localhost:8080/
curl -X POST http://localhost:8080/api/users
curl -X PUT http://localhost:8080/data/update
curl -X DELETE http://localhost:8080/resource/123
```

## Purpose

This server is designed to work with the DNS Hijack Solution, where unresolvable domains are redirected to this mock server. It allows applications to continue functioning normally during local testing without access to external production services.

## Testing

The mock server includes comprehensive unit tests covering:

- **HTTP 200 Response**: Verifies all requests return 200 OK with correct JSON structure
- **All HTTP Methods**: Tests GET, POST, PUT, DELETE, PATCH all work correctly  
- **Basic Logging**: Validates that only method and URL are logged (no sensitive data)
- **Response Consistency**: Ensures consistent response format across all endpoints

Run tests with `npm test` to validate functionality.
