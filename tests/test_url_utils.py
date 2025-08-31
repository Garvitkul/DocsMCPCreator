"""Tests for URL utilities."""

import pytest
import responses
from unittest.mock import patch, MagicMock

from doc_mcp_generator.url_utils import (
    URLValidator, RobotsTxtChecker, URLFilter
)


class TestURLValidator:
    """Test URL validation functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = URLValidator()
    
    def test_validate_url_format_valid(self):
        """Test URL format validation with valid URLs."""
        assert self.validator.validate_url_format('https://example.com') is True
        assert self.validator.validate_url_format('http://docs.example.com/path') is True
        assert self.validator.validate_url_format('https://sub.domain.com/path?query=1') is True
    
    def test_validate_url_format_invalid(self):
        """Test URL format validation with invalid URLs."""
        assert self.validator.validate_url_format('invalid-url') is False
        assert self.validator.validate_url_format('ftp://example.com') is False
        assert self.validator.validate_url_format('') is False
        assert self.validator.validate_url_format('example.com') is False
    
    @responses.activate
    def test_check_url_accessibility_success(self):
        """Test URL accessibility check with successful response."""
        responses.add(responses.HEAD, 'https://example.com', status=200)
        
        is_accessible, error = self.validator.check_url_accessibility('https://example.com')
        assert is_accessible is True
        assert error is None
    
    @responses.activate
    def test_check_url_accessibility_method_not_allowed(self):
        """Test URL accessibility check with method not allowed."""
        responses.add(responses.HEAD, 'https://example.com', status=405)
        responses.add(responses.GET, 'https://example.com', status=200)
        
        is_accessible, error = self.validator.check_url_accessibility('https://example.com')
        assert is_accessible is True
        assert error is None
    
    @responses.activate
    def test_check_url_accessibility_not_found(self):
        """Test URL accessibility check with not found response."""
        responses.add(responses.HEAD, 'https://example.com', status=404)
        
        is_accessible, error = self.validator.check_url_accessibility('https://example.com')
        assert is_accessible is False
        assert 'HTTP 404' in error
    
    def test_normalize_url(self):
        """Test URL normalization."""
        # Remove fragment
        assert self.validator.normalize_url('https://example.com/page#section') == 'https://example.com/page'
        
        # Remove tracking parameters
        url_with_tracking = 'https://example.com/page?utm_source=test&param=value&utm_campaign=test'
        normalized = self.validator.normalize_url(url_with_tracking)
        assert 'utm_source' not in normalized
        assert 'utm_campaign' not in normalized
        assert 'param=value' in normalized
    
    def test_is_same_domain(self):
        """Test domain comparison."""
        assert self.validator.is_same_domain('https://example.com/page1', 'https://example.com/page2') is True
        assert self.validator.is_same_domain('https://example.com', 'https://other.com') is False
        assert self.validator.is_same_domain('https://sub.example.com', 'https://example.com') is False


class TestRobotsTxtChecker:
    """Test robots.txt functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.checker = RobotsTxtChecker()
    
    def test_get_robots_txt_url(self):
        """Test robots.txt URL generation."""
        assert self.checker.get_robots_txt_url('https://example.com/page') == 'https://example.com/robots.txt'
        assert self.checker.get_robots_txt_url('http://docs.example.com/path') == 'http://docs.example.com/robots.txt'
    
    @responses.activate
    def test_fetch_robots_txt_success(self):
        """Test successful robots.txt fetching."""
        robots_content = """
User-agent: *
Disallow: /private/
Allow: /public/
Crawl-delay: 1
"""
        responses.add(responses.GET, 'https://example.com/robots.txt', 
                     body=robots_content, status=200)
        
        robot_parser = self.checker.fetch_robots_txt('https://example.com')
        assert robot_parser is not None
    
    @responses.activate
    def test_fetch_robots_txt_not_found(self):
        """Test robots.txt fetching when file doesn't exist."""
        responses.add(responses.GET, 'https://example.com/robots.txt', status=404)
        
        robot_parser = self.checker.fetch_robots_txt('https://example.com')
        assert robot_parser is not None  # Should return empty parser
    
    @responses.activate
    def test_can_fetch_allowed(self):
        """Test can_fetch with allowed URL."""
        robots_content = """
User-agent: *
Disallow: /private/
Allow: /public/
"""
        responses.add(responses.GET, 'https://example.com/robots.txt', 
                     body=robots_content, status=200)
        
        # Mock the RobotFileParser to avoid actual parsing complexity
        with patch('doc_mcp_generator.url_utils.RobotFileParser') as mock_parser_class:
            mock_parser = MagicMock()
            mock_parser.can_fetch.return_value = True
            mock_parser_class.return_value = mock_parser
            
            can_fetch = self.checker.can_fetch('https://example.com/public/page')
            assert can_fetch is True
    
    @responses.activate
    def test_can_fetch_disallowed(self):
        """Test can_fetch with disallowed URL."""
        robots_content = """
User-agent: *
Disallow: /private/
"""
        responses.add(responses.GET, 'https://example.com/robots.txt', 
                     body=robots_content, status=200)
        
        with patch('doc_mcp_generator.url_utils.RobotFileParser') as mock_parser_class:
            mock_parser = MagicMock()
            mock_parser.can_fetch.return_value = False
            mock_parser_class.return_value = mock_parser
            
            can_fetch = self.checker.can_fetch('https://example.com/private/page')
            assert can_fetch is False
    
    @responses.activate
    def test_get_sitemaps(self):
        """Test sitemap extraction from robots.txt."""
        robots_content = """
User-agent: *
Disallow: /private/
Sitemap: https://example.com/sitemap.xml
Sitemap: https://example.com/sitemap2.xml
"""
        responses.add(responses.GET, 'https://example.com/robots.txt', 
                     body=robots_content, status=200)
        
        sitemaps = self.checker.get_sitemaps('https://example.com')
        assert len(sitemaps) == 2
        assert 'https://example.com/sitemap.xml' in sitemaps
        assert 'https://example.com/sitemap2.xml' in sitemaps


class TestURLFilter:
    """Test URL filtering functionality."""
    
    def test_should_crawl_url_default_excludes(self):
        """Test URL filtering with default exclude patterns."""
        filter_obj = URLFilter()
        base_domain = 'https://example.com'
        
        # Should exclude common file types
        assert filter_obj.should_crawl_url('https://example.com/file.pdf', base_domain) is False
        assert filter_obj.should_crawl_url('https://example.com/image.jpg', base_domain) is False
        assert filter_obj.should_crawl_url('https://example.com/style.css', base_domain) is False
        
        # Should exclude URLs with query parameters
        assert filter_obj.should_crawl_url('https://example.com/page?search=test', base_domain) is False
        
        # Should allow regular pages
        assert filter_obj.should_crawl_url('https://example.com/docs/page', base_domain) is True
    
    def test_should_crawl_url_custom_patterns(self):
        """Test URL filtering with custom patterns."""
        filter_obj = URLFilter(
            include_patterns=[r'/docs/', r'/api-reference/'],
            exclude_patterns=[r'/old-docs/']
        )
        base_domain = 'https://example.com'
        
        # Should include URLs matching include patterns
        assert filter_obj.should_crawl_url('https://example.com/docs/page', base_domain) is True
        assert filter_obj.should_crawl_url('https://example.com/api-reference/method', base_domain) is True
        
        # Should exclude URLs not matching include patterns
        assert filter_obj.should_crawl_url('https://example.com/blog/post', base_domain) is False
        
        # Should exclude URLs matching exclude patterns even if they match include
        assert filter_obj.should_crawl_url('https://example.com/docs/old-docs/page', base_domain) is False
    
    def test_should_crawl_url_different_domain(self):
        """Test URL filtering with different domains."""
        filter_obj = URLFilter()
        base_domain = 'https://example.com'
        
        # Should exclude URLs from different domains
        assert filter_obj.should_crawl_url('https://other.com/page', base_domain) is False
        assert filter_obj.should_crawl_url('https://sub.example.com/page', base_domain) is False
    
    def test_filter_urls(self):
        """Test filtering a list of URLs."""
        filter_obj = URLFilter(include_patterns=[r'/docs/'])
        base_domain = 'https://example.com'
        
        urls = [
            'https://example.com/docs/page1',
            'https://example.com/docs/page2',
            'https://example.com/blog/post',
            'https://other.com/docs/page',
            'https://example.com/docs/file.pdf'
        ]
        
        filtered = filter_obj.filter_urls(urls, base_domain)
        
        # Should include docs pages from same domain, exclude others
        assert 'https://example.com/docs/page1' in filtered
        assert 'https://example.com/docs/page2' in filtered
        assert 'https://example.com/blog/post' not in filtered
        assert 'https://other.com/docs/page' not in filtered
        assert 'https://example.com/docs/file.pdf' not in filtered  # PDF excluded by default