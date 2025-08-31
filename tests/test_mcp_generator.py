"""Tests for MCP server generation functionality."""

import json
import pytest
import tempfile
from pathlib import Path
from datetime import datetime

from doc_mcp_generator.generator import MCPServerGenerator, ProtocolImplementer, QueryHandler
from doc_mcp_generator.mcp_templates import MCPServerTemplate
from doc_mcp_generator.models import (
    GeneratorConfig, ProcessedContent, ProcessedPage, ContentHierarchy,
    SearchIndex, ContentMetadata, CodeBlock
)


class TestMCPServerTemplate:
    """Test MCP server template generation."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.template = MCPServerTemplate(
            server_name="test-docs",
            server_description="Test documentation server",
            content_source="https://example.com/docs",
            version="1.0.0"
        )
    
    def test_generate_server_py(self):
        """Test Python server file generation."""
        server_code = self.template.generate_server_py(None)
        
        # Check basic structure
        assert "#!/usr/bin/env python3" in server_code
        assert "class DocumentationMCPServer" in server_code
        assert "async def search_documentation" in server_code
        assert "async def get_page_content" in server_code
        assert "async def list_sections" in server_code
        assert "async def get_related_pages" in server_code
        
        # Check MCP protocol methods
        assert "@self.server.list_resources()" in server_code
        assert "@self.server.read_resource()" in server_code
        assert "@self.server.list_tools()" in server_code
        assert "@self.server.call_tool()" in server_code
        
        # Check server name is included
        assert "test-docs" in server_code
    
    def test_generate_package_json(self):
        """Test package.json generation."""
        package_json_str = self.template.generate_package_json()
        package_json = json.loads(package_json_str)
        
        assert package_json["name"] == "test-docs"
        assert package_json["version"] == "1.0.0"
        assert package_json["description"] == "Test documentation server"
        assert "mcp" in package_json["keywords"]
        assert "mcp" in package_json["dependencies"]
    
    def test_generate_requirements_txt(self):
        """Test requirements.txt generation."""
        requirements = self.template.generate_requirements_txt()
        
        assert "mcp>=0.1.0" in requirements
        assert "asyncio-mqtt" in requirements
        assert "pydantic" in requirements
        assert "pytest" in requirements
    
    def test_generate_dockerfile(self):
        """Test Dockerfile generation."""
        dockerfile = self.template.generate_dockerfile()
        
        assert "FROM python:3.11-slim" in dockerfile
        assert "COPY requirements.txt" in dockerfile
        assert "COPY server.py" in dockerfile
        assert "COPY content_data.json" in dockerfile
        assert "CMD [\"python\", \"server.py\"]" in dockerfile
    
    def test_generate_docker_compose_yml(self):
        """Test docker-compose.yml generation."""
        docker_compose = self.template.generate_docker_compose_yml()
        
        assert "version: '3.8'" in docker_compose
        assert "test-docs:" in docker_compose
        assert "build: ." in docker_compose
        assert "restart: unless-stopped" in docker_compose
    
    def test_generate_readme_md(self):
        """Test README.md generation."""
        readme = self.template.generate_readme_md()
        
        assert "# test-docs MCP Server" in readme
        assert "Test documentation server" in readme
        assert "https://example.com/docs" in readme
        assert "## Installation" in readme
        assert "## Usage" in readme
        assert "## Available Tools" in readme
    
    def test_generate_mcp_config_json(self):
        """Test MCP configuration generation."""
        config_str = self.template.generate_mcp_config_json()
        config = json.loads(config_str)
        
        assert "mcpServers" in config
        assert "test-docs" in config["mcpServers"]
        assert config["mcpServers"]["test-docs"]["command"] == "python"
        assert "server.py" in config["mcpServers"]["test-docs"]["args"]
        assert "search_documentation" in config["mcpServers"]["test-docs"]["autoApprove"]
    
    def test_generate_test_file(self):
        """Test test file generation."""
        test_code = self.template.generate_test_file()
        
        assert "class TestDocumentationMCPServer" in test_code
        assert "def test_search_documentation" in test_code
        assert "def test_get_page_content" in test_code
        assert "def test_list_sections" in test_code
        assert "@pytest.mark.asyncio" in test_code


class TestMCPServerGenerator:
    """Test MCP server generator functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = GeneratorConfig(
            output_dir="./test_output",
            server_name="test-server",
            server_description="Test MCP server"
        )
        self.generator = MCPServerGenerator(self.config)
    
    def create_test_processed_content(self) -> ProcessedContent:
        """Create test processed content."""
        pages = [
            ProcessedPage(
                url="https://example.com/page1",
                title="Test Page 1",
                content="This is test content for page 1",
                sections=["docs", "getting-started"],
                keywords=["test", "example"],
                code_blocks=[CodeBlock(language="python", content="print('hello')")],
                cross_references=["https://example.com/page2"],
                metadata={"test": "data"}
            ),
            ProcessedPage(
                url="https://example.com/page2",
                title="Test Page 2",
                content="This is test content for page 2",
                sections=["docs", "api"],
                keywords=["api", "reference"],
                code_blocks=[],
                cross_references=[],
                metadata={}
            )
        ]
        
        hierarchy = ContentHierarchy(
            root_sections=["docs"],
            section_tree={"docs": ["getting-started", "api"]},
            page_sections={
                "https://example.com/page1": ["docs", "getting-started"],
                "https://example.com/page2": ["docs", "api"]
            }
        )
        
        search_index = SearchIndex(
            keywords={"test": ["https://example.com/page1"], "api": ["https://example.com/page2"]},
            topics={"docs": ["https://example.com/page1", "https://example.com/page2"]},
            full_text_index={
                "https://example.com/page1": "TITLE: Test Page 1 CONTENT: This is test content",
                "https://example.com/page2": "TITLE: Test Page 2 CONTENT: This is test content"
            }
        )
        
        metadata = ContentMetadata(
            total_pages=2,
            total_sections=3,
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
    
    def test_create_server_structure(self):
        """Test server directory structure creation."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "test_server"
            
            self.generator.create_server_structure(str(output_dir))
            
            # Check directory structure
            assert output_dir.exists()
            assert (output_dir / "tests").exists()
            assert (output_dir / "docs").exists()
    
    def test_serialize_processed_content(self):
        """Test processed content serialization."""
        processed_content = self.create_test_processed_content()
        
        serialized = self.generator._serialize_processed_content(processed_content)
        
        # Check structure
        assert "pages" in serialized
        assert "search_index" in serialized
        assert "hierarchy" in serialized
        assert "metadata" in serialized
        assert "generation_info" in serialized
        
        # Check pages data
        assert len(serialized["pages"]) == 2
        page1 = serialized["pages"][0]
        assert page1["url"] == "https://example.com/page1"
        assert page1["title"] == "Test Page 1"
        assert len(page1["code_blocks"]) == 1
        assert page1["code_blocks"][0]["language"] == "python"
        
        # Check search index
        assert "keywords" in serialized["search_index"]
        assert "topics" in serialized["search_index"]
        assert "full_text_index" in serialized["search_index"]
        
        # Check hierarchy
        assert serialized["hierarchy"]["root_sections"] == ["docs"]
        assert "docs" in serialized["hierarchy"]["section_tree"]
        
        # Check metadata
        assert serialized["metadata"]["total_pages"] == 2
        assert serialized["metadata"]["source_url"] == "https://example.com"
    
    def test_generate_server_integration(self):
        """Test complete server generation."""
        processed_content = self.create_test_processed_content()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Update config to use temp directory
            self.config.output_dir = temp_dir
            generator = MCPServerGenerator(self.config)
            
            # Generate server
            output_path = generator.generate_server(processed_content)
            
            # Check that files were created
            output_dir = Path(output_path)
            assert (output_dir / "server.py").exists()
            assert (output_dir / "content_data.json").exists()
            assert (output_dir / "requirements.txt").exists()
            assert (output_dir / "package.json").exists()
            assert (output_dir / "Dockerfile").exists()
            assert (output_dir / "docker-compose.yml").exists()
            assert (output_dir / "README.md").exists()
            assert (output_dir / "mcp_config.json").exists()
            assert (output_dir / "tests" / "test_server.py").exists()
            
            # Check content data file
            with open(output_dir / "content_data.json", "r") as f:
                content_data = json.load(f)
            
            assert len(content_data["pages"]) == 2
            assert "search_index" in content_data
            assert "hierarchy" in content_data
            assert "metadata" in content_data
            
            # Check server.py is executable
            server_py_path = output_dir / "server.py"
            assert os.access(server_py_path, os.X_OK)


class TestProtocolImplementer:
    """Test MCP protocol implementation."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.implementer = ProtocolImplementer()
    
    def test_implement_mcp_methods(self):
        """Test MCP method implementation."""
        from doc_mcp_generator.models import MCPServerConfig
        
        config = MCPServerConfig(
            name="test-server",
            description="Test server",
            version="1.0.0",
            content_source="https://example.com",
            search_capabilities=["keyword", "full_text"],
            dependencies=["mcp"]
        )
        
        methods = self.implementer.implement_mcp_methods(config)
        
        # Check that all required methods are implemented
        assert "list_resources" in methods
        assert "read_resource" in methods
        assert "list_tools" in methods
        assert "call_tool" in methods
        
        # Check method content
        assert "@self.server.list_resources()" in methods["list_resources"]
        assert "@self.server.read_resource()" in methods["read_resource"]
        assert "@self.server.list_tools()" in methods["list_tools"]
        assert "@self.server.call_tool()" in methods["call_tool"]


class TestQueryHandler:
    """Test query handling functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.handler = QueryHandler()
    
    def create_test_processed_content(self) -> ProcessedContent:
        """Create test processed content for query testing."""
        pages = [
            ProcessedPage(
                url="https://example.com/api",
                title="API Documentation",
                content="Learn about our REST API endpoints and authentication",
                sections=["api"],
                keywords=["api", "rest", "authentication"],
                code_blocks=[],
                cross_references=[],
                metadata={}
            ),
            ProcessedPage(
                url="https://example.com/guide",
                title="Getting Started Guide",
                content="Quick start guide for new users",
                sections=["guides"],
                keywords=["guide", "getting-started", "tutorial"],
                code_blocks=[],
                cross_references=[],
                metadata={}
            )
        ]
        
        search_index = SearchIndex(
            keywords={
                "api": ["https://example.com/api"],
                "guide": ["https://example.com/guide"],
                "authentication": ["https://example.com/api"]
            },
            topics={
                "api": ["https://example.com/api"],
                "guides": ["https://example.com/guide"]
            },
            full_text_index={
                "https://example.com/api": "TITLE: API Documentation CONTENT: Learn about our REST API endpoints and authentication",
                "https://example.com/guide": "TITLE: Getting Started Guide CONTENT: Quick start guide for new users"
            }
        )
        
        return ProcessedContent(
            pages=pages,
            hierarchy=ContentHierarchy([], {}, {}),
            search_index=search_index,
            metadata=ContentMetadata(2, 2, "", datetime.now(), "")
        )
    
    def test_keyword_search(self):
        """Test keyword-based search."""
        processed_content = self.create_test_processed_content()
        
        results = self.handler._keyword_search("api", processed_content, 10)
        
        assert len(results) == 1
        assert results[0]["page"].title == "API Documentation"
        assert results[0]["match_type"] == "keyword"
        assert results[0]["score"] == 10
    
    def test_full_text_search(self):
        """Test full-text search."""
        processed_content = self.create_test_processed_content()
        
        results = self.handler._full_text_search("REST", processed_content, 10)
        
        assert len(results) == 1
        assert results[0]["page"].title == "API Documentation"
        assert results[0]["match_type"] == "full_text"
        assert results[0]["score"] > 0
    
    def test_handle_query(self):
        """Test query handling with different algorithms."""
        processed_content = self.create_test_processed_content()
        
        # Test keyword search
        results = self.handler.handle_query("api", processed_content, "keyword", 5)
        assert len(results) == 1
        assert results[0]["page"].title == "API Documentation"
        
        # Test full-text search
        results = self.handler.handle_query("guide", processed_content, "full_text", 5)
        assert len(results) >= 1
        
        # Test fallback to keyword search for unknown algorithm
        results = self.handler.handle_query("api", processed_content, "unknown", 5)
        assert len(results) == 1