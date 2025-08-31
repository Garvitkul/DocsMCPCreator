"""CLI interface for the Documentation MCP Generator."""

import click
import os
import re
from pathlib import Path
from urllib.parse import urlparse
from typing import Optional, List

from .models import ScrapingConfig, GeneratorConfig
from .scraper import DocumentationScraper
from .processor import ContentProcessor
from .generator import MCPServerGenerator
from .storage import DataStore


@click.command()
@click.option('--url', required=True, help='Documentation URL to scrape')
@click.option('--output-dir', default='./generated_mcp_server', 
              help='Directory for generated MCP server')
@click.option('--max-depth', default=5, type=int,
              help='Maximum crawl depth (1-10)')
@click.option('--rate-limit', default=1.0, type=float,
              help='Requests per second limit (0.1-10.0)')
@click.option('--exclude-patterns', multiple=True,
              help='CSS selectors to exclude (can be used multiple times)')
@click.option('--include-patterns', multiple=True,
              help='CSS selectors to include (can be used multiple times)')
@click.option('--server-name', required=True,
              help='Name for the generated MCP server (alphanumeric and hyphens only)')
@click.option('--server-description', default='',
              help='Description for the generated MCP server')
@click.option('--no-robots-txt', is_flag=True,
              help='Ignore robots.txt restrictions')
@click.option('--test-mode', is_flag=True,
              help='Enable test mode (bypasses robots.txt, reduces limits)')
@click.option('--user-agent', default='DocumentationMCPGenerator/0.1.0',
              help='User agent string for web requests')
@click.option('--cache-dir', default='.doc_mcp_cache',
              help='Directory for caching scraped content')
@click.option('--verbose', '-v', is_flag=True,
              help='Enable verbose output')
@click.version_option(version='0.1.0')
def main(url: str, output_dir: str, max_depth: int, rate_limit: float,
         exclude_patterns: tuple, include_patterns: tuple, server_name: str, 
         server_description: str, no_robots_txt: bool, user_agent: str,
         cache_dir: str, verbose: bool, test_mode: bool):
    """Generate an MCP server from documentation website.
    
    Examples:
    
    \b
    # Basic usage
    doc-mcp-generator --url https://docs.example.com --server-name example-docs
    
    \b
    # With custom configuration
    doc-mcp-generator \\
        --url https://cloud.google.com/docs \\
        --server-name gcp-docs \\
        --max-depth 3 \\
        --rate-limit 0.5 \\
        --exclude-patterns "nav" \\
        --exclude-patterns "footer"
    """
    
    # Set up logging level
    if verbose:
        click.echo("Verbose mode enabled")
    
    click.echo("🚀 Starting Documentation MCP Generator...")
    
    # Validate configuration
    if not validate_config(url, output_dir, server_name, max_depth, rate_limit):
        raise click.Abort()
    
    # Adjust settings for test mode
    if test_mode:
        click.echo("🧪 Test mode enabled - bypassing robots.txt and reducing limits")
        no_robots_txt = True
        max_depth = min(max_depth, 2)  # Limit depth in test mode
        rate_limit = max(rate_limit, 2.0)  # Increase rate limit in test mode
    
    # Create configurations
    scraping_config = ScrapingConfig(
        url=url,
        max_depth=max_depth,
        rate_limit=rate_limit,
        exclude_patterns=list(exclude_patterns),
        include_patterns=list(include_patterns),
        respect_robots_txt=not no_robots_txt,
        user_agent=user_agent
    )
    
    generator_config = GeneratorConfig(
        output_dir=output_dir,
        server_name=server_name,
        server_description=server_description or f"MCP server for {url}"
    )
    
    # Display configuration summary
    display_config_summary(scraping_config, generator_config, verbose)
    
    try:
        # Run the pipeline
        run_pipeline(scraping_config, generator_config, cache_dir, verbose)
        
        click.echo("✅ MCP server generation completed successfully!")
        click.echo(f"📁 Generated server location: {output_dir}")
        click.echo(f"📖 See {output_dir}/README.md for setup instructions")
        
    except Exception as e:
        click.echo(f"❌ Error during generation: {str(e)}", err=True)
        if verbose:
            import traceback
            click.echo(traceback.format_exc(), err=True)
        raise click.Abort()


def validate_config(url: str, output_dir: str, server_name: str, 
                   max_depth: int, rate_limit: float) -> bool:
    """Validate user configuration with comprehensive checks."""
    
    # URL validation
    if not validate_url(url):
        return False
    
    # Server name validation
    if not validate_server_name(server_name):
        return False
    
    # Output directory validation
    if not validate_output_dir(output_dir):
        return False
    
    # Numeric parameter validation
    if not validate_numeric_params(max_depth, rate_limit):
        return False
    
    return True


def validate_url(url: str) -> bool:
    """Validate URL format and accessibility."""
    if not url.startswith(('http://', 'https://')):
        click.echo("❌ Error: URL must start with http:// or https://", err=True)
        return False
    
    try:
        parsed = urlparse(url)
        if not parsed.netloc:
            click.echo("❌ Error: Invalid URL format", err=True)
            return False
    except Exception:
        click.echo("❌ Error: Invalid URL format", err=True)
        return False
    
    return True


def validate_server_name(server_name: str) -> bool:
    """Validate server name format."""
    if not server_name.strip():
        click.echo("❌ Error: Server name cannot be empty", err=True)
        return False
    
    # Check for valid characters (alphanumeric, hyphens, underscores)
    if not re.match(r'^[a-zA-Z0-9_-]+$', server_name):
        click.echo("❌ Error: Server name can only contain letters, numbers, hyphens, and underscores", err=True)
        return False
    
    if len(server_name) > 50:
        click.echo("❌ Error: Server name must be 50 characters or less", err=True)
        return False
    
    return True


def validate_output_dir(output_dir: str) -> bool:
    """Validate output directory."""
    try:
        output_path = Path(output_dir)
        
        # Check if parent directory exists and is writable
        parent_dir = output_path.parent
        if not parent_dir.exists():
            click.echo(f"❌ Error: Parent directory does not exist: {parent_dir}", err=True)
            return False
        
        if not os.access(parent_dir, os.W_OK):
            click.echo(f"❌ Error: No write permission for directory: {parent_dir}", err=True)
            return False
        
        # Warn if output directory already exists
        if output_path.exists():
            click.echo(f"⚠️  Warning: Output directory already exists: {output_dir}")
            click.echo("   Existing files may be overwritten.")
            
    except Exception as e:
        click.echo(f"❌ Error validating output directory: {str(e)}", err=True)
        return False
    
    return True


def validate_numeric_params(max_depth: int, rate_limit: float) -> bool:
    """Validate numeric parameters."""
    if not (1 <= max_depth <= 10):
        click.echo("❌ Error: Max depth must be between 1 and 10", err=True)
        return False
    
    if not (0.1 <= rate_limit <= 10.0):
        click.echo("❌ Error: Rate limit must be between 0.1 and 10.0 requests per second", err=True)
        return False
    
    return True


def display_config_summary(scraping_config: ScrapingConfig, 
                          generator_config: GeneratorConfig, 
                          verbose: bool):
    """Display configuration summary."""
    click.echo("\n📋 Configuration Summary:")
    click.echo(f"   URL: {scraping_config.url}")
    click.echo(f"   Server Name: {generator_config.server_name}")
    click.echo(f"   Output Directory: {generator_config.output_dir}")
    click.echo(f"   Max Depth: {scraping_config.max_depth}")
    click.echo(f"   Rate Limit: {scraping_config.rate_limit} req/sec")
    click.echo(f"   Respect robots.txt: {scraping_config.respect_robots_txt}")
    
    if verbose:
        click.echo(f"   User Agent: {scraping_config.user_agent}")
        if scraping_config.exclude_patterns:
            click.echo(f"   Exclude Patterns: {', '.join(scraping_config.exclude_patterns)}")
        if scraping_config.include_patterns:
            click.echo(f"   Include Patterns: {', '.join(scraping_config.include_patterns)}")
    
    click.echo()


def run_pipeline(scraping_config: ScrapingConfig, generator_config: GeneratorConfig,
                cache_dir: str, verbose: bool):
    """Orchestrate the three-phase process."""
    
    # Initialize components
    data_store = DataStore(cache_dir)
    scraper = DocumentationScraper(scraping_config)
    processor = ContentProcessor()
    generator = MCPServerGenerator(generator_config)
    
    # Phase 1: Scraping
    click.echo("🕷️  Phase 1: Scraping documentation...")
    if verbose:
        click.echo(f"   Starting crawl from: {scraping_config.url}")
    
    scraped_pages = scraper.crawl_site(scraping_config.url)
    
    if not scraped_pages:
        stats = scraper.get_crawl_statistics()
        error_msg = f"No pages were successfully scraped. Failed URLs: {len(stats['failed_urls'])}"
        if stats['failed_urls']:
            error_msg += f"\nFirst few failed URLs: {stats['failed_urls'][:3]}"
        
        # Add helpful suggestions based on common issues
        error_msg += "\n\n💡 Common solutions:"
        error_msg += "\n   • SSL issues: Try --test-mode or --no-robots-txt"
        error_msg += "\n   • Robots.txt blocking: Try --no-robots-txt"
        error_msg += "\n   • Network issues: Check your internet connection"
        error_msg += "\n   • Invalid URL: Verify the documentation URL is correct"
        
        raise click.ClickException(error_msg)
    
    click.echo(f"   ✅ Scraped {len(scraped_pages)} pages")
    
    # Save scraped data
    data_store.save_scraped_data(scraped_pages, "scraped_data.json")
    
    # Phase 2: Processing
    click.echo("🔄 Phase 2: Processing content...")
    processed_content = processor.process_scraped_data(scraped_pages)
    
    if verbose:
        click.echo(f"   ✅ Processed {len(processed_content.pages)} pages")
        click.echo(f"   ✅ Created {len(processed_content.hierarchy.root_sections)} root sections")
    
    # Phase 3: Generation
    click.echo("⚙️  Phase 3: Generating MCP server...")
    server_path = generator.generate_server(processed_content)
    
    if verbose:
        click.echo(f"   ✅ Generated server at: {server_path}")


def get_default_config() -> dict:
    """Get default configuration values."""
    return {
        'max_depth': 5,
        'rate_limit': 1.0,
        'respect_robots_txt': True,
        'user_agent': 'DocumentationMCPGenerator/0.1.0',
        'cache_dir': '.doc_mcp_cache',
        'output_dir': './generated_mcp_server'
    }


if __name__ == '__main__':
    main()