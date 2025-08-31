"""Web scraping components for documentation sites."""

import logging
from typing import List, Dict, Any, Optional
from .models import ScrapedPage, ScrapingConfig
from .url_utils import URLValidator, RobotsTxtChecker, URLFilter

logger = logging.getLogger(__name__)


class DocumentationScraper:
    """Main scraper orchestrator."""
    
    def __init__(self, config: ScrapingConfig):
        self.config = config
        self.url_validator = URLValidator(user_agent=config.user_agent)
        self.robots_checker = RobotsTxtChecker(user_agent=config.user_agent)
        self.url_filter = URLFilter(
            include_patterns=config.include_patterns,
            exclude_patterns=config.exclude_patterns
        )
        self.page_extractor = PageExtractor(config)
        self.link_discoverer = LinkDiscoverer(config)
        
        # Crawling state
        self.visited_urls = set()
        self.failed_urls = set()
        self.scraped_pages = []
        
        # Error tracking
        self.consecutive_failures = 0
        self.max_consecutive_failures = 3  # Stop after 3 consecutive failures
        self.total_failures = 0
        self.max_total_failures = 10  # Stop if more than 10 total failures
        
        # Rate limiting
        self.last_request_time = 0
        self.request_delay = 1.0 / config.rate_limit
    
    def crawl_site(self, url: str) -> List[ScrapedPage]:
        """Main crawling method."""
        logger.info(f"Starting crawl of {url} with max depth {self.config.max_depth}")
        
        # Validate starting URL
        is_valid, error_msg = self.validate_start_url(url)
        if not is_valid:
            logger.error(f"Invalid start URL: {error_msg}")
            return []
        
        # Initialize crawling queue with starting URL
        from collections import deque
        crawl_queue = deque([(url, 0)])  # (url, depth)
        
        # Get crawl delay from robots.txt if available and if we're respecting robots.txt
        if self.config.respect_robots_txt:
            robots_delay = self.robots_checker.get_crawl_delay(url)
            if robots_delay and robots_delay > self.request_delay:
                self.request_delay = robots_delay
                logger.info(f"Using robots.txt crawl delay: {robots_delay} seconds")
        else:
            logger.info("Skipping robots.txt crawl delay check (robots.txt disabled)")
        
        # Crawl pages breadth-first
        import time
        start_time = time.time()
        max_crawl_time = 300  # 5 minutes max
        processed_count = 0
        
        while crawl_queue:
            current_url, depth = crawl_queue.popleft()
            processed_count += 1
            
            # Skip if already visited or failed
            if current_url in self.visited_urls or current_url in self.failed_urls:
                continue
            
            # Check for timeout
            if time.time() - start_time > max_crawl_time:
                logger.error(f"Crawl timeout after {max_crawl_time} seconds. Stopping.")
                print(f"⏰ Timeout: Stopping crawl after {max_crawl_time} seconds")
                break
            
            # Skip if max depth exceeded
            if depth > self.config.max_depth:
                logger.debug(f"Skipping {current_url} - max depth exceeded")
                continue
            
            # Rate limiting
            self._apply_rate_limit()
            
            # Extract page content
            logger.info(f"Crawling {current_url} (depth {depth})")
            print(f"🔍 Crawling: {current_url}")  # Immediate console feedback
            scraped_page = self.page_extractor.extract_page_content(current_url)
            
            # If this is the first page and it fails, stop immediately
            if scraped_page is None and len(self.visited_urls) == 0 and len(self.failed_urls) == 0:
                logger.error(f"Failed to crawl the starting page {current_url}. Stopping immediately.")
                self.failed_urls.add(current_url)
                break
            
            if scraped_page:
                self.scraped_pages.append(scraped_page)
                self.visited_urls.add(current_url)
                self.consecutive_failures = 0  # Reset failure counter on success
                
                # Discover new links if not at max depth
                if depth < self.config.max_depth:
                    new_links = self.link_discoverer.discover_links_from_page(
                        scraped_page, current_url
                    )
                    
                    # Add new links to queue
                    for link in new_links:
                        if link not in self.visited_urls and link not in self.failed_urls:
                            crawl_queue.append((link, depth + 1))
                            logger.debug(f"Added to queue: {link} (depth {depth + 1})")
                
                logger.info(f"Successfully crawled {current_url}")
                print(f"✅ Success: {current_url} ({len(self.scraped_pages)} pages so far)")
            else:
                self.failed_urls.add(current_url)
                self.consecutive_failures += 1
                self.total_failures += 1
                logger.warning(f"Failed to crawl {current_url} (consecutive: {self.consecutive_failures}, total: {self.total_failures})")
                print(f"❌ Failed: {current_url}")
                
                # Stop immediately if first 3 pages all fail (likely systematic issue)
                total_attempts = len(self.visited_urls) + len(self.failed_urls)
                if total_attempts <= 3 and len(self.scraped_pages) == 0:
                    logger.error(f"All of the first {total_attempts} pages failed. This indicates a systematic issue (SSL, robots.txt, etc.). Stopping crawl.")
                    break
                
                # Stop if too many consecutive failures
                if self.consecutive_failures >= self.max_consecutive_failures:
                    logger.error(f"Stopping crawl after {self.consecutive_failures} consecutive failures")
                    break
                
                # Stop if too many total failures
                if self.total_failures >= self.max_total_failures:
                    logger.error(f"Stopping crawl after {self.total_failures} total failures")
                    break
        
        logger.info(f"Crawling completed. Scraped {len(self.scraped_pages)} pages, "
                   f"failed {len(self.failed_urls)} pages")
        
        return self.scraped_pages
    
    def validate_start_url(self, url: str) -> tuple[bool, Optional[str]]:
        """Validate the starting URL."""
        # Validate URL format and accessibility
        is_valid, error_msg = self.url_validator.validate_and_check_url(url)
        if not is_valid:
            return False, error_msg
        
        # Check robots.txt if required
        if self.config.respect_robots_txt:
            try:
                if not self.robots_checker.can_fetch(url):
                    return False, "URL is disallowed by robots.txt"
            except Exception as e:
                # If robots.txt check fails due to SSL or other issues, fail immediately
                if "certificate verify failed" in str(e).lower() or "ssl" in str(e).lower():
                    return False, f"SSL certificate error: {str(e)}. Use --no-robots-txt or --test-mode to bypass."
                return False, f"Robots.txt check failed: {str(e)}"
        
        return True, None
    
    def _apply_rate_limit(self):
        """Apply rate limiting between requests."""
        import time
        
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.request_delay:
            sleep_time = self.request_delay - time_since_last
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def get_crawl_statistics(self) -> Dict[str, Any]:
        """Get crawling statistics."""
        return {
            'total_pages_scraped': len(self.scraped_pages),
            'total_pages_failed': len(self.failed_urls),
            'total_urls_visited': len(self.visited_urls),
            'success_rate': len(self.scraped_pages) / max(len(self.visited_urls) + len(self.failed_urls), 1),
            'failed_urls': list(self.failed_urls)
        }


class PageExtractor:
    """Extracts content from individual pages."""
    
    def __init__(self, config: ScrapingConfig):
        self.config = config
        self.url_validator = URLValidator(user_agent=config.user_agent)
        self.session = self._create_session()
    
    def _create_session(self):
        """Create a requests session with proper configuration."""
        import requests
        import urllib3
        
        # Suppress SSL warnings
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        
        session = requests.Session()
        session.headers.update({
            'User-Agent': self.config.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # Disable SSL verification to handle certificate issues
        session.verify = False
        
        return session
    
    def extract_page_content(self, url: str) -> Optional[ScrapedPage]:
        """Extracts clean text from a page."""
        try:
            logger.info(f"Extracting content from: {url}")
            
            # Fetch the page with shorter timeout
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            # Parse the HTML
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract page components
            title = self._extract_title(soup)
            content = self._extract_main_content(soup)
            headers = self._extract_headers(soup)
            code_blocks = self._extract_code_blocks(soup)
            links = self._extract_links(soup, url)
            metadata = self._extract_metadata(soup, response)
            
            # Create ScrapedPage object
            from datetime import datetime
            scraped_page = ScrapedPage(
                url=url,
                title=title,
                content=content,
                headers=headers,
                code_blocks=code_blocks,
                links=links,
                metadata=metadata,
                timestamp=datetime.now()
            )
            
            logger.debug(f"Successfully extracted content from {url}: {len(content)} chars")
            return scraped_page
            
        except Exception as e:
            error_msg = str(e).lower()
            logger.error(f"Error extracting content from {url}: {str(e)}")
            
            # Check for critical errors that should stop the crawl
            if any(critical in error_msg for critical in [
                "certificate verify failed", "ssl", "connection error", 
                "timeout", "name or service not known", "nodename nor servname provided"
            ]):
                logger.error(f"Critical network error detected. This will likely affect all pages.")
                
            if "codeblock" in error_msg:
                logger.error(f"CodeBlock processing error - this should have been fixed")
            return None
    
    def _extract_title(self, soup) -> str:
        """Extract page title."""
        # Try different title sources in order of preference
        title_selectors = [
            'h1',
            'title',
            '.page-title',
            '.main-title',
            '[data-title]'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text(strip=True)
                if title:
                    return title
        
        return "Untitled Page"
    
    def _extract_main_content(self, soup) -> str:
        """Extract main content while removing navigation and other noise."""
        # Remove unwanted elements
        self._remove_unwanted_elements(soup)
        
        # Try to find main content area
        main_content = self._find_main_content_area(soup)
        
        if main_content:
            # Clean and extract text
            text = self._clean_text(main_content.get_text(separator='\n', strip=True))
        else:
            # Fallback to body content
            body = soup.find('body')
            if body:
                text = self._clean_text(body.get_text(separator='\n', strip=True))
            else:
                text = self._clean_text(soup.get_text(separator='\n', strip=True))
        
        return text
    
    def _remove_unwanted_elements(self, soup):
        """Remove navigation, footer, and other unwanted elements."""
        # Default selectors to remove
        unwanted_selectors = [
            'nav', 'footer', 'header', 'aside',
            '.navigation', '.nav', '.navbar', '.menu',
            '.footer', '.header', '.sidebar', '.aside',
            '.breadcrumb', '.breadcrumbs',
            '.social', '.share', '.sharing',
            '.advertisement', '.ads', '.ad',
            '.popup', '.modal', '.overlay',
            'script', 'style', 'noscript',
            '.toc', '#toc', '.table-of-contents',
            '.edit-page', '.edit-link',
            '.print', '.print-link'
        ]
        
        # Add user-defined exclude patterns
        unwanted_selectors.extend(self.config.exclude_patterns)
        
        # Remove unwanted elements
        for selector in unwanted_selectors:
            for element in soup.select(selector):
                element.decompose()
    
    def _find_main_content_area(self, soup):
        """Find the main content area of the page."""
        # Try different main content selectors in order of preference
        main_selectors = [
            'main',
            '[role="main"]',
            '.main-content',
            '.content',
            '.page-content',
            '.article-content',
            '.post-content',
            '.documentation',
            '.docs-content',
            '#content',
            '#main-content',
            '.container .content',
            'article'
        ]
        
        for selector in main_selectors:
            element = soup.select_one(selector)
            if element:
                return element
        
        return None
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text."""
        import re
        
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)  # Multiple newlines to double
        text = re.sub(r'[ \t]+', ' ', text)  # Multiple spaces/tabs to single space
        text = re.sub(r'^\s+|\s+$', '', text, flags=re.MULTILINE)  # Trim lines
        
        # Remove common noise patterns
        text = re.sub(r'Skip to (?:main )?content', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Table of contents?', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Edit this page', '', text, flags=re.IGNORECASE)
        
        return text.strip()
    
    def _extract_headers(self, soup) -> List[str]:
        """Extract all headers from the page."""
        headers = []
        for level in range(1, 7):  # h1 to h6
            for header in soup.find_all(f'h{level}'):
                header_text = header.get_text(strip=True)
                if header_text:
                    headers.append(header_text)
        return headers
    
    def _extract_code_blocks(self, soup) -> List:
        """Extract code blocks from the page."""
        from .models import CodeBlock
        code_blocks = []
        processed_elements = set()
        
        # Find code blocks in various formats
        code_selectors = [
            'pre code',
            'pre',
            '.highlight code',
            '.code-block',
            '.codehilite',
            '[class*="language-"]',
            '[class*="lang-"]'
        ]
        
        for selector in code_selectors:
            for element in soup.select(selector):
                # Skip if already processed (nested elements)
                if element in processed_elements:
                    continue
                
                code_text = element.get_text()
                if not code_text.strip():
                    continue
                
                # Try to determine language
                language = self._detect_code_language(element)
                
                code_block = CodeBlock(
                    language=language,
                    content=code_text.strip()
                )
                code_blocks.append(code_block)
                processed_elements.add(element)
        
        return code_blocks
    
    def _detect_code_language(self, element) -> str:
        """Detect programming language from code element."""
        # Check class attributes for language hints
        classes = element.get('class', [])
        for class_name in classes:
            if class_name.startswith('language-'):
                return class_name[9:]  # Remove 'language-' prefix
            elif class_name.startswith('lang-'):
                return class_name[5:]   # Remove 'lang-' prefix
            elif class_name in ['python', 'javascript', 'java', 'cpp', 'c', 'go', 'rust', 'php']:
                return class_name
        
        # Check parent element
        parent = element.parent
        if parent:
            parent_classes = parent.get('class', [])
            for class_name in parent_classes:
                if class_name.startswith('language-'):
                    return class_name[9:]
                elif class_name.startswith('lang-'):
                    return class_name[5:]
        
        # Check data attributes
        lang_attrs = ['data-lang', 'data-language']
        for attr in lang_attrs:
            lang = element.get(attr)
            if lang:
                return lang
        
        return 'text'  # Default to plain text
    
    def _extract_links(self, soup, base_url: str) -> List[str]:
        """Extract all links from the page."""
        from urllib.parse import urljoin, urlparse
        
        links = []
        base_domain = urlparse(base_url).netloc
        
        for link in soup.find_all('a', href=True):
            href = link['href'].strip()
            
            # Skip empty hrefs, javascript links, mailto, tel, etc.
            if not href or href.startswith(('#', 'javascript:', 'mailto:', 'tel:', 'ftp:')):
                continue
            
            # Skip external links that are clearly not documentation
            if href.startswith('http') and not href.startswith(('http://' + base_domain, 'https://' + base_domain)):
                continue
            
            try:
                # Convert relative URLs to absolute
                absolute_url = urljoin(base_url, href)
                parsed_url = urlparse(absolute_url)
                
                # Only include links from the same domain
                if parsed_url.netloc != base_domain:
                    continue
                
                # Skip common non-content URLs
                path = parsed_url.path.lower()
                if any(skip in path for skip in ['/login', '/logout', '/register', '/signup', 
                                               '/search', '/contact', '/about', '/privacy',
                                               '/terms', '/legal', '/support', '/help',
                                               '.pdf', '.zip', '.tar', '.gz', '.exe',
                                               '/edit', '/delete', '/admin']):
                    continue
                
                # Skip URLs that look like API endpoints or non-documentation
                if any(skip in path for skip in ['/api/', '/v1/', '/v2/', '/webhook', 
                                               '/callback', '/response', '/request']):
                    continue
                
                # Skip URLs that are just single words (likely navigation elements, not content)
                path_parts = [part for part in path.split('/') if part]
                if len(path_parts) == 1 and len(path_parts[0]) < 15 and not any(char in path_parts[0] for char in ['-', '_', '.']):
                    logger.debug(f"Skipping single-word URL: {absolute_url}")
                    continue
                
                # Only include URLs that look like documentation paths
                if not any(doc_indicator in path for doc_indicator in [
                    '/docs/', '/doc/', '/guide/', '/tutorial/', '/reference/', 
                    '/api/', '/manual/', '/wiki/', '.html', '.md', '/concepts/',
                    '/getting-started/', '/quickstart/', '/examples/', '/tasks/'
                ]) and len(path_parts) < 2:
                    logger.debug(f"Skipping non-documentation URL: {absolute_url}")
                    continue
                
                normalized_url = self.url_validator.normalize_url(absolute_url)
                if normalized_url not in links and self.url_validator.validate_url_format(normalized_url):
                    links.append(normalized_url)
                    
            except Exception as e:
                logger.debug(f"Skipping invalid URL {href}: {str(e)}")
                continue
        
        return links
    
    def _extract_metadata(self, soup, response) -> Dict[str, Any]:
        """Extract metadata from the page."""
        metadata = {}
        
        # Basic response metadata
        metadata['status_code'] = response.status_code
        metadata['content_type'] = response.headers.get('content-type', '')
        metadata['content_length'] = len(response.content)
        
        # HTML metadata
        metadata['lang'] = soup.get('lang', '')
        
        # Meta tags
        meta_tags = {}
        for meta in soup.find_all('meta'):
            name = meta.get('name') or meta.get('property') or meta.get('http-equiv')
            content = meta.get('content')
            if name and content:
                meta_tags[name] = content
        
        metadata['meta_tags'] = meta_tags
        
        # Structured data (JSON-LD)
        json_ld_scripts = soup.find_all('script', type='application/ld+json')
        if json_ld_scripts:
            import json
            structured_data = []
            for script in json_ld_scripts:
                try:
                    data = json.loads(script.string)
                    structured_data.append(data)
                except (json.JSONDecodeError, AttributeError):
                    pass
            metadata['structured_data'] = structured_data
        
        return metadata


class LinkDiscoverer:
    """Finds and validates internal links."""
    
    def __init__(self, config: ScrapingConfig):
        self.config = config
        self.url_validator = URLValidator(user_agent=config.user_agent)
        self.robots_checker = RobotsTxtChecker(user_agent=config.user_agent)
        self.url_filter = URLFilter(
            include_patterns=config.include_patterns,
            exclude_patterns=config.exclude_patterns
        )
    
    def discover_links_from_page(self, scraped_page: ScrapedPage, base_url: str) -> List[str]:
        """Discover and validate links from a scraped page."""
        # Get links already extracted by PageExtractor
        raw_links = scraped_page.links
        
        # Skip content-based link discovery as it generates too many false positives
        # content_links = self._discover_links_from_content(scraped_page.content, base_url)
        
        # Use only HTML-extracted links
        all_links = list(set(raw_links))
        
        # Validate and filter
        valid_links = self.validate_and_filter_urls(all_links, base_url)
        
        logger.debug(f"Discovered {len(all_links)} total links, {len(valid_links)} valid links from {scraped_page.url}")
        
        return valid_links
    
    def discover_links(self, page_content: str, base_url: str) -> List[str]:
        """Finds internal documentation links from HTML content."""
        from bs4 import BeautifulSoup
        from urllib.parse import urljoin, urlparse
        
        soup = BeautifulSoup(page_content, 'html.parser')
        links = []
        base_domain = urlparse(base_url).netloc
        
        # Find all anchor tags with href attributes
        for link in soup.find_all('a', href=True):
            href = link['href']
            
            # Skip empty hrefs
            if not href.strip():
                continue
            
            # Convert relative URLs to absolute
            absolute_url = urljoin(base_url, href)
            
            # Only include links from the same domain
            if urlparse(absolute_url).netloc == base_domain:
                normalized_url = self.url_validator.normalize_url(absolute_url)
                if normalized_url not in links:
                    links.append(normalized_url)
        
        # Also look for links in common documentation patterns
        doc_links = self._find_documentation_links(soup, base_url)
        links.extend(doc_links)
        
        return list(set(links))  # Remove duplicates
    
    def _discover_links_from_content(self, content: str, base_url: str) -> List[str]:
        """Discover links from text content using patterns."""
        import re
        from urllib.parse import urljoin, urlparse
        
        links = []
        base_domain = urlparse(base_url).netloc
        
        # More restrictive pattern for URLs - only match paths that look like real URLs
        # Must have at least 2 path segments or end with common file extensions
        url_pattern = r'https?://[^\s<>"\']+|/[a-zA-Z0-9][a-zA-Z0-9\-_/]*(?:/[a-zA-Z0-9\-_]+)+(?:\.[a-zA-Z]{2,5})?'
        
        for match in re.finditer(url_pattern, content):
            url = match.group().strip()
            
            # Skip if it's just a single word after /
            if url.startswith('/') and '/' not in url[1:]:
                continue
                
            # Skip if it looks like a random word (no path structure)
            if url.startswith('/') and not any(char in url[1:] for char in ['/', '.', '-', '_']):
                continue
            
            # Convert relative URLs to absolute
            if url.startswith('/'):
                absolute_url = urljoin(base_url, url)
            else:
                absolute_url = url
            
            # Only include links from the same domain
            try:
                parsed = urlparse(absolute_url)
                if parsed.netloc == base_domain and parsed.path != '/':
                    # Additional validation - path should look like a real documentation path
                    path = parsed.path.lower()
                    if any(doc_indicator in path for doc_indicator in [
                        '/docs/', '/doc/', '/guide/', '/tutorial/', '/reference/', 
                        '/api/', '/help/', '/manual/', '/wiki/', '.html', '.md'
                    ]):
                        normalized_url = self.url_validator.normalize_url(absolute_url)
                        links.append(normalized_url)
            except Exception:
                continue  # Skip malformed URLs
        
        return links
    
    def _find_documentation_links(self, soup, base_url: str) -> List[str]:
        """Find links using documentation-specific patterns."""
        from urllib.parse import urljoin, urlparse
        
        links = []
        base_domain = urlparse(base_url).netloc
        
        # Look for navigation menus
        nav_selectors = [
            'nav a[href]',
            '.navigation a[href]',
            '.nav a[href]',
            '.menu a[href]',
            '.sidebar a[href]',
            '.toc a[href]',
            '.table-of-contents a[href]'
        ]
        
        for selector in nav_selectors:
            for link in soup.select(selector):
                href = link.get('href')
                if href:
                    absolute_url = urljoin(base_url, href)
                    if urlparse(absolute_url).netloc == base_domain:
                        normalized_url = self.url_validator.normalize_url(absolute_url)
                        links.append(normalized_url)
        
        # Look for "next" and "previous" links
        next_prev_selectors = [
            'a[rel="next"]',
            'a[rel="prev"]',
            'a[rel="previous"]',
            '.next-page a[href]',
            '.prev-page a[href]',
            '.previous-page a[href]',
            '.pagination a[href]'
        ]
        
        for selector in next_prev_selectors:
            for link in soup.select(selector):
                href = link.get('href')
                if href:
                    absolute_url = urljoin(base_url, href)
                    if urlparse(absolute_url).netloc == base_domain:
                        normalized_url = self.url_validator.normalize_url(absolute_url)
                        links.append(normalized_url)
        
        # Look for breadcrumb links
        breadcrumb_selectors = [
            '.breadcrumb a[href]',
            '.breadcrumbs a[href]',
            '[aria-label="breadcrumb"] a[href]'
        ]
        
        for selector in breadcrumb_selectors:
            for link in soup.select(selector):
                href = link.get('href')
                if href:
                    absolute_url = urljoin(base_url, href)
                    if urlparse(absolute_url).netloc == base_domain:
                        normalized_url = self.url_validator.normalize_url(absolute_url)
                        links.append(normalized_url)
        
        return list(set(links))  # Remove duplicates
    
    def respect_robots_txt(self, url: str) -> bool:
        """Checks robots.txt compliance."""
        if not self.config.respect_robots_txt:
            return True
        
        return self.robots_checker.can_fetch(url)
    
    def validate_and_filter_urls(self, urls: List[str], base_domain: str) -> List[str]:
        """Validate and filter URLs for crawling."""
        valid_urls = []
        
        for url in urls:
            # Normalize URL
            normalized_url = self.url_validator.normalize_url(url)
            
            # Check if URL should be crawled based on patterns
            if not self.url_filter.should_crawl_url(normalized_url, base_domain):
                logger.debug(f"URL filtered out by patterns: {normalized_url}")
                continue
            
            # Check robots.txt compliance
            if not self.respect_robots_txt(normalized_url):
                logger.debug(f"URL disallowed by robots.txt: {normalized_url}")
                continue
            
            valid_urls.append(normalized_url)
        
        return valid_urls
    
    def prioritize_urls(self, urls: List[str], base_url: str) -> List[str]:
        """Prioritize URLs for crawling based on documentation patterns."""
        from urllib.parse import urlparse
        
        # Define priority patterns (higher score = higher priority)
        priority_patterns = [
            (r'/docs?/', 10),
            (r'/documentation/', 10),
            (r'/guide/', 8),
            (r'/tutorial/', 8),
            (r'/api/', 7),
            (r'/reference/', 7),
            (r'/getting-started/', 9),
            (r'/quickstart/', 9),
            (r'/overview/', 6),
            (r'/introduction/', 6),
            (r'/index', 5),
            (r'/readme', 5)
        ]
        
        def calculate_priority(url: str) -> int:
            import re
            score = 0
            url_path = urlparse(url).path.lower()
            
            for pattern, points in priority_patterns:
                if re.search(pattern, url_path):
                    score += points
            
            # Prefer shorter paths (likely more important)
            path_depth = len([p for p in url_path.split('/') if p])
            score += max(0, 10 - path_depth)
            
            return score
        
        # Sort URLs by priority (highest first)
        prioritized = sorted(urls, key=calculate_priority, reverse=True)
        
        logger.debug(f"Prioritized {len(urls)} URLs for crawling")
        return prioritized