"""Tests for crawling and link discovery functionality."""

import pytest
import responses
from unittest.mock import patch, MagicMock
from collections import deque

from doc_mcp_generator.scraper import DocumentationScraper, LinkDiscoverer
from doc_mcp_generator.models import ScrapingConfig, ScrapedPage, CodeBlock
from datetime import datetime


class TestDocumentationScraper:
    """Test DocumentationScraper crawling functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = ScrapingConfig(
            url='https://example.com',
            max_depth=2,
            rate_limit=10.0  # Fast for testing
        )
        self.scraper = DocumentationScraper(self.config)
    
    def create_test_page(self, url: str, title: str, links: list = None) -> str:
        """Create test HTML page with links."""
        links = links or []
        link_html = ''.join(f'<a href="{link}">Link to {link}</a>' for link in links)
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head><title>{title}</title></head>
        <body>
            <main>
                <h1>{title}</h1>
                <p>Content for {title}</p>
                {link_html}
            </main>
        </body>
        </html>
        """
    
    @responses.activate
    def test_crawl_site_single_page(self):
        """Test crawling a single page."""
        html_content = self.create_test_page('https://example.com', 'Home Page')
        
        responses.add(responses.HEAD, 'https://example.com', status=200)
        responses.add(responses.GET, 'https://example.com/robots.txt', status=404)
        responses.add(responses.GET, 'https://example.com', body=html_content, status=200)
        
        pages = self.scraper.crawl_site('https://example.com')
        
        assert len(pages) == 1
        assert pages[0].title == 'Home Page'
        assert pages[0].url == 'https://example.com'
    
    @responses.activate
    def test_crawl_site_multiple_pages(self):
        """Test crawling multiple linked pages."""
        # Set up pages with links
        home_html = self.create_test_page(
            'https://example.com', 
            'Home Page', 
            ['https://example.com/page1', 'https://example.com/page2']
        )
        page1_html = self.create_test_page('https://example.com/page1', 'Page 1')
        page2_html = self.create_test_page('https://example.com/page2', 'Page 2')
        
        # Mock responses
        responses.add(responses.HEAD, 'https://example.com', status=200)
        responses.add(responses.GET, 'https://example.com/robots.txt', status=404)
        responses.add(responses.GET, 'https://example.com', body=home_html, status=200)
        responses.add(responses.GET, 'https://example.com/page1', body=page1_html, status=200)
        responses.add(responses.GET, 'https://example.com/page2', body=page2_html, status=200)
        
        pages = self.scraper.crawl_site('https://example.com')
        
        assert len(pages) == 3
        page_titles = [page.title for page in pages]
        assert 'Home Page' in page_titles
        assert 'Page 1' in page_titles
        assert 'Page 2' in page_titles
    
    @responses.activate
    def test_crawl_site_max_depth_limit(self):
        """Test that crawling respects max depth limit."""
        # Create a chain of pages deeper than max_depth
        home_html = self.create_test_page('https://example.com', 'Home', ['https://example.com/level1'])
        level1_html = self.create_test_page('https://example.com/level1', 'Level 1', ['https://example.com/level2'])
        level2_html = self.create_test_page('https://example.com/level2', 'Level 2', ['https://example.com/level3'])
        level3_html = self.create_test_page('https://example.com/level3', 'Level 3')
        
        responses.add(responses.HEAD, 'https://example.com', status=200)
        responses.add(responses.GET, 'https://example.com/robots.txt', status=404)
        responses.add(responses.GET, 'https://example.com', body=home_html, status=200)
        responses.add(responses.GET, 'https://example.com/level1', body=level1_html, status=200)
        responses.add(responses.GET, 'https://example.com/level2', body=level2_html, status=200)
        responses.add(responses.GET, 'https://example.com/level3', body=level3_html, status=200)
        
        pages = self.scraper.crawl_site('https://example.com')
        
        # Should only crawl up to max_depth (2), so Home + Level1 + Level2 = 3 pages
        assert len(pages) == 3
        page_titles = [page.title for page in pages]
        assert 'Home' in page_titles
        assert 'Level 1' in page_titles
        assert 'Level 2' in page_titles
        assert 'Level 3' not in page_titles  # Should be excluded due to depth limit
    
    @responses.activate
    def test_crawl_site_failed_page(self):
        """Test handling of failed page requests."""
        home_html = self.create_test_page(
            'https://example.com', 
            'Home', 
            ['https://example.com/good', 'https://example.com/bad']
        )
        good_html = self.create_test_page('https://example.com/good', 'Good Page')
        
        responses.add(responses.HEAD, 'https://example.com', status=200)
        responses.add(responses.GET, 'https://example.com/robots.txt', status=404)
        responses.add(responses.GET, 'https://example.com', body=home_html, status=200)
        responses.add(responses.GET, 'https://example.com/good', body=good_html, status=200)
        responses.add(responses.GET, 'https://example.com/bad', status=404)
        
        pages = self.scraper.crawl_site('https://example.com')
        
        assert len(pages) == 2  # Home and Good page only
        stats = self.scraper.get_crawl_statistics()
        assert stats['total_pages_failed'] == 1
        assert 'https://example.com/bad' in stats['failed_urls']
    
    def test_rate_limiting(self):
        """Test rate limiting functionality."""
        import time
        
        # Set a slow rate limit
        config = ScrapingConfig(url='https://example.com', rate_limit=2.0)  # 2 requests per second
        scraper = DocumentationScraper(config)
        
        start_time = time.time()
        
        # Simulate multiple rate limit applications
        scraper._apply_rate_limit()
        scraper._apply_rate_limit()
        
        elapsed = time.time() - start_time
        
        # Should take at least 0.5 seconds (1/rate_limit) for the second call
        assert elapsed >= 0.4  # Allow some tolerance
    
    def test_get_crawl_statistics(self):
        """Test crawl statistics generation."""
        # Add some test data
        self.scraper.scraped_pages = [MagicMock(), MagicMock()]
        self.scraper.failed_urls = {'https://example.com/failed'}
        self.scraper.visited_urls = {'https://example.com/page1', 'https://example.com/page2'}
        
        stats = self.scraper.get_crawl_statistics()
        
        assert stats['total_pages_scraped'] == 2
        assert stats['total_pages_failed'] == 1
        assert stats['total_urls_visited'] == 2
        assert stats['success_rate'] == 2/3  # 2 successful out of 3 total attempts
        assert 'https://example.com/failed' in stats['failed_urls']


class TestLinkDiscoverer:
    """Test LinkDiscoverer functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = ScrapingConfig(url='https://example.com')
        self.link_discoverer = LinkDiscoverer(self.config)
    
    def create_scraped_page(self, url: str, links: list = None) -> ScrapedPage:
        """Create a test ScrapedPage object."""
        return ScrapedPage(
            url=url,
            title='Test Page',
            content='Test content',
            headers=['Header 1'],
            code_blocks=[],
            links=links or [],
            metadata={},
            timestamp=datetime.now()
        )
    
    def test_discover_links_from_page(self):
        """Test link discovery from a scraped page."""
        scraped_page = self.create_scraped_page(
            'https://example.com/page1',
            ['https://example.com/page2', 'https://example.com/page3']
        )
        
        with patch.object(self.link_discoverer, 'validate_and_filter_urls') as mock_validate:
            mock_validate.return_value = ['https://example.com/page2']
            
            links = self.link_discoverer.discover_links_from_page(scraped_page, 'https://example.com')
            
            assert 'https://example.com/page2' in links
            mock_validate.assert_called_once()
    
    def test_discover_links_from_html(self):
        """Test link discovery from HTML content."""
        html_content = """
        <html>
        <body>
            <nav>
                <a href="/docs/guide">Guide</a>
                <a href="/docs/api">API</a>
            </nav>
            <main>
                <a href="/docs/tutorial">Tutorial</a>
                <a href="https://external.com/page">External</a>
            </main>
        </body>
        </html>
        """
        
        links = self.link_discoverer.discover_links(html_content, 'https://example.com')
        
        # Should include internal links only
        assert any('example.com/docs/guide' in link for link in links)
        assert any('example.com/docs/api' in link for link in links)
        assert any('example.com/docs/tutorial' in link for link in links)
        
        # Should exclude external links
        assert not any('external.com' in link for link in links)
    
    def test_discover_links_from_content_text(self):
        """Test link discovery from text content."""
        content = """
        Check out our API documentation at /api/reference
        Also see https://example.com/guides/getting-started
        External link: https://other.com/page should be ignored
        """
        
        links = self.link_discoverer._discover_links_from_content(content, 'https://example.com')
        
        # Should find internal links
        assert any('example.com/api/reference' in link for link in links)
        assert any('example.com/guides/getting-started' in link for link in links)
        
        # Should exclude external links
        assert not any('other.com' in link for link in links)
    
    def test_find_documentation_links(self):
        """Test finding documentation-specific links."""
        from bs4 import BeautifulSoup
        
        html = """
        <html>
        <body>
            <nav class="navigation">
                <a href="/docs/overview">Overview</a>
            </nav>
            <div class="toc">
                <a href="/docs/section1">Section 1</a>
            </div>
            <div class="pagination">
                <a href="/docs/prev" rel="prev">Previous</a>
                <a href="/docs/next" rel="next">Next</a>
            </div>
            <div class="breadcrumb">
                <a href="/docs">Docs</a>
                <a href="/docs/category">Category</a>
            </div>
        </body>
        </html>
        """
        
        soup = BeautifulSoup(html, 'html.parser')
        links = self.link_discoverer._find_documentation_links(soup, 'https://example.com')
        
        # Should find all documentation-specific links
        assert any('example.com/docs/overview' in link for link in links)
        assert any('example.com/docs/section1' in link for link in links)
        assert any('example.com/docs/prev' in link for link in links)
        assert any('example.com/docs/next' in link for link in links)
        assert any('example.com/docs' in link for link in links)
        assert any('example.com/docs/category' in link for link in links)
    
    def test_prioritize_urls(self):
        """Test URL prioritization for crawling."""
        urls = [
            'https://example.com/blog/post',
            'https://example.com/docs/getting-started',
            'https://example.com/api/reference',
            'https://example.com/docs/guide/advanced/deep/nested',
            'https://example.com/docs/overview',
            'https://example.com/random/page'
        ]
        
        prioritized = self.link_discoverer.prioritize_urls(urls, 'https://example.com')
        
        # Getting started should be high priority
        assert prioritized.index('https://example.com/docs/getting-started') < 3
        
        # Docs pages should generally be higher than non-docs
        docs_indices = [i for i, url in enumerate(prioritized) if '/docs/' in url]
        non_docs_indices = [i for i, url in enumerate(prioritized) if '/docs/' not in url]
        
        # Most docs pages should come before most non-docs pages
        assert min(docs_indices) < max(non_docs_indices)
    
    def test_validate_and_filter_urls_integration(self):
        """Test URL validation and filtering integration."""
        urls = [
            'https://example.com/docs/page1',
            'https://example.com/docs/page2.pdf',  # Should be filtered out
            'https://other.com/docs/page',         # Different domain
            'https://example.com/admin/panel'      # Should be filtered if admin in exclude
        ]
        
        # Configure with exclude patterns
        config = ScrapingConfig(url='https://example.com', exclude_patterns=['admin'])
        link_discoverer = LinkDiscoverer(config)
        
        with patch.object(link_discoverer.robots_checker, 'can_fetch', return_value=True):
            filtered = link_discoverer.validate_and_filter_urls(urls, 'https://example.com')
        
        # Should include valid docs page
        assert 'https://example.com/docs/page1' in filtered
        
        # Should exclude PDF, different domain, and admin
        assert not any('.pdf' in url for url in filtered)
        assert not any('other.com' in url for url in filtered)
        assert not any('admin' in url for url in filtered)