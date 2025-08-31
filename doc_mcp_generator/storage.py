"""Storage and caching components."""

import json
import pickle
import hashlib
import logging
import time
from pathlib import Path
from typing import Any, Optional, Dict, List
from datetime import datetime, timedelta
from dataclasses import asdict

from .models import ScrapedPage, ProcessedContent

logger = logging.getLogger(__name__)


class DataStore:
    """Handles file I/O operations with versioning and compression."""
    
    def __init__(self, base_dir: str = ".doc_mcp_cache"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        (self.base_dir / "scraped").mkdir(exist_ok=True)
        (self.base_dir / "processed").mkdir(exist_ok=True)
        (self.base_dir / "generated").mkdir(exist_ok=True)
        (self.base_dir / "metadata").mkdir(exist_ok=True)
    
    def save_scraped_data(self, data: List[ScrapedPage], filename: str):
        """Persists scraped content with metadata."""
        try:
            # Convert ScrapedPage objects to dictionaries
            serializable_data = []
            for page in data:
                page_dict = {
                    'url': page.url,
                    'title': page.title,
                    'content': page.content,
                    'headers': page.headers,
                    'code_blocks': [
                        {
                            'language': cb.language,
                            'content': cb.content,
                            'line_number': cb.line_number
                        } for cb in page.code_blocks
                    ],
                    'links': page.links,
                    'metadata': page.metadata,
                    'timestamp': page.timestamp.isoformat()
                }
                serializable_data.append(page_dict)
            
            # Save data with metadata
            file_path = self.base_dir / "scraped" / filename
            metadata = {
                'total_pages': len(data),
                'saved_at': datetime.now().isoformat(),
                'data_hash': self._calculate_data_hash(serializable_data),
                'version': '1.0'
            }
            
            # Save main data
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(serializable_data, f, indent=2, ensure_ascii=False)
            
            # Save metadata
            metadata_path = self.base_dir / "metadata" / f"{filename}.meta"
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Saved {len(data)} scraped pages to {file_path}")
            
        except Exception as e:
            logger.error(f"Failed to save scraped data: {e}")
            raise
    
    def load_scraped_data(self, filename: str) -> Optional[List[ScrapedPage]]:
        """Loads scraped content from file."""
        try:
            file_path = self.base_dir / "scraped" / filename
            
            if not file_path.exists():
                logger.warning(f"Scraped data file not found: {file_path}")
                return None
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Convert back to ScrapedPage objects
            scraped_pages = []
            for page_dict in data:
                from .models import CodeBlock
                
                code_blocks = [
                    CodeBlock(
                        language=cb['language'],
                        content=cb['content'],
                        line_number=cb.get('line_number')
                    ) for cb in page_dict.get('code_blocks', [])
                ]
                
                page = ScrapedPage(
                    url=page_dict['url'],
                    title=page_dict['title'],
                    content=page_dict['content'],
                    headers=page_dict['headers'],
                    code_blocks=code_blocks,
                    links=page_dict['links'],
                    metadata=page_dict['metadata'],
                    timestamp=datetime.fromisoformat(page_dict['timestamp'])
                )
                scraped_pages.append(page)
            
            logger.info(f"Loaded {len(scraped_pages)} scraped pages from {file_path}")
            return scraped_pages
            
        except Exception as e:
            logger.error(f"Failed to load scraped data: {e}")
            return None
    
    def save_processed_data(self, data: ProcessedContent, filename: str):
        """Saves processed content with efficient serialization."""
        try:
            # Convert ProcessedContent to serializable format
            serializable_data = {
                'pages': [
                    {
                        'url': page.url,
                        'title': page.title,
                        'content': page.content,
                        'sections': page.sections,
                        'keywords': page.keywords,
                        'code_blocks': [
                            {
                                'language': cb.language,
                                'content': cb.content,
                                'line_number': cb.line_number
                            } for cb in page.code_blocks
                        ],
                        'cross_references': page.cross_references,
                        'metadata': page.metadata
                    } for page in data.pages
                ],
                'hierarchy': {
                    'root_sections': data.hierarchy.root_sections,
                    'section_tree': data.hierarchy.section_tree,
                    'page_sections': data.hierarchy.page_sections
                },
                'search_index': {
                    'keywords': data.search_index.keywords,
                    'topics': data.search_index.topics,
                    'full_text_index': data.search_index.full_text_index
                },
                'metadata': {
                    'total_pages': data.metadata.total_pages,
                    'total_sections': data.metadata.total_sections,
                    'source_url': data.metadata.source_url,
                    'processing_timestamp': data.metadata.processing_timestamp.isoformat(),
                    'content_hash': data.metadata.content_hash
                }
            }
            
            # Add additional metadata if present
            if hasattr(data.search_index, 'phrase_index'):
                serializable_data['search_index']['phrase_index'] = data.search_index.phrase_index
            
            if hasattr(data.metadata, 'page_summaries'):
                serializable_data['metadata']['page_summaries'] = data.metadata.page_summaries
            
            if hasattr(data.metadata, 'cross_reference_map'):
                serializable_data['metadata']['cross_reference_map'] = data.metadata.cross_reference_map
            
            if hasattr(data.metadata, 'section_related_map'):
                serializable_data['metadata']['section_related_map'] = data.metadata.section_related_map
            
            # Save processed data
            file_path = self.base_dir / "processed" / filename
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(serializable_data, f, indent=2, ensure_ascii=False)
            
            # Save metadata
            metadata = {
                'total_pages': len(data.pages),
                'total_sections': data.metadata.total_sections,
                'saved_at': datetime.now().isoformat(),
                'data_hash': self._calculate_data_hash(serializable_data),
                'version': '1.0'
            }
            
            metadata_path = self.base_dir / "metadata" / f"{filename}.meta"
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Saved processed data with {len(data.pages)} pages to {file_path}")
            
        except Exception as e:
            logger.error(f"Failed to save processed data: {e}")
            raise
    
    def load_processed_data(self, filename: str) -> Optional[ProcessedContent]:
        """Loads structured content from file."""
        try:
            file_path = self.base_dir / "processed" / filename
            
            if not file_path.exists():
                logger.warning(f"Processed data file not found: {file_path}")
                return None
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Reconstruct ProcessedContent object
            from .models import (
                ProcessedPage, ContentHierarchy, SearchIndex, 
                ContentMetadata, CodeBlock
            )
            
            # Reconstruct pages
            pages = []
            for page_dict in data['pages']:
                code_blocks = [
                    CodeBlock(
                        language=cb['language'],
                        content=cb['content'],
                        line_number=cb.get('line_number')
                    ) for cb in page_dict.get('code_blocks', [])
                ]
                
                page = ProcessedPage(
                    url=page_dict['url'],
                    title=page_dict['title'],
                    content=page_dict['content'],
                    sections=page_dict['sections'],
                    keywords=page_dict['keywords'],
                    code_blocks=code_blocks,
                    cross_references=page_dict['cross_references'],
                    metadata=page_dict['metadata']
                )
                pages.append(page)
            
            # Reconstruct hierarchy
            hierarchy = ContentHierarchy(
                root_sections=data['hierarchy']['root_sections'],
                section_tree=data['hierarchy']['section_tree'],
                page_sections=data['hierarchy']['page_sections']
            )
            
            # Reconstruct search index
            search_index = SearchIndex(
                keywords=data['search_index']['keywords'],
                topics=data['search_index']['topics'],
                full_text_index=data['search_index']['full_text_index']
            )
            
            # Add additional search index data if present
            if 'phrase_index' in data['search_index']:
                search_index.phrase_index = data['search_index']['phrase_index']
            
            # Reconstruct metadata
            metadata = ContentMetadata(
                total_pages=data['metadata']['total_pages'],
                total_sections=data['metadata']['total_sections'],
                source_url=data['metadata']['source_url'],
                processing_timestamp=datetime.fromisoformat(data['metadata']['processing_timestamp']),
                content_hash=data['metadata']['content_hash']
            )
            
            # Add additional metadata if present
            if 'page_summaries' in data['metadata']:
                metadata.page_summaries = data['metadata']['page_summaries']
            
            if 'cross_reference_map' in data['metadata']:
                metadata.cross_reference_map = data['metadata']['cross_reference_map']
            
            if 'section_related_map' in data['metadata']:
                metadata.section_related_map = data['metadata']['section_related_map']
            
            processed_content = ProcessedContent(
                pages=pages,
                hierarchy=hierarchy,
                search_index=search_index,
                metadata=metadata
            )
            
            logger.info(f"Loaded processed data with {len(pages)} pages from {file_path}")
            return processed_content
            
        except Exception as e:
            logger.error(f"Failed to load processed data: {e}")
            return None
    
    def save_generated_server(self, server_path: str, metadata: Dict[str, Any]):
        """Save metadata about generated server."""
        try:
            metadata_with_timestamp = {
                **metadata,
                'generated_at': datetime.now().isoformat(),
                'server_path': server_path
            }
            
            metadata_file = self.base_dir / "generated" / "server_metadata.json"
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata_with_timestamp, f, indent=2)
            
            logger.info(f"Saved server generation metadata to {metadata_file}")
            
        except Exception as e:
            logger.error(f"Failed to save server metadata: {e}")
    
    def get_file_metadata(self, filename: str) -> Optional[Dict[str, Any]]:
        """Get metadata for a stored file."""
        try:
            metadata_path = self.base_dir / "metadata" / f"{filename}.meta"
            
            if not metadata_path.exists():
                return None
            
            with open(metadata_path, 'r', encoding='utf-8') as f:
                return json.load(f)
                
        except Exception as e:
            logger.error(f"Failed to load metadata for {filename}: {e}")
            return None
    
    def cleanup_old_files(self, max_age_days: int = 30):
        """Clean up old cache files."""
        try:
            cutoff_time = datetime.now() - timedelta(days=max_age_days)
            cleaned_count = 0
            
            for subdir in ["scraped", "processed", "generated", "metadata"]:
                dir_path = self.base_dir / subdir
                
                for file_path in dir_path.glob("*"):
                    if file_path.is_file():
                        file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                        
                        if file_time < cutoff_time:
                            file_path.unlink()
                            cleaned_count += 1
            
            logger.info(f"Cleaned up {cleaned_count} old cache files")
            
        except Exception as e:
            logger.error(f"Failed to cleanup old files: {e}")
    
    def _calculate_data_hash(self, data: Any) -> str:
        """Calculate hash of data for change detection."""
        data_str = json.dumps(data, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(data_str.encode()).hexdigest()


class CacheManager:
    """Manages scraping cache for efficiency with TTL and validation."""
    
    def __init__(self, cache_dir: str = ".doc_mcp_cache", default_ttl: int = 3600):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
        # Create cache subdirectories
        (self.cache_dir / "pages").mkdir(exist_ok=True)
        (self.cache_dir / "urls").mkdir(exist_ok=True)
        
        self.default_ttl = default_ttl  # Time to live in seconds
        self.cache_index = self._load_cache_index()
    
    def _load_cache_index(self) -> Dict[str, Dict[str, Any]]:
        """Load cache index from disk."""
        index_file = self.cache_dir / "cache_index.json"
        
        try:
            if index_file.exists():
                with open(index_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load cache index: {e}")
        
        return {}
    
    def _save_cache_index(self):
        """Save cache index to disk."""
        try:
            index_file = self.cache_dir / "cache_index.json"
            with open(index_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache_index, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save cache index: {e}")
    
    def _get_cache_key(self, url: str) -> str:
        """Generate cache key for URL."""
        return hashlib.md5(url.encode()).hexdigest()
    
    def is_cached(self, url: str) -> bool:
        """Check if URL content is cached and valid."""
        cache_key = self._get_cache_key(url)
        
        if cache_key not in self.cache_index:
            return False
        
        cache_entry = self.cache_index[cache_key]
        cache_time = datetime.fromisoformat(cache_entry['cached_at'])
        ttl = cache_entry.get('ttl', self.default_ttl)
        
        # Check if cache is still valid
        if datetime.now() - cache_time > timedelta(seconds=ttl):
            # Cache expired, remove it
            self._remove_cache_entry(cache_key)
            return False
        
        # Check if cache file still exists
        cache_file = self.cache_dir / "pages" / f"{cache_key}.json"
        if not cache_file.exists():
            self._remove_cache_entry(cache_key)
            return False
        
        return True
    
    def get_cached_content(self, url: str) -> Optional[Dict[str, Any]]:
        """Retrieve cached content for URL."""
        if not self.is_cached(url):
            return None
        
        try:
            cache_key = self._get_cache_key(url)
            cache_file = self.cache_dir / "pages" / f"{cache_key}.json"
            
            with open(cache_file, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
            
            # Update access time
            self.cache_index[cache_key]['last_accessed'] = datetime.now().isoformat()
            self._save_cache_index()
            
            logger.debug(f"Cache hit for URL: {url}")
            return cached_data
            
        except Exception as e:
            logger.error(f"Failed to retrieve cached content for {url}: {e}")
            return None
    
    def cache_content(self, url: str, content: Any, ttl: Optional[int] = None):
        """Cache content for URL with optional TTL."""
        try:
            cache_key = self._get_cache_key(url)
            cache_file = self.cache_dir / "pages" / f"{cache_key}.json"
            
            # Save content to file
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(content, f, indent=2, ensure_ascii=False, default=str)
            
            # Update cache index
            self.cache_index[cache_key] = {
                'url': url,
                'cached_at': datetime.now().isoformat(),
                'last_accessed': datetime.now().isoformat(),
                'ttl': ttl or self.default_ttl,
                'content_hash': hashlib.md5(str(content).encode()).hexdigest(),
                'file_size': cache_file.stat().st_size
            }
            
            self._save_cache_index()
            logger.debug(f"Cached content for URL: {url}")
            
        except Exception as e:
            logger.error(f"Failed to cache content for {url}: {e}")
    
    def _remove_cache_entry(self, cache_key: str):
        """Remove cache entry and associated files."""
        try:
            # Remove from index
            if cache_key in self.cache_index:
                del self.cache_index[cache_key]
                self._save_cache_index()
            
            # Remove cache file
            cache_file = self.cache_dir / "pages" / f"{cache_key}.json"
            if cache_file.exists():
                cache_file.unlink()
                
        except Exception as e:
            logger.error(f"Failed to remove cache entry {cache_key}: {e}")
    
    def invalidate_url(self, url: str):
        """Invalidate cache for specific URL."""
        cache_key = self._get_cache_key(url)
        self._remove_cache_entry(cache_key)
        logger.info(f"Invalidated cache for URL: {url}")
    
    def clear_cache(self):
        """Clear all cached content."""
        try:
            # Remove all cache files
            for cache_file in (self.cache_dir / "pages").glob("*.json"):
                cache_file.unlink()
            
            # Clear index
            self.cache_index = {}
            self._save_cache_index()
            
            logger.info("Cleared all cached content")
            
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_entries = len(self.cache_index)
        total_size = sum(entry.get('file_size', 0) for entry in self.cache_index.values())
        
        # Calculate hit rate (would need to track hits/misses in production)
        stats = {
            'total_entries': total_entries,
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'cache_directory': str(self.cache_dir),
            'default_ttl_seconds': self.default_ttl
        }
        
        if total_entries > 0:
            # Find oldest and newest entries
            timestamps = [datetime.fromisoformat(entry['cached_at']) 
                         for entry in self.cache_index.values()]
            stats['oldest_entry'] = min(timestamps).isoformat()
            stats['newest_entry'] = max(timestamps).isoformat()
        
        return stats
    
    def cleanup_expired_cache(self):
        """Remove expired cache entries."""
        try:
            expired_keys = []
            current_time = datetime.now()
            
            for cache_key, entry in self.cache_index.items():
                cache_time = datetime.fromisoformat(entry['cached_at'])
                ttl = entry.get('ttl', self.default_ttl)
                
                if current_time - cache_time > timedelta(seconds=ttl):
                    expired_keys.append(cache_key)
            
            # Remove expired entries
            for cache_key in expired_keys:
                self._remove_cache_entry(cache_key)
            
            logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")
            
        except Exception as e:
            logger.error(f"Failed to cleanup expired cache: {e}")
    
    def manage_cache(self, url: str) -> Optional[Any]:
        """Comprehensive cache management for URL."""
        # Check if cached and valid
        if self.is_cached(url):
            return self.get_cached_content(url)
        
        # Cache miss - return None to indicate content needs to be fetched
        return None