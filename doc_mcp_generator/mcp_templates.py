"""MCP server templates and protocol implementation."""

import json
from typing import Dict, Any, List, Optional
from datetime import datetime


class MCPServerTemplate:
    """Template for generating MCP server implementations."""
    
    def __init__(self, server_name: str, server_description: str, 
                 content_source: str, version: str = "1.0.0"):
        self.server_name = server_name
        self.server_description = server_description
        self.content_source = content_source
        self.version = version
    
    def generate_server_py(self, processed_content) -> str:
        """Generate the main MCP server Python file."""
        return f'''#!/usr/bin/env python3
"""
{self.server_name} MCP Server

Generated MCP server for {self.content_source}
{self.server_description}

Generated on: {datetime.now().isoformat()}
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Sequence
from urllib.parse import urlparse

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource, Tool, TextContent, ImageContent, EmbeddedResource,
    CallToolRequest, CallToolResult, ListResourcesRequest, ListResourcesResult,
    ListToolsRequest, ListToolsResult, ReadResourceRequest, ReadResourceResult
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load processed content
CONTENT_DATA = None

def load_content_data():
    """Load the processed documentation content."""
    global CONTENT_DATA
    try:
        with open('content_data.json', 'r', encoding='utf-8') as f:
            CONTENT_DATA = json.load(f)
        logger.info(f"Loaded content data with {{len(CONTENT_DATA.get('pages', []))}} pages")
    except Exception as e:
        logger.error(f"Failed to load content data: {{e}}")
        CONTENT_DATA = {{"pages": [], "search_index": {{}}, "metadata": {{}}}}

class DocumentationMCPServer:
    """MCP Server for {self.server_name} documentation."""
    
    def __init__(self):
        self.server = Server("{self.server_name}")
        self.setup_handlers()
        load_content_data()
    
    def setup_handlers(self):
        """Set up MCP protocol handlers."""
        
        @self.server.list_resources()
        async def list_resources() -> List[Resource]:
            """List available documentation resources."""
            resources = []
            
            if CONTENT_DATA and 'pages' in CONTENT_DATA:
                for page in CONTENT_DATA['pages']:
                    resource = Resource(
                        uri=f"doc://{{{{page['url']}}}}",
                        name=page['title'],
                        description=f"Documentation page: {{{{page['title']}}}}",
                        mimeType="text/plain"
                    )
                    resources.append(resource)
            
            return resources
        
        @self.server.read_resource()
        async def read_resource(uri: str) -> str:
            """Read a specific documentation resource."""
            if not uri.startswith("doc://"):
                raise ValueError(f"Unsupported URI scheme: {{uri}}")
            
            # Extract URL from URI
            doc_url = uri[6:]  # Remove "doc://" prefix
            
            # Find the page in content data
            if CONTENT_DATA and 'pages' in CONTENT_DATA:
                for page in CONTENT_DATA['pages']:
                    if page['url'] == doc_url:
                        content = f"# {{{{page['title']}}}}\\n\\n{{{{page['content']}}}}"
                        
                        # Add code blocks if present
                        if page.get('code_blocks'):
                            content += "\\n\\n## Code Examples\\n"
                            for code_block in page['code_blocks']:
                                content += f"\\n```{{{{code_block['language']}}}}\\n{{{{code_block['content']}}}}\\n```\\n"
                        
                        return content
            
            raise ValueError(f"Resource not found: {{uri}}")
        
        @self.server.list_tools()
        async def list_tools() -> List[Tool]:
            """List available tools."""
            return [
                Tool(
                    name="search_documentation",
                    description="Search through the documentation content",
                    inputSchema={{
                        "type": "object",
                        "properties": {{
                            "query": {{
                                "type": "string",
                                "description": "Search query"
                            }},
                            "limit": {{
                                "type": "integer",
                                "description": "Maximum number of results to return",
                                "default": 10
                            }}
                        }},
                        "required": ["query"]
                    }}
                ),
                Tool(
                    name="get_page_content",
                    description="Get the full content of a specific documentation page",
                    inputSchema={{
                        "type": "object",
                        "properties": {{
                            "url": {{
                                "type": "string",
                                "description": "URL of the documentation page"
                            }}
                        }},
                        "required": ["url"]
                    }}
                ),
                Tool(
                    name="list_sections",
                    description="List all available documentation sections",
                    inputSchema={{
                        "type": "object",
                        "properties": {{}}
                    }}
                ),
                Tool(
                    name="get_related_pages",
                    description="Get pages related to a specific page or topic",
                    inputSchema={{
                        "type": "object",
                        "properties": {{
                            "url": {{
                                "type": "string",
                                "description": "URL of the reference page"
                            }},
                            "topic": {{
                                "type": "string",
                                "description": "Topic to find related pages for"
                            }}
                        }}
                    }}
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
            """Handle tool calls."""
            if name == "search_documentation":
                return await self.search_documentation(arguments)
            elif name == "get_page_content":
                return await self.get_page_content(arguments)
            elif name == "list_sections":
                return await self.list_sections(arguments)
            elif name == "get_related_pages":
                return await self.get_related_pages(arguments)
            else:
                raise ValueError(f"Unknown tool: {{name}}")
    
    async def search_documentation(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Search through documentation content."""
        query = arguments.get("query", "").lower()
        limit = arguments.get("limit", 10)
        
        if not query:
            return [TextContent(type="text", text="Please provide a search query.")]
        
        results = []
        
        if CONTENT_DATA and 'pages' in CONTENT_DATA:
            # Search through pages
            for page in CONTENT_DATA['pages']:
                score = 0
                
                # Check title match
                if query in page['title'].lower():
                    score += 10
                
                # Check content match
                if query in page['content'].lower():
                    score += 5
                
                # Check keywords match
                if 'keywords' in page:
                    for keyword in page['keywords']:
                        if query in keyword.lower():
                            score += 3
                
                # Check sections match
                if 'sections' in page:
                    for section in page['sections']:
                        if query in section.lower():
                            score += 2
                
                if score > 0:
                    # Get page summary
                    summary = page['content'][:200] + "..." if len(page['content']) > 200 else page['content']
                    
                    results.append({{
                        'title': page['title'],
                        'url': page['url'],
                        'summary': summary,
                        'score': score
                    }})
            
            # Sort by score and limit results
            results.sort(key=lambda x: x['score'], reverse=True)
            results = results[:limit]
        
        if not results:
            return [TextContent(type="text", text=f"No results found for query: {{query}}")]
        
        # Format results
        response_text = f"Found {{len(results)}} results for '{{query}}':\\n\\n"
        for i, result in enumerate(results, 1):
            response_text += f"{{i}}. **{{result['title']}}**\\n"
            response_text += f"   URL: {{result['url']}}\\n"
            response_text += f"   {{result['summary']}}\\n\\n"
        
        return [TextContent(type="text", text=response_text)]
    
    async def get_page_content(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Get full content of a specific page."""
        url = arguments.get("url")
        
        if not url:
            return [TextContent(type="text", text="Please provide a page URL.")]
        
        if CONTENT_DATA and 'pages' in CONTENT_DATA:
            for page in CONTENT_DATA['pages']:
                if page['url'] == url:
                    content = f"# {{page['title']}}\\n\\n{{page['content']}}"
                    
                    # Add sections if present
                    if page.get('sections'):
                        content += f"\\n\\n**Sections:** {{', '.join(page['sections'])}}"
                    
                    # Add keywords if present
                    if page.get('keywords'):
                        content += f"\\n\\n**Keywords:** {{', '.join(page['keywords'])}}"
                    
                    # Add code blocks if present
                    if page.get('code_blocks'):
                        content += "\\n\\n## Code Examples\\n"
                        for code_block in page['code_blocks']:
                            content += f"\\n```{{code_block['language']}}\\n{{code_block['content']}}\\n```\\n"
                    
                    return [TextContent(type="text", text=content)]
        
        return [TextContent(type="text", text=f"Page not found: {{url}}")]
    
    async def list_sections(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """List all available documentation sections."""
        sections = set()
        
        if CONTENT_DATA and 'pages' in CONTENT_DATA:
            for page in CONTENT_DATA['pages']:
                if 'sections' in page:
                    sections.update(page['sections'])
        
        if not sections:
            return [TextContent(type="text", text="No sections found.")]
        
        sections_list = sorted(list(sections))
        response_text = f"Available documentation sections ({{len(sections_list)}}):\\n\\n"
        
        for section in sections_list:
            # Count pages in this section
            page_count = 0
            if CONTENT_DATA and 'pages' in CONTENT_DATA:
                for page in CONTENT_DATA['pages']:
                    if 'sections' in page and section in page['sections']:
                        page_count += 1
            
            response_text += f"- **{{section}}** ({{page_count}} pages)\\n"
        
        return [TextContent(type="text", text=response_text)]
    
    async def get_related_pages(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Get pages related to a specific page or topic."""
        url = arguments.get("url")
        topic = arguments.get("topic")
        
        if not url and not topic:
            return [TextContent(type="text", text="Please provide either a URL or topic.")]
        
        related_pages = []
        
        if CONTENT_DATA and 'pages' in CONTENT_DATA:
            if url:
                # Find pages with similar sections or cross-references
                target_page = None
                for page in CONTENT_DATA['pages']:
                    if page['url'] == url:
                        target_page = page
                        break
                
                if target_page:
                    target_sections = set(target_page.get('sections', []))
                    
                    for page in CONTENT_DATA['pages']:
                        if page['url'] != url:
                            page_sections = set(page.get('sections', []))
                            
                            # Check for common sections
                            if target_sections & page_sections:
                                related_pages.append(page)
            
            elif topic:
                # Find pages in the specified topic/section
                for page in CONTENT_DATA['pages']:
                    if 'sections' in page and topic.lower() in [s.lower() for s in page['sections']]:
                        related_pages.append(page)
                    elif topic.lower() in page['title'].lower():
                        related_pages.append(page)
        
        if not related_pages:
            search_term = url or topic
            return [TextContent(type="text", text=f"No related pages found for: {{search_term}}")]
        
        # Limit to top 10 related pages
        related_pages = related_pages[:10]
        
        response_text = f"Found {{len(related_pages)}} related pages:\\n\\n"
        for i, page in enumerate(related_pages, 1):
            summary = page['content'][:150] + "..." if len(page['content']) > 150 else page['content']
            response_text += f"{{i}}. **{{page['title']}}**\\n"
            response_text += f"   URL: {{page['url']}}\\n"
            response_text += f"   {{summary}}\\n\\n"
        
        return [TextContent(type="text", text=response_text)]
    
    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="{self.server_name}",
                    server_version="{self.version}",
                    capabilities={{
                        "resources": {{}},
                        "tools": {{}}
                    }}
                )
            )

async def main():
    """Main entry point."""
    server = DocumentationMCPServer()
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())
'''
    
    def generate_package_json(self) -> str:
        """Generate package.json for Node.js compatibility."""
        return json.dumps({
            "name": self.server_name.lower().replace('_', '-'),
            "version": self.version,
            "description": self.server_description,
            "main": "server.py",
            "scripts": {
                "start": "python server.py"
            },
            "keywords": [
                "mcp",
                "documentation",
                "server",
                self.server_name.lower()
            ],
            "author": "Documentation MCP Generator",
            "license": "MIT",
            "dependencies": {
                "mcp": "^0.1.0"
            }
        }, indent=2)
    
    def generate_requirements_txt(self) -> str:
        """Generate requirements.txt for Python dependencies."""
        return """# MCP Server Dependencies
mcp>=0.1.0

# Additional dependencies
asyncio-mqtt>=0.11.0
pydantic>=2.0.0
typing-extensions>=4.0.0

# Development dependencies (optional)
pytest>=7.0.0
pytest-asyncio>=0.21.0
black>=23.0.0
mypy>=1.0.0
"""
    
    def generate_dockerfile(self) -> str:
        """Generate Dockerfile for containerized deployment."""
        return f'''FROM python:3.11-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY server.py .
COPY content_data.json .

# Create non-root user
RUN useradd --create-home --shell /bin/bash mcp
USER mcp

# Expose port (if needed for HTTP mode)
EXPOSE 8000

# Run the MCP server
CMD ["python", "server.py"]
'''
    
    def generate_docker_compose_yml(self) -> str:
        """Generate docker-compose.yml for easy deployment."""
        return f'''version: '3.8'

services:
  {self.server_name.lower().replace('_', '-')}:
    build: .
    container_name: {self.server_name.lower().replace('_', '-')}-mcp
    restart: unless-stopped
    volumes:
      - ./content_data.json:/app/content_data.json:ro
    environment:
      - PYTHONUNBUFFERED=1
      - LOG_LEVEL=INFO
    # Uncomment for HTTP mode
    # ports:
    #   - "8000:8000"
    
    # For stdio mode, use:
    stdin_open: true
    tty: true
'''
    
    def generate_readme_md(self, setup_instructions: str = "") -> str:
        """Generate README.md with setup and usage instructions."""
        return f'''# {self.server_name} MCP Server

{self.server_description}

Generated from: {self.content_source}

## Overview

This is a Model Context Protocol (MCP) server that provides access to documentation content through a standardized interface. The server supports searching, browsing, and retrieving documentation pages with full-text search capabilities.

## Features

- **Full-text Search**: Search through all documentation content
- **Page Retrieval**: Get complete content of specific documentation pages
- **Section Browsing**: List and explore documentation sections
- **Related Content**: Find pages related to specific topics or pages
- **Resource Access**: Access documentation as MCP resources

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Verify the content data file exists:
```bash
ls -la content_data.json
```

3. Test the server:
```bash
# Use the startup script (recommended)
./start_server.sh

# Or run directly
python server.py
```

### Startup Scripts

For better reliability and error handling, use the provided startup scripts:

**Unix/Linux/macOS:**
```bash
./start_server.sh
```

**Windows:**
```cmd
start_server.bat
```

These scripts provide:
- Automatic environment setup
- Dependency validation
- Better error messages
- Proper Python path configuration

### Docker Installation

1. Build the Docker image:
```bash
docker build -t {self.server_name.lower()}-mcp .
```

2. Run with Docker Compose:
```bash
docker-compose up -d
```

## Usage

### Running the Server

**Stdio Mode (recommended):**
```bash
python server.py
```

**With MCP Client:**

Add to your MCP client configuration (use absolute paths):

**Claude Desktop** (`~/Library/Application Support/Claude/claude_desktop_config.json`):
```json
{{
  "mcpServers": {{
    "{self.server_name}": {{
      "command": "/full/path/to/start_server.sh",
      "args": [],
      "env": {{}}
    }}
  }}
}}
```

**Open WebUI** (`~/.open-webui/mcp.json`):
```json
{{
  "mcpServers": {{
    "{self.server_name}": {{
      "command": "/full/path/to/start_server.sh",
      "args": [],
      "env": {{}},
      "disabled": false,
      "autoApprove": [
        "search_documentation",
        "get_page_content",
        "list_sections"
      ]
    }}
  }}
}}
```

**Generic MCP Client:**
```json
{{
  "mcpServers": {{
    "{self.server_name}": {{
      "command": "python",
      "args": ["/path/to/server.py"],
      "env": {{}}
    }}
  }}
}}
```

### Available Tools

1. **search_documentation**
   - Search through all documentation content
   - Parameters: `query` (string), `limit` (integer, optional)

2. **get_page_content**
   - Retrieve full content of a specific page
   - Parameters: `url` (string)

3. **list_sections**
   - List all available documentation sections
   - Parameters: none

4. **get_related_pages**
   - Find pages related to a URL or topic
   - Parameters: `url` (string, optional), `topic` (string, optional)

### Available Resources

All documentation pages are available as resources with URIs in the format:
```
doc://https://example.com/path/to/page
```

## Configuration

The server loads content from `content_data.json` which contains:
- Processed documentation pages
- Search indexes
- Content metadata
- Cross-references

## Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black server.py
```

### Type Checking

```bash
mypy server.py
```

## Troubleshooting

### Common Issues

1. **Content data not found**
   - Ensure `content_data.json` exists in the same directory as `server.py`
   - Check file permissions

2. **Import errors**
   - Verify all dependencies are installed: `pip install -r requirements.txt`
   - Check Python version compatibility

3. **Server not responding**
   - Check server logs for error messages
   - Verify MCP client configuration

### Logging

The server logs to stdout. Increase verbosity by setting:
```bash
export LOG_LEVEL=DEBUG
python server.py
```

## Content Statistics

- **Total Pages**: {{len(CONTENT_DATA.get('pages', []))}} (loaded at runtime)
- **Source**: {self.content_source}
- **Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## License

MIT License - see LICENSE file for details.

## Support

For issues related to the MCP server implementation, please check:
- MCP Protocol Documentation: https://modelcontextprotocol.io/
- Server logs for error details
- Content data integrity

{setup_instructions}
'''
    
    def generate_startup_script(self) -> str:
        """Generate Unix/Linux/macOS startup script."""
        return f'''#!/bin/bash
# Startup script for {self.server_name} MCP Server
# This script ensures proper environment setup and error handling

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
cd "$SCRIPT_DIR"

# Set environment variables for better MCP compatibility
export PYTHONPATH="$SCRIPT_DIR"
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is not installed or not in PATH" >&2
    exit 1
fi

# Check if required files exist
if [ ! -f "server.py" ]; then
    echo "Error: server.py not found in $SCRIPT_DIR" >&2
    exit 1
fi

if [ ! -f "content_data.json" ]; then
    echo "Error: content_data.json not found in $SCRIPT_DIR" >&2
    exit 1
fi

# Check if dependencies are installed
if ! python3 -c "import mcp" 2>/dev/null; then
    echo "Error: MCP dependencies not installed. Run: pip install -r requirements.txt" >&2
    exit 1
fi

# Start the MCP server
exec python3 server.py "$@"
'''

    def generate_windows_startup_script(self) -> str:
        """Generate Windows startup script."""
        return f'''@echo off
REM Startup script for {self.server_name} MCP Server
REM This script ensures proper environment setup and error handling

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

REM Set environment variables for better MCP compatibility
set PYTHONPATH=%SCRIPT_DIR%
set PYTHONUNBUFFERED=1
set PYTHONDONTWRITEBYTECODE=1

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH >&2
    exit /b 1
)

REM Check if required files exist
if not exist "server.py" (
    echo Error: server.py not found in %SCRIPT_DIR% >&2
    exit /b 1
)

if not exist "content_data.json" (
    echo Error: content_data.json not found in %SCRIPT_DIR% >&2
    exit /b 1
)

REM Check if dependencies are installed
python -c "import mcp" >nul 2>&1
if errorlevel 1 (
    echo Error: MCP dependencies not installed. Run: pip install -r requirements.txt >&2
    exit /b 1
)

REM Start the MCP server
python server.py %*
'''

    def generate_mcp_config_json(self) -> str:
        """Generate MCP client configuration."""
        return json.dumps({
            "mcpServers": {
                self.server_name: {
                    "command": "./start_server.sh",
                    "args": [],
                    "env": {
                        "PYTHONUNBUFFERED": "1"
                    },
                    "disabled": False,
                    "autoApprove": [
                        "search_documentation",
                        "get_page_content",
                        "list_sections"
                    ]
                }
            }
        }, indent=2)
    
    def generate_test_file(self) -> str:
        """Generate basic test file for the MCP server."""
        return f'''#!/usr/bin/env python3
"""
Tests for {self.server_name} MCP Server
"""

import asyncio
import json
import pytest
from unittest.mock import patch, mock_open

from server import DocumentationMCPServer, load_content_data


@pytest.fixture
def mock_content_data():
    """Mock content data for testing."""
    return {{
        "pages": [
            {{
                "url": "https://example.com/test-page",
                "title": "Test Page",
                "content": "This is test content for the documentation page.",
                "sections": ["test", "documentation"],
                "keywords": ["test", "example", "documentation"],
                "code_blocks": [
                    {{
                        "language": "python",
                        "content": "print('Hello, World!')"
                    }}
                ]
            }}
        ],
        "search_index": {{
            "keywords": {{
                "test": ["https://example.com/test-page"]
            }},
            "topics": {{
                "documentation": ["https://example.com/test-page"]
            }}
        }},
        "metadata": {{
            "total_pages": 1,
            "source_url": "https://example.com"
        }}
    }}


class TestDocumentationMCPServer:
    """Test the MCP server functionality."""
    
    @pytest.fixture
    def server(self):
        """Create a test server instance."""
        return DocumentationMCPServer()
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.load')
    def test_load_content_data(self, mock_json_load, mock_file, mock_content_data):
        """Test content data loading."""
        mock_json_load.return_value = mock_content_data
        
        load_content_data()
        
        mock_file.assert_called_once_with('content_data.json', 'r', encoding='utf-8')
        mock_json_load.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_documentation(self, server, mock_content_data):
        """Test documentation search functionality."""
        with patch('server.CONTENT_DATA', mock_content_data):
            results = await server.search_documentation({{"query": "test", "limit": 5}})
            
            assert len(results) == 1
            assert "Test Page" in results[0].text
            assert "https://example.com/test-page" in results[0].text
    
    @pytest.mark.asyncio
    async def test_get_page_content(self, server, mock_content_data):
        """Test page content retrieval."""
        with patch('server.CONTENT_DATA', mock_content_data):
            results = await server.get_page_content({{"url": "https://example.com/test-page"}})
            
            assert len(results) == 1
            assert "Test Page" in results[0].text
            assert "This is test content" in results[0].text
            assert "```python" in results[0].text
    
    @pytest.mark.asyncio
    async def test_list_sections(self, server, mock_content_data):
        """Test section listing."""
        with patch('server.CONTENT_DATA', mock_content_data):
            results = await server.list_sections({{}})
            
            assert len(results) == 1
            assert "test" in results[0].text
            assert "documentation" in results[0].text
    
    @pytest.mark.asyncio
    async def test_get_related_pages(self, server, mock_content_data):
        """Test related pages functionality."""
        with patch('server.CONTENT_DATA', mock_content_data):
            results = await server.get_related_pages({{"topic": "documentation"}})
            
            assert len(results) == 1
            assert "Test Page" in results[0].text


if __name__ == "__main__":
    pytest.main([__file__])
'''