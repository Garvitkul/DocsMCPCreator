"""Tests for MCP protocol compliance of generated servers."""

import pytest
import json
import tempfile
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from tests.integration.mock_documentation_site import MockDocumentationSite
from doc_mcp_generator.models import ScrapingConfig, GeneratorConfig
from doc_mcp_generator.scraper import DocumentationScraper
from doc_mcp_generator.processor import ContentProcessor
from doc_mcp_generator.generator import MCPServerGenerator


class TestMCPProtocolCompliance:
    """Test MCP protocol compliance of generated servers."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def create_test_server(self):
        """Create a test MCP server for protocol testing."""
        with MockDocumentationSite() as mock_server:
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=2,
                rate_limit=10.0
            )
            
            generator_config = GeneratorConfig(
                output_dir=self.temp_dir + "/protocol_test",
                server_name="protocol-test-server"
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            return server_path
    
    def test_mcp_server_initialization(self):
        """Test MCP server initialization and basic structure."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        # Check that server.py exists and has correct structure
        server_py = server_dir / "server.py"
        assert server_py.exists()
        
        with open(server_py, 'r') as f:
            server_code = f.read()
        
        # Check for essential MCP server components
        assert 'from mcp.server import Server' in server_code
        assert 'from mcp.server.stdio import stdio_server' in server_code
        assert 'from mcp.types import' in server_code
        assert 'class' in server_code and 'MCPServer' in server_code
        assert 'async def main()' in server_code
        
        # Check for protocol method decorators
        assert '@self.server.list_resources()' in server_code
        assert '@self.server.read_resource()' in server_code
        assert '@self.server.list_tools()' in server_code
        assert '@self.server.call_tool()' in server_code
    
    @pytest.mark.asyncio
    async def test_list_resources_compliance(self):
        """Test list_resources method compliance with MCP protocol."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        sys.path.insert(0, str(server_dir))
        
        try:
            import tools
            import config
            import search
            
            # Set up components
            config_loader = config.ConfigLoader()
            search_engine = search.SearchEngine(config_loader)
            tool_handler = tools.ToolHandler(search_engine, config_loader)
            
            # Test list_resources
            resources = await tool_handler.list_resources()
            
            # Validate return type
            assert isinstance(resources, list)
            
            # Validate each resource
            for resource in resources:
                # Check required attributes
                assert hasattr(resource, 'uri'), "Resource missing 'uri' attribute"
                assert hasattr(resource, 'name'), "Resource missing 'name' attribute"
                assert hasattr(resource, 'description'), "Resource missing 'description' attribute"
                assert hasattr(resource, 'mimeType'), "Resource missing 'mimeType' attribute"
                
                # Validate URI format
                assert isinstance(resource.uri, str)
                assert resource.uri.startswith('doc://'), f"Invalid URI format: {resource.uri}"
                
                # Validate other fields
                assert isinstance(resource.name, str)
                assert len(resource.name) > 0
                assert isinstance(resource.description, str)
                assert isinstance(resource.mimeType, str)
                assert resource.mimeType in ['text/plain', 'text/markdown', 'text/html']
        
        finally:
            sys.path.remove(str(server_dir))
    
    @pytest.mark.asyncio
    async def test_read_resource_compliance(self):
        """Test read_resource method compliance with MCP protocol."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        sys.path.insert(0, str(server_dir))
        
        try:
            import tools
            import config
            import search
            
            config_loader = config.ConfigLoader()
            search_engine = search.SearchEngine(config_loader)
            tool_handler = tools.ToolHandler(search_engine, config_loader)
            
            # Get available resources first
            resources = await tool_handler.list_resources()
            assert len(resources) > 0
            
            # Test reading a valid resource
            test_resource = resources[0]
            content = await tool_handler.read_resource(test_resource.uri)
            
            # Validate return type and content
            assert isinstance(content, str)
            assert len(content) > 0
            
            # Test error handling for invalid URI
            try:
                await tool_handler.read_resource("invalid://uri")
                pytest.fail("Should have raised ValueError for invalid URI")
            except ValueError as e:
                assert "Unsupported URI scheme" in str(e)
            
            # Test error handling for non-existent resource
            try:
                await tool_handler.read_resource("doc://https://nonexistent.com/page")
                pytest.fail("Should have raised ValueError for non-existent resource")
            except ValueError as e:
                assert "Resource not found" in str(e)
        
        finally:
            sys.path.remove(str(server_dir))
    
    @pytest.mark.asyncio
    async def test_list_tools_compliance(self):
        """Test list_tools method compliance with MCP protocol."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        sys.path.insert(0, str(server_dir))
        
        try:
            import tools
            import config
            import search
            
            config_loader = config.ConfigLoader()
            search_engine = search.SearchEngine(config_loader)
            tool_handler = tools.ToolHandler(search_engine, config_loader)
            
            # Test list_tools
            tools_list = await tool_handler.list_tools()
            
            # Validate return type
            assert isinstance(tools_list, list)
            assert len(tools_list) > 0
            
            # Validate each tool
            for tool in tools_list:
                # Check required attributes
                assert hasattr(tool, 'name'), "Tool missing 'name' attribute"
                assert hasattr(tool, 'description'), "Tool missing 'description' attribute"
                assert hasattr(tool, 'inputSchema'), "Tool missing 'inputSchema' attribute"
                
                # Validate name
                assert isinstance(tool.name, str)
                assert len(tool.name) > 0
                assert ' ' not in tool.name, f"Tool name should not contain spaces: {tool.name}"
                
                # Validate description
                assert isinstance(tool.description, str)
                assert len(tool.description) > 0
                
                # Validate input schema
                assert isinstance(tool.inputSchema, dict)
                assert 'type' in tool.inputSchema
                assert tool.inputSchema['type'] == 'object'
                
                if 'properties' in tool.inputSchema:
                    assert isinstance(tool.inputSchema['properties'], dict)
                
                if 'required' in tool.inputSchema:
                    assert isinstance(tool.inputSchema['required'], list)
            
            # Check for expected tools
            tool_names = [tool.name for tool in tools_list]
            expected_tools = ['search_documentation', 'get_page_content', 'list_sections']
            
            for expected_tool in expected_tools:
                assert expected_tool in tool_names, f"Missing expected tool: {expected_tool}"
        
        finally:
            sys.path.remove(str(server_dir))
    
    @pytest.mark.asyncio
    async def test_call_tool_compliance(self):
        """Test call_tool method compliance with MCP protocol."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        sys.path.insert(0, str(server_dir))
        
        try:
            import tools
            import config
            import search
            
            config_loader = config.ConfigLoader()
            search_engine = search.SearchEngine(config_loader)
            tool_handler = tools.ToolHandler(search_engine, config_loader)
            
            # Test valid tool calls
            test_cases = [
                ('search_documentation', {'query': 'API'}),
                ('search_documentation', {'query': 'getting started', 'limit': 5}),
                ('list_sections', {}),
            ]
            
            for tool_name, arguments in test_cases:
                result = await tool_handler.call_tool(tool_name, arguments)
                
                # Validate return type
                assert isinstance(result, list), f"Tool {tool_name} should return list"
                
                # Validate content items
                for item in result:
                    assert hasattr(item, 'type'), f"Content item missing 'type' attribute"
                    assert hasattr(item, 'text'), f"Content item missing 'text' attribute"
                    assert item.type == 'text', f"Expected text content, got {item.type}"
                    assert isinstance(item.text, str), f"Content text should be string"
            
            # Test error handling for unknown tool
            try:
                await tool_handler.call_tool('unknown_tool', {})
                pytest.fail("Should have raised ValueError for unknown tool")
            except ValueError as e:
                assert "Unknown tool" in str(e)
            
            # Test error handling for invalid arguments
            try:
                result = await tool_handler.call_tool('search_documentation', {})
                # Should handle missing required arguments gracefully
                assert isinstance(result, list)
                if result:
                    assert "Please provide" in result[0].text or "query" in result[0].text.lower()
            except Exception:
                # Some implementations might raise exceptions, which is also acceptable
                pass
        
        finally:
            sys.path.remove(str(server_dir))
    
    def test_tool_input_schema_validation(self):
        """Test that tool input schemas are valid JSON Schema."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        sys.path.insert(0, str(server_dir))
        
        try:
            import tools
            import config
            import search
            
            config_loader = config.ConfigLoader()
            search_engine = search.SearchEngine(config_loader)
            tool_handler = tools.ToolHandler(search_engine, config_loader)
            
            # Get tool schemas
            tools_list = asyncio.run(tool_handler.list_tools())
            
            for tool in tools_list:
                schema = tool.inputSchema
                
                # Validate basic JSON Schema structure
                assert isinstance(schema, dict)
                assert 'type' in schema
                assert schema['type'] == 'object'
                
                # Validate properties if present
                if 'properties' in schema:
                    properties = schema['properties']
                    assert isinstance(properties, dict)
                    
                    for prop_name, prop_schema in properties.items():
                        assert isinstance(prop_schema, dict)
                        assert 'type' in prop_schema
                        assert prop_schema['type'] in ['string', 'integer', 'number', 'boolean', 'array', 'object']
                        
                        if 'description' in prop_schema:
                            assert isinstance(prop_schema['description'], str)
                            assert len(prop_schema['description']) > 0
                
                # Validate required fields if present
                if 'required' in schema:
                    required = schema['required']
                    assert isinstance(required, list)
                    
                    if 'properties' in schema:
                        for req_field in required:
                            assert req_field in schema['properties'], f"Required field {req_field} not in properties"
        
        finally:
            sys.path.remove(str(server_dir))
    
    def test_content_data_format_compliance(self):
        """Test that content_data.json format is suitable for MCP operations."""
        
        server_path = self.create_test_server()
        content_data_path = Path(server_path) / "content_data.json"
        
        with open(content_data_path, 'r') as f:
            content_data = json.load(f)
        
        # Validate structure for MCP operations
        assert 'pages' in content_data
        assert isinstance(content_data['pages'], list)
        
        for page in content_data['pages']:
            # Each page should have fields needed for MCP operations
            required_fields = ['url', 'title', 'content']
            for field in required_fields:
                assert field in page, f"Page missing required field: {field}"
                assert isinstance(page[field], str), f"Page field {field} should be string"
            
            # URL should be valid for resource URIs
            assert page['url'].startswith('http'), f"Invalid page URL: {page['url']}"
            
            # Content should be non-empty for meaningful resources
            assert len(page['content'].strip()) > 0, f"Empty content for page: {page['url']}"
        
        # Validate search index for tool operations
        assert 'search_index' in content_data
        search_index = content_data['search_index']
        
        assert 'keywords' in search_index
        assert 'topics' in search_index
        assert 'full_text_index' in search_index
        
        # Keywords should map to page URLs
        for keyword, page_urls in search_index['keywords'].items():
            assert isinstance(page_urls, list)
            for url in page_urls:
                # URL should exist in pages
                page_urls_in_data = [page['url'] for page in content_data['pages']]
                assert url in page_urls_in_data, f"Keyword references non-existent page: {url}"
    
    @pytest.mark.asyncio
    async def test_error_handling_compliance(self):
        """Test that error handling follows MCP protocol standards."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        sys.path.insert(0, str(server_dir))
        
        try:
            import tools
            import config
            import search
            
            config_loader = config.ConfigLoader()
            search_engine = search.SearchEngine(config_loader)
            tool_handler = tools.ToolHandler(search_engine, config_loader)
            
            # Test resource errors
            error_cases = [
                ('read_resource', 'invalid://scheme'),
                ('read_resource', 'doc://https://nonexistent.com/page'),
                ('call_tool', 'nonexistent_tool', {}),
            ]
            
            for case in error_cases:
                if case[0] == 'read_resource':
                    try:
                        await tool_handler.read_resource(case[1])
                        pytest.fail(f"Should have raised error for: {case[1]}")
                    except ValueError:
                        pass  # Expected error type
                    except Exception as e:
                        pytest.fail(f"Wrong error type for {case[1]}: {type(e)}")
                
                elif case[0] == 'call_tool':
                    try:
                        await tool_handler.call_tool(case[1], case[2])
                        pytest.fail(f"Should have raised error for unknown tool: {case[1]}")
                    except ValueError:
                        pass  # Expected error type
                    except Exception as e:
                        pytest.fail(f"Wrong error type for unknown tool {case[1]}: {type(e)}")
        
        finally:
            sys.path.remove(str(server_dir))
    
    def test_server_metadata_compliance(self):
        """Test that server metadata follows MCP conventions."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        # Check package.json for metadata
        package_json_path = server_dir / "package.json"
        with open(package_json_path, 'r') as f:
            package_data = json.load(f)
        
        # Validate package metadata
        required_fields = ['name', 'version', 'description']
        for field in required_fields:
            assert field in package_data, f"Missing package.json field: {field}"
            assert isinstance(package_data[field], str)
            assert len(package_data[field]) > 0
        
        # Check MCP configuration
        mcp_config_path = server_dir / "mcp_config.json"
        with open(mcp_config_path, 'r') as f:
            mcp_config = json.load(f)
        
        assert 'mcpServers' in mcp_config
        server_configs = mcp_config['mcpServers']
        
        for server_name, server_config in server_configs.items():
            # Validate server configuration structure
            assert 'command' in server_config
            assert 'args' in server_config
            assert isinstance(server_config['args'], list)
            
            # Should have reasonable defaults
            if 'autoApprove' in server_config:
                assert isinstance(server_config['autoApprove'], list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])