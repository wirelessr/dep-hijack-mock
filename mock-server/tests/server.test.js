const request = require('supertest');
const { createServer } = require('../server');

describe('Mock HTTP Server', () => {
    let app;
    
    beforeAll(() => {
        app = createServer();
    });
    
    // Test basic HTTP 200 OK response
    describe('test_http_200_response', () => {
        test('should return HTTP 200 OK for GET request to root path', async () => {
            const response = await request(app)
                .get('/')
                .expect(200);
            
            expect(response.body).toEqual({
                status: "mocked",
                timestamp: expect.any(String),
                original_request: {
                    method: "GET",
                    url: "/",
                    host: expect.any(String)
                }
            });
            
            // Verify timestamp is valid ISO string
            expect(new Date(response.body.timestamp).toISOString()).toBe(response.body.timestamp);
        });
        
        test('should return HTTP 200 OK for any path', async () => {
            const response = await request(app)
                .get('/api/users/123')
                .expect(200);
            
            expect(response.body.status).toBe("mocked");
            expect(response.body.timestamp).toBeDefined();
        });
    });
    
    // Test accepts all HTTP methods
    describe('test_accepts_all_methods', () => {
        const testPath = '/test/endpoint';
        
        test('should accept GET requests', async () => {
            await request(app)
                .get(testPath)
                .expect(200)
                .expect(res => {
                    expect(res.body.status).toBe("mocked");
                });
        });
        
        test('should accept POST requests', async () => {
            await request(app)
                .post(testPath)
                .send({ test: 'data' })
                .expect(200)
                .expect(res => {
                    expect(res.body.status).toBe("mocked");
                });
        });
        
        test('should accept PUT requests', async () => {
            await request(app)
                .put(testPath)
                .send({ test: 'data' })
                .expect(200)
                .expect(res => {
                    expect(res.body.status).toBe("mocked");
                });
        });
        
        test('should accept DELETE requests', async () => {
            await request(app)
                .delete(testPath)
                .expect(200)
                .expect(res => {
                    expect(res.body.status).toBe("mocked");
                });
        });
        
        test('should accept PATCH requests', async () => {
            await request(app)
                .patch(testPath)
                .send({ test: 'data' })
                .expect(200)
                .expect(res => {
                    expect(res.body.status).toBe("mocked");
                });
        });
    });
    
    // Test basic logging functionality
    describe('test_basic_logging', () => {
        let consoleSpy;
        
        beforeEach(() => {
            consoleSpy = jest.spyOn(console, 'log').mockImplementation();
        });
        
        afterEach(() => {
            consoleSpy.mockRestore();
        });
        
        test('should log request method and URL', async () => {
            await request(app)
                .get('/test/logging')
                .expect(200);
            
            expect(consoleSpy).toHaveBeenCalledWith(expect.stringContaining('HTTP request: GET /test/logging'));
        });
        
        test('should log POST method and URL', async () => {
            await request(app)
                .post('/api/data')
                .send({ test: 'payload' })
                .expect(200);
            
            expect(consoleSpy).toHaveBeenCalledWith(expect.stringContaining('HTTP request: POST /api/data'));
        });
        
        test('should log only method and URL, not request body', async () => {
            await request(app)
                .put('/secure/endpoint')
                .send({ sensitive: 'data', password: 'secret' })
                .expect(200);
            
            expect(consoleSpy).toHaveBeenCalledWith(expect.stringContaining('HTTP request: PUT /secure/endpoint'));
            expect(consoleSpy).not.toHaveBeenCalledWith(expect.stringContaining('sensitive'));
            expect(consoleSpy).not.toHaveBeenCalledWith(expect.stringContaining('password'));
        });
    });
    
    // Test response format consistency
    describe('Response Format', () => {
        test('should always return same response structure', async () => {
            const paths = ['/', '/api', '/api/users', '/data/123', '/deeply/nested/path'];
            const methods = ['get', 'post', 'put', 'delete'];
            
            for (const path of paths) {
                for (const method of methods) {
                    const response = await request(app)[method](path).expect(200);
                    
                    expect(response.body).toHaveProperty('status', 'mocked');
                    expect(response.body).toHaveProperty('timestamp');
                    expect(response.body).toHaveProperty('original_request');
                    expect(typeof response.body.timestamp).toBe('string');
                    expect(Object.keys(response.body)).toEqual(['status', 'timestamp', 'original_request']);
                }
            }
        });
    });
});
