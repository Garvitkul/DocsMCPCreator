#!/usr/bin/env python3
"""
Basic usage examples for Documentation MCP Generator.

This script demonstrates how to use the Documentation MCP Generator
programmatically to create MCP servers from documentation websites.
"""

import tempfile
from pathlib import Path

from doc_mcp_generator.models import ScrapingConfig, GeneratorConfig
from doc_mcp_generator.scraper import DocumentationScraper
from doc_mcp_generator.processor import ContentProcessor
from doc_mcp_generator.generator import MCPServerGenerator
from doc_mcp_generator.storage import DataStore


def basic_example():
    """Basic example of generating an MCP server."""
    print("🚀 Basic MCP Server Generation Example")
    
    # Configure scraping
    scraping_config = ScrapingConfig(
        url="https://docs.python.org/3/",
        max_depth=2,
        rate_limit=1.0,
        respect_robots_txt=True
    )
    
    # Configure generation
    generator_config = GeneratorConfig(
        output_dir="./python-docs-mcp",
        server_name="python-docs",
        server_description="Python 3 Documentation MCP Server"
    )
    
    try:
        # Step 1: Scrape the documentation
        print("📥 Scraping documentation...")
        scraper = DocumentationScraper(scraping_config)
        scraped_pages = scraper.crawl_site(scraping_config.url)
        print(f"   Scraped {len(scraped_pages)} pages")
        
        # Step 2: Process the content
        print("🔄 Processing content...")
        processor = ContentProcessor()
        processed_content = processor.process_scraped_data(scraped_pages)
        print(f"   Processed {len(processed_content.pages)} pages")
        print(f"   Created {len(processed_content.hierarchy.root_sections)} root sections")
        
        # Step 3: Generate MCP server
        print("⚙️  Generating MCP server...")
        generator = MCPServerGenerator(generator_config)
        server_path = generator.generate_server(processed_content)
        print(f"   Generated server at: {server_path}")
        
        print("✅ MCP server generation completed successfully!")
        print(f"📁 Server location: {server_path}")
        print(f"📖 See {server_path}/README.md for setup instructions")
        
    except Exception as e:
        print(f"❌ Error: {e}")


def advanced_example():
    """Advanced example with custom configuration and storage."""
    print("\n🔧 Advanced MCP Server Generation Example")
    
    # Create temporary directory for this example
    with tempfile.TemporaryDirectory() as temp_dir:
        # Advanced scraping configuration
        scraping_config = ScrapingConfig(
            url="https://fastapi.tiangolo.com/",
            max_depth=3,
            rate_limit=2.0,
            exclude_patterns=["nav", "footer", ".sidebar"],
            include_patterns=["/tutorial/", "/advanced/"],
            respect_robots_txt=True,
            user_agent="DocMCPGenerator-Example/1.0"
        )
        
        # Advanced generation configuration
        generator_config = GeneratorConfig(
            output_dir=Path(temp_dir) / "fastapi-mcp",
            server_name="fastapi-docs",
            server_description="FastAPI Documentation MCP Server",
            include_search=True,
            include_logging=True
        )
        
        # Set up storage for caching
        storage_dir = Path(temp_dir) / "storage"
        data_store = DataStore(str(storage_dir))
        
        try:
            print("📥 Scraping with advanced configuration...")
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            # Save scraped data for future use
            print("💾 Saving scraped data...")
            data_store.save_scraped_data(scraped_pages, "fastapi_scraped.json")
            
            print("🔄 Processing with advanced features...")
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            # Save processed data
            print("💾 Saving processed data...")
            data_store.save_processed_data(processed_content, "fastapi_processed.json")
            
            print("⚙️  Generating advanced MCP server...")
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            # Display statistics
            stats = scraper.get_crawl_statistics()
            print(f"\n📊 Crawling Statistics:")
            print(f"   Total pages scraped: {stats['total_pages_scraped']}")
            print(f"   Total pages failed: {stats['total_pages_failed']}")
            print(f"   Success rate: {stats['success_rate']:.2%}")
            
            print(f"\n📈 Content Statistics:")
            print(f"   Total pages: {processed_content.metadata.total_pages}")
            print(f"   Total sections: {processed_content.metadata.total_sections}")
            print(f"   Keywords indexed: {len(processed_content.search_index.keywords)}")
            print(f"   Topics indexed: {len(processed_content.search_index.topics)}")
            
            print(f"\n✅ Advanced MCP server generated at: {server_path}")
            
        except Exception as e:
            print(f"❌ Error in advanced example: {e}")


def configuration_example():
    """Example showing different configuration options."""
    print("\n⚙️  Configuration Examples")
    
    # Minimal configuration
    minimal_config = ScrapingConfig(
        url="https://docs.example.com",
        max_depth=1,
        rate_limit=0.5
    )
    print("📝 Minimal configuration:")
    print(f"   URL: {minimal_config.url}")
    print(f"   Max depth: {minimal_config.max_depth}")
    print(f"   Rate limit: {minimal_config.rate_limit}")
    
    # Comprehensive configuration
    comprehensive_config = ScrapingConfig(
        url="https://docs.example.com",
        max_depth=5,
        rate_limit=3.0,
        exclude_patterns=["nav", "footer", ".advertisement", ".social"],
        include_patterns=["/docs/", "/guides/", "/api/"],
        respect_robots_txt=True,
        user_agent="MyCustomBot/1.0"
    )
    print("\n📝 Comprehensive configuration:")
    print(f"   URL: {comprehensive_config.url}")
    print(f"   Max depth: {comprehensive_config.max_depth}")
    print(f"   Rate limit: {comprehensive_config.rate_limit}")
    print(f"   Exclude patterns: {comprehensive_config.exclude_patterns}")
    print(f"   Include patterns: {comprehensive_config.include_patterns}")
    print(f"   User agent: {comprehensive_config.user_agent}")
    
    # Generator configuration options
    gen_config = GeneratorConfig(
        output_dir="./custom-server",
        server_name="custom-docs-server",
        server_description="Custom documentation server with advanced features",
        include_search=True,
        include_logging=True,
        python_version="3.9+"
    )
    print("\n📝 Generator configuration:")
    print(f"   Output directory: {gen_config.output_dir}")
    print(f"   Server name: {gen_config.server_name}")
    print(f"   Include search: {gen_config.include_search}")
    print(f"   Include logging: {gen_config.include_logging}")


def error_handling_example():
    """Example showing error handling best practices."""
    print("\n🛡️  Error Handling Example")
    
    # Configuration that might cause errors
    problematic_config = ScrapingConfig(
        url="https://nonexistent-domain-12345.com",
        max_depth=2,
        rate_limit=1.0
    )
    
    generator_config = GeneratorConfig(
        output_dir="./error-test",
        server_name="error-test-server"
    )
    
    try:
        print("📥 Attempting to scrape non-existent domain...")
        scraper = DocumentationScraper(problematic_config)
        scraped_pages = scraper.crawl_site(problematic_config.url)
        
        if not scraped_pages:
            print("⚠️  No pages were scraped (expected for non-existent domain)")
            print("   The system handled the error gracefully")
        else:
            print(f"📄 Unexpectedly scraped {len(scraped_pages)} pages")
            
    except Exception as e:
        print(f"❌ Caught exception: {e}")
        print("   This demonstrates the error handling in action")
    
    # Show how to handle partial failures
    print("\n🔄 Handling partial failures...")
    try:
        # Even with errors, we can still process what we have
        processor = ContentProcessor()
        
        # Create minimal test data to show processing works
        from doc_mcp_generator.models import ScrapedPage, CodeBlock
        from datetime import datetime
        
        test_pages = [
            ScrapedPage(
                url="https://example.com/test",
                title="Test Page",
                content="This is test content for demonstration",
                headers=["Test Header"],
                code_blocks=[CodeBlock(language="python", content="print('hello')")],
                links=[],
                metadata={},
                timestamp=datetime.now()
            )
        ]
        
        processed_content = processor.process_scraped_data(test_pages)
        print(f"✅ Successfully processed {len(processed_content.pages)} test pages")
        
        # Generate server even with minimal data
        generator = MCPServerGenerator(generator_config)
        server_path = generator.generate_server(processed_content)
        print(f"✅ Generated server with minimal data at: {server_path}")
        
    except Exception as e:
        print(f"❌ Error in processing: {e}")


if __name__ == "__main__":
    print("🎯 Documentation MCP Generator - Usage Examples")
    print("=" * 50)
    
    # Run examples
    basic_example()
    advanced_example()
    configuration_example()
    error_handling_example()
    
    print("\n🎉 Examples completed!")
    print("\nFor more information:")
    print("📖 Read the README.md file")
    print("🔧 Check the CONTRIBUTING.md for development")
    print("📚 Explore the generated servers to see the results")