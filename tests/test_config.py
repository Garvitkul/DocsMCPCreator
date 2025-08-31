"""Tests for configuration management."""

import json
import pytest
import tempfile
from pathlib import Path

from doc_mcp_generator.config import (
    ConfigManager, load_config_from_file, get_config_from_env,
    create_sample_config_file
)
from doc_mcp_generator.models import ScrapingConfig, GeneratorConfig


class TestConfigManager:
    """Test ConfigManager functionality."""
    
    def test_config_manager_init(self):
        """Test ConfigManager initialization."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_dir = Path(temp_dir) / "test_config"
            manager = ConfigManager(str(config_dir))
            
            assert manager.config_dir == config_dir
            assert config_dir.exists()
            assert manager.config_file == config_dir / "config.json"
    
    def test_save_and_load_config(self):
        """Test saving and loading configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = ConfigManager(temp_dir)
            
            # Create test configurations
            scraping_config = ScrapingConfig(url="https://example.com")
            generator_config = GeneratorConfig(
                output_dir="./test",
                server_name="test-server"
            )
            
            # Save configuration
            manager.save_config(scraping_config, generator_config)
            
            # Load configuration
            loaded_config = manager.load_config()
            
            assert loaded_config is not None
            assert loaded_config['version'] == '0.1.0'
            assert loaded_config['scraping']['url'] == "https://example.com"
            assert loaded_config['generator']['server_name'] == "test-server"
    
    def test_load_nonexistent_config(self):
        """Test loading configuration when file doesn't exist."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = ConfigManager(temp_dir)
            loaded_config = manager.load_config()
            assert loaded_config is None
    
    def test_get_default_configs(self):
        """Test getting default configurations."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = ConfigManager(temp_dir)
            
            scraping_config = manager.get_default_scraping_config("https://example.com")
            generator_config = manager.get_default_generator_config("test-server")
            
            assert scraping_config.url == "https://example.com"
            assert scraping_config.max_depth == 5
            assert scraping_config.rate_limit == 1.0
            assert 'nav' in scraping_config.exclude_patterns
            
            assert generator_config.server_name == "test-server"
            assert generator_config.include_search is True
            assert generator_config.python_version == "3.8+"
    
    def test_merge_with_defaults(self):
        """Test merging user configuration with defaults."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = ConfigManager(temp_dir)
            
            user_config = {
                'scraping': {
                    'max_depth': 3,
                    'rate_limit': 0.5
                },
                'generator': {
                    'include_logging': False
                }
            }
            
            scraping_config, generator_config = manager.merge_with_defaults(
                user_config, "https://example.com", "test-server"
            )
            
            # Check merged values
            assert scraping_config.max_depth == 3  # User override
            assert scraping_config.rate_limit == 0.5  # User override
            assert scraping_config.url == "https://example.com"  # Default
            
            assert generator_config.include_logging is False  # User override
            assert generator_config.server_name == "test-server"  # Default


class TestConfigUtilities:
    """Test configuration utility functions."""
    
    def test_load_config_from_file(self):
        """Test loading configuration from a specific file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            test_config = {'test': 'value'}
            json.dump(test_config, f)
            temp_file = f.name
        
        try:
            loaded_config = load_config_from_file(temp_file)
            assert loaded_config == test_config
        finally:
            Path(temp_file).unlink()
    
    def test_load_config_from_nonexistent_file(self):
        """Test loading configuration from nonexistent file."""
        loaded_config = load_config_from_file("nonexistent_file.json")
        assert loaded_config is None
    
    def test_create_sample_config_file(self):
        """Test creating a sample configuration file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "sample_config.json"
            
            created_path = create_sample_config_file(str(output_path))
            
            assert Path(created_path).exists()
            
            # Load and verify the sample config
            with open(output_path, 'r') as f:
                sample_config = json.load(f)
            
            assert 'scraping' in sample_config
            assert 'generator' in sample_config
            assert 'version' in sample_config
            assert sample_config['scraping']['max_depth'] == 5
            assert sample_config['generator']['include_search'] is True
    
    def test_get_config_from_env(self, monkeypatch):
        """Test getting configuration from environment variables."""
        # Set environment variables
        monkeypatch.setenv('DOC_MCP_MAX_DEPTH', '3')
        monkeypatch.setenv('DOC_MCP_RATE_LIMIT', '0.5')
        monkeypatch.setenv('DOC_MCP_USER_AGENT', 'TestAgent/1.0')
        monkeypatch.setenv('DOC_MCP_EXCLUDE_PATTERNS', 'nav,footer,.sidebar')
        monkeypatch.setenv('DOC_MCP_OUTPUT_DIR', './custom_output')
        
        config = get_config_from_env()
        
        assert config['scraping']['max_depth'] == 3
        assert config['scraping']['rate_limit'] == 0.5
        assert config['scraping']['user_agent'] == 'TestAgent/1.0'
        assert config['scraping']['exclude_patterns'] == ['nav', 'footer', '.sidebar']
        assert config['generator']['output_dir'] == './custom_output'