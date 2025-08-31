"""Tests for storage and caching functionality."""

import json
import pytest
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import patch

from doc_mcp_generator.storage import DataStore, CacheManager
from doc_mcp_generator.models import (
    ScrapedPage, ProcessedContent, ProcessedPage, ContentHierarchy,
    SearchIndex, ContentMetadata, CodeBlock
)


class TestDataStore:
    """Test DataStore functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.data_store = DataStore(self.temp_dir)
    
    def create_test_scraped_pages(self) -> list:
        """Create test scraped pages."""
        code_block = CodeBlock(language="python", content="print('hello')", line_number=1)
        
        pages = [
            ScrapedPage(
                url="https://example.com/page1",
                title="Test Page 1",
                content="This is test content for page 1",
                headers=["Header 1", "Header 2"],
                code_blocks=[code_block],
                links=["https://example.com/page2"],
                metadata={"category": "test"},
                timestamp=datetime.now()
            ),
            ScrapedPage(
                url="https://example.com/page2",
                title="Test Page 2",
                content="This is test content for page 2",
                headers=["Header A"],
                code_blocks=[],
                links=[],
                metadata={"category": "example"},
                timestamp=datetime.now()
            )
        ]
        return pages
    
    def create_test_processed_content(self) -> ProcessedContent:
        """Create test processed content."""
        pages = [
            ProcessedPage(
                url="https://example.com/page1",
                title="Test Page 1",
                content="Processed content 1",
                sections=["test"],
                keywords=["test", "example"],
                code_blocks=[CodeBlock(language="python", content="print('test')")],
                cross_references=["https://example.com/page2"],
                metadata={"processed": True}
            )
        ]
        
        hierarchy = ContentHierarchy(
            root_sections=["test"],
            section_tree={"test": ["subsection"]},
            page_sections={"https://example.com/page1": ["test"]}
        )
        
        search_index = SearchIndex(
            keywords={"test": ["https://example.com/page1"]},
            topics={"test": ["https://example.com/page1"]},
            full_text_index={"https://example.com/page1": "searchable content"}
        )
        
        metadata = ContentMetadata(
            total_pages=1,
            total_sections=1,
            source_url="https://example.com",
            processing_timestamp=datetime.now(),
            content_hash="test_hash"
        )
        
        return ProcessedContent(
            pages=pages,
            hierarchy=hierarchy,
            search_index=search_index,
            metadata=metadata
        )
    
    def test_save_and_load_scraped_data(self):
        """Test saving and loading scraped data."""
        pages = self.create_test_scraped_pages()
        
        # Save data
        self.data_store.save_scraped_data(pages, "test_scraped.json")
        
        # Check files were created
        data_file = Path(self.temp_dir) / "scraped" / "test_scraped.json"
        metadata_file = Path(self.temp_dir) / "metadata" / "test_scraped.json.meta"
        
        assert data_file.exists()
        assert metadata_file.exists()
        
        # Load data
        loaded_pages = self.data_store.load_scraped_data("test_scraped.json")
        
        assert loaded_pages is not None
        assert len(loaded_pages) == 2
        assert loaded_pages[0].title == "Test Page 1"
        assert loaded_pages[0].url == "https://example.com/page1"
        assert len(loaded_pages[0].code_blocks) == 1
        assert loaded_pages[0].code_blocks[0].language == "python"
    
    def test_save_and_load_processed_data(self):
        """Test saving and loading processed data."""
        processed_content = self.create_test_processed_content()
        
        # Save data
        self.data_store.save_processed_data(processed_content, "test_processed.json")
        
        # Check files were created
        data_file = Path(self.temp_dir) / "processed" / "test_processed.json"
        metadata_file = Path(self.temp_dir) / "metadata" / "test_processed.json.meta"
        
        assert data_file.exists()
        assert metadata_file.exists()
        
        # Load data
        loaded_content = self.data_store.load_processed_data("test_processed.json")
        
        assert loaded_content is not None
        assert len(loaded_content.pages) == 1
        assert loaded_content.pages[0].title == "Test Page 1"
        assert loaded_content.metadata.total_pages == 1
        assert "test" in loaded_content.search_index.keywords
        assert len(loaded_content.hierarchy.root_sections) == 1
    
    def test_get_file_metadata(self):
        """Test metadata retrieval."""
        pages = self.create_test_scraped_pages()
        self.data_store.save_scraped_data(pages, "test_metadata.json")
        
        metadata = self.data_store.get_file_metadata("test_metadata.json")
        
        assert metadata is not None
        assert metadata["total_pages"] == 2
        assert "saved_at" in metadata
        assert "data_hash" in metadata
        assert metadata["version"] == "1.0"
    
    def test_save_generated_server_metadata(self):
        """Test saving server generation metadata."""
        metadata = {
            "server_name": "test-server",
            "total_pages": 10,
            "generation_time": 5.2
        }
        
        self.data_store.save_generated_server("/path/to/server", metadata)
        
        # Check metadata file was created
        metadata_file = Path(self.temp_dir) / "generated" / "server_metadata.json"
        assert metadata_file.exists()
        
        # Check content
        with open(metadata_file, 'r') as f:
            saved_metadata = json.load(f)
        
        assert saved_metadata["server_name"] == "test-server"
        assert saved_metadata["server_path"] == "/path/to/server"
        assert "generated_at" in saved_metadata
    
    def test_cleanup_old_files(self):
        """Test cleanup of old files."""
        # Create some test files
        pages = self.create_test_scraped_pages()
        self.data_store.save_scraped_data(pages, "old_file.json")
        
        # Modify file timestamp to make it appear old
        old_file = Path(self.temp_dir) / "scraped" / "old_file.json"
        old_time = datetime.now() - timedelta(days=35)
        old_timestamp = old_time.timestamp()
        
        import os
        os.utime(old_file, (old_timestamp, old_timestamp))
        
        # Run cleanup
        self.data_store.cleanup_old_files(max_age_days=30)
        
        # File should be removed
        assert not old_file.exists()
    
    def test_load_nonexistent_file(self):
        """Test loading non-existent files."""
        result = self.data_store.load_scraped_data("nonexistent.json")
        assert result is None
        
        result = self.data_store.load_processed_data("nonexistent.json")
        assert result is None


class TestCacheManager:
    """Test CacheManager functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.cache_manager = CacheManager(self.temp_dir, default_ttl=3600)
    
    def test_cache_and_retrieve_content(self):
        """Test caching and retrieving content."""
        url = "https://example.com/test-page"
        content = {
            "title": "Test Page",
            "content": "This is test content",
            "timestamp": datetime.now().isoformat()
        }
        
        # Initially not cached
        assert not self.cache_manager.is_cached(url)
        assert self.cache_manager.get_cached_content(url) is None
        
        # Cache content
        self.cache_manager.cache_content(url, content)
        
        # Should now be cached
        assert self.cache_manager.is_cached(url)
        
        # Retrieve cached content
        cached_content = self.cache_manager.get_cached_content(url)
        assert cached_content is not None
        assert cached_content["title"] == "Test Page"
        assert cached_content["content"] == "This is test content"
    
    def test_cache_expiration(self):
        """Test cache expiration functionality."""
        url = "https://example.com/expire-test"
        content = {"data": "test"}
        
        # Cache with short TTL
        self.cache_manager.cache_content(url, content, ttl=1)  # 1 second TTL
        
        # Should be cached initially
        assert self.cache_manager.is_cached(url)
        
        # Wait for expiration
        import time
        time.sleep(2)
        
        # Should no longer be cached
        assert not self.cache_manager.is_cached(url)
        assert self.cache_manager.get_cached_content(url) is None
    
    def test_cache_invalidation(self):
        """Test cache invalidation."""
        url = "https://example.com/invalidate-test"
        content = {"data": "test"}
        
        # Cache content
        self.cache_manager.cache_content(url, content)
        assert self.cache_manager.is_cached(url)
        
        # Invalidate cache
        self.cache_manager.invalidate_url(url)
        
        # Should no longer be cached
        assert not self.cache_manager.is_cached(url)
    
    def test_clear_cache(self):
        """Test clearing all cache."""
        urls = [
            "https://example.com/page1",
            "https://example.com/page2",
            "https://example.com/page3"
        ]
        
        # Cache multiple items
        for url in urls:
            self.cache_manager.cache_content(url, {"data": f"content for {url}"})
        
        # All should be cached
        for url in urls:
            assert self.cache_manager.is_cached(url)
        
        # Clear cache
        self.cache_manager.clear_cache()
        
        # None should be cached
        for url in urls:
            assert not self.cache_manager.is_cached(url)
    
    def test_cache_stats(self):
        """Test cache statistics."""
        # Initially empty
        stats = self.cache_manager.get_cache_stats()
        assert stats["total_entries"] == 0
        assert stats["total_size_bytes"] == 0
        
        # Add some content
        urls = ["https://example.com/page1", "https://example.com/page2"]
        for url in urls:
            self.cache_manager.cache_content(url, {"data": f"content for {url}"})
        
        # Check updated stats
        stats = self.cache_manager.get_cache_stats()
        assert stats["total_entries"] == 2
        assert stats["total_size_bytes"] > 0
        assert stats["total_size_mb"] > 0
        assert "oldest_entry" in stats
        assert "newest_entry" in stats
    
    def test_cleanup_expired_cache(self):
        """Test cleanup of expired cache entries."""
        # Cache some content with different TTLs
        self.cache_manager.cache_content("https://example.com/short", {"data": "short"}, ttl=1)
        self.cache_manager.cache_content("https://example.com/long", {"data": "long"}, ttl=3600)
        
        # Wait for short TTL to expire
        import time
        time.sleep(2)
        
        # Run cleanup
        self.cache_manager.cleanup_expired_cache()
        
        # Short TTL should be removed, long TTL should remain
        assert not self.cache_manager.is_cached("https://example.com/short")
        assert self.cache_manager.is_cached("https://example.com/long")
    
    def test_manage_cache_integration(self):
        """Test comprehensive cache management."""
        url = "https://example.com/manage-test"
        content = {"data": "test content"}
        
        # Initially should return None (cache miss)
        result = self.cache_manager.manage_cache(url)
        assert result is None
        
        # Cache the content
        self.cache_manager.cache_content(url, content)
        
        # Should now return cached content
        result = self.cache_manager.manage_cache(url)
        assert result is not None
        assert result["data"] == "test content"
    
    def test_cache_index_persistence(self):
        """Test that cache index persists across instances."""
        url = "https://example.com/persist-test"
        content = {"data": "persistent"}
        
        # Cache content
        self.cache_manager.cache_content(url, content)
        
        # Create new cache manager instance with same directory
        new_cache_manager = CacheManager(self.temp_dir)
        
        # Should still be cached
        assert new_cache_manager.is_cached(url)
        cached_content = new_cache_manager.get_cached_content(url)
        assert cached_content["data"] == "persistent"
    
    def test_cache_key_generation(self):
        """Test cache key generation."""
        url1 = "https://example.com/page1"
        url2 = "https://example.com/page2"
        url3 = "https://example.com/page1"  # Same as url1
        
        key1 = self.cache_manager._get_cache_key(url1)
        key2 = self.cache_manager._get_cache_key(url2)
        key3 = self.cache_manager._get_cache_key(url3)
        
        # Different URLs should have different keys
        assert key1 != key2
        
        # Same URLs should have same keys
        assert key1 == key3
        
        # Keys should be consistent
        assert len(key1) == 32  # MD5 hash length