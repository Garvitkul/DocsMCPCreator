"""Mock documentation site for integration testing."""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import time
from urllib.parse import urlparse, parse_qs
from typing import Dict, Any, Optional


class MockDocumentationHandler(BaseHTTPRequestHandler):
    """HTTP handler for mock documentation site."""
    
    # Mock site structure and content
    SITE_CONTENT = {
        '/': {
            'title': 'Documentation Home',
            'content': '''
            <html>
            <head>
                <title>Documentation Home</title>
                <meta name="description" content="Main documentation site">
            </head>
            <body>
                <nav class="navigation">
                    <a href="/getting-started">Getting Started</a>
                    <a href="/api">API Reference</a>
                    <a href="/guides">Guides</a>
                </nav>
                <main class="main-content">
                    <h1>Welcome to Our Documentation</h1>
                    <p>This is the main documentation site with comprehensive guides and API reference.</p>
                    <h2>Quick Links</h2>
                    <ul>
                        <li><a href="/getting-started">Getting Started Guide</a></li>
                        <li><a href="/api/authentication">Authentication</a></li>
                        <li><a href="/guides/tutorial">Tutorial</a></li>
                    </ul>
                </main>
                <footer class="footer">
                    <p>© 2024 Documentation Site</p>
                </footer>
            </body>
            </html>
            '''
        },
        '/getting-started': {
            'title': 'Getting Started',
            'content': '''
            <html>
            <head>
                <title>Getting Started</title>
            </head>
            <body>
                <nav class="navigation">
                    <a href="/">Home</a>
                    <a href="/api">API</a>
                </nav>
                <main>
                    <h1>Getting Started</h1>
                    <p>Learn how to get started with our platform quickly and easily.</p>
                    
                    <h2>Installation</h2>
                    <p>First, install the required dependencies:</p>
                    <pre><code class="language-bash">npm install our-platform</code></pre>
                    
                    <h2>Quick Setup</h2>
                    <p>Initialize your project:</p>
                    <pre><code class="language-javascript">
const platform = require('our-platform');
platform.init({
    apiKey: 'your-api-key',
    environment: 'development'
});
                    </code></pre>
                    
                    <p>Next, check out our <a href="/guides/tutorial">tutorial</a> for a complete walkthrough.</p>
                </main>
            </body>
            </html>
            '''
        },
        '/api': {
            'title': 'API Reference',
            'content': '''
            <html>
            <head>
                <title>API Reference</title>
            </head>
            <body>
                <main>
                    <h1>API Reference</h1>
                    <p>Complete API documentation for developers.</p>
                    
                    <h2>Base URL</h2>
                    <p>All API requests should be made to: <code>https://api.example.com/v1</code></p>
                    
                    <h2>Authentication</h2>
                    <p>See <a href="/api/authentication">authentication guide</a> for details.</p>
                    
                    <h2>Endpoints</h2>
                    <ul>
                        <li><a href="/api/users">Users API</a></li>
                        <li><a href="/api/data">Data API</a></li>
                    </ul>
                </main>
            </body>
            </html>
            '''
        },
        '/api/authentication': {
            'title': 'Authentication',
            'content': '''
            <html>
            <head>
                <title>API Authentication</title>
            </head>
            <body>
                <main>
                    <h1>Authentication</h1>
                    <p>Learn how to authenticate with our API using various methods.</p>
                    
                    <h2>API Keys</h2>
                    <p>The simplest way to authenticate is using API keys:</p>
                    <pre><code class="language-bash">
curl -H "Authorization: Bearer YOUR_API_KEY" \\
     https://api.example.com/v1/users
                    </code></pre>
                    
                    <h2>OAuth2</h2>
                    <p>For more secure applications, use OAuth2:</p>
                    <pre><code class="language-python">
import requests

# Get access token
response = requests.post('https://api.example.com/oauth/token', {
    'grant_type': 'client_credentials',
    'client_id': 'your_client_id',
    'client_secret': 'your_client_secret'
})

token = response.json()['access_token']
                    </code></pre>
                </main>
            </body>
            </html>
            '''
        },
        '/api/users': {
            'title': 'Users API',
            'content': '''
            <html>
            <head>
                <title>Users API</title>
            </head>
            <body>
                <main>
                    <h1>Users API</h1>
                    <p>Manage users in your application.</p>
                    
                    <h2>List Users</h2>
                    <p><code>GET /users</code></p>
                    <p>Returns a list of all users.</p>
                    
                    <h3>Example Response</h3>
                    <pre><code class="language-json">
{
  "users": [
    {
      "id": 1,
      "name": "John Doe",
      "email": "john@example.com"
    }
  ]
}
                    </code></pre>
                    
                    <h2>Create User</h2>
                    <p><code>POST /users</code></p>
                    <p>Creates a new user.</p>
                </main>
            </body>
            </html>
            '''
        },
        '/guides': {
            'title': 'Guides',
            'content': '''
            <html>
            <head>
                <title>Guides</title>
            </head>
            <body>
                <main>
                    <h1>Guides</h1>
                    <p>Step-by-step guides for common tasks.</p>
                    
                    <div class="guide-list">
                        <h2>Available Guides</h2>
                        <ul>
                            <li><a href="/guides/tutorial">Complete Tutorial</a></li>
                            <li><a href="/guides/best-practices">Best Practices</a></li>
                            <li><a href="/guides/troubleshooting">Troubleshooting</a></li>
                        </ul>
                    </div>
                </main>
            </body>
            </html>
            '''
        },
        '/guides/tutorial': {
            'title': 'Complete Tutorial',
            'content': '''
            <html>
            <head>
                <title>Complete Tutorial</title>
            </head>
            <body>
                <main>
                    <h1>Complete Tutorial</h1>
                    <p>A comprehensive tutorial covering all aspects of our platform.</p>
                    
                    <h2>Step 1: Setup</h2>
                    <p>Follow the <a href="/getting-started">getting started guide</a> first.</p>
                    
                    <h2>Step 2: Authentication</h2>
                    <p>Set up authentication as described in the <a href="/api/authentication">auth guide</a>.</p>
                    
                    <h2>Step 3: Your First API Call</h2>
                    <p>Make your first API call:</p>
                    <pre><code class="language-javascript">
const response = await fetch('https://api.example.com/v1/users', {
    headers: {
        'Authorization': 'Bearer ' + apiKey
    }
});
const users = await response.json();
console.log(users);
                    </code></pre>
                    
                    <h2>Next Steps</h2>
                    <p>Check out our <a href="/guides/best-practices">best practices guide</a>.</p>
                </main>
            </body>
            </html>
            '''
        },
        '/robots.txt': {
            'title': 'Robots.txt',
            'content': '''User-agent: *
Allow: /
Disallow: /private/
Disallow: /admin/
Crawl-delay: 1

Sitemap: http://localhost:8000/sitemap.xml
''',
            'content_type': 'text/plain'
        },
        '/sitemap.xml': {
            'title': 'Sitemap',
            'content': '''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url>
        <loc>http://localhost:8000/</loc>
        <changefreq>daily</changefreq>
        <priority>1.0</priority>
    </url>
    <url>
        <loc>http://localhost:8000/getting-started</loc>
        <changefreq>weekly</changefreq>
        <priority>0.8</priority>
    </url>
    <url>
        <loc>http://localhost:8000/api</loc>
        <changefreq>weekly</changefreq>
        <priority>0.8</priority>
    </url>
</urlset>''',
            'content_type': 'application/xml'
        }
    }
    
    def do_GET(self):
        """Handle GET requests."""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # Handle robots.txt and sitemap.xml
        if path in self.SITE_CONTENT:
            page_data = self.SITE_CONTENT[path]
            content_type = page_data.get('content_type', 'text/html')
            
            self.send_response(200)
            self.send_header('Content-type', content_type)
            self.send_header('Content-Length', str(len(page_data['content'])))
            self.end_headers()
            
            self.wfile.write(page_data['content'].encode('utf-8'))
            return
        
        # Handle 404 for unknown paths
        if path not in self.SITE_CONTENT:
            self.send_response(404)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            
            error_content = '''
            <html>
            <head><title>404 Not Found</title></head>
            <body>
                <h1>404 - Page Not Found</h1>
                <p>The requested page was not found.</p>
            </body>
            </html>
            '''
            self.wfile.write(error_content.encode('utf-8'))
            return
        
        # Serve the requested page
        page_data = self.SITE_CONTENT[path]
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.send_header('Content-Length', str(len(page_data['content'])))
        self.end_headers()
        
        self.wfile.write(page_data['content'].encode('utf-8'))
    
    def do_HEAD(self):
        """Handle HEAD requests."""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path in self.SITE_CONTENT:
            page_data = self.SITE_CONTENT[path]
            content_type = page_data.get('content_type', 'text/html')
            
            self.send_response(200)
            self.send_header('Content-type', content_type)
            self.send_header('Content-Length', str(len(page_data['content'])))
            self.end_headers()
        else:
            self.send_response(404)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
    
    def log_message(self, format, *args):
        """Override to suppress default logging."""
        pass


class MockDocumentationServer:
    """Mock documentation server for testing."""
    
    def __init__(self, host='localhost', port=8000):
        self.host = host
        self.port = port
        self.server = None
        self.server_thread = None
        self.base_url = f"http://{host}:{port}"
    
    def start(self):
        """Start the mock server."""
        self.server = HTTPServer((self.host, self.port), MockDocumentationHandler)
        self.server_thread = threading.Thread(target=self.server.serve_forever)
        self.server_thread.daemon = True
        self.server_thread.start()
        
        # Wait a bit for server to start
        time.sleep(0.1)
        
        return self.base_url
    
    def stop(self):
        """Stop the mock server."""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        
        if self.server_thread:
            self.server_thread.join(timeout=1)
    
    def get_expected_pages(self) -> Dict[str, Dict[str, Any]]:
        """Get expected pages for validation."""
        expected_pages = {}
        
        for path, data in MockDocumentationHandler.SITE_CONTENT.items():
            if path not in ['/robots.txt', '/sitemap.xml']:
                expected_pages[f"{self.base_url}{path}"] = {
                    'title': data['title'],
                    'has_content': True,
                    'has_links': '<a href=' in data['content'],
                    'has_code_blocks': '<code' in data['content'] or '<pre>' in data['content'],
                    'expected_sections': self._extract_expected_sections(data['content'])
                }
        
        return expected_pages
    
    def _extract_expected_sections(self, content: str) -> list:
        """Extract expected sections from HTML content."""
        import re
        
        # Find h1, h2, h3 headers
        headers = re.findall(r'<h[1-3][^>]*>([^<]+)</h[1-3]>', content)
        return [header.strip() for header in headers]
    
    def get_expected_links(self) -> Dict[str, list]:
        """Get expected internal links for each page."""
        expected_links = {}
        
        for path, data in MockDocumentationHandler.SITE_CONTENT.items():
            if path not in ['/robots.txt', '/sitemap.xml']:
                page_url = f"{self.base_url}{path}"
                links = self._extract_internal_links(data['content'])
                expected_links[page_url] = [f"{self.base_url}{link}" for link in links]
        
        return expected_links
    
    def _extract_internal_links(self, content: str) -> list:
        """Extract internal links from HTML content."""
        import re
        
        # Find href attributes that start with /
        links = re.findall(r'href="(/[^"]*)"', content)
        return list(set(links))  # Remove duplicates
    
    def add_slow_endpoint(self, path: str, delay: float = 2.0):
        """Add an endpoint that responds slowly for testing timeouts."""
        original_content = MockDocumentationHandler.SITE_CONTENT.get(path, {})
        
        def slow_handler(self):
            time.sleep(delay)
            return original_content
        
        # This would require modifying the handler class dynamically
        # For now, we'll just note this as a feature that could be added
        pass
    
    def add_error_endpoint(self, path: str, status_code: int = 500):
        """Add an endpoint that returns an error for testing error handling."""
        # Similar to slow_endpoint, this would require dynamic handler modification
        pass


# Context manager for easy testing
class MockDocumentationSite:
    """Context manager for mock documentation site."""
    
    def __init__(self, host='localhost', port=8000):
        self.server = MockDocumentationServer(host, port)
        self.base_url = None
    
    def __enter__(self):
        self.base_url = self.server.start()
        return self.server
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.server.stop()


# Utility functions for testing
def create_test_site_config():
    """Create a test configuration for the mock site."""
    return {
        'base_url': 'http://localhost:8000',
        'expected_pages': 7,  # Number of HTML pages (excluding robots.txt, sitemap.xml)
        'expected_sections': ['getting-started', 'api', 'guides'],
        'expected_code_languages': ['bash', 'javascript', 'python', 'json'],
        'expected_links_per_page': {
            '/': 3,  # Main navigation links
            '/getting-started': 2,  # Links to other pages
            '/api': 2,  # Links to sub-pages
            '/api/authentication': 0,  # No internal links
            '/api/users': 0,  # No internal links
            '/guides': 3,  # Links to guide pages
            '/guides/tutorial': 3,  # Links to other pages
        }
    }


def validate_scraped_content(scraped_pages, expected_config):
    """Validate scraped content against expected configuration."""
    validation_results = {
        'total_pages': len(scraped_pages),
        'pages_with_content': sum(1 for page in scraped_pages if page.content.strip()),
        'pages_with_code_blocks': sum(1 for page in scraped_pages if page.code_blocks),
        'unique_languages': set(),
        'total_links': 0,
        'validation_errors': []
    }
    
    for page in scraped_pages:
        # Count links
        validation_results['total_links'] += len(page.links)
        
        # Collect code languages
        for code_block in page.code_blocks:
            validation_results['unique_languages'].add(code_block.language)
        
        # Validate page has title
        if not page.title or page.title == "Untitled Page":
            validation_results['validation_errors'].append(f"Page {page.url} has no title")
        
        # Validate page has content
        if not page.content.strip():
            validation_results['validation_errors'].append(f"Page {page.url} has no content")
    
    # Convert set to list for JSON serialization
    validation_results['unique_languages'] = list(validation_results['unique_languages'])
    
    return validation_results