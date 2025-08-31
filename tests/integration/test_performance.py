"""Performance tests for Documentation MCP Generator."""

import pytest
import time
import tempfile
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from tests.integration.mock_documentation_site import MockDocumentationSite
from doc_mcp_generator.models import ScrapingConfig, GeneratorConfig
from doc_mcp_generator.scraper import DocumentationScraper
from doc_mcp_generator.processor import ContentProcessor
from doc_mcp_generator.generator import MCPServerGenerator
from doc_mcp_generator.storage import DataStore, CacheManager


class TestScrapingPerformance:
    """Test scraping performance characteristics."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def test_concurrent_scraping_performance(self):
        """Test performance with concurrent scraping operations."""
        
        with MockDocumentationSite() as mock_server:
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=2,
                rate_limit=10.0
            )
            
            def scrape_site():
                scraper = DocumentationScraper(scraping_config)
                return scraper.crawl_site(scraping_config.url)
            
            start_time = time.time()
            
            # Run multiple scraping operations concurrently
            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = [executor.submit(scrape_site) for _ in range(3)]
                results = [future.result() for future in as_completed(futures)]
            
            end_time = time.time()
            total_time = end_time - start_time
            
            # All should succeed
            assert all(len(result) > 0 for result in results)
            
            # Should complete in reasonable time
            assert total_time < 15.0  # 3 concurrent operations in under 15 seconds
            
            print(f"Concurrent scraping: {total_time:.2f}s for 3 operations")
    
    def test_rate_limiting_performance(self):
        """Test rate limiting impact on performance."""
        
        with MockDocumentationSite() as mock_server:
            # Test with different rate limits
            rate_limits = [1.0, 5.0, 10.0]
            results = {}
            
            for rate_limit in rate_limits:
                scraping_config = ScrapingConfig(
                    url=mock_server.base_url,
                    max_depth=2,
                    rate_limit=rate_limit
                )
                
                scraper = DocumentationScraper(scraping_config)
                
                start_time = time.time()
                scraped_pages = scraper.crawl_site(scraping_config.url)
                end_time = time.time()
                
                results[rate_limit] = {
                    'time': end_time - start_time,
                    'pages': len(scraped_pages)
                }
            
            # Higher rate limits should be faster (or at least not slower)
            assert results[10.0]['time'] <= results[1.0]['time'] * 1.5  # Allow some variance
            
            # All should scrape the same number of pages
            page_counts = [r['pages'] for r in results.values()]
            assert len(set(page_counts)) == 1  # All counts should be the same
            
            print("Rate limiting performance:")
            for rate, result in results.items():
                print(f"  {rate} req/s: {result['time']:.2f}s, {result['pages']} pages")
    
    def test_depth_scaling_performance(self):
        """Test how performance scales with crawl depth."""
        
        with MockDocumentationSite() as mock_server:
            depths = [1, 2, 3]
            results = {}
            
            for depth in depths:
                scraping_config = ScrapingConfig(
                    url=mock_server.base_url,
                    max_depth=depth,
                    rate_limit=10.0
                )
                
                scraper = DocumentationScraper(scraping_config)
                
                start_time = time.time()
                scraped_pages = scraper.crawl_site(scraping_config.url)
                end_time = time.time()
                
                results[depth] = {
                    'time': end_time - start_time,
                    'pages': len(scraped_pages)
                }
            
            # Deeper crawls should find more pages
            assert results[3]['pages'] >= results[2]['pages']
            assert results[2]['pages'] >= results[1]['pages']
            
            print("Depth scaling performance:")
            for depth, result in results.items():
                print(f"  Depth {depth}: {result['time']:.2f}s, {result['pages']} pages")


class TestProcessingPerformance:
    """Test content processing performance."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def test_processing_scalability(self):
        """Test processing performance with different content sizes."""
        
        with MockDocumentationSite() as mock_server:
            # Scrape content first
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=3,
                rate_limit=10.0
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            # Test processing with different subsets
            page_counts = [1, len(scraped_pages) // 2, len(scraped_pages)]
            results = {}
            
            for count in page_counts:
                if count > len(scraped_pages):
                    continue
                
                test_pages = scraped_pages[:count]
                processor = ContentProcessor()
                
                start_time = time.time()
                processed_content = processor.process_scraped_data(test_pages)
                end_time = time.time()
                
                results[count] = {
                    'time': end_time - start_time,
                    'keywords': len(processed_content.search_index.keywords),
                    'topics': len(processed_content.search_index.topics)
                }
            
            # Processing time should scale reasonably
            if len(results) >= 2:
                times = list(results.values())
                # Processing time shouldn't increase exponentially
                assert times[-1]['time'] <= times[0]['time'] * len(scraped_pages) * 2
            
            print("Processing scalability:")
            for count, result in results.items():
                print(f"  {count} pages: {result['time']:.2f}s, "
                      f"{result['keywords']} keywords, {result['topics']} topics")
    
    def test_memory_efficiency(self):
        """Test memory efficiency during processing."""
        
        try:
            import psutil
            import os
        except ImportError:
            pytest.skip("psutil not available for memory testing")
        
        with MockDocumentationSite() as mock_server:
            process = psutil.Process(os.getpid())
            
            # Get baseline memory
            baseline_memory = process.memory_info().rss / 1024 / 1024  # MB
            
            # Scrape content
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=3,
                rate_limit=10.0
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            after_scraping_memory = process.memory_info().rss / 1024 / 1024
            
            # Process content
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            after_processing_memory = process.memory_info().rss / 1024 / 1024
            
            # Generate server
            generator_config = GeneratorConfig(
                output_dir=os.path.join(self.temp_dir, "memory_test"),
                server_name="memory-test-server"
            )
            
            generator = MCPServerGenerator(generator_config)
            server_path = generator.generate_server(processed_content)
            
            final_memory = process.memory_info().rss / 1024 / 1024
            
            # Memory increases should be reasonable
            scraping_increase = after_scraping_memory - baseline_memory
            processing_increase = after_processing_memory - after_scraping_memory
            generation_increase = final_memory - after_processing_memory
            
            print(f"Memory usage:")
            print(f"  Baseline: {baseline_memory:.1f}MB")
            print(f"  After scraping: {after_scraping_memory:.1f}MB (+{scraping_increase:.1f}MB)")
            print(f"  After processing: {after_processing_memory:.1f}MB (+{processing_increase:.1f}MB)")
            print(f"  After generation: {final_memory:.1f}MB (+{generation_increase:.1f}MB)")
            
            # Total memory increase should be reasonable for the amount of content
            total_increase = final_memory - baseline_memory
            assert total_increase < 50  # Less than 50MB for test content


class TestStoragePerformance:
    """Test storage and caching performance."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def test_caching_performance_impact(self):
        """Test performance impact of caching."""
        
        with MockDocumentationSite() as mock_server:
            cache_dir = os.path.join(self.temp_dir, "cache_perf")
            
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=2,
                rate_limit=5.0
            )
            
            # First run without cache
            scraper1 = DocumentationScraper(scraping_config)
            
            start_time = time.time()
            scraped_pages_1 = scraper1.crawl_site(scraping_config.url)
            first_run_time = time.time() - start_time
            
            # Set up caching
            cache_manager = CacheManager(cache_dir)
            
            # Cache the scraped content
            for page in scraped_pages_1:
                cache_manager.cache_content(page.url, {
                    'title': page.title,
                    'content': page.content,
                    'headers': page.headers
                })
            
            # Verify caching worked
            cache_stats = cache_manager.get_cache_stats()
            assert cache_stats['total_entries'] == len(scraped_pages_1)
            
            print(f"Caching performance:")
            print(f"  First run (no cache): {first_run_time:.2f}s")
            print(f"  Cached {cache_stats['total_entries']} entries")
            print(f"  Cache size: {cache_stats['total_size_mb']:.2f}MB")
    
    def test_storage_io_performance(self):
        """Test storage I/O performance."""
        
        with MockDocumentationSite() as mock_server:
            storage_dir = os.path.join(self.temp_dir, "storage_perf")
            data_store = DataStore(storage_dir)
            
            # Scrape content
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=2,
                rate_limit=10.0
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            # Test save performance
            start_time = time.time()
            data_store.save_scraped_data(scraped_pages, "perf_test.json")
            save_time = time.time() - start_time
            
            # Test load performance
            start_time = time.time()
            loaded_pages = data_store.load_scraped_data("perf_test.json")
            load_time = time.time() - start_time
            
            # Verify correctness
            assert len(loaded_pages) == len(scraped_pages)
            
            # Performance should be reasonable
            assert save_time < 5.0  # Save should complete in under 5 seconds
            assert load_time < 5.0  # Load should complete in under 5 seconds
            
            print(f"Storage I/O performance:")
            print(f"  Save {len(scraped_pages)} pages: {save_time:.2f}s")
            print(f"  Load {len(loaded_pages)} pages: {load_time:.2f}s")
            
            # Test file size
            file_path = Path(storage_dir) / "scraped" / "perf_test.json"
            file_size = file_path.stat().st_size / 1024 / 1024  # MB
            print(f"  File size: {file_size:.2f}MB")


class TestGenerationPerformance:
    """Test MCP server generation performance."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def test_generation_performance(self):
        """Test MCP server generation performance."""
        
        with MockDocumentationSite() as mock_server:
            # Prepare content
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=3,
                rate_limit=10.0
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            # Test generation performance
            generator_config = GeneratorConfig(
                output_dir=os.path.join(self.temp_dir, "gen_perf"),
                server_name="perf-test-server"
            )
            
            generator = MCPServerGenerator(generator_config)
            
            start_time = time.time()
            server_path = generator.generate_server(processed_content)
            generation_time = time.time() - start_time
            
            # Verify generation completed
            server_dir = Path(server_path)
            assert server_dir.exists()
            
            # Count generated files
            generated_files = list(server_dir.rglob("*"))
            file_count = len([f for f in generated_files if f.is_file()])
            
            # Performance should be reasonable
            assert generation_time < 10.0  # Should complete in under 10 seconds
            
            print(f"Generation performance:")
            print(f"  Generated {file_count} files in {generation_time:.2f}s")
            print(f"  Server path: {server_path}")
            
            # Test generated content data size
            content_data_path = server_dir / "content_data.json"
            if content_data_path.exists():
                content_size = content_data_path.stat().st_size / 1024 / 1024  # MB
                print(f"  Content data size: {content_size:.2f}MB")
    
    def test_template_rendering_performance(self):
        """Test template rendering performance."""
        
        from doc_mcp_generator.code_generator import CodeGenerator
        
        # Create test processed content
        with MockDocumentationSite() as mock_server:
            scraping_config = ScrapingConfig(
                url=mock_server.base_url,
                max_depth=2,
                rate_limit=10.0
            )
            
            scraper = DocumentationScraper(scraping_config)
            scraped_pages = scraper.crawl_site(scraping_config.url)
            
            processor = ContentProcessor()
            processed_content = processor.process_scraped_data(scraped_pages)
            
            # Test template rendering
            code_generator = CodeGenerator()
            
            config = {
                "server_name": "template-perf-test",
                "server_description": "Template performance test",
                "version": "1.0.0"
            }
            
            start_time = time.time()
            generated_files = code_generator.generate_server_code(config, processed_content)
            rendering_time = time.time() - start_time
            
            # Verify templates rendered
            assert len(generated_files) >= 4  # Should generate multiple files
            
            # Performance should be reasonable
            assert rendering_time < 5.0  # Template rendering should be fast
            
            print(f"Template rendering performance:")
            print(f"  Rendered {len(generated_files)} templates in {rendering_time:.2f}s")
            
            # Check generated code size
            total_code_size = sum(len(content) for content in generated_files.values())
            print(f"  Total generated code: {total_code_size / 1024:.1f}KB")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])