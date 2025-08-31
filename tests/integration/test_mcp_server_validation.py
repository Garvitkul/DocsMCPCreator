"""Tests for validating generated MCP server functionality."""

import pytest
import json
import tempfile
import subprocess
import sys
import time
import asyncio
from pathlib import Path
from unittest.mock import patch, MagicMock

from tests.integration.mock_documentation_site import MockDocumentationSite
from doc_mcp_generator.models import ScrapingConfig, GeneratorConfig
from doc_mcp_generator.scraper import DocumentationScraper
from doc_mcp_generator.processor import ContentProcessor
from doc_mcp_generator.generator import MCPServerGenerator


class TestMCPServerGeneration:
    """Test MCP server generation and structure validation."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def test_generated_server_structure(self):
        """Test that generated server has correct file structure."""
        
        with MockDocumentationSite() as mock_server:
            # Generate a complete MCP server
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=2,
                rate_limit=10.0
            )
            
            generator_config = GeneratorConfig(
                output_dir=self.temp_dir + "/test_server",
                server_name="test-validation-server",
                server_description="Test server for validation"
            )
            
            # Run complete pipeline
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            # Validate file structure
            server_dir = Path(server_path)
            
            # Check required files exist
            required_files = [
                "server.py",
                "server_simple.py",  # Backward compatibility version
                "tools.py",
                "search.py", 
                "config.py",
                "content_data.json",
                "requirements.txt",
                "package.json",
                "Dockerfile",
                "docker-compose.yml",
                "README.md",
                "mcp_config.json"
            ]
            
            for file_name in required_files:
                file_path = server_dir / file_name
                assert file_path.exists(), f"Required file missing: {file_name}"
                assert file_path.stat().st_size > 0, f"File is empty: {file_name}"
            
            # Check test directory
            test_dir = server_dir / "tests"
            assert test_dir.exists()
            assert (test_dir / "test_server.py").exists()
            
            # Validate Python files are executable
            python_files = ["server.py", "server_simple.py"]
            for py_file in python_files:
                py_path = server_dir / py_file
                assert py_path.stat().st_mode & 0o111, f"Python file not executable: {py_file}"
    
    def test_content_data_validation(self):
        """Test that content_data.json is properly formatted and complete."""
        
        with MockDocumentationSite() as mock_server:
            # Generate server
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=2,
                rate_limit=10.0
            )
            
            generator_config = GeneratorConfig(
                output_dir=self.temp_dir + "/content_test",
                server_name="content-test-server"
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            # Load and validate content data
            content_data_path = Path(server_path) / "content_data.json"
            with open(content_data_path, 'r', encoding='utf-8') as f:
                content_data = json.load(f)
            
            # Validate structure
            required_keys = ['pages', 'search_index', 'hierarchy', 'metadata', 'generation_info']
            for key in required_keys:
                assert key in content_data, f"Missing key in content_data: {key}"
            
            # Validate pages
            assert len(content_data['pages']) > 0
            for page in content_data['pages']:
                page_keys = ['url', 'title', 'content', 'sections', 'keywords', 'code_blocks']
                for key in page_keys:
                    assert key in page, f"Missing key in page: {key}"
            
            # Validate search index
            search_index = content_data['search_index']
            assert 'keywords' in search_index
            assert 'topics' in search_index
            assert 'full_text_index' in search_index
            assert len(search_index['keywords']) > 0
            
            # Validate hierarchy
            hierarchy = content_data['hierarchy']
            assert 'root_sections' in hierarchy
            assert 'section_tree' in hierarchy
            assert 'page_sections' in hierarchy
            
            # Validate metadata
            metadata = content_data['metadata']
            assert metadata['total_pages'] == len(content_data['pages'])
            assert 'source_url' in metadata
            assert 'processing_timestamp' in metadata
    
    def test_generated_code_syntax(self):
        """Test that generated Python code has valid syntax."""
        
        with MockDocumentationSite() as mock_server:
            # Generate server
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=2,
                rate_limit=10.0
            )
            
            generator_config = GeneratorConfig(
                output_dir=self.temp_dir + "/syntax_test",
                server_name="syntax-test-server"
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            # Check syntax of all Python files
            server_dir = Path(server_path)
            python_files = [
                "server.py",
                "server_simple.py",
                "tools.py",
                "search.py",
                "config.py",
                "tests/test_server.py"
            ]
            
            for py_file in python_files:
                py_path = server_dir / py_file
                if py_path.exists():
                    # Check syntax by compiling
                    with open(py_path, 'r', encoding='utf-8') as f:
                        code = f.read()
                    
                    try:
                        compile(code, str(py_path), 'exec')
                    except SyntaxError as e:
                        pytest.fail(f"Syntax error in {py_file}: {e}")
    
    def test_requirements_validation(self):
        """Test that requirements.txt contains valid dependencies."""
        
        with MockDocumentationSite() as mock_server:
            # Generate server
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=1,
                rate_limit=10.0
            )
            
            generator_config = GeneratorConfig(
                output_dir=self.temp_dir + "/req_test",
                server_name="req-test-server"
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            # Validate requirements.txt
            req_path = Path(server_path) / "requirements.txt"
            with open(req_path, 'r') as f:
                requirements = f.read()
            
            # Check for essential dependencies
            essential_deps = ['mcp', 'asyncio', 'pydantic']
            for dep in essential_deps:
                assert dep in requirements, f"Missing essential dependency: {dep}"
            
            # Validate format (should have version specifiers)
            lines = [line.strip() for line in requirements.split('\n') if line.strip() and not line.startswith('#')]
            for line in lines:
                if '==' in line or '>=' in line or '<=' in line or '~=' in line:
                    continue  # Has version specifier
                elif line.isalpha() or '-' in line:
                    continue  # Package name without version (acceptable)
                else:
                    pytest.fail(f"Invalid requirement format: {line}")


class TestMCPServerFunctionality:
    """Test actual MCP server functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def create_test_server(self):
        """Create a test MCP server."""
        with MockDocumentationSite() as mock_server:
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=2,
                rate_limit=10.0
            )
            
            generator_config = GeneratorConfig(
                output_dir=self.temp_dir + "/func_test",
                server_name="func-test-server"
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            return server_path
    
    def test_server_import_validation(self):
        """Test that generated server modules can be imported."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        # Add server directory to Python path
        sys.path.insert(0, str(server_dir))
        
        try:
            # Test importing main modules
            import config
            import search
            import tools
            
            # Test that classes can be instantiated
            config_loader = config.ConfigLoader()
            assert config_loader is not None
            
            # Test configuration loading
            content_data = config_loader.load_content_data()
            assert content_data is not None
            assert 'pages' in content_data
            
            # Test search engine
            search_engine = search.SearchEngine(config_loader)
            assert search_engine is not None
            
            # Test tool handler
            tool_handler = tools.ToolHandler(search_engine, config_loader)
            assert tool_handler is not None
            
        except ImportError as e:
            pytest.fail(f"Failed to import generated modules: {e}")
        finally:
            # Clean up Python path
            sys.path.remove(str(server_dir))
    
    @pytest.mark.asyncio
    async def test_mcp_protocol_methods(self):
        """Test MCP protocol method implementations."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        sys.path.insert(0, str(server_dir))
        
        try:
            import config
            import search
            import tools
            
            # Set up components
            config_loader = config.ConfigLoader()
            search_engine = search.SearchEngine(config_loader)
            tool_handler = tools.ToolHandler(search_engine, config_loader)
            
            # Test list_resources
            resources = await tool_handler.list_resources()
            assert isinstance(resources, list)
            assert len(resources) > 0
            
            # Validate resource structure
            for resource in resources:
                assert hasattr(resource, 'uri')
                assert hasattr(resource, 'name')
                assert resource.uri.startswith('doc://')
            
            # Test read_resource
            if resources:
                test_uri = resources[0].uri
                content = await tool_handler.read_resource(test_uri)
                assert isinstance(content, str)
                assert len(content) > 0
            
            # Test list_tools
            tools_list = await tool_handler.list_tools()
            assert isinstance(tools_list, list)
            assert len(tools_list) > 0
            
            # Validate tool structure
            expected_tools = ['search_documentation', 'get_page_content', 'list_sections']
            tool_names = [tool.name for tool in tools_list]
            
            for expected_tool in expected_tools:
                assert expected_tool in tool_names, f"Missing expected tool: {expected_tool}"
            
            # Test call_tool - search_documentation
            search_result = await tool_handler.call_tool('search_documentation', {'query': 'API'})
            assert isinstance(search_result, list)
            assert len(search_result) > 0
            
            # Test call_tool - list_sections
            sections_result = await tool_handler.call_tool('list_sections', {})
            assert isinstance(sections_result, list)
            assert len(sections_result) > 0
            
        except Exception as e:
            pytest.fail(f"MCP protocol method test failed: {e}")
        finally:
            sys.path.remove(str(server_dir))
    
    @pytest.mark.asyncio
    async def test_search_functionality(self):
        """Test search functionality of generated server."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        sys.path.insert(0, str(server_dir))
        
        try:
            import config
            import search
            
            config_loader = config.ConfigLoader()
            search_engine = search.SearchEngine(config_loader)
            
            # Test different search algorithms
            search_algorithms = ['keyword', 'full_text', 'hybrid']
            
            for algorithm in search_algorithms:
                results = await search_engine.search('API', limit=5, algorithm=algorithm)
                assert isinstance(results, list)
                
                # Validate result structure
                for result in results:
                    assert 'url' in result
                    assert 'title' in result
                    assert 'summary' in result
                    assert 'score' in result
                    assert isinstance(result['score'], (int, float))
            
            # Test search with different queries
            test_queries = ['getting started', 'authentication', 'tutorial']
            
            for query in test_queries:
                results = await search_engine.search(query, limit=3)
                assert isinstance(results, list)
                # Results might be empty for some queries, which is acceptable
            
        except Exception as e:
            pytest.fail(f"Search functionality test failed: {e}")
        finally:
            sys.path.remove(str(server_dir))
    
    def test_configuration_loading(self):
        """Test configuration loading and validation."""
        
        server_path = self.create_test_server()
        server_dir = Path(server_path)
        
        sys.path.insert(0, str(server_dir))
        
        try:
            import config
            
            config_loader = config.ConfigLoader()
            
            # Test content data loading
            content_data = config_loader.load_content_data()
            assert content_data is not None
            assert isinstance(content_data, dict)
            
            # Test configuration values
            server_name = config_loader.get_config('server_name')
            assert server_name == 'func-test-server'
            
            version = config_loader.get_config('version')
            assert version is not None
            
            # Test default values
            default_value = config_loader.get_config('nonexistent_key', 'default')
            assert default_value == 'default'
            
        except Exception as e:
            pytest.fail(f"Configuration loading test failed: {e}")
        finally:
            sys.path.remove(str(server_dir))


class TestMCPServerDeployment:
    """Test deployment aspects of generated MCP servers."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def test_docker_configuration(self):
        """Test Docker configuration files."""
        
        with MockDocumentationSite() as mock_server:
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=1,
                rate_limit=10.0
            )
            
            generator_config = GeneratorConfig(
                output_dir=self.temp_dir + "/docker_test",
                server_name="docker-test-server"
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            server_dir = Path(server_path)
            
            # Validate Dockerfile
            dockerfile_path = server_dir / "Dockerfile"
            assert dockerfile_path.exists()
            
            with open(dockerfile_path, 'r') as f:
                dockerfile_content = f.read()
            
            # Check essential Dockerfile components
            assert 'FROM python:' in dockerfile_content
            assert 'COPY requirements.txt' in dockerfile_content
            assert 'COPY server.py' in dockerfile_content
            assert 'COPY content_data.json' in dockerfile_content
            assert 'CMD ["python", "server.py"]' in dockerfile_content
            
            # Validate docker-compose.yml
            compose_path = server_dir / "docker-compose.yml"
            assert compose_path.exists()
            
            with open(compose_path, 'r') as f:
                compose_content = f.read()
            
            assert 'version:' in compose_content
            assert 'services:' in compose_content
            assert 'docker-test-server' in compose_content
    
    def test_mcp_client_configuration(self):
        """Test MCP client configuration file."""
        
        with MockDocumentationSite() as mock_server:
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=1,
                rate_limit=10.0
            )
            
            generator_config = GeneratorConfig(
                output_dir=self.temp_dir + "/mcp_config_test",
                server_name="mcp-config-test-server"
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            # Validate MCP configuration
            mcp_config_path = Path(server_path) / "mcp_config.json"
            assert mcp_config_path.exists()
            
            with open(mcp_config_path, 'r') as f:
                mcp_config = json.load(f)
            
            # Validate structure
            assert 'mcpServers' in mcp_config
            assert 'mcp-config-test-server' in mcp_config['mcpServers']
            
            server_config = mcp_config['mcpServers']['mcp-config-test-server']
            assert 'command' in server_config
            assert 'args' in server_config
            assert server_config['command'] == 'python'
            assert 'server.py' in server_config['args']
    
    def test_readme_documentation(self):
        """Test README documentation completeness."""
        
        with MockDocumentationSite() as mock_server:
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=1,
                rate_limit=10.0
            )
            
            generator_config = GeneratorConfig(
                output_dir=self.temp_dir + "/readme_test",
                server_name="readme-test-server",
                server_description="Test server for README validation"
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            # Validate README
            readme_path = Path(server_path) / "README.md"
            assert readme_path.exists()
            
            with open(readme_path, 'r') as f:
                readme_content = f.read()
            
            # Check essential sections
            required_sections = [
                '# readme-test-server MCP Server',
                '## Installation',
                '## Usage',
                '## Available Tools',
                '## Configuration'
            ]
            
            for section in required_sections:
                assert section in readme_content, f"Missing README section: {section}"
            
            # Check that server description is included
            assert "Test server for README validation" in readme_content
            
            # Check that installation instructions are present
            assert 'pip install' in readme_content
            assert 'requirements.txt' in readme_content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])