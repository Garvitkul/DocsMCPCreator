"""Tests for CLI interface."""

import pytest
from click.testing import CliRunner
from doc_mcp_generator.cli import (
    main, validate_config, validate_url, validate_server_name,
    validate_output_dir, validate_numeric_params
)


class TestCLI:
    """Test CLI functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.runner = CliRunner()
    
    def test_cli_help(self):
        """Test CLI help output."""
        result = self.runner.invoke(main, ['--help'])
        assert result.exit_code == 0
        assert 'Generate an MCP server from documentation website' in result.output
        assert '--url' in result.output
        assert '--server-name' in result.output
    
    def test_cli_version(self):
        """Test CLI version output."""
        result = self.runner.invoke(main, ['--version'])
        assert result.exit_code == 0
        assert '0.1.0' in result.output
    
    def test_cli_missing_required_args(self):
        """Test CLI with missing required arguments."""
        result = self.runner.invoke(main, [])
        assert result.exit_code != 0
        assert 'Missing option' in result.output
    
    def test_cli_invalid_url(self):
        """Test CLI with invalid URL."""
        result = self.runner.invoke(main, [
            '--url', 'invalid-url',
            '--server-name', 'test-server'
        ])
        assert result.exit_code != 0
        assert 'URL must start with http://' in result.output


class TestValidation:
    """Test validation functions."""
    
    def test_validate_url_valid(self):
        """Test URL validation with valid URLs."""
        assert validate_url('https://example.com') is True
        assert validate_url('http://docs.example.com/path') is True
    
    def test_validate_url_invalid(self):
        """Test URL validation with invalid URLs."""
        assert validate_url('invalid-url') is False
        assert validate_url('ftp://example.com') is False
        assert validate_url('') is False
    
    def test_validate_server_name_valid(self):
        """Test server name validation with valid names."""
        assert validate_server_name('test-server') is True
        assert validate_server_name('my_server_123') is True
        assert validate_server_name('ServerName') is True
    
    def test_validate_server_name_invalid(self):
        """Test server name validation with invalid names."""
        assert validate_server_name('') is False
        assert validate_server_name('   ') is False
        assert validate_server_name('server with spaces') is False
        assert validate_server_name('server@domain.com') is False
        assert validate_server_name('a' * 51) is False  # Too long
    
    def test_validate_numeric_params_valid(self):
        """Test numeric parameter validation with valid values."""
        assert validate_numeric_params(5, 1.0) is True
        assert validate_numeric_params(1, 0.1) is True
        assert validate_numeric_params(10, 10.0) is True
    
    def test_validate_numeric_params_invalid(self):
        """Test numeric parameter validation with invalid values."""
        assert validate_numeric_params(0, 1.0) is False  # max_depth too low
        assert validate_numeric_params(11, 1.0) is False  # max_depth too high
        assert validate_numeric_params(5, 0.05) is False  # rate_limit too low
        assert validate_numeric_params(5, 15.0) is False  # rate_limit too high
    
    def test_validate_config_integration(self):
        """Test complete configuration validation."""
        # Valid configuration
        assert validate_config(
            'https://example.com',
            './test_output',
            'test-server',
            5,
            1.0
        ) is True
        
        # Invalid URL
        assert validate_config(
            'invalid-url',
            './test_output',
            'test-server',
            5,
            1.0
        ) is False
        
        # Invalid server name
        assert validate_config(
            'https://example.com',
            './test_output',
            'invalid server name',
            5,
            1.0
        ) is False


class TestConfigurationDisplay:
    """Test configuration display functionality."""
    
    def test_config_summary_display(self):
        """Test that configuration summary displays correctly."""
        # This would require mocking click.echo, but for now we test
        # that the function doesn't raise exceptions
        from doc_mcp_generator.models import ScrapingConfig, GeneratorConfig
        from doc_mcp_generator.cli import display_config_summary
        
        scraping_config = ScrapingConfig(url='https://example.com')
        generator_config = GeneratorConfig(
            output_dir='./test',
            server_name='test-server'
        )
        
        # Should not raise an exception
        display_config_summary(scraping_config, generator_config, verbose=False)
        display_config_summary(scraping_config, generator_config, verbose=True)