"""Configuration management for Documentation MCP Generator."""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import asdict

from .models import ScrapingConfig, GeneratorConfig


class ConfigManager:
    """Manages configuration loading and saving."""
    
    def __init__(self, config_dir: str = ".doc_mcp_config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)
        self.config_file = self.config_dir / "config.json"
    
    def save_config(self, scraping_config: ScrapingConfig, 
                   generator_config: GeneratorConfig) -> None:
        """Save configuration to file."""
        config_data = {
            'scraping': asdict(scraping_config),
            'generator': asdict(generator_config),
            'version': '0.1.0'
        }
        
        with open(self.config_file, 'w') as f:
            json.dump(config_data, f, indent=2, default=str)
    
    def load_config(self) -> Optional[Dict[str, Any]]:
        """Load configuration from file."""
        if not self.config_file.exists():
            return None
        
        try:
            with open(self.config_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None
    
    def get_default_scraping_config(self, url: str) -> ScrapingConfig:
        """Get default scraping configuration."""
        return ScrapingConfig(
            url=url,
            max_depth=5,
            rate_limit=1.0,
            exclude_patterns=[
                'nav', 'footer', '.navigation', '.sidebar',
                '.breadcrumb', '.toc', '#toc'
            ],
            include_patterns=[],
            respect_robots_txt=True,
            user_agent='DocumentationMCPGenerator/0.1.0'
        )
    
    def get_default_generator_config(self, server_name: str, 
                                   output_dir: str = './generated_mcp_server') -> GeneratorConfig:
        """Get default generator configuration."""
        return GeneratorConfig(
            output_dir=output_dir,
            server_name=server_name,
            server_description=f"MCP server generated from documentation",
            include_search=True,
            include_logging=True,
            python_version="3.8+"
        )
    
    def merge_with_defaults(self, user_config: Dict[str, Any], 
                           url: str, server_name: str) -> tuple[ScrapingConfig, GeneratorConfig]:
        """Merge user configuration with defaults."""
        # Get default configurations
        default_scraping = self.get_default_scraping_config(url)
        default_generator = self.get_default_generator_config(server_name)
        
        # Merge scraping config
        scraping_data = asdict(default_scraping)
        if 'scraping' in user_config:
            scraping_data.update(user_config['scraping'])
        
        # Merge generator config
        generator_data = asdict(default_generator)
        if 'generator' in user_config:
            generator_data.update(user_config['generator'])
        
        # Create config objects
        scraping_config = ScrapingConfig(**scraping_data)
        generator_config = GeneratorConfig(**generator_data)
        
        return scraping_config, generator_config


def load_config_from_file(config_file: str) -> Optional[Dict[str, Any]]:
    """Load configuration from a specific file."""
    config_path = Path(config_file)
    
    if not config_path.exists():
        return None
    
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return None


def get_config_from_env() -> Dict[str, Any]:
    """Get configuration values from environment variables."""
    config = {}
    
    # Scraping configuration from environment
    if os.getenv('DOC_MCP_MAX_DEPTH'):
        config.setdefault('scraping', {})['max_depth'] = int(os.getenv('DOC_MCP_MAX_DEPTH'))
    
    if os.getenv('DOC_MCP_RATE_LIMIT'):
        config.setdefault('scraping', {})['rate_limit'] = float(os.getenv('DOC_MCP_RATE_LIMIT'))
    
    if os.getenv('DOC_MCP_USER_AGENT'):
        config.setdefault('scraping', {})['user_agent'] = os.getenv('DOC_MCP_USER_AGENT')
    
    if os.getenv('DOC_MCP_EXCLUDE_PATTERNS'):
        patterns = os.getenv('DOC_MCP_EXCLUDE_PATTERNS').split(',')
        config.setdefault('scraping', {})['exclude_patterns'] = [p.strip() for p in patterns]
    
    # Generator configuration from environment
    if os.getenv('DOC_MCP_OUTPUT_DIR'):
        config.setdefault('generator', {})['output_dir'] = os.getenv('DOC_MCP_OUTPUT_DIR')
    
    if os.getenv('DOC_MCP_PYTHON_VERSION'):
        config.setdefault('generator', {})['python_version'] = os.getenv('DOC_MCP_PYTHON_VERSION')
    
    return config


def create_sample_config_file(output_path: str = "doc_mcp_config.json"):
    """Create a sample configuration file."""
    sample_config = {
        "scraping": {
            "max_depth": 5,
            "rate_limit": 1.0,
            "exclude_patterns": [
                "nav", "footer", ".navigation", ".sidebar",
                ".breadcrumb", ".toc", "#toc"
            ],
            "include_patterns": [],
            "respect_robots_txt": True,
            "user_agent": "DocumentationMCPGenerator/0.1.0"
        },
        "generator": {
            "server_description": "Generated MCP server from documentation",
            "include_search": True,
            "include_logging": True,
            "python_version": "3.8+"
        },
        "version": "0.1.0"
    }
    
    with open(output_path, 'w') as f:
        json.dump(sample_config, f, indent=2)
    
    return output_path