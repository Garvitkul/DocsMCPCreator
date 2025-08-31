"""Tests for data models."""

import pytest
from datetime import datetime
from doc_mcp_generator.models import (
    ScrapedPage, CodeBlock, ScrapingConfig, GeneratorConfig
)


def test_scraped_page_creation():
    """Test ScrapedPage model creation."""
    code_block = CodeBlock(language="python", content="print('hello')")
    page = ScrapedPage(
        url="https://example.com/page1",
        title="Test Page",
        content="This is test content",
        headers=["Header 1", "Header 2"],
        code_blocks=[code_block],
        links=["https://example.com/page2"],
        metadata={"section": "intro"},
        timestamp=datetime.now()
    )
    
    assert page.url == "https://example.com/page1"
    assert page.title == "Test Page"
    assert len(page.code_blocks) == 1
    assert page.code_blocks[0].language == "python"


def test_scraping_config_defaults():
    """Test ScrapingConfig default values."""
    config = ScrapingConfig(url="https://example.com")
    
    assert config.max_depth == 5
    assert config.rate_limit == 1.0
    assert config.exclude_patterns == []
    assert config.include_patterns == []
    assert config.respect_robots_txt is True


def test_generator_config_creation():
    """Test GeneratorConfig model creation."""
    config = GeneratorConfig(
        output_dir="./test_output",
        server_name="test-server"
    )
    
    assert config.output_dir == "./test_output"
    assert config.server_name == "test-server"
    assert config.include_search is True
    assert config.python_version == "3.8+"