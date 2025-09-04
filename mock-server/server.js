const express = require('express');
const fs = require('fs');
const path = require('path');

// Set up centralized logging
const LOG_DIR = '/var/log/dns-hijack';

// Ensure log directory exists
function ensureLogDir() {
    try {
        if (!fs.existsSync(LOG_DIR)) {
            fs.mkdirSync(LOG_DIR, { recursive: true });
        }
    } catch (err) {
        console.warn(`Warning: Could not create log directory: ${err.message}`);
    }
}

// Enhanced logging function
function logMessage(level, message) {
    const timestamp = new Date().toISOString().replace('T', ' ').substr(0, 19);
    const logLine = `${timestamp} - [MOCK-SERVER] - ${level} - ${message}`;
    
    // Log to console
    console.log(logLine);
    
    // Log to file if possible
    try {
        fs.appendFileSync(path.join(LOG_DIR, 'mock-server.log'), logLine + '\n');
    } catch (err) {
        // Silently fail if file logging is not available
    }
}

// Create and configure the Express app
function createServer() {
    ensureLogDir();
    
    const app = express();

    // Middleware to parse JSON bodies (for POST/PUT requests)
    app.use(express.json({ limit: '10mb' }));
    app.use(express.urlencoded({ extended: true, limit: '10mb' }));

    // Catch-all route handler for ALL HTTP methods and ALL paths
    app.all('/*', (req, res) => {
        // Enhanced request logging with original port information
        const originalHost = req.get('Host') || 'unknown';
        const userAgent = req.get('User-Agent') || 'unknown';
        
        logMessage('INFO', `HTTP request: ${req.method} ${req.url} (Host: ${originalHost}, UserAgent: ${userAgent})`);
        
        // Log body size for non-GET requests
        if (req.body && Object.keys(req.body).length > 0) {
            logMessage('INFO', `Request body size: ${JSON.stringify(req.body).length} bytes`);
        }
        
        // Return simple JSON response with 200 OK status
        const response = {
            status: "mocked",
            timestamp: new Date().toISOString(),
            original_request: {
                method: req.method,
                url: req.url,
                host: originalHost
            }
        };
        
        res.status(200).json(response);
        
        logMessage('INFO', `HTTP response: 200 OK (mocked response sent)`);
    });
    
    return app;
}

// Start server if this file is run directly
if (require.main === module) {
    const PORT = process.env.MOCK_PORT || 8080;
    const app = createServer();
    
    // Enhanced startup logging
    logMessage('INFO', '='.repeat(50));
    logMessage('INFO', 'DNS HIJACK SOLUTION - MOCK HTTP SERVER STARTING...');
    logMessage('INFO', '='.repeat(50));
    
    // Start the server
    const server = app.listen(PORT, '0.0.0.0', () => {
        logMessage('INFO', '='.repeat(50));
        logMessage('INFO', 'MOCK HTTP SERVER STARTUP SUCCESSFUL');
        logMessage('INFO', `Listening on: 0.0.0.0:${PORT} (HTTP)`);
        logMessage('INFO', 'Ready to handle all HTTP requests with 200 OK responses');
        logMessage('INFO', 'Configured for DNS hijacked domains and port remapping');
        logMessage('INFO', '='.repeat(50));
    });

    // Graceful shutdown
    process.on('SIGTERM', () => {
        logMessage('INFO', 'Received SIGTERM, shutting down gracefully...');
        server.close(() => {
            logMessage('INFO', 'Mock HTTP Server shutdown complete');
            process.exit(0);
        });
    });

    process.on('SIGINT', () => {
        logMessage('INFO', 'Received SIGINT, shutting down gracefully...');
        server.close(() => {
            logMessage('INFO', 'Mock HTTP Server shutdown complete');
            process.exit(0);
        });
    });
}

// Export for testing
module.exports = { createServer };
