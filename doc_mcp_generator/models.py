"""Data models for the Documentation MCP Generator."""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Any, Optional


@dataclass
class CodeBlock:
    """Represents a code block found in documentation."""
    language: str
    content: str
    line_number: Optional[int] = None


@dataclass
class ScrapedPage:
    """Represents a scraped documentation page."""
    url: str
    title: str
    content: str
    headers: List[str]
    code_blocks: List[CodeBlock]
    links: List[str]
    metadata: Dict[str, Any]
    timestamp: datetime


@dataclass
class ContentHierarchy:
    """Represents the hierarchical structure of documentation."""
    root_sections: List[str]
    section_tree: Dict[str, List[str]]
    page_sections: Dict[str, List[str]]


@dataclass
class SearchIndex:
    """Represents searchable indexes for documentation content."""
    keywords: Dict[str, List[str]]  # keyword -> list of page URLs
    topics: Dict[str, List[str]]    # topic -> list of page URLs
    full_text_index: Dict[str, str] # page URL -> searchable content


@dataclass
class ContentMetadata:
    """Metadata about the processed content."""
    total_pages: int
    total_sections: int
    source_url: str
    processing_timestamp: datetime
    content_hash: str


@dataclass
class ProcessedPage:
    """Represents a processed documentation page."""
    url: str
    title: str
    content: str
    sections: List[str]
    keywords: List[str]
    code_blocks: List[CodeBlock]
    cross_references: List[str]
    metadata: Dict[str, Any]


@dataclass
class ProcessedContent:
    """Represents the complete processed documentation."""
    pages: List[ProcessedPage]
    hierarchy: ContentHierarchy
    search_index: SearchIndex
    metadata: ContentMetadata


@dataclass
class MCPServerConfig:
    """Configuration for the generated MCP server."""
    name: str
    description: str
    version: str
    content_source: str
    search_capabilities: List[str]
    dependencies: List[str]


@dataclass
class ScrapingConfig:
    """Configuration for the web scraping process."""
    url: str
    max_depth: int = 5
    rate_limit: float = 1.0  # requests per second
    exclude_patterns: List[str] = None
    include_patterns: List[str] = None
    respect_robots_txt: bool = True
    user_agent: str = "DocumentationMCPGenerator/0.1.0"
    
    def __post_init__(self):
        if self.exclude_patterns is None:
            self.exclude_patterns = []
        if self.include_patterns is None:
            self.include_patterns = []


@dataclass
class GeneratorConfig:
    """Configuration for MCP server generation."""
    output_dir: str
    server_name: str
    server_description: str = ""
    include_search: bool = True
    include_logging: bool = True
    python_version: str = "3.8+"