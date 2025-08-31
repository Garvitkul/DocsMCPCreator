"""Tests for search indexing functionality."""

import pytest
from datetime import datetime

from doc_mcp_generator.processor import SearchIndexer
from doc_mcp_generator.models import (
    ProcessedPage, ProcessedContent, ContentHierarchy, 
    SearchIndex, ContentMetadata, CodeBlock
)


class TestSearchIndexer:
    """Test SearchIndexer functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.indexer = SearchIndexer()
    
    def create_test_page(self, url: str, title: str, content: str, 
                        keywords: list = None, sections: list = None,
                        code_blocks: list = None) -> ProcessedPage:
        """Create a test ProcessedPage."""
        return ProcessedPage(
            url=url,
            title=title,
            content=content,
            sections=sections or [],
            keywords=keywords or [],
            code_blocks=code_blocks or [],
            cross_references=[],
            metadata={}
        )
    
    def test_generate_search_metadata(self):
        """Test search metadata generation."""
        pages = [
            self.create_test_page(
                'https://example.com/api/auth',
                'Authentication Guide',
                'Learn about API authentication using OAuth2 and JWT tokens',
                keywords=['api', 'authentication', 'oauth2', 'jwt'],
                sections=['api', 'authentication']
            ),
            self.create_test_page(
                'https://example.com/guides/getting-started',
                'Getting Started',
                'Quick start guide for new users',
                keywords=['guide', 'getting-started', 'quickstart'],
                sections=['guides', 'getting-started']
            )
        ]
        
        search_index = self.indexer.generate_search_metadata(pages)
        
        # Check keyword index
        assert 'api' in search_index.keywords
        assert 'https://example.com/api/auth' in search_index.keywords['api']
        assert 'authentication' in search_index.keywords
        
        # Check topic index
        assert 'api' in search_index.topics
        assert 'https://example.com/api/auth' in search_index.topics['api']
        assert 'guides' in search_index.topics
        assert 'https://example.com/guides/getting-started' in search_index.topics['guides']
        
        # Check full-text index
        assert len(search_index.full_text_index) == 2
        assert 'https://example.com/api/auth' in search_index.full_text_index
        auth_content = search_index.full_text_index['https://example.com/api/auth']
        assert 'TITLE: Authentication Guide' in auth_content
        assert 'CONTENT: Learn about API authentication' in auth_content
    
    def test_create_searchable_content(self):
        """Test searchable content creation."""
        code_block = CodeBlock(language='python', content='import requests')
        
        page = self.create_test_page(
            'https://example.com/example',
            'Example Page',
            'This is example content',
            keywords=['example', 'test'],
            sections=['examples'],
            code_blocks=[code_block]
        )
        
        searchable_content = self.indexer._create_searchable_content(page)
        
        assert 'TITLE: Example Page' in searchable_content
        assert 'CONTENT: This is example content' in searchable_content
        assert 'CODE_PYTHON: import requests' in searchable_content
        assert 'SECTIONS: examples' in searchable_content
        assert 'KEYWORDS: example test' in searchable_content
    
    def test_enhance_keyword_index(self):
        """Test keyword index enhancement."""
        pages = [
            self.create_test_page(
                'https://example.com/api',
                'API Documentation',
                'API reference guide',
                keywords=['api']
            )
        ]
        
        keywords_index = {'api': ['https://example.com/api']}
        
        self.indexer._enhance_keyword_index(keywords_index, pages)
        
        # Should add synonyms
        assert 'interface' in keywords_index
        assert 'endpoint' in keywords_index
        assert 'service' in keywords_index
        
        # Should add title-based keywords
        assert 'documentation' in keywords_index
        assert 'https://example.com/api' in keywords_index['documentation']
    
    def test_enhance_topic_index(self):
        """Test topic index enhancement."""
        pages = [
            self.create_test_page(
                'https://example.com/docs/getting-started',
                'Getting Started Guide',
                'Introduction to our API with authentication examples',
                sections=['docs']
            ),
            self.create_test_page(
                'https://example.com/api/reference',
                'API Reference',
                'Complete API reference with authentication and security details',
                sections=['api']
            )
        ]
        
        topics_index = {'docs': ['https://example.com/docs/getting-started']}
        
        self.indexer._enhance_topic_index(topics_index, pages)
        
        # Should infer topics from URL patterns
        assert 'getting-started' in topics_index
        assert 'https://example.com/docs/getting-started' in topics_index['getting-started']
        
        # Should infer topics from content
        assert 'authentication' in topics_index
        # Both pages mention authentication, so both should be in the topic
        auth_pages = topics_index['authentication']
        assert len(auth_pages) == 2
    
    def test_infer_topics_from_content(self):
        """Test topic inference from content."""
        pages = [
            self.create_test_page(
                'https://example.com/security',
                'Security Guide',
                'Learn about security best practices including SSL encryption and HTTPS certificates',
                sections=['guides']
            ),
            self.create_test_page(
                'https://example.com/performance',
                'Performance Tips',
                'Optimize your application performance with caching and benchmarking techniques',
                sections=['guides']
            )
        ]
        
        topics_index = {}
        
        self.indexer._infer_topics_from_content(topics_index, pages)
        
        # Should infer security topic
        assert 'security' in topics_index
        assert 'https://example.com/security' in topics_index['security']
        
        # Should infer performance topic
        assert 'performance' in topics_index
        assert 'https://example.com/performance' in topics_index['performance']
    
    def test_extract_words(self):
        """Test word extraction."""
        text = "This is a test with some stop words and meaningful content"
        words = self.indexer._extract_words(text)
        
        # Should include meaningful words
        assert 'test' in words
        assert 'meaningful' in words
        assert 'content' in words
        
        # Should exclude stop words
        assert 'this' not in words
        assert 'with' not in words
        assert 'and' not in words
    
    def test_optimize_for_retrieval(self):
        """Test content optimization for retrieval."""
        pages = [
            self.create_test_page(
                'https://example.com/getting-started',
                'Getting Started',
                'This is a getting started guide. It helps new users. Learn the basics here.',
                keywords=['getting-started'],
                sections=['guides']
            ),
            self.create_test_page(
                'https://example.com/api',
                'API Reference',
                'Complete API reference documentation. Find all endpoints here.',
                keywords=['api', 'reference'],
                sections=['api']
            )
        ]
        
        # Create test content structure
        hierarchy = ContentHierarchy(
            root_sections=['guides', 'api'],
            section_tree={'guides': ['getting-started'], 'api': ['reference']},
            page_sections={
                'https://example.com/getting-started': ['guides'],
                'https://example.com/api': ['api']
            }
        )
        
        search_index = SearchIndex(
            keywords={'getting-started': ['https://example.com/getting-started']},
            topics={'guides': ['https://example.com/getting-started']},
            full_text_index={'https://example.com/getting-started': 'test content'}
        )
        
        metadata = ContentMetadata(
            total_pages=2,
            total_sections=2,
            source_url='https://example.com',
            processing_timestamp=datetime.now(),
            content_hash='test_hash'
        )
        
        content = ProcessedContent(
            pages=pages,
            hierarchy=hierarchy,
            search_index=search_index,
            metadata=metadata
        )
        
        # Optimize content
        self.indexer.optimize_for_retrieval(content)
        
        # Check that optimization added metadata
        assert hasattr(content.metadata, 'url_to_page_map')
        assert len(content.metadata.url_to_page_map) == 2
        
        assert hasattr(content.search_index, 'phrase_index')
        assert 'getting started' in content.search_index.phrase_index
        
        assert hasattr(content.metadata, 'page_summaries')
        assert len(content.metadata.page_summaries) == 2
        
        assert hasattr(content.metadata, 'cross_reference_map')
        assert hasattr(content.metadata, 'section_related_map')
    
    def test_create_content_summaries(self):
        """Test content summary creation."""
        pages = [
            self.create_test_page(
                'https://example.com/long-content',
                'Long Content',
                'This is the first sentence. This is the second sentence. ' +
                'This is a very long third sentence that goes on and on with lots of details. ' +
                'This is the fourth sentence. This is the fifth sentence.'
            ),
            self.create_test_page(
                'https://example.com/short-content',
                'Short Content',
                'Short content here.'
            )
        ]
        
        # Create minimal content structure
        content = ProcessedContent(
            pages=pages,
            hierarchy=ContentHierarchy([], {}, {}),
            search_index=SearchIndex({}, {}, {}),
            metadata=ContentMetadata(2, 0, '', datetime.now(), '')
        )
        
        self.indexer._create_content_summaries(content)
        
        # Check summaries were created
        assert hasattr(content.metadata, 'page_summaries')
        summaries = content.metadata.page_summaries
        
        # Long content should be truncated
        long_summary = summaries['https://example.com/long-content']
        assert len(long_summary) < 400  # Should be truncated
        assert 'This is the first sentence' in long_summary
        
        # Short content should be preserved
        short_summary = summaries['https://example.com/short-content']
        assert 'Short content here' in short_summary
    
    def test_build_cross_reference_maps(self):
        """Test cross-reference map building."""
        pages = [
            ProcessedPage(
                url='https://example.com/page1',
                title='Page 1',
                content='Content 1',
                sections=['section1'],
                keywords=[],
                code_blocks=[],
                cross_references=['https://example.com/page2'],
                metadata={}
            ),
            ProcessedPage(
                url='https://example.com/page2',
                title='Page 2',
                content='Content 2',
                sections=['section1', 'section2'],
                keywords=[],
                code_blocks=[],
                cross_references=['https://example.com/page3'],
                metadata={}
            ),
            ProcessedPage(
                url='https://example.com/page3',
                title='Page 3',
                content='Content 3',
                sections=['section2'],
                keywords=[],
                code_blocks=[],
                cross_references=[],
                metadata={}
            )
        ]
        
        content = ProcessedContent(
            pages=pages,
            hierarchy=ContentHierarchy([], {}, {}),
            search_index=SearchIndex({}, {}, {}),
            metadata=ContentMetadata(3, 2, '', datetime.now(), '')
        )
        
        self.indexer._build_cross_reference_maps(content)
        
        # Check cross-reference map
        ref_map = content.metadata.cross_reference_map
        
        # Should have bidirectional references
        assert 'https://example.com/page2' in ref_map['https://example.com/page1']
        assert 'https://example.com/page1' in ref_map['https://example.com/page2']
        
        # Check section-related map
        section_map = content.metadata.section_related_map
        assert 'section1' in section_map
        assert len(section_map['section1']) == 2  # page1 and page2
        assert 'section2' in section_map
        assert len(section_map['section2']) == 2  # page2 and page3