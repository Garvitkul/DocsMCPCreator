"""Tests for scraper URL validation functionality."""

import pytest
import responses
from unittest.mock import patch, MagicMock

from doc_mcp_generator.scraper import DocumentationScraper, LinkDiscoverer
from doc_mcp_generator.models import ScrapingConfig


class TestDocumentationScraperValidation:
    """Test DocumentationScraper URL validation."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = ScrapingConfig(url='https://example.com')
        self.scraper = DocumentationScraper(self.config)
    
    @responses.activate
    def test_validate_start_url_success(self):
        """Test successful start URL validation."""
        responses.add(responses.HEAD, 'https://example.com', status=200)
        responses.add(responses.GET, 'https://example.com/robots.txt', status=404)
        
        is_valid, error = self.scraper.validate_start_url('https://example.com')
        assert is_valid is True
        assert error is None
    
    def test_validate_start_url_invalid_format(self):
        """Test start URL validation with invalid format."""
        is_valid, error = self.scraper.validate_start_url('invalid-url')
        assert is_valid is False
        assert 'Invalid URL format' in error
    
    @responses.activate
    def test_validate_start_url_robots_disallowed(self):
        """Test start URL validation when robots.txt disallows."""
        responses.add(responses.HEAD, 'https://example.com', status=200)
        
        # Mock robots.txt checker to return False
        with patch.object(self.scraper.robots_checker, 'can_fetch', return_value=False):
            is_valid, error = self.scraper.validate_start_url('https://example.com')
            assert is_valid is False
            assert 'disallowed by robots.txt' in error
    
    @responses.activate
    def test_validate_start_url_robots_ignored(self):
        """Test start URL validation when robots.txt is ignored."""
        config = ScrapingConfig(url='https://example.com', respect_robots_txt=False)
        scraper = DocumentationScraper(config)
        
        responses.add(responses.HEAD, 'https://example.com', status=200)
        
        # Even if robots.txt would disallow, should succeed when ignored
        with patch.object(scraper.robots_checker, 'can_fetch', return_value=False):
            is_valid, error = scraper.validate_start_url('https://example.com')
            assert is_valid is True
            assert error is None


class TestLinkDiscovererValidation:
    """Test LinkDiscoverer URL validation and filtering."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = ScrapingConfig(
            url='https://example.com',
            exclude_patterns=['admin', 'private'],
            include_patterns=['docs', 'api']
        )
        self.link_discoverer = LinkDiscoverer(self.config)
    
    def test_respect_robots_txt_enabled(self):
        """Test robots.txt checking when enabled."""
        with patch.object(self.link_discoverer.robots_checker, 'can_fetch', return_value=True):
            assert self.link_discoverer.respect_robots_txt('https://example.com/page') is True
        
        with patch.object(self.link_discoverer.robots_checker, 'can_fetch', return_value=False):
            assert self.link_discoverer.respect_robots_txt('https://example.com/page') is False
    
    def test_respect_robots_txt_disabled(self):
        """Test robots.txt checking when disabled."""
        config = ScrapingConfig(url='https://example.com', respect_robots_txt=False)
        link_discoverer = LinkDiscoverer(config)
        
        # Should always return True when robots.txt is disabled
        with patch.object(link_discoverer.robots_checker, 'can_fetch', return_value=False):
            assert link_discoverer.respect_robots_txt('https://example.com/page') is True
    
    def test_validate_and_filter_urls(self):
        """Test URL validation and filtering."""
        urls = [
            'https://example.com/docs/page1',
            'https://example.com/docs/page2',
            'https://example.com/admin/panel',
            'https://example.com/api/endpoint',
            'https://other.com/docs/page',
            'https://example.com/docs/file.pdf'
        ]
        
        # Mock robots.txt checker to allow all URLs
        with patch.object(self.link_discoverer.robots_checker, 'can_fetch', return_value=True):
            filtered_urls = self.link_discoverer.validate_and_filter_urls(
                urls, 'https://example.com'
            )
        
        # Should include docs and api pages from same domain
        assert 'https://example.com/docs/page1' in filtered_urls
        assert 'https://example.com/docs/page2' in filtered_urls
        assert 'https://example.com/api/endpoint' in filtered_urls
        
        # Should exclude admin (matches exclude pattern)
        assert 'https://example.com/admin/panel' not in filtered_urls
        
        # Should exclude different domain
        assert 'https://other.com/docs/page' not in filtered_urls
        
        # Should exclude PDF (default exclude pattern)
        assert 'https://example.com/docs/file.pdf' not in filtered_urls
    
    def test_validate_and_filter_urls_robots_blocked(self):
        """Test URL filtering when robots.txt blocks some URLs."""
        urls = [
            'https://example.com/docs/page1',
            'https://example.com/docs/page2',
            'https://example.com/api/endpoint'
        ]
        
        # Mock robots.txt checker to block page2
        def mock_can_fetch(url):
            return 'page2' not in url
        
        with patch.object(self.link_discoverer.robots_checker, 'can_fetch', side_effect=mock_can_fetch):
            filtered_urls = self.link_discoverer.validate_and_filter_urls(
                urls, 'https://example.com'
            )
        
        assert 'https://example.com/docs/page1' in filtered_urls
        assert 'https://example.com/docs/page2' not in filtered_urls  # Blocked by robots.txt
        assert 'https://example.com/api/endpoint' in filtered_urls