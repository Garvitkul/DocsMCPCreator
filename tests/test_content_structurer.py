"""Tests for content structuring functionality."""

import pytest
from datetime import datetime
from urllib.parse import urlparse

from doc_mcp_generator.processor import ContentProcessor, ContentStructurer
from doc_mcp_generator.models import ScrapedPage, CodeBlock


class TestContentStructurer:
    """Test ContentStructurer functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.structurer = ContentStructurer()
    
    def create_test_page(self, url: str, title: str, headers: list = None, 
                        content: str = "Test content") -> ScrapedPage:
        """Create a test ScrapedPage."""
        return ScrapedPage(
            url=url,
            title=title,
            content=content,
            headers=headers or [],
            code_blocks=[],
            links=[],
            metadata={},
            timestamp=datetime.now()
        )
    
    def test_analyze_url_patterns(self):
        """Test URL pattern analysis."""
        pages = [
            self.create_test_page('https://example.com/docs/guide/getting-started', 'Getting Started'),
            self.create_test_page('https://example.com/docs/guide/tutorial', 'Tutorial'),
            self.create_test_page('https://example.com/docs/api/reference', 'API Reference'),
            self.create_test_page('https://example.com/docs/api/examples', 'API Examples'),
        ]
        
        url_structure = self.structurer._analyze_url_patterns(pages)
        
        # Should identify hierarchical structure
        assert 'root' in url_structure
        assert 'docs' in url_structure['root']
        assert 'docs' in url_structure
        assert 'guide' in url_structure['docs']
        assert 'api' in url_structure['docs']
        assert 'getting-started' in url_structure['docs/guide']
        assert 'tutorial' in url_structure['docs/guide']
    
    def test_extract_content_sections(self):
        """Test content section extraction."""
        pages = [
            self.create_test_page(
                'https://example.com/getting-started', 
                'Getting Started Guide',
                headers=['Installation', 'Quick Start', 'First Steps']
            ),
            self.create_test_page(
                'https://example.com/api-reference', 
                'API Reference',
                headers=['Authentication', 'Endpoints', 'Examples']
            ),
            self.create_test_page(
                'https://example.com/troubleshooting', 
                'Troubleshooting',
                headers=['Common Issues', 'FAQ', 'Support']
            ),
        ]
        
        sections = self.structurer._extract_content_sections(pages)
        
        # Should extract common documentation sections
        assert any('getting started' in section or 'getting-started' in section for section in sections)
        assert any('api' in section for section in sections)
        assert any('troubleshooting' in section for section in sections)
    
    def test_build_section_tree(self):
        """Test section tree building."""
        url_structure = {
            'root': ['docs'],
            'docs': ['guide', 'api', 'reference'],
            'docs/guide': ['getting-started', 'tutorial'],
            'docs/api': ['authentication', 'endpoints']
        }
        
        content_sections = {'getting started', 'api reference', 'troubleshooting'}
        
        section_tree = self.structurer._build_section_tree(url_structure, content_sections)
        
        # Should include URL structure
        assert 'docs' in section_tree['root']
        assert 'guide' in section_tree['docs']
        assert 'api' in section_tree['docs']
        
        # Should include content sections
        assert 'getting-started' in section_tree
        assert 'api-reference' in section_tree
        assert 'troubleshooting' in section_tree
    
    def test_determine_root_sections(self):
        """Test root section determination."""
        section_tree = {
            'root': ['docs', 'blog'],
            'docs': ['guide', 'api'],
            'guide': ['getting-started', 'tutorial'],
            'api': ['reference', 'examples'],
            'blog': ['posts', 'archive']
        }
        
        root_sections = self.structurer._determine_root_sections(section_tree)
        
        # Should identify top-level sections that aren't children
        assert 'docs' in root_sections
        assert 'blog' in root_sections
        
        # Should not include child sections
        assert 'guide' not in root_sections
        assert 'api' not in root_sections
        assert 'getting-started' not in root_sections
    
    def test_map_pages_to_sections(self):
        """Test page to section mapping."""
        pages = [
            self.create_test_page(
                'https://example.com/docs/guide/getting-started', 
                'Getting Started',
                headers=['Installation', 'Setup']
            ),
            self.create_test_page(
                'https://example.com/docs/api/reference', 
                'API Reference',
                headers=['Authentication', 'Endpoints']
            ),
        ]
        
        section_tree = {
            'docs': ['guide', 'api'],
            'guide': ['getting-started', 'tutorial'],
            'api': ['reference', 'examples']
        }
        
        page_sections = self.structurer._map_pages_to_sections(pages, section_tree)
        
        # Should map pages to appropriate sections
        getting_started_sections = page_sections['https://example.com/docs/guide/getting-started']
        assert 'docs' in getting_started_sections or 'guide' in getting_started_sections
        
        api_sections = page_sections['https://example.com/docs/api/reference']
        assert 'docs' in api_sections or 'api' in api_sections
    
    def test_create_content_hierarchy_integration(self):
        """Test complete content hierarchy creation."""
        pages = [
            self.create_test_page(
                'https://example.com/docs/getting-started', 
                'Getting Started',
                headers=['Installation', 'Quick Start'],
                content='Learn how to get started with our API'
            ),
            self.create_test_page(
                'https://example.com/docs/guide/tutorial', 
                'Tutorial',
                headers=['Step 1', 'Step 2'],
                content='Follow this tutorial to build your first app'
            ),
            self.create_test_page(
                'https://example.com/docs/api/reference', 
                'API Reference',
                headers=['Authentication', 'Endpoints'],
                content='Complete API reference documentation'
            ),
        ]
        
        hierarchy = self.structurer.create_content_hierarchy(pages)
        
        # Should have root sections
        assert len(hierarchy.root_sections) > 0
        
        # Should have section tree
        assert len(hierarchy.section_tree) > 0
        
        # Should map all pages to sections
        assert len(hierarchy.page_sections) == len(pages)
        
        # Verify structure makes sense
        for page in pages:
            assert page.url in hierarchy.page_sections
            page_sections = hierarchy.page_sections[page.url]
            assert isinstance(page_sections, list)


class TestContentProcessor:
    """Test ContentProcessor functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = ContentProcessor()
    
    def create_test_page(self, url: str, title: str, headers: list = None, 
                        content: str = "Test content") -> ScrapedPage:
        """Create a test ScrapedPage."""
        return ScrapedPage(
            url=url,
            title=title,
            content=content,
            headers=headers or [],
            code_blocks=[],
            links=[f"{url}/related1", f"{url}/related2"],
            metadata={'test': 'data'},
            timestamp=datetime.now()
        )
    
    def test_extract_keywords(self):
        """Test keyword extraction."""
        content = "This is a test document about API authentication and authorization. " \
                 "The API provides secure access to user data and supports OAuth2 protocol."
        headers = ["Authentication", "Authorization", "OAuth2"]
        
        keywords = self.processor._extract_keywords(content, headers)
        
        # Should extract relevant keywords
        assert 'api' in keywords
        assert 'authentication' in keywords
        assert 'authorization' in keywords
        assert 'oauth2' in keywords
        
        # Should not include stop words
        assert 'the' not in keywords
        assert 'and' not in keywords
        assert 'this' not in keywords
    
    def test_process_single_page(self):
        """Test single page processing."""
        from doc_mcp_generator.models import ContentHierarchy
        
        page = self.create_test_page(
            'https://example.com/docs/api/auth',
            'Authentication Guide',
            headers=['Overview', 'API Keys', 'OAuth2'],
            content='Learn about API authentication methods including OAuth2 and API keys'
        )
        
        # Create a simple hierarchy for testing
        hierarchy = ContentHierarchy(
            root_sections=['docs'],
            section_tree={'docs': ['api'], 'api': ['auth']},
            page_sections={'https://example.com/docs/api/auth': ['docs', 'api']}
        )
        
        processed_page = self.processor._process_single_page(page, hierarchy)
        
        assert processed_page is not None
        assert processed_page.url == page.url
        assert processed_page.title == page.title
        assert processed_page.content == page.content
        assert len(processed_page.keywords) > 0
        assert 'api' in processed_page.keywords
        assert 'authentication' in processed_page.keywords
        assert len(processed_page.sections) > 0
        assert len(processed_page.cross_references) > 0
    
    def test_determine_page_sections(self):
        """Test page section determination."""
        from doc_mcp_generator.models import ContentHierarchy
        
        page = self.create_test_page(
            'https://example.com/docs/api/reference',
            'API Reference',
            content='This page contains API reference documentation'
        )
        
        hierarchy = ContentHierarchy(
            root_sections=['docs'],
            section_tree={'docs': ['api'], 'api': ['reference']},
            page_sections={}
        )
        
        sections = self.processor._determine_page_sections(page, hierarchy)
        
        # Should identify sections based on URL path
        assert len(sections) > 0
    
    def test_calculate_content_hash(self):
        """Test content hash calculation."""
        from doc_mcp_generator.models import ProcessedPage
        
        pages = [
            ProcessedPage(
                url='https://example.com/page1',
                title='Page 1',
                content='Content 1',
                sections=[],
                keywords=[],
                code_blocks=[],
                cross_references=[],
                metadata={}
            ),
            ProcessedPage(
                url='https://example.com/page2',
                title='Page 2',
                content='Content 2',
                sections=[],
                keywords=[],
                code_blocks=[],
                cross_references=[],
                metadata={}
            )
        ]
        
        hash1 = self.processor._calculate_content_hash(pages)
        
        # Modify content and recalculate
        pages[0].content = 'Modified content 1'
        hash2 = self.processor._calculate_content_hash(pages)
        
        # Hashes should be different
        assert hash1 != hash2
        assert len(hash1) == 32  # MD5 hash length
        assert len(hash2) == 32
    
    def test_create_content_metadata(self):
        """Test content metadata creation."""
        raw_pages = [
            self.create_test_page('https://example.com/page1', 'Page 1'),
            self.create_test_page('https://example.com/page2', 'Page 2'),
        ]
        
        from doc_mcp_generator.models import ProcessedPage
        processed_pages = [
            ProcessedPage(
                url=page.url,
                title=page.title,
                content=page.content,
                sections=['docs'],
                keywords=['test'],
                code_blocks=[],
                cross_references=[],
                metadata={}
            ) for page in raw_pages
        ]
        
        metadata = self.processor._create_content_metadata(raw_pages, processed_pages)
        
        assert metadata.total_pages == 2
        assert metadata.total_sections == 1  # Only 'docs' section
        assert metadata.source_url == 'https://example.com'
        assert metadata.content_hash is not None
        assert len(metadata.content_hash) == 32