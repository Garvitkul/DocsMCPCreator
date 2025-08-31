"""Advanced code generation system for MCP servers."""

import os
import stat
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from jinja2 import Environment, BaseLoader, Template

logger = logging.getLogger(__name__)


class StringTemplateLoader(BaseLoader):
    """Custom Jinja2 loader for string templates."""
    
    def __init__(self, templates: Dict[str, str]):
        self.templates = templates
    
    def get_source(self, environment: Environment, template: str):
        if template not in self.templates:
            raise FileNotFoundError(f"Template {template} not found")
        
        source = self.templates[template]
        return source, None, lambda: True


class CodeGenerator:
    """Advanced code generation system with templating support."""
    
    def __init__(self):
        self.templates = {}
        self.jinja_env = None
        self._setup_templates()
    
    def _setup_templates(self):
        """Set up Jinja2 templates for code generation."""
        self.templates = {
            "server_main": self._get_server_main_template(),
            "tool_handler": self._get_tool_handler_template(),
            "search_engine": self._get_search_engine_template(),
            "config_loader": self._get_config_loader_template(),
            "test_suite": self._get_test_suite_template()
        }
        
        # Create Jinja2 environment
        loader = StringTemplateLoader(self.templates)
        self.jinja_env = Environment(loader=loader, trim_blocks=True, lstrip_blocks=True)
    
    def generate_server_code(self, config: Dict[str, Any], 
                           processed_content: Any) -> Dict[str, str]:
        """Generate complete server code with advanced features."""
        
        # Prepare template context
        context = self._prepare_template_context(config, processed_content)
        
        # Generate code files
        generated_files = {}
        
        # Main server file
        server_template = self.jinja_env.get_template("server_main")
        generated_files["server.py"] = server_template.render(context)
        
        # Tool handler module
        tool_template = self.jinja_env.get_template("tool_handler")
        generated_files["tools.py"] = tool_template.render(context)
        
        # Search engine module
        search_template = self.jinja_env.get_template("search_engine")
        generated_files["search.py"] = search_template.render(context)
        
        # Configuration loader
        config_template = self.jinja_env.get_template("config_loader")
        generated_files["config.py"] = config_template.render(context)
        
        # Test suite
        test_template = self.jinja_env.get_template("test_suite")
        generated_files["tests/test_server.py"] = test_template.render(context)
        
        return generated_files
    
    def _prepare_template_context(self, config: Dict[str, Any], 
                                processed_content: Any) -> Dict[str, Any]:
        """Prepare context for template rendering."""
        
        # Extract content statistics
        content_stats = self._analyze_content(processed_content)
        
        # Prepare search capabilities
        search_capabilities = self._determine_search_capabilities(processed_content)
        
        # Generate tool configurations
        tool_configs = self._generate_tool_configs(processed_content)
        
        context = {
            "server_name": config.get("server_name", "documentation-server"),
            "server_description": config.get("server_description", "Generated MCP server"),
            "version": config.get("version", "1.0.0"),
            "content_stats": content_stats,
            "search_capabilities": search_capabilities,
            "tool_configs": tool_configs,
            "has_code_blocks": content_stats.get("has_code_blocks", False),
            "has_images": content_stats.get("has_images", False),
            "sections": content_stats.get("sections", []),
            "total_pages": content_stats.get("total_pages", 0),
            "languages": content_stats.get("languages", []),
            "enable_caching": config.get("enable_caching", True),
            "enable_analytics": config.get("enable_analytics", False),
            "log_level": config.get("log_level", "INFO")
        }
        
        return context
    
    def _analyze_content(self, processed_content: Any) -> Dict[str, Any]:
        """Analyze processed content to determine generation parameters."""
        stats = {
            "total_pages": 0,
            "has_code_blocks": False,
            "has_images": False,
            "sections": [],
            "languages": set(),
            "avg_content_length": 0,
            "max_content_length": 0
        }
        
        if not processed_content or not hasattr(processed_content, 'pages'):
            return stats
        
        total_length = 0
        max_length = 0
        
        for page in processed_content.pages:
            stats["total_pages"] += 1
            
            # Check for code blocks
            if page.code_blocks:
                stats["has_code_blocks"] = True
                for code_block in page.code_blocks:
                    stats["languages"].add(code_block.language)
            
            # Collect sections
            if page.sections:
                stats["sections"].extend(page.sections)
            
            # Content length analysis
            content_length = len(page.content)
            total_length += content_length
            max_length = max(max_length, content_length)
        
        # Calculate averages and finalize stats
        if stats["total_pages"] > 0:
            stats["avg_content_length"] = total_length // stats["total_pages"]
        
        stats["max_content_length"] = max_length
        stats["sections"] = list(set(stats["sections"]))  # Remove duplicates
        stats["languages"] = list(stats["languages"])
        
        return stats
    
    def _determine_search_capabilities(self, processed_content: Any) -> List[str]:
        """Determine what search capabilities to enable."""
        capabilities = ["keyword", "full_text"]
        
        if processed_content and hasattr(processed_content, 'search_index'):
            if hasattr(processed_content.search_index, 'topics'):
                capabilities.append("topic")
            
            if hasattr(processed_content.search_index, 'phrase_index'):
                capabilities.append("phrase")
        
        return capabilities
    
    def _generate_tool_configs(self, processed_content: Any) -> List[Dict[str, Any]]:
        """Generate tool configurations based on content."""
        tools = [
            {
                "name": "search_documentation",
                "description": "Search through documentation content",
                "enabled": True,
                "priority": 1
            },
            {
                "name": "get_page_content",
                "description": "Get full content of a documentation page",
                "enabled": True,
                "priority": 2
            },
            {
                "name": "list_sections",
                "description": "List all documentation sections",
                "enabled": True,
                "priority": 3
            },
            {
                "name": "get_related_pages",
                "description": "Find related pages",
                "enabled": True,
                "priority": 4
            }
        ]
        
        # Add conditional tools based on content
        if processed_content and hasattr(processed_content, 'pages'):
            # Check if we have code blocks
            has_code = any(page.code_blocks for page in processed_content.pages)
            if has_code:
                tools.append({
                    "name": "search_code",
                    "description": "Search through code examples",
                    "enabled": True,
                    "priority": 5
                })
            
            # Check if we have hierarchical structure
            if hasattr(processed_content, 'hierarchy') and processed_content.hierarchy.section_tree:
                tools.append({
                    "name": "browse_hierarchy",
                    "description": "Browse documentation hierarchy",
                    "enabled": True,
                    "priority": 6
                })
        
        return tools
    
    def _get_server_main_template(self) -> str:
        """Get the main server template."""
        return '''#!/usr/bin/env python3
"""
{{ server_name }} MCP Server

{{ server_description }}

Generated with advanced features:
- Search capabilities: {{ search_capabilities | join(", ") }}
- Total pages: {{ total_pages }}
- Sections: {{ sections | length }}
{% if languages %}
- Programming languages: {{ languages | join(", ") }}
{% endif %}
"""

import asyncio
import logging
from typing import Any, Dict, List

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server

from tools import ToolHandler
from search import SearchEngine
from config import ConfigLoader

# Configure logging
logging.basicConfig(
    level=logging.{{ log_level }},
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class {{ server_name.replace('-', '').title() }}MCPServer:
    """Advanced MCP Server for {{ server_name }}."""
    
    def __init__(self):
        self.server = Server("{{ server_name }}")
        self.config = ConfigLoader()
        self.search_engine = SearchEngine(self.config)
        self.tool_handler = ToolHandler(self.search_engine, self.config)
        
        # Load content data
        self.content_data = self.config.load_content_data()
        if not self.content_data:
            logger.error("Failed to load content data")
            raise RuntimeError("Content data not available")
        
        logger.info(f"Loaded {{ total_pages }} pages with {{ sections | length }} sections")
        
        # Setup MCP handlers
        self.setup_handlers()
    
    def setup_handlers(self):
        """Set up MCP protocol handlers."""
        
        @self.server.list_resources()
        async def list_resources():
            """List available documentation resources."""
            return await self.tool_handler.list_resources()
        
        @self.server.read_resource()
        async def read_resource(uri: str):
            """Read a specific documentation resource."""
            return await self.tool_handler.read_resource(uri)
        
        @self.server.list_tools()
        async def list_tools():
            """List available tools."""
            return await self.tool_handler.list_tools()
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Dict[str, Any]):
            """Handle tool calls."""
            return await self.tool_handler.call_tool(name, arguments)
    
    async def run(self):
        """Run the MCP server."""
        logger.info("Starting {{ server_name }} MCP Server v{{ version }}")
        
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="{{ server_name }}",
                    server_version="{{ version }}",
                    capabilities={
                        "resources": {},
                        "tools": {}
                    }
                )
            )

async def main():
    """Main entry point."""
    try:
        server = {{ server_name.replace('-', '').title() }}MCPServer()
        await server.run()
    except Exception as e:
        logger.error(f"Server error: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
'''
    
    def _get_tool_handler_template(self) -> str:
        """Get the tool handler template."""
        return '''"""Tool handler for MCP server."""

import logging
from typing import Any, Dict, List
from mcp.types import Resource, Tool, TextContent

logger = logging.getLogger(__name__)

class ToolHandler:
    """Handles MCP tool operations."""
    
    def __init__(self, search_engine, config):
        self.search_engine = search_engine
        self.config = config
        self.content_data = config.load_content_data()
    
    async def list_resources(self) -> List[Resource]:
        """List available documentation resources."""
        resources = []
        
        if self.content_data and 'pages' in self.content_data:
            for page in self.content_data['pages']:
                resource = Resource(
                    uri=f"doc://{page['url']}",
                    name=page['title'],
                    description=f"Documentation: {page['title']}",
                    mimeType="text/markdown"
                )
                resources.append(resource)
        
        logger.info(f"Listed {len(resources)} resources")
        return resources
    
    async def read_resource(self, uri: str) -> str:
        """Read a specific documentation resource."""
        if not uri.startswith("doc://"):
            raise ValueError(f"Unsupported URI scheme: {uri}")
        
        doc_url = uri[6:]  # Remove "doc://" prefix
        
        if self.content_data and 'pages' in self.content_data:
            for page in self.content_data['pages']:
                if page['url'] == doc_url:
                    content = f"# {page['title']}\\n\\n{page['content']}"
                    
                    # Add code blocks
                    if page.get('code_blocks'):
                        content += "\\n\\n## Code Examples\\n"
                        for code_block in page['code_blocks']:
                            content += f"\\n```{code_block['language']}\\n{code_block['content']}\\n```\\n"
                    
                    # Add metadata
                    if page.get('sections'):
                        content += f"\\n\\n**Sections:** {', '.join(page['sections'])}"
                    
                    return content
        
        raise ValueError(f"Resource not found: {uri}")
    
    async def list_tools(self) -> List[Tool]:
        """List available tools."""
        tools = []
        
        {% for tool in tool_configs %}
        {% if tool.enabled %}
        tools.append(Tool(
            name="{{ tool.name }}",
            description="{{ tool.description }}",
            inputSchema=self._get_{{ tool.name }}_schema()
        ))
        {% endif %}
        {% endfor %}
        
        return tools
    
    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle tool calls."""
        logger.info(f"Calling tool: {name} with args: {arguments}")
        
        {% for tool in tool_configs %}
        {% if tool.enabled %}
        if name == "{{ tool.name }}":
            return await self.{{ tool.name }}(arguments)
        {% endif %}
        {% endfor %}
        
        raise ValueError(f"Unknown tool: {name}")
    
    # Tool implementations
    {% for tool in tool_configs %}
    {% if tool.enabled %}
    async def {{ tool.name }}(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """{{ tool.description }}."""
        # Implementation for {{ tool.name }}
        {% if tool.name == "search_documentation" %}
        query = arguments.get("query", "")
        limit = arguments.get("limit", 10)
        
        if not query:
            return [TextContent(type="text", text="Please provide a search query.")]
        
        results = await self.search_engine.search(query, limit)
        
        if not results:
            return [TextContent(type="text", text=f"No results found for: {query}")]
        
        response = f"Found {len(results)} results for '{query}':\\n\\n"
        for i, result in enumerate(results, 1):
            response += f"{i}. **{result['title']}**\\n"
            response += f"   URL: {result['url']}\\n"
            response += f"   {result['summary']}\\n\\n"
        
        return [TextContent(type="text", text=response)]
        
        {% elif tool.name == "get_page_content" %}
        url = arguments.get("url")
        if not url:
            return [TextContent(type="text", text="Please provide a page URL.")]
        
        try:
            content = await self.read_resource(f"doc://{url}")
            return [TextContent(type="text", text=content)]
        except ValueError as e:
            return [TextContent(type="text", text=str(e))]
        
        {% elif tool.name == "list_sections" %}
        sections = set()
        if self.content_data and 'pages' in self.content_data:
            for page in self.content_data['pages']:
                if 'sections' in page:
                    sections.update(page['sections'])
        
        if not sections:
            return [TextContent(type="text", text="No sections found.")]
        
        sections_list = sorted(list(sections))
        response = f"Available sections ({len(sections_list)}):\\n\\n"
        for section in sections_list:
            page_count = sum(1 for page in self.content_data['pages'] 
                           if 'sections' in page and section in page['sections'])
            response += f"- **{section}** ({page_count} pages)\\n"
        
        return [TextContent(type="text", text=response)]
        
        {% else %}
        # Placeholder implementation for {{ tool.name }}
        return [TextContent(type="text", text="Tool not yet implemented: {{ tool.name }}")]
        {% endif %}
    
    def _get_{{ tool.name }}_schema(self) -> Dict[str, Any]:
        """Get schema for {{ tool.name }} tool."""
        {% if tool.name == "search_documentation" %}
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum results to return",
                    "default": 10,
                    "minimum": 1,
                    "maximum": 50
                }
            },
            "required": ["query"]
        }
        {% elif tool.name == "get_page_content" %}
        return {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "URL of the documentation page"
                }
            },
            "required": ["url"]
        }
        {% else %}
        return {
            "type": "object",
            "properties": {}
        }
        {% endif %}
    
    {% endif %}
    {% endfor %}
'''
    
    def _get_search_engine_template(self) -> str:
        """Get the search engine template."""
        return '''"""Advanced search engine for documentation content."""

import logging
import re
from typing import Any, Dict, List, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)

class SearchEngine:
    """Advanced search engine with multiple algorithms."""
    
    def __init__(self, config):
        self.config = config
        self.content_data = config.load_content_data()
        self.capabilities = {{ search_capabilities }}
        
        # Initialize search indexes
        self.keyword_index = {}
        self.topic_index = {}
        self.full_text_index = {}
        
        if self.content_data:
            self._build_indexes()
    
    def _build_indexes(self):
        """Build search indexes from content data."""
        if 'search_index' in self.content_data:
            search_index = self.content_data['search_index']
            self.keyword_index = search_index.get('keywords', {})
            self.topic_index = search_index.get('topics', {})
            self.full_text_index = search_index.get('full_text_index', {})
        
        logger.info(f"Built indexes: {len(self.keyword_index)} keywords, "
                   f"{len(self.topic_index)} topics, {len(self.full_text_index)} pages")
    
    async def search(self, query: str, limit: int = 10, 
                    algorithm: str = "hybrid") -> List[Dict[str, Any]]:
        """Perform search with specified algorithm."""
        
        if algorithm == "hybrid":
            return await self._hybrid_search(query, limit)
        elif algorithm == "keyword":
            return await self._keyword_search(query, limit)
        elif algorithm == "full_text":
            return await self._full_text_search(query, limit)
        elif algorithm == "topic":
            return await self._topic_search(query, limit)
        else:
            logger.warning(f"Unknown search algorithm: {algorithm}, using hybrid")
            return await self._hybrid_search(query, limit)
    
    async def _hybrid_search(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """Hybrid search combining multiple algorithms."""
        results = {}
        
        # Keyword search (high weight)
        keyword_results = await self._keyword_search(query, limit * 2)
        for result in keyword_results:
            url = result['url']
            if url not in results:
                results[url] = result
                results[url]['score'] = 0
            results[url]['score'] += result['score'] * 3
        
        # Full-text search (medium weight)
        fulltext_results = await self._full_text_search(query, limit * 2)
        for result in fulltext_results:
            url = result['url']
            if url not in results:
                results[url] = result
                results[url]['score'] = 0
            results[url]['score'] += result['score'] * 2
        
        # Topic search (low weight)
        topic_results = await self._topic_search(query, limit * 2)
        for result in topic_results:
            url = result['url']
            if url not in results:
                results[url] = result
                results[url]['score'] = 0
            results[url]['score'] += result['score'] * 1
        
        # Sort by combined score and limit
        sorted_results = sorted(results.values(), key=lambda x: x['score'], reverse=True)
        return sorted_results[:limit]
    
    async def _keyword_search(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """Keyword-based search."""
        query_lower = query.lower()
        results = []
        
        for keyword, page_urls in self.keyword_index.items():
            if query_lower in keyword.lower():
                for url in page_urls:
                    page = self._get_page_by_url(url)
                    if page:
                        results.append({
                            'url': url,
                            'title': page['title'],
                            'summary': self._get_page_summary(page),
                            'score': 10,
                            'match_type': 'keyword'
                        })
        
        return results[:limit]
    
    async def _full_text_search(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """Full-text search."""
        query_lower = query.lower()
        results = []
        
        for url, content in self.full_text_index.items():
            if query_lower in content.lower():
                page = self._get_page_by_url(url)
                if page:
                    score = content.lower().count(query_lower)
                    results.append({
                        'url': url,
                        'title': page['title'],
                        'summary': self._get_page_summary(page),
                        'score': score,
                        'match_type': 'full_text'
                    })
        
        # Sort by score and limit
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:limit]
    
    async def _topic_search(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """Topic-based search."""
        query_lower = query.lower()
        results = []
        
        for topic, page_urls in self.topic_index.items():
            if query_lower in topic.lower():
                for url in page_urls:
                    page = self._get_page_by_url(url)
                    if page:
                        results.append({
                            'url': url,
                            'title': page['title'],
                            'summary': self._get_page_summary(page),
                            'score': 5,
                            'match_type': 'topic'
                        })
        
        return results[:limit]
    
    def _get_page_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        """Get page data by URL."""
        if not self.content_data or 'pages' not in self.content_data:
            return None
        
        for page in self.content_data['pages']:
            if page['url'] == url:
                return page
        
        return None
    
    def _get_page_summary(self, page: Dict[str, Any]) -> str:
        """Get page summary."""
        content = page.get('content', '')
        if len(content) <= 200:
            return content
        
        # Try to get a good summary
        sentences = re.split(r'[.!?]+', content)
        summary = ""
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and len(summary + sentence) < 200:
                summary += sentence + ". "
            else:
                break
        
        return summary.strip() or content[:200] + "..."
'''
    
    def _get_config_loader_template(self) -> str:
        """Get the configuration loader template."""
        return '''"""Configuration loader for MCP server."""

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

class ConfigLoader:
    """Loads and manages server configuration."""
    
    def __init__(self):
        self.content_data = None
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load server configuration."""
        config = {
            "server_name": "{{ server_name }}",
            "version": "{{ version }}",
            "log_level": "{{ log_level }}",
            "enable_caching": {{ enable_caching }},
            "enable_analytics": {{ enable_analytics }},
            "content_file": "content_data.json"
        }
        
        # Override with environment variables
        for key in config:
            env_key = f"MCP_{key.upper()}"
            if env_key in os.environ:
                config[key] = os.environ[env_key]
        
        return config
    
    def load_content_data(self) -> Optional[Dict[str, Any]]:
        """Load content data from JSON file."""
        if self.content_data is not None:
            return self.content_data
        
        content_file = self.config.get("content_file", "content_data.json")
        content_path = Path(content_file)
        
        if not content_path.exists():
            logger.error(f"Content file not found: {content_path}")
            return None
        
        try:
            with open(content_path, 'r', encoding='utf-8') as f:
                self.content_data = json.load(f)
            
            logger.info(f"Loaded content data from {content_path}")
            return self.content_data
            
        except Exception as e:
            logger.error(f"Failed to load content data: {e}")
            return None
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        return self.config.get(key, default)
    
    def reload_content(self) -> bool:
        """Reload content data."""
        self.content_data = None
        return self.load_content_data() is not None
'''
    
    def _get_test_suite_template(self) -> str:
        """Get the test suite template."""
        return '''"""Test suite for {{ server_name }} MCP Server."""

import asyncio
import json
import pytest
from unittest.mock import patch, mock_open, MagicMock

from server import {{ server_name.replace('-', '').title() }}MCPServer
from tools import ToolHandler
from search import SearchEngine
from config import ConfigLoader

@pytest.fixture
def mock_content_data():
    """Mock content data for testing."""
    return {
        "pages": [
            {
                "url": "https://example.com/test-page",
                "title": "Test Page",
                "content": "This is test content for documentation.",
                "sections": ["test", "documentation"],
                "keywords": ["test", "example", "documentation"],
                "code_blocks": [
                    {
                        "language": "python",
                        "content": "print('Hello, World!')"
                    }
                ]
            }
        ],
        "search_index": {
            "keywords": {
                "test": ["https://example.com/test-page"]
            },
            "topics": {
                "documentation": ["https://example.com/test-page"]
            },
            "full_text_index": {
                "https://example.com/test-page": "TITLE: Test Page CONTENT: This is test content"
            }
        },
        "metadata": {
            "total_pages": 1,
            "source_url": "https://example.com"
        }
    }

class TestConfigLoader:
    """Test configuration loader."""
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.load')
    def test_load_content_data(self, mock_json_load, mock_file, mock_content_data):
        """Test content data loading."""
        mock_json_load.return_value = mock_content_data
        
        config = ConfigLoader()
        content = config.load_content_data()
        
        assert content is not None
        assert len(content['pages']) == 1
        assert content['pages'][0]['title'] == 'Test Page'

class TestSearchEngine:
    """Test search engine functionality."""
    
    @pytest.fixture
    def search_engine(self, mock_content_data):
        """Create search engine with mock data."""
        config = MagicMock()
        config.load_content_data.return_value = mock_content_data
        return SearchEngine(config)
    
    @pytest.mark.asyncio
    async def test_keyword_search(self, search_engine):
        """Test keyword search."""
        results = await search_engine._keyword_search("test", 10)
        
        assert len(results) > 0
        assert results[0]['match_type'] == 'keyword'
        assert 'Test Page' in results[0]['title']
    
    @pytest.mark.asyncio
    async def test_full_text_search(self, search_engine):
        """Test full-text search."""
        results = await search_engine._full_text_search("content", 10)
        
        assert len(results) > 0
        assert results[0]['match_type'] == 'full_text'
        assert results[0]['score'] > 0
    
    @pytest.mark.asyncio
    async def test_hybrid_search(self, search_engine):
        """Test hybrid search."""
        results = await search_engine._hybrid_search("test", 10)
        
        assert len(results) > 0
        assert results[0]['score'] > 0

class TestToolHandler:
    """Test tool handler functionality."""
    
    @pytest.fixture
    def tool_handler(self, mock_content_data):
        """Create tool handler with mock data."""
        config = MagicMock()
        config.load_content_data.return_value = mock_content_data
        search_engine = SearchEngine(config)
        return ToolHandler(search_engine, config)
    
    @pytest.mark.asyncio
    async def test_list_resources(self, tool_handler):
        """Test resource listing."""
        resources = await tool_handler.list_resources()
        
        assert len(resources) == 1
        assert resources[0].name == "Test Page"
        assert resources[0].uri == "doc://https://example.com/test-page"
    
    @pytest.mark.asyncio
    async def test_read_resource(self, tool_handler):
        """Test resource reading."""
        content = await tool_handler.read_resource("doc://https://example.com/test-page")
        
        assert "Test Page" in content
        assert "This is test content" in content
        assert "```python" in content
    
    @pytest.mark.asyncio
    async def test_search_documentation(self, tool_handler):
        """Test documentation search."""
        results = await tool_handler.search_documentation({"query": "test", "limit": 5})
        
        assert len(results) == 1
        assert "Test Page" in results[0].text

if __name__ == "__main__":
    pytest.main([__file__])
'''
    
    def write_generated_files(self, output_dir: Path, generated_files: Dict[str, str]):
        """Write generated files to the output directory."""
        
        for file_path, content in generated_files.items():
            full_path = output_dir / file_path
            
            # Create parent directories
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Make Python files executable
            if file_path.endswith('.py') and not file_path.startswith('tests/'):
                os.chmod(full_path, stat.S_IRWXU | stat.S_IRGRP | stat.S_IROTH)
            
            logger.info(f"Generated: {file_path}")
    
    def validate_generated_code(self, generated_files: Dict[str, str]) -> List[str]:
        """Validate generated code for syntax errors."""
        errors = []
        
        for file_path, content in generated_files.items():
            if file_path.endswith('.py'):
                try:
                    compile(content, file_path, 'exec')
                except SyntaxError as e:
                    errors.append(f"Syntax error in {file_path}: {e}")
        
        return errors