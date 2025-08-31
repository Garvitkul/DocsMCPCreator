"""Content processing components for structuring scraped data."""

import logging
import re
from typing import List, Dict, Set, Optional, Tuple
from urllib.parse import urlparse
from collections import defaultdict, Counter
from datetime import datetime
import hashlib

from .models import (
    ScrapedPage, ProcessedContent, ProcessedPage, ContentHierarchy,
    SearchIndex, ContentMetadata
)

logger = logging.getLogger(__name__)


class ContentProcessor:
    """Main processing orchestrator."""
    
    def __init__(self):
        self.content_structurer = ContentStructurer()
        self.search_indexer = SearchIndexer()
    
    def process_scraped_data(self, raw_data: List[ScrapedPage]) -> ProcessedContent:
        """Main processing pipeline."""
        logger.info(f"Processing {len(raw_data)} scraped pages")
        
        # Step 1: Create content hierarchy
        hierarchy = self.content_structurer.create_content_hierarchy(raw_data)
        
        # Step 2: Process individual pages
        processed_pages = []
        for page in raw_data:
            processed_page = self._process_single_page(page, hierarchy)
            if processed_page:
                processed_pages.append(processed_page)
        
        # Step 3: Generate search indexes
        search_index = self.search_indexer.generate_search_metadata(processed_pages)
        
        # Step 4: Create metadata
        metadata = self._create_content_metadata(raw_data, processed_pages)
        
        # Step 5: Create final processed content
        processed_content = ProcessedContent(
            pages=processed_pages,
            hierarchy=hierarchy,
            search_index=search_index,
            metadata=metadata
        )
        
        # Step 6: Optimize for retrieval
        self.search_indexer.optimize_for_retrieval(processed_content)
        
        logger.info(f"Successfully processed {len(processed_pages)} pages")
        return processed_content
    
    def _process_single_page(self, page: ScrapedPage, hierarchy: ContentHierarchy) -> Optional[ProcessedPage]:
        """Process a single scraped page."""
        try:
            # Extract keywords from content
            keywords = self._extract_keywords(page.content, page.headers)
            
            # Determine page sections based on hierarchy
            sections = self._determine_page_sections(page, hierarchy)
            
            # Find cross-references
            cross_references = self._find_cross_references(page, hierarchy)
            
            # Create processed page
            processed_page = ProcessedPage(
                url=page.url,
                title=page.title,
                content=page.content,
                sections=sections,
                keywords=keywords,
                code_blocks=page.code_blocks,
                cross_references=cross_references,
                metadata=page.metadata
            )
            
            return processed_page
            
        except Exception as e:
            logger.error(f"Error processing page {page.url}: {str(e)}")
            return None
    
    def _extract_keywords(self, content: str, headers: List[str]) -> List[str]:
        """Extract keywords from page content."""
        # Combine content and headers for keyword extraction
        text = content + " " + " ".join(headers)
        
        # Simple keyword extraction (can be enhanced with NLP libraries)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        
        # Filter out common stop words
        stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had',
            'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his',
            'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy',
            'did', 'she', 'use', 'way', 'will', 'with', 'this', 'that', 'have',
            'from', 'they', 'know', 'want', 'been', 'good', 'much', 'some', 'time',
            'very', 'when', 'come', 'here', 'just', 'like', 'long', 'make', 'many',
            'over', 'such', 'take', 'than', 'them', 'well', 'were'
        }
        
        # Count word frequencies
        word_counts = Counter(word for word in words if word not in stop_words)
        
        # Return top keywords
        return [word for word, count in word_counts.most_common(20)]
    
    def _determine_page_sections(self, page: ScrapedPage, hierarchy: ContentHierarchy) -> List[str]:
        """Determine which sections a page belongs to."""
        sections = []
        
        # Analyze URL path for section information
        url_path = urlparse(page.url).path
        path_parts = [part for part in url_path.split('/') if part]
        
        # Map path parts to sections
        for part in path_parts:
            if part in hierarchy.section_tree:
                sections.append(part)
        
        # Analyze content for section keywords
        content_lower = page.content.lower()
        for section in hierarchy.root_sections:
            if section.lower() in content_lower:
                sections.append(section)
        
        return list(set(sections))  # Remove duplicates
    
    def _find_cross_references(self, page: ScrapedPage, hierarchy: ContentHierarchy) -> List[str]:
        """Find cross-references to other pages."""
        cross_refs = []
        
        # Use the links already extracted from the page
        for link in page.links:
            # Normalize and add to cross-references
            cross_refs.append(link)
        
        return cross_refs
    
    def _create_content_metadata(self, raw_pages: List[ScrapedPage], 
                                processed_pages: List[ProcessedPage]) -> ContentMetadata:
        """Create metadata about the processed content."""
        # Calculate content hash for change detection
        content_hash = self._calculate_content_hash(processed_pages)
        
        # Determine source URL (use the most common domain)
        domains = [urlparse(page.url).netloc for page in raw_pages]
        source_domain = Counter(domains).most_common(1)[0][0] if domains else "unknown"
        source_url = f"https://{source_domain}"
        
        # Count sections
        all_sections = set()
        for page in processed_pages:
            all_sections.update(page.sections)
        
        return ContentMetadata(
            total_pages=len(processed_pages),
            total_sections=len(all_sections),
            source_url=source_url,
            processing_timestamp=datetime.now(),
            content_hash=content_hash
        )
    
    def _calculate_content_hash(self, pages: List[ProcessedPage]) -> str:
        """Calculate a hash of the content for change detection."""
        content_string = ""
        for page in sorted(pages, key=lambda p: p.url):
            content_string += f"{page.url}:{page.title}:{page.content[:1000]}"
        
        return hashlib.md5(content_string.encode()).hexdigest()


class ContentStructurer:
    """Organizes content into hierarchical sections."""
    
    def create_content_hierarchy(self, pages: List[ScrapedPage]) -> ContentHierarchy:
        """Builds document structure from scraped pages."""
        logger.info("Creating content hierarchy")
        
        # Analyze URL patterns to determine structure
        url_structure = self._analyze_url_patterns(pages)
        
        # Extract sections from headers and content
        content_sections = self._extract_content_sections(pages)
        
        # Build section tree
        section_tree = self._build_section_tree(url_structure, content_sections)
        
        # Determine root sections
        root_sections = self._determine_root_sections(section_tree)
        
        # Map pages to sections
        page_sections = self._map_pages_to_sections(pages, section_tree)
        
        hierarchy = ContentHierarchy(
            root_sections=root_sections,
            section_tree=section_tree,
            page_sections=page_sections
        )
        
        logger.info(f"Created hierarchy with {len(root_sections)} root sections")
        return hierarchy
    
    def _analyze_url_patterns(self, pages: List[ScrapedPage]) -> Dict[str, List[str]]:
        """Analyze URL patterns to understand site structure."""
        url_structure = defaultdict(list)
        
        for page in pages:
            url_path = urlparse(page.url).path
            path_parts = [part for part in url_path.split('/') if part]
            
            # Build hierarchical structure from URL paths
            for i, part in enumerate(path_parts):
                parent = '/'.join(path_parts[:i]) if i > 0 else 'root'
                if part not in url_structure[parent]:
                    url_structure[parent].append(part)
        
        return dict(url_structure)
    
    def _extract_content_sections(self, pages: List[ScrapedPage]) -> Set[str]:
        """Extract section names from page content and headers."""
        sections = set()
        
        # Common documentation section patterns
        section_patterns = [
            r'\b(getting[- ]started|quickstart|quick[- ]start)\b',
            r'\b(installation|install|setup)\b',
            r'\b(tutorial|tutorials|guide|guides)\b',
            r'\b(api|reference|documentation|docs)\b',
            r'\b(examples|samples|demos)\b',
            r'\b(configuration|config|settings)\b',
            r'\b(troubleshooting|faq|help)\b',
            r'\b(overview|introduction|intro)\b',
            r'\b(advanced|expert)\b',
            r'\b(concepts|fundamentals|basics)\b'
        ]
        
        for page in pages:
            # Extract from headers
            for header in page.headers:
                header_lower = header.lower()
                for pattern in section_patterns:
                    if re.search(pattern, header_lower):
                        # Extract the matched section name
                        match = re.search(pattern, header_lower)
                        if match:
                            sections.add(match.group(1).replace('-', ' ').replace('_', ' '))
            
            # Extract from URL paths
            url_path = urlparse(page.url).path.lower()
            for pattern in section_patterns:
                if re.search(pattern, url_path):
                    match = re.search(pattern, url_path)
                    if match:
                        sections.add(match.group(1).replace('-', ' ').replace('_', ' '))
        
        return sections
    
    def _build_section_tree(self, url_structure: Dict[str, List[str]], 
                           content_sections: Set[str]) -> Dict[str, List[str]]:
        """Build a hierarchical section tree."""
        section_tree = {}
        
        # Start with URL-based structure
        for parent, children in url_structure.items():
            section_tree[parent] = children.copy()
        
        # Enhance with content-based sections
        for section in content_sections:
            section_key = section.replace(' ', '-').lower()
            if section_key not in section_tree:
                section_tree[section_key] = []
        
        # Add common documentation hierarchies
        common_hierarchies = {
            'getting-started': ['installation', 'quickstart', 'first-steps'],
            'guides': ['tutorial', 'examples', 'best-practices'],
            'reference': ['api', 'configuration', 'troubleshooting'],
            'advanced': ['concepts', 'architecture', 'customization']
        }
        
        for parent, children in common_hierarchies.items():
            if parent in section_tree:
                for child in children:
                    if child not in section_tree[parent]:
                        section_tree[parent].append(child)
        
        return section_tree
    
    def _determine_root_sections(self, section_tree: Dict[str, List[str]]) -> List[str]:
        """Determine the root-level sections."""
        # Find sections that are not children of other sections
        all_children = set()
        for children in section_tree.values():
            all_children.update(children)
        
        root_sections = []
        for section in section_tree.keys():
            if section not in all_children and section != 'root':
                root_sections.append(section)
        
        # If no clear root sections, use common documentation patterns
        if not root_sections:
            common_roots = ['docs', 'documentation', 'guide', 'api', 'reference']
            for root in common_roots:
                if root in section_tree:
                    root_sections.append(root)
        
        # Fallback to all top-level sections
        if not root_sections:
            root_sections = list(section_tree.keys())
        
        return sorted(root_sections)
    
    def _map_pages_to_sections(self, pages: List[ScrapedPage], 
                              section_tree: Dict[str, List[str]]) -> Dict[str, List[str]]:
        """Map pages to their corresponding sections."""
        page_sections = {}
        
        for page in pages:
            sections = []
            url_path = urlparse(page.url).path.lower()
            
            # Check which sections this page belongs to based on URL
            for section in section_tree.keys():
                if section in url_path or any(child in url_path for child in section_tree[section]):
                    sections.append(section)
            
            # Check based on page title and headers
            page_text = (page.title + " " + " ".join(page.headers)).lower()
            for section in section_tree.keys():
                section_words = section.replace('-', ' ').replace('_', ' ')
                if section_words in page_text:
                    sections.append(section)
            
            page_sections[page.url] = list(set(sections))  # Remove duplicates
        
        return page_sections


class SearchIndexer:
    """Creates searchable metadata and indexes."""
    
    def __init__(self):
        self.stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had',
            'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his',
            'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy',
            'did', 'she', 'use', 'way', 'will', 'with', 'this', 'that', 'have',
            'from', 'they', 'know', 'want', 'been', 'good', 'much', 'some', 'time',
            'very', 'when', 'come', 'here', 'just', 'like', 'long', 'make', 'many',
            'over', 'such', 'take', 'than', 'them', 'well', 'were', 'about', 'into',
            'through', 'during', 'before', 'after', 'above', 'below', 'between'
        }
    
    def generate_search_metadata(self, pages: List[ProcessedPage]) -> SearchIndex:
        """Creates searchable indexes."""
        logger.info(f"Generating search indexes for {len(pages)} pages")
        
        # Initialize indexes
        keywords_index = defaultdict(list)
        topics_index = defaultdict(list)
        full_text_index = {}
        
        # Process each page
        for page in pages:
            # Build keyword index
            for keyword in page.keywords:
                if keyword not in keywords_index[keyword]:
                    keywords_index[keyword].append(page.url)
            
            # Build topic index from sections
            for section in page.sections:
                if page.url not in topics_index[section]:
                    topics_index[section].append(page.url)
            
            # Build full-text search index
            searchable_content = self._create_searchable_content(page)
            full_text_index[page.url] = searchable_content
        
        # Enhance indexes with additional metadata
        self._enhance_keyword_index(keywords_index, pages)
        self._enhance_topic_index(topics_index, pages)
        
        search_index = SearchIndex(
            keywords=dict(keywords_index),
            topics=dict(topics_index),
            full_text_index=full_text_index
        )
        
        logger.info(f"Generated search index with {len(keywords_index)} keywords, "
                   f"{len(topics_index)} topics, {len(full_text_index)} pages")
        
        return search_index
    
    def _create_searchable_content(self, page: ProcessedPage) -> str:
        """Create searchable content string for a page."""
        # Combine title, content, headers, and code blocks
        searchable_parts = [
            f"TITLE: {page.title}",
            f"CONTENT: {page.content}",
        ]
        
        # Add code blocks with language information
        for code_block in page.code_blocks:
            searchable_parts.append(f"CODE_{code_block.language.upper()}: {code_block.content}")
        
        # Add sections as searchable metadata
        if page.sections:
            searchable_parts.append(f"SECTIONS: {' '.join(page.sections)}")
        
        # Add keywords
        if page.keywords:
            searchable_parts.append(f"KEYWORDS: {' '.join(page.keywords)}")
        
        return " ".join(searchable_parts)
    
    def _enhance_keyword_index(self, keywords_index: Dict[str, List[str]], 
                              pages: List[ProcessedPage]):
        """Enhance keyword index with additional terms."""
        # Add synonyms and related terms
        synonym_map = {
            'api': ['interface', 'endpoint', 'service'],
            'authentication': ['auth', 'login', 'credentials'],
            'configuration': ['config', 'settings', 'setup'],
            'installation': ['install', 'setup', 'deployment'],
            'tutorial': ['guide', 'walkthrough', 'example'],
            'reference': ['docs', 'documentation', 'manual'],
            'troubleshooting': ['debug', 'error', 'problem', 'issue'],
            'getting started': ['quickstart', 'introduction', 'overview']
        }
        
        # Add synonym mappings
        for keyword, synonyms in synonym_map.items():
            if keyword in keywords_index:
                for synonym in synonyms:
                    if synonym not in keywords_index:
                        keywords_index[synonym] = keywords_index[keyword].copy()
        
        # Add title-based keywords
        for page in pages:
            title_words = self._extract_words(page.title.lower())
            for word in title_words:
                if word not in self.stop_words and len(word) > 2:
                    if page.url not in keywords_index[word]:
                        keywords_index[word].append(page.url)
    
    def _enhance_topic_index(self, topics_index: Dict[str, List[str]], 
                            pages: List[ProcessedPage]):
        """Enhance topic index with inferred topics."""
        # Infer topics from URL patterns
        for page in pages:
            url_path = urlparse(page.url).path.lower()
            
            # Common documentation topics
            topic_patterns = {
                'getting-started': ['getting-started', 'quickstart', 'introduction'],
                'api': ['api', 'reference', 'endpoint'],
                'guides': ['guide', 'tutorial', 'walkthrough'],
                'examples': ['example', 'sample', 'demo'],
                'configuration': ['config', 'settings', 'setup'],
                'troubleshooting': ['troubleshoot', 'debug', 'error', 'faq'],
                'advanced': ['advanced', 'expert', 'deep-dive'],
                'concepts': ['concept', 'theory', 'fundamental']
            }
            
            for topic, patterns in topic_patterns.items():
                if any(pattern in url_path for pattern in patterns):
                    if page.url not in topics_index[topic]:
                        topics_index[topic].append(page.url)
        
        # Infer topics from content analysis
        self._infer_topics_from_content(topics_index, pages)
    
    def _infer_topics_from_content(self, topics_index: Dict[str, List[str]], 
                                  pages: List[ProcessedPage]):
        """Infer topics from content analysis."""
        # Define topic keywords
        topic_keywords = {
            'authentication': ['auth', 'login', 'password', 'token', 'oauth', 'jwt'],
            'database': ['database', 'sql', 'query', 'table', 'schema'],
            'security': ['security', 'encrypt', 'ssl', 'https', 'certificate'],
            'performance': ['performance', 'speed', 'optimize', 'cache', 'benchmark'],
            'deployment': ['deploy', 'production', 'server', 'hosting', 'cloud'],
            'testing': ['test', 'unit', 'integration', 'mock', 'assert'],
            'monitoring': ['monitor', 'log', 'metric', 'alert', 'dashboard'],
            'integration': ['integrate', 'webhook', 'callback', 'plugin']
        }
        
        for page in pages:
            content_lower = page.content.lower()
            
            for topic, keywords in topic_keywords.items():
                keyword_count = sum(1 for keyword in keywords if keyword in content_lower)
                
                # If page contains multiple keywords for a topic, add it to that topic
                if keyword_count >= 2:
                    if page.url not in topics_index[topic]:
                        topics_index[topic].append(page.url)
    
    def _extract_words(self, text: str) -> List[str]:
        """Extract words from text."""
        words = re.findall(r'\b[a-zA-Z]{2,}\b', text)
        return [word.lower() for word in words if word.lower() not in self.stop_words]
    
    def optimize_for_retrieval(self, content: ProcessedContent):
        """Optimizes data for MCP queries."""
        logger.info("Optimizing content for retrieval")
        
        # Create reverse indexes for faster lookups
        self._create_reverse_indexes(content)
        
        # Optimize search index for common query patterns
        self._optimize_search_patterns(content)
        
        # Create content summaries for quick previews
        self._create_content_summaries(content)
        
        # Build cross-reference maps
        self._build_cross_reference_maps(content)
        
        logger.info("Content optimization completed")
    
    def _create_reverse_indexes(self, content: ProcessedContent):
        """Create reverse indexes for faster lookups."""
        # Create URL to page mapping
        url_to_page = {page.url: page for page in content.pages}
        
        # Add to metadata for quick access
        if not hasattr(content.metadata, 'url_to_page_map'):
            content.metadata.url_to_page_map = url_to_page
    
    def _optimize_search_patterns(self, content: ProcessedContent):
        """Optimize for common search patterns."""
        # Create phrase indexes for common multi-word searches
        phrase_index = defaultdict(list)
        
        common_phrases = [
            'getting started', 'api reference', 'quick start', 'user guide',
            'installation guide', 'configuration options', 'best practices',
            'error handling', 'code examples', 'troubleshooting guide'
        ]
        
        for page in content.pages:
            page_text = f"{page.title} {page.content}".lower()
            
            for phrase in common_phrases:
                if phrase in page_text:
                    phrase_index[phrase].append(page.url)
        
        # Add phrase index to search index
        content.search_index.phrase_index = dict(phrase_index)
    
    def _create_content_summaries(self, content: ProcessedContent):
        """Create content summaries for quick previews."""
        summaries = {}
        
        for page in content.pages:
            # Create a summary from the first few sentences
            sentences = re.split(r'[.!?]+', page.content)
            summary_sentences = []
            char_count = 0
            
            for sentence in sentences:
                sentence = sentence.strip()
                if sentence and char_count + len(sentence) < 300:
                    summary_sentences.append(sentence)
                    char_count += len(sentence)
                else:
                    break
            
            summary = '. '.join(summary_sentences)
            if summary and not summary.endswith('.'):
                summary += '.'
            
            summaries[page.url] = summary or page.content[:200] + "..."
        
        # Add summaries to metadata
        content.metadata.page_summaries = summaries
    
    def _build_cross_reference_maps(self, content: ProcessedContent):
        """Build cross-reference maps for related content discovery."""
        # Build bidirectional reference map
        reference_map = defaultdict(set)
        
        for page in content.pages:
            for ref_url in page.cross_references:
                # Add forward reference
                reference_map[page.url].add(ref_url)
                # Add backward reference
                reference_map[ref_url].add(page.url)
        
        # Convert sets to lists for JSON serialization
        reference_map = {url: list(refs) for url, refs in reference_map.items()}
        
        # Add to metadata
        content.metadata.cross_reference_map = reference_map
        
        # Build section-based related content
        section_related = defaultdict(list)
        for page in content.pages:
            for section in page.sections:
                section_related[section].append(page.url)
        
        content.metadata.section_related_map = dict(section_related)