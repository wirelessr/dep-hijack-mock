const express = require('express');

// Create and configure the Express app
function createServer() {
    const app = express();

    // Middleware to parse JSON bodies (for POST/PUT requests)
    app.use(express.json({ limit: '10mb' }));
    app.use(express.urlencoded({ extended: true, limit: '10mb' }));

    // Catch-all route handler for ALL HTTP methods and ALL paths
    app.all('/*', (req, res) => {
        // Basic request logging (method and URL only)
        console.log(`${req.method} ${req.url}`);
        
        // Return simple JSON response with 200 OK status
        res.status(200).json({
            status: "mocked",
            timestamp: new Date().toISOString()
        });
    });
    
    return app;
}

// Start server if this file is run directly
if (require.main === module) {
    const PORT = process.env.MOCK_PORT || 8080;
    const app = createServer();
    
    // Start the server
    app.listen(PORT, '0.0.0.0', () => {
        console.log(`Mock HTTP Server listening on port ${PORT}`);
        console.log(`Ready to handle requests on all paths and methods`);
    });

    // Graceful shutdown
    process.on('SIGTERM', () => {
        console.log('Mock HTTP Server shutting down gracefully');
        process.exit(0);
    });

    process.on('SIGINT', () => {
        console.log('Mock HTTP Server shutting down gracefully');
        process.exit(0);
    });
}

// Export for testing
module.exports = { createServer };
