"""Tests for page content extraction."""

import pytest
import responses
from bs4 import BeautifulSoup
from datetime import datetime

from doc_mcp_generator.scraper import PageExtractor
from doc_mcp_generator.models import ScrapingConfig, CodeBlock


class TestPageExtractor:
    """Test page content extraction functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = ScrapingConfig(url='https://example.com')
        self.extractor = PageExtractor(self.config)
    
    def create_test_html(self, title="Test Page", content="Test content", 
                        headers=None, code_blocks=None, links=None):
        """Create test HTML content."""
        headers = headers or []
        code_blocks = code_blocks or []
        links = links or []
        
        html = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <title>{title}</title>
            <meta name="description" content="Test page description">
            <meta property="og:title" content="{title}">
        </head>
        <body>
            <nav class="navigation">
                <a href="/nav1">Nav 1</a>
                <a href="/nav2">Nav 2</a>
            </nav>
            
            <main class="main-content">
                <h1>{title}</h1>
                {content}
                
                {''.join(f'<h{i+2}>{header}</h{i+2}>' for i, header in enumerate(headers))}
                
                {''.join(f'<pre><code class="language-{cb["lang"]}">{cb["code"]}</code></pre>' 
                         for cb in code_blocks)}
                
                {''.join(f'<a href="{link["url"]}">{link["text"]}</a>' for link in links)}
            </main>
            
            <footer class="footer">
                <p>Footer content</p>
            </footer>
            
            <script type="application/ld+json">
            {{
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": "{title}"
            }}
            </script>
        </body>
        </html>
        """
        return html
    
    @responses.activate
    def test_extract_page_content_success(self):
        """Test successful page content extraction."""
        html_content = self.create_test_html(
            title="Documentation Page",
            content="<p>This is the main documentation content.</p>",
            headers=["Section 1", "Section 2"],
            code_blocks=[{"lang": "python", "code": "print('hello')"}],
            links=[{"url": "https://example.com/page2", "text": "Related Page"}]
        )
        
        responses.add(
            responses.GET,
            'https://example.com/test-page',
            body=html_content,
            status=200,
            content_type='text/html'
        )
        
        result = self.extractor.extract_page_content('https://example.com/test-page')
        
        assert result is not None
        assert result.title == "Documentation Page"
        assert "main documentation content" in result.content
        assert "Footer content" not in result.content  # Should be removed
        assert "Nav 1" not in result.content  # Navigation should be removed
        assert len(result.headers) >= 3  # h1 + 2 additional headers
        assert len(result.code_blocks) == 1
        assert result.code_blocks[0].language == "python"
        assert result.code_blocks[0].content == "print('hello')"
        assert len(result.links) > 0
        assert isinstance(result.timestamp, datetime)
    
    @responses.activate
    def test_extract_page_content_http_error(self):
        """Test page extraction with HTTP error."""
        responses.add(
            responses.GET,
            'https://example.com/not-found',
            status=404
        )
        
        result = self.extractor.extract_page_content('https://example.com/not-found')
        assert result is None
    
    def test_extract_title_various_sources(self):
        """Test title extraction from various sources."""
        # Test h1 title
        html = '<html><body><h1>H1 Title</h1><title>HTML Title</title></body></html>'
        soup = BeautifulSoup(html, 'html.parser')
        title = self.extractor._extract_title(soup)
        assert title == "H1 Title"
        
        # Test fallback to HTML title
        html = '<html><head><title>HTML Title</title></head><body></body></html>'
        soup = BeautifulSoup(html, 'html.parser')
        title = self.extractor._extract_title(soup)
        assert title == "HTML Title"
        
        # Test fallback to default
        html = '<html><body></body></html>'
        soup = BeautifulSoup(html, 'html.parser')
        title = self.extractor._extract_title(soup)
        assert title == "Untitled Page"
    
    def test_remove_unwanted_elements(self):
        """Test removal of unwanted elements."""
        html = """
        <html>
        <body>
            <nav>Navigation</nav>
            <main>Main content</main>
            <footer>Footer</footer>
            <script>alert('test');</script>
            <style>body { color: red; }</style>
        </body>
        </html>
        """
        soup = BeautifulSoup(html, 'html.parser')
        self.extractor._remove_unwanted_elements(soup)
        
        # Check that unwanted elements are removed
        assert soup.find('nav') is None
        assert soup.find('footer') is None
        assert soup.find('script') is None
        assert soup.find('style') is None
        
        # Check that main content remains
        assert soup.find('main') is not None
    
    def test_find_main_content_area(self):
        """Test finding main content area."""
        # Test with main tag
        html = '<html><body><main>Main content</main><div>Other content</div></body></html>'
        soup = BeautifulSoup(html, 'html.parser')
        main_content = self.extractor._find_main_content_area(soup)
        assert main_content.name == 'main'
        
        # Test with role="main"
        html = '<html><body><div role="main">Main content</div><div>Other content</div></body></html>'
        soup = BeautifulSoup(html, 'html.parser')
        main_content = self.extractor._find_main_content_area(soup)
        assert main_content.get('role') == 'main'
        
        # Test with class-based selector
        html = '<html><body><div class="main-content">Main content</div><div>Other content</div></body></html>'
        soup = BeautifulSoup(html, 'html.parser')
        main_content = self.extractor._find_main_content_area(soup)
        assert 'main-content' in main_content.get('class', [])
    
    def test_clean_text(self):
        """Test text cleaning functionality."""
        # Test excessive whitespace removal
        text = "Line 1\n\n\n\nLine 2\n   \n   \nLine 3"
        cleaned = self.extractor._clean_text(text)
        assert cleaned == "Line 1\n\nLine 2\n\nLine 3"
        
        # Test noise pattern removal
        text = "Skip to main content\nActual content\nEdit this page"
        cleaned = self.extractor._clean_text(text)
        assert "Skip to main content" not in cleaned
        assert "Edit this page" not in cleaned
        assert "Actual content" in cleaned
    
    def test_extract_headers(self):
        """Test header extraction."""
        html = """
        <html>
        <body>
            <h1>Main Title</h1>
            <h2>Section 1</h2>
            <h3>Subsection 1.1</h3>
            <h2>Section 2</h2>
            <h4>Deep Section</h4>
        </body>
        </html>
        """
        soup = BeautifulSoup(html, 'html.parser')
        headers = self.extractor._extract_headers(soup)
        
        assert len(headers) == 5
        assert "Main Title" in headers
        assert "Section 1" in headers
        assert "Subsection 1.1" in headers
        assert "Section 2" in headers
        assert "Deep Section" in headers
    
    def test_extract_code_blocks(self):
        """Test code block extraction."""
        html = """
        <html>
        <body>
            <pre><code class="language-python">print('hello')</code></pre>
            <pre><code class="lang-javascript">console.log('world');</code></pre>
            <div class="highlight"><code>plain code</code></div>
        </body>
        </html>
        """
        soup = BeautifulSoup(html, 'html.parser')
        code_blocks = self.extractor._extract_code_blocks(soup)
        
        assert len(code_blocks) >= 2  # At least the first two should be detected
        
        # Check Python code block
        python_block = next((cb for cb in code_blocks if cb.language == 'python'), None)
        assert python_block is not None
        assert "print('hello')" in python_block.content
        
        # Check JavaScript code block
        js_block = next((cb for cb in code_blocks if cb.language == 'javascript'), None)
        assert js_block is not None
        assert "console.log('world');" in js_block.content
    
    def test_detect_code_language(self):
        """Test code language detection."""
        # Test language- prefix
        element = BeautifulSoup('<code class="language-python"></code>', 'html.parser').find('code')
        language = self.extractor._detect_code_language(element)
        assert language == 'python'
        
        # Test lang- prefix
        element = BeautifulSoup('<code class="lang-javascript"></code>', 'html.parser').find('code')
        language = self.extractor._detect_code_language(element)
        assert language == 'javascript'
        
        # Test direct language name
        element = BeautifulSoup('<code class="python"></code>', 'html.parser').find('code')
        language = self.extractor._detect_code_language(element)
        assert language == 'python'
        
        # Test data attribute
        element = BeautifulSoup('<code data-lang="go"></code>', 'html.parser').find('code')
        language = self.extractor._detect_code_language(element)
        assert language == 'go'
        
        # Test fallback
        element = BeautifulSoup('<code></code>', 'html.parser').find('code')
        language = self.extractor._detect_code_language(element)
        assert language == 'text'
    
    def test_extract_links(self):
        """Test link extraction."""
        html = """
        <html>
        <body>
            <a href="/page1">Internal Page 1</a>
            <a href="https://example.com/page2">Internal Page 2</a>
            <a href="https://other.com/page">External Page</a>
            <a href="#section">Fragment Link</a>
            <a href="mailto:test@example.com">Email Link</a>
        </body>
        </html>
        """
        soup = BeautifulSoup(html, 'html.parser')
        links = self.extractor._extract_links(soup, 'https://example.com/current')
        
        # Should include internal links only
        assert any('example.com/page1' in link for link in links)
        assert any('example.com/page2' in link for link in links)
        
        # Should exclude external links
        assert not any('other.com' in link for link in links)
    
    def test_extract_metadata(self):
        """Test metadata extraction."""
        html = """
        <html lang="en">
        <head>
            <meta name="description" content="Test description">
            <meta property="og:title" content="OG Title">
            <script type="application/ld+json">
            {"@context": "https://schema.org", "@type": "WebPage", "name": "Test"}
            </script>
        </head>
        <body></body>
        </html>
        """
        
        # Mock response object
        class MockResponse:
            status_code = 200
            headers = {'content-type': 'text/html; charset=utf-8'}
            content = html.encode('utf-8')
        
        soup = BeautifulSoup(html, 'html.parser')
        metadata = self.extractor._extract_metadata(soup, MockResponse())
        
        assert metadata['status_code'] == 200
        assert metadata['content_type'] == 'text/html; charset=utf-8'
        assert metadata['lang'] == 'en'
        assert 'description' in metadata['meta_tags']
        assert metadata['meta_tags']['description'] == 'Test description'
        assert 'og:title' in metadata['meta_tags']
        assert len(metadata['structured_data']) == 1
        assert metadata['structured_data'][0]['@type'] == 'WebPage'