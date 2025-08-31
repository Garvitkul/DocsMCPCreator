# Contributing to Documentation MCP Generator

Thank you for your interest in contributing to the Documentation MCP Generator! This document provides guidelines and information for contributors.

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- Git
- Basic understanding of web scraping and MCP protocol

### Development Setup

1. **Fork and Clone**
   ```bash
   git clone https://github.com/your-username/documentation-mcp-generator.git
   cd documentation-mcp-generator
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Development Dependencies**
   ```bash
   pip install -e ".[dev]"
   ```

4. **Verify Installation**
   ```bash
   pytest
   doc-mcp-generator --help
   ```

## 🏗️ Project Structure

Understanding the project structure will help you contribute effectively:

```
doc_mcp_generator/
├── cli.py                 # Command-line interface
├── scraper.py            # Web scraping components
├── processor.py          # Content processing and structuring
├── generator.py          # MCP server generation
├── storage.py            # Storage and caching systems
├── url_utils.py          # URL validation and utilities
├── error_handling.py     # Comprehensive error handling
├── logging_config.py     # Logging configuration
├── code_generator.py     # Advanced code generation
├── mcp_templates.py      # MCP server templates
├── config.py             # Configuration management
└── models.py             # Data models and types

tests/
├── unit/                 # Unit tests for individual components
├── integration/          # Integration tests with mock servers
└── fixtures/             # Test data and fixtures
```

## 🎯 Types of Contributions

We welcome various types of contributions:

### 🐛 Bug Reports

When reporting bugs, please include:

- **Clear description** of the issue
- **Steps to reproduce** the problem
- **Expected vs actual behavior**
- **Environment details** (OS, Python version, etc.)
- **Log output** if available

Use our bug report template:

```markdown
**Bug Description**
A clear description of what the bug is.

**To Reproduce**
Steps to reproduce the behavior:
1. Run command '...'
2. With configuration '...'
3. See error

**Expected Behavior**
What you expected to happen.

**Environment**
- OS: [e.g. macOS 12.0]
- Python: [e.g. 3.9.7]
- Version: [e.g. 1.0.0]

**Additional Context**
Add any other context about the problem here.
```

### ✨ Feature Requests

For feature requests, please:

- **Describe the feature** and its use case
- **Explain the motivation** behind the request
- **Provide examples** of how it would be used
- **Consider implementation** complexity

### 🔧 Code Contributions

We accept contributions for:

- **Bug fixes**
- **New features**
- **Performance improvements**
- **Documentation improvements**
- **Test coverage improvements**

## 📝 Development Guidelines

### Code Style

We follow PEP 8 with some specific guidelines:

```python
# Use type hints for all functions
def process_content(pages: List[ScrapedPage]) -> ProcessedContent:
    """Process scraped pages into structured content.
    
    Args:
        pages: List of scraped pages to process
        
    Returns:
        Processed content with search indexes and hierarchy
    """
    pass

# Use descriptive variable names
scraped_pages = scraper.crawl_site(url)
processed_content = processor.process_scraped_data(scraped_pages)

# Keep functions focused and small
def validate_url(url: str) -> bool:
    """Validate URL format."""
    return url.startswith(('http://', 'https://'))
```

### Code Quality Tools

Run these tools before submitting:

```bash
# Format code
black doc_mcp_generator/

# Check style
flake8 doc_mcp_generator/

# Type checking
mypy doc_mcp_generator/

# Run tests
pytest --cov=doc_mcp_generator
```

### Testing Requirements

- **Unit tests** for all new functions
- **Integration tests** for new features
- **Maintain coverage** above 90%
- **Test edge cases** and error conditions

Example test structure:

```python
class TestContentProcessor:
    """Test content processing functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = ContentProcessor()
    
    def test_process_scraped_data(self):
        """Test processing of scraped data."""
        # Arrange
        scraped_pages = create_test_pages()
        
        # Act
        result = self.processor.process_scraped_data(scraped_pages)
        
        # Assert
        assert len(result.pages) == len(scraped_pages)
        assert result.metadata.total_pages == len(scraped_pages)
```

### Documentation

- **Docstrings** for all public functions and classes
- **Type hints** for all parameters and return values
- **Examples** in docstrings when helpful
- **Update README** for new features

## 🔄 Development Workflow

### 1. Create Feature Branch

```bash
git checkout -b feature/your-feature-name
```

### 2. Make Changes

- Write code following our guidelines
- Add tests for new functionality
- Update documentation as needed

### 3. Test Your Changes

```bash
# Run all tests
pytest

# Run specific test categories
pytest tests/unit/
pytest tests/integration/

# Check coverage
pytest --cov=doc_mcp_generator --cov-report=html
```

### 4. Commit Changes

Use conventional commit messages:

```bash
git commit -m "feat: add support for custom CSS selectors"
git commit -m "fix: handle timeout errors in scraper"
git commit -m "docs: update installation instructions"
git commit -m "test: add integration tests for error handling"
```

### 5. Push and Create PR

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request with:

- **Clear title** describing the change
- **Detailed description** of what was changed and why
- **Link to related issues** if applicable
- **Screenshots** for UI changes (if any)

## 🧪 Testing Guidelines

### Unit Tests

Focus on testing individual components:

```python
def test_url_validation():
    """Test URL validation logic."""
    validator = URLValidator()
    
    # Test valid URLs
    assert validator.validate_url_format('https://example.com')
    assert validator.validate_url_format('http://docs.example.com')
    
    # Test invalid URLs
    assert not validator.validate_url_format('invalid-url')
    assert not validator.validate_url_format('ftp://example.com')
```

### Integration Tests

Test component interactions:

```python
def test_complete_pipeline():
    """Test complete scraping to generation pipeline."""
    with MockDocumentationSite() as mock_server:
        # Configure and run pipeline
        config = ScrapingConfig(url=mock_server.base_url)
        scraper = DocumentationScraper(config)
        
        # Test pipeline
        pages = scraper.crawl_site(config.url)
        assert len(pages) > 0
        
        processor = ContentProcessor()
        content = processor.process_scraped_data(pages)
        assert content.metadata.total_pages == len(pages)
```

### Performance Tests

Include performance tests for significant changes:

```python
def test_large_site_performance():
    """Test performance with large documentation sites."""
    start_time = time.time()
    
    # Run operation
    result = process_large_dataset()
    
    end_time = time.time()
    assert end_time - start_time < 30.0  # Should complete in 30 seconds
```

## 🚀 Release Process

### Version Numbering

We use semantic versioning (SemVer):

- **MAJOR**: Breaking changes
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes (backward compatible)

### Release Checklist

For maintainers preparing releases:

1. **Update version** in `setup.py` and `__init__.py`
2. **Update CHANGELOG** with new features and fixes
3. **Run full test suite** including integration tests
4. **Update documentation** if needed
5. **Create release tag** and GitHub release
6. **Publish to PyPI** (if applicable)

## 🤝 Community Guidelines

### Code of Conduct

We are committed to providing a welcoming and inclusive environment. Please:

- **Be respectful** and considerate
- **Be collaborative** and helpful
- **Be patient** with newcomers
- **Focus on constructive feedback**

### Communication

- **GitHub Issues**: Bug reports and feature requests
- **GitHub Discussions**: General questions and ideas
- **Pull Requests**: Code contributions and reviews

### Getting Help

If you need help:

1. **Check documentation** and existing issues
2. **Ask in GitHub Discussions** for general questions
3. **Create an issue** for specific problems
4. **Join our community** discussions

## 📚 Resources

### Learning Resources

- [MCP Protocol Documentation](https://modelcontextprotocol.io/)
- [Python Web Scraping Guide](https://realpython.com/web-scraping-python/)
- [BeautifulSoup Documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [Click CLI Framework](https://click.palletsprojects.com/)

### Development Tools

- **IDE**: VS Code with Python extension
- **Debugging**: Use `pytest --pdb` for debugging tests
- **Profiling**: Use `cProfile` for performance analysis
- **Documentation**: Sphinx for generating docs

## 🎉 Recognition

Contributors will be recognized in:

- **CONTRIBUTORS.md** file
- **GitHub contributors** page
- **Release notes** for significant contributions
- **Special thanks** in documentation

## 📞 Questions?

If you have questions about contributing:

- **Open a discussion** on GitHub
- **Check existing issues** for similar questions
- **Review this guide** for common answers

Thank you for contributing to Documentation MCP Generator! 🚀