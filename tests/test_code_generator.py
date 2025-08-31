"""Tests for advanced code generation system."""

import pytest
import tempfile
from pathlib import Path
from datetime import datetime

from doc_mcp_generator.code_generator import CodeGenerator
from doc_mcp_generator.models import (
    ProcessedContent, ProcessedPage, ContentHierarchy,
    SearchIndex, ContentMetadata, CodeBlock
)


class TestCodeGenerator:
    """Test advanced code generation functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.generator = CodeGenerator()
    
    def create_test_processed_content(self) -> ProcessedContent:
        """Create test processed content."""
        pages = [
            ProcessedPage(
                url="https://example.com/api",
                title="API Documentation",
                content="Learn about our REST API endpoints and authentication methods.",
                sections=["api", "authentication"],
                keywords=["api", "rest", "authentication", "endpoints"],
                code_blocks=[
                    CodeBlock(language="python", content="import requests\nresponse = requests.get('/api/users')"),
                    CodeBlock(language="javascript", content="fetch('/api/users').then(r => r.json())")
                ],
                cross_references=["https://example.com/auth"],
                metadata={"category": "reference"}
            ),
            ProcessedPage(
                url="https://example.com/auth",
                title="Authentication Guide",
                content="How to authenticate with our API using OAuth2 and API keys.",
                sections=["authentication", "security"],
                keywords=["auth", "oauth2", "api-keys", "security"],
                code_blocks=[
                    CodeBlock(language="bash", content="curl -H 'Authorization: Bearer token' /api/users")
                ],
                cross_references=["https://example.com/api"],
                metadata={"category": "guide"}
            )
        ]
        
        hierarchy = ContentHierarchy(
            root_sections=["api", "authentication"],
            section_tree={"api": ["endpoints", "reference"], "authentication": ["oauth2", "api-keys"]},
            page_sections={
                "https://example.com/api": ["api"],
                "https://example.com/auth": ["authentication"]
            }
        )
        
        search_index = SearchIndex(
            keywords={
                "api": ["https://example.com/api"],
                "authentication": ["https://example.com/auth"],
                "oauth2": ["https://example.com/auth"]
            },
            topics={
                "api": ["https://example.com/api"],
                "authentication": ["https://example.com/auth"]
            },
            full_text_index={
                "https://example.com/api": "TITLE: API Documentation CONTENT: Learn about our REST API",
                "https://example.com/auth": "TITLE: Authentication Guide CONTENT: How to authenticate"
            }
        )
        
        metadata = ContentMetadata(
            total_pages=2,
            total_sections=2,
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
    
    def test_analyze_content(self):
        """Test content analysis for generation parameters."""
        processed_content = self.create_test_processed_content()
        
        stats = self.generator._analyze_content(processed_content)
        
        assert stats["total_pages"] == 2
        assert stats["has_code_blocks"] is True
        assert "python" in stats["languages"]
        assert "javascript" in stats["languages"]
        assert "bash" in stats["languages"]
        assert "api" in stats["sections"]
        assert "authentication" in stats["sections"]
        assert stats["avg_content_length"] > 0
        assert stats["max_content_length"] > 0
    
    def test_determine_search_capabilities(self):
        """Test search capability determination."""
        processed_content = self.create_test_processed_content()
        
        capabilities = self.generator._determine_search_capabilities(processed_content)
        
        assert "keyword" in capabilities
        assert "full_text" in capabilities
        assert "topic" in capabilities
    
    def test_generate_tool_configs(self):
        """Test tool configuration generation."""
        processed_content = self.create_test_processed_content()
        
        tool_configs = self.generator._generate_tool_configs(processed_content)
        
        # Check basic tools
        tool_names = [tool["name"] for tool in tool_configs]
        assert "search_documentation" in tool_names
        assert "get_page_content" in tool_names
        assert "list_sections" in tool_names
        assert "get_related_pages" in tool_names
        
        # Check conditional tools
        assert "search_code" in tool_names  # Should be added due to code blocks
        assert "browse_hierarchy" in tool_names  # Should be added due to hierarchy
        
        # Check tool properties
        search_tool = next(tool for tool in tool_configs if tool["name"] == "search_documentation")
        assert search_tool["enabled"] is True
        assert search_tool["priority"] == 1
    
    def test_prepare_template_context(self):
        """Test template context preparation."""
        processed_content = self.create_test_processed_content()
        config = {
            "server_name": "test-docs",
            "server_description": "Test documentation server",
            "version": "1.0.0"
        }
        
        context = self.generator._prepare_template_context(config, processed_content)
        
        assert context["server_name"] == "test-docs"
        assert context["server_description"] == "Test documentation server"
        assert context["version"] == "1.0.0"
        assert context["total_pages"] == 2
        assert context["has_code_blocks"] is True
        assert "python" in context["languages"]
        assert "api" in context["sections"]
        assert "keyword" in context["search_capabilities"]
        assert len(context["tool_configs"]) >= 4
    
    def test_generate_server_code(self):
        """Test complete server code generation."""
        processed_content = self.create_test_processed_content()
        config = {
            "server_name": "test-docs",
            "server_description": "Test documentation server",
            "version": "1.0.0",
            "enable_caching": True,
            "log_level": "INFO"
        }
        
        generated_files = self.generator.generate_server_code(config, processed_content)
        
        # Check that all expected files are generated
        expected_files = [
            "server.py",
            "tools.py", 
            "search.py",
            "config.py",
            "tests/test_server.py"
        ]
        
        for expected_file in expected_files:
            assert expected_file in generated_files
            assert len(generated_files[expected_file]) > 0
        
        # Check server.py content
        server_code = generated_files["server.py"]
        assert "class TestDocsMCPServer" in server_code
        assert "async def main()" in server_code
        assert "test-docs" in server_code
        
        # Check tools.py content
        tools_code = generated_files["tools.py"]
        assert "class ToolHandler" in tools_code
        assert "async def search_documentation" in tools_code
        assert "async def get_page_content" in tools_code
        
        # Check search.py content
        search_code = generated_files["search.py"]
        assert "class SearchEngine" in search_code
        assert "async def _hybrid_search" in search_code
        assert "async def _keyword_search" in search_code
        
        # Check config.py content
        config_code = generated_files["config.py"]
        assert "class ConfigLoader" in config_code
        assert "def load_content_data" in config_code
        
        # Check test file content
        test_code = generated_files["tests/test_server.py"]
        assert "class TestConfigLoader" in test_code
        assert "class TestSearchEngine" in test_code
        assert "class TestToolHandler" in test_code
    
    def test_validate_generated_code(self):
        """Test code validation functionality."""
        # Valid Python code
        valid_files = {
            "test.py": "def hello():\n    return 'world'"
        }
        
        errors = self.generator.validate_generated_code(valid_files)
        assert len(errors) == 0
        
        # Invalid Python code
        invalid_files = {
            "test.py": "def hello(\n    return 'world'"  # Missing closing parenthesis
        }
        
        errors = self.generator.validate_generated_code(invalid_files)
        assert len(errors) == 1
        assert "Syntax error" in errors[0]
    
    def test_write_generated_files(self):
        """Test file writing functionality."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            
            generated_files = {
                "server.py": "#!/usr/bin/env python3\nprint('Hello, World!')",
                "config.py": "CONFIG = {'test': True}",
                "tests/test_server.py": "import pytest\n\ndef test_example():\n    assert True"
            }
            
            self.generator.write_generated_files(output_dir, generated_files)
            
            # Check files were created
            assert (output_dir / "server.py").exists()
            assert (output_dir / "config.py").exists()
            assert (output_dir / "tests" / "test_server.py").exists()
            
            # Check file contents
            with open(output_dir / "server.py", "r") as f:
                content = f.read()
                assert "Hello, World!" in content
            
            # Check executable permissions on server.py
            server_py = output_dir / "server.py"
            assert os.access(server_py, os.X_OK)
    
    def test_template_rendering_with_real_data(self):
        """Test template rendering with realistic data."""
        processed_content = self.create_test_processed_content()
        config = {
            "server_name": "api-docs",
            "server_description": "API Documentation Server",
            "version": "2.0.0",
            "enable_caching": False,
            "enable_analytics": True,
            "log_level": "DEBUG"
        }
        
        context = self.generator._prepare_template_context(config, processed_content)
        
        # Test server template rendering
        server_template = self.generator.jinja_env.get_template("server_main")
        server_code = server_template.render(context)
        
        # Check that template variables were properly substituted
        assert "api-docs" in server_code
        assert "API Documentation Server" in server_code
        assert "v2.0.0" in server_code
        assert "logging.DEBUG" in server_code
        assert "Total pages: 2" in server_code
        assert "python, javascript, bash" in server_code
        
        # Test tools template rendering
        tools_template = self.generator.jinja_env.get_template("tool_handler")
        tools_code = tools_template.render(context)
        
        # Check tool implementations
        assert "async def search_documentation" in tools_code
        assert "async def search_code" in tools_code  # Should be included due to code blocks
        assert "async def browse_hierarchy" in tools_code  # Should be included due to hierarchy