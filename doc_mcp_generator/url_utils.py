"""URL utilities for validation and robots.txt handling."""

import requests
import time
from urllib.parse import urljoin, urlparse, parse_qs
from urllib.robotparser import RobotFileParser
from typing import Optional, Set, List
import logging

logger = logging.getLogger(__name__)


class URLValidator:
    """Validates URLs and checks accessibility."""
    
    def __init__(self, timeout: int = 10, user_agent: str = "DocumentationMCPGenerator/0.1.0"):
        self.timeout = timeout
        self.user_agent = user_agent
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': user_agent})
        # Disable SSL verification to handle certificate issues
        self.session.verify = False
        # Suppress SSL warnings
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    def validate_url_format(self, url: str) -> bool:
        """Validate URL format."""
        try:
            parsed = urlparse(url)
            return bool(parsed.netloc and parsed.scheme in ('http', 'https'))
        except Exception:
            return False
    
    def check_url_accessibility(self, url: str) -> tuple[bool, Optional[str]]:
        """Check if URL is accessible."""
        try:
            response = self.session.head(url, timeout=self.timeout, allow_redirects=True, verify=False)
            
            if response.status_code == 200:
                return True, None
            elif response.status_code == 405:  # Method not allowed, try GET
                response = self.session.get(url, timeout=self.timeout, allow_redirects=True, verify=False)
                if response.status_code == 200:
                    return True, None
            
            return False, f"HTTP {response.status_code}: {response.reason}"
            
        except requests.exceptions.Timeout:
            return False, "Request timeout"
        except requests.exceptions.ConnectionError:
            return False, "Connection error"
        except requests.exceptions.RequestException as e:
            return False, f"Request error: {str(e)}"
    
    def validate_and_check_url(self, url: str) -> tuple[bool, Optional[str]]:
        """Validate URL format and check accessibility."""
        if not self.validate_url_format(url):
            return False, "Invalid URL format"
        
        return self.check_url_accessibility(url)
    
    def normalize_url(self, url: str) -> str:
        """Normalize URL by removing fragments and unnecessary parameters."""
        parsed = urlparse(url)
        
        # Remove fragment
        normalized = parsed._replace(fragment='').geturl()
        
        # Remove common tracking parameters
        tracking_params = {'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content'}
        if parsed.query:
            query_params = parse_qs(parsed.query)
            filtered_params = {k: v for k, v in query_params.items() if k not in tracking_params}
            if filtered_params:
                from urllib.parse import urlencode
                query_string = urlencode(filtered_params, doseq=True)
                normalized = parsed._replace(query=query_string, fragment='').geturl()
            else:
                normalized = parsed._replace(query='', fragment='').geturl()
        
        return normalized
    
    def is_same_domain(self, url1: str, url2: str) -> bool:
        """Check if two URLs are from the same domain."""
        try:
            domain1 = urlparse(url1).netloc.lower()
            domain2 = urlparse(url2).netloc.lower()
            return domain1 == domain2
        except Exception:
            return False


class RobotsTxtChecker:
    """Handles robots.txt parsing and compliance checking."""
    
    def __init__(self, user_agent: str = "DocumentationMCPGenerator/0.1.0", 
                 cache_duration: int = 3600):
        self.user_agent = user_agent
        self.cache_duration = cache_duration
        self._robots_cache = {}  # URL -> (RobotFileParser, timestamp)
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': user_agent})
        # Disable SSL verification to handle certificate issues
        self.session.verify = False
        # Suppress SSL warnings
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    def get_robots_txt_url(self, url: str) -> str:
        """Get robots.txt URL for a given URL."""
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    
    def fetch_robots_txt(self, base_url: str) -> Optional[RobotFileParser]:
        """Fetch and parse robots.txt for a domain."""
        robots_url = self.get_robots_txt_url(base_url)
        
        # Check cache
        if robots_url in self._robots_cache:
            robot_parser, timestamp = self._robots_cache[robots_url]
            if time.time() - timestamp < self.cache_duration:
                return robot_parser
        
        try:
            logger.debug(f"Fetching robots.txt from {robots_url}")
            response = self.session.get(robots_url, timeout=10, verify=False)
            
            robot_parser = RobotFileParser()
            robot_parser.set_url(robots_url)
            
            if response.status_code == 200:
                robot_parser.read()
                # Set the content manually since we already have it
                robot_parser.set_url(robots_url)
                lines = response.text.splitlines()
                robot_parser.read()
                
                # Cache the result
                self._robots_cache[robots_url] = (robot_parser, time.time())
                logger.debug(f"Successfully parsed robots.txt from {robots_url}")
                return robot_parser
            else:
                logger.debug(f"No robots.txt found at {robots_url} (HTTP {response.status_code})")
                # Create empty parser for domains without robots.txt
                robot_parser = RobotFileParser()
                robot_parser.set_url(robots_url)
                self._robots_cache[robots_url] = (robot_parser, time.time())
                return robot_parser
                
        except Exception as e:
            logger.warning(f"Error fetching robots.txt from {robots_url}: {str(e)}")
            # Create a permissive parser when we can't fetch robots.txt
            robot_parser = RobotFileParser()
            robot_parser.set_url(robots_url)
            # Cache the permissive result
            self._robots_cache[robots_url] = (robot_parser, time.time())
            return robot_parser
    
    def can_fetch(self, url: str, user_agent: Optional[str] = None) -> bool:
        """Check if the given URL can be fetched according to robots.txt."""
        if user_agent is None:
            user_agent = self.user_agent
        
        try:
            robot_parser = self.fetch_robots_txt(url)
            
            # If we couldn't fetch robots.txt, assume we can fetch
            if robot_parser is None:
                logger.debug(f"Could not fetch robots.txt for {url}, assuming allowed")
                return True
            
            can_fetch = robot_parser.can_fetch(user_agent, url)
            logger.debug(f"robots.txt check for {url}: {'allowed' if can_fetch else 'disallowed'}")
            return can_fetch
            
        except Exception as e:
            logger.warning(f"Error checking robots.txt for {url}: {str(e)}")
            # If there's an error, assume we can fetch to avoid blocking
            return True
    
    def get_crawl_delay(self, base_url: str, user_agent: Optional[str] = None) -> Optional[float]:
        """Get crawl delay from robots.txt."""
        if user_agent is None:
            user_agent = self.user_agent
        
        try:
            robot_parser = self.fetch_robots_txt(base_url)
            if robot_parser is None:
                return None
            
            delay = robot_parser.crawl_delay(user_agent)
            if delay is not None:
                logger.debug(f"Crawl delay for {base_url}: {delay} seconds")
                return float(delay)
            
        except Exception as e:
            logger.warning(f"Error getting crawl delay for {base_url}: {str(e)}")
        
        return None
    
    def get_sitemaps(self, base_url: str) -> List[str]:
        """Get sitemap URLs from robots.txt."""
        try:
            robot_parser = self.fetch_robots_txt(base_url)
            if robot_parser is None:
                return []
            
            # Note: RobotFileParser doesn't have a direct method for sitemaps
            # We'll need to parse the robots.txt content manually
            robots_url = self.get_robots_txt_url(base_url)
            response = self.session.get(robots_url, timeout=10, verify=False)
            
            if response.status_code != 200:
                return []
            
            sitemaps = []
            for line in response.text.splitlines():
                line = line.strip()
                if line.lower().startswith('sitemap:'):
                    sitemap_url = line[8:].strip()  # Remove 'sitemap:' prefix
                    if sitemap_url:
                        sitemaps.append(sitemap_url)
            
            logger.debug(f"Found {len(sitemaps)} sitemaps in robots.txt for {base_url}")
            return sitemaps
            
        except Exception as e:
            logger.warning(f"Error getting sitemaps from robots.txt for {base_url}: {str(e)}")
            return []


class URLFilter:
    """Filters URLs based on patterns and rules."""
    
    def __init__(self, include_patterns: List[str] = None, 
                 exclude_patterns: List[str] = None):
        self.include_patterns = include_patterns or []
        self.exclude_patterns = exclude_patterns or []
        
        # Common patterns to exclude by default
        self.default_exclude_patterns = [
            r'\.pdf$', r'\.doc$', r'\.docx$', r'\.xls$', r'\.xlsx$',
            r'\.ppt$', r'\.pptx$', r'\.zip$', r'\.tar$', r'\.gz$',
            r'\.jpg$', r'\.jpeg$', r'\.png$', r'\.gif$', r'\.svg$',
            r'\.css$', r'\.js$', r'\.ico$', r'\.xml$', r'\.json$',
            r'/api/', r'/admin/', r'/login', r'/logout', r'/search',
            r'\?', r'#'  # URLs with query parameters or fragments
        ]
    
    def should_crawl_url(self, url: str, base_domain: str) -> bool:
        """Determine if a URL should be crawled."""
        import re
        
        # Must be same domain
        if not URLValidator().is_same_domain(url, base_domain):
            return False
        
        # Check exclude patterns first
        all_exclude_patterns = self.exclude_patterns + self.default_exclude_patterns
        for pattern in all_exclude_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                return False
        
        # If include patterns are specified, URL must match at least one
        if self.include_patterns:
            for pattern in self.include_patterns:
                if re.search(pattern, url, re.IGNORECASE):
                    return True
            return False
        
        return True
    
    def filter_urls(self, urls: List[str], base_domain: str) -> List[str]:
        """Filter a list of URLs based on crawling rules."""
        return [url for url in urls if self.should_crawl_url(url, base_domain)]