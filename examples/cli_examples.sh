#!/bin/bash

# Documentation MCP Generator - CLI Examples
# This script demonstrates various ways to use the doc-mcp-generator CLI

echo "🎯 Documentation MCP Generator - CLI Examples"
echo "=============================================="

# Basic usage example
echo ""
echo "📝 Basic Usage:"
echo "doc-mcp-generator --url https://docs.python.org/3/ --server-name python-docs"

# Advanced configuration example
echo ""
echo "🔧 Advanced Configuration:"
echo "doc-mcp-generator \\"
echo "  --url https://fastapi.tiangolo.com/ \\"
echo "  --server-name fastapi-docs \\"
echo "  --server-description 'FastAPI Documentation MCP Server' \\"
echo "  --max-depth 4 \\"
echo "  --rate-limit 2.0 \\"
echo "  --output-dir ./fastapi-mcp-server \\"
echo "  --exclude-patterns 'nav' 'footer' '.sidebar' \\"
echo "  --include-patterns '/tutorial/' '/advanced/' '/reference/' \\"
echo "  --verbose"

# Site-specific examples
echo ""
echo "🌐 Site-Specific Examples:"

echo ""
echo "GitHub Documentation:"
echo "doc-mcp-generator \\"
echo "  --url https://docs.github.com/ \\"
echo "  --server-name github-docs \\"
echo "  --max-depth 3 \\"
echo "  --rate-limit 1.0 \\"
echo "  --exclude-patterns '.Header' '.Footer' '.sidebar' \\"
echo "  --include-patterns '/en/'"

echo ""
echo "ReadTheDocs Documentation:"
echo "doc-mcp-generator \\"
echo "  --url https://requests.readthedocs.io/ \\"
echo "  --server-name requests-docs \\"
echo "  --max-depth 4 \\"
echo "  --exclude-patterns '.wy-nav-side' '.rst-footer-buttons' \\"
echo "  --include-patterns '/en/latest/'"

echo ""
echo "Django Documentation:"
echo "doc-mcp-generator \\"
echo "  --url https://docs.djangoproject.com/ \\"
echo "  --server-name django-docs \\"
echo "  --max-depth 5 \\"
echo "  --rate-limit 1.5 \\"
echo "  --exclude-patterns '#nav-global' '#footer' '.sidebar' \\"
echo "  --include-patterns '/en/'"

# Performance optimization examples
echo ""
echo "⚡ Performance Optimization:"

echo ""
echo "Fast scraping (higher rate limit):"
echo "doc-mcp-generator \\"
echo "  --url https://docs.example.com/ \\"
echo "  --server-name example-docs \\"
echo "  --rate-limit 5.0 \\"
echo "  --max-depth 2"

echo ""
echo "Conservative scraping (lower rate limit):"
echo "doc-mcp-generator \\"
echo "  --url https://docs.example.com/ \\"
echo "  --server-name example-docs \\"
echo "  --rate-limit 0.5 \\"
echo "  --max-depth 3"

echo ""
echo "Focused scraping (specific sections only):"
echo "doc-mcp-generator \\"
echo "  --url https://docs.example.com/ \\"
echo "  --server-name example-api-docs \\"
echo "  --include-patterns '/api/' '/reference/' \\"
echo "  --max-depth 6"

# Error handling examples
echo ""
echo "🛡️  Error Handling:"

echo ""
echo "Ignore robots.txt (use with caution):"
echo "doc-mcp-generator \\"
echo "  --url https://docs.example.com/ \\"
echo "  --server-name example-docs \\"
echo "  --no-robots-txt"

echo ""
echo "Custom cache directory:"
echo "doc-mcp-generator \\"
echo "  --url https://docs.example.com/ \\"
echo "  --server-name example-docs \\"
echo "  --cache-dir ./custom-cache"

echo ""
echo "Verbose output for debugging:"
echo "doc-mcp-generator \\"
echo "  --url https://docs.example.com/ \\"
echo "  --server-name example-docs \\"
echo "  --verbose"

# Configuration file examples
echo ""
echo "📄 Using Configuration Files:"

echo ""
echo "With minimal configuration file:"
echo "doc-mcp-generator \\"
echo "  --url https://docs.example.com/ \\"
echo "  --server-name example-docs \\"
echo "  --config examples/config_examples/minimal_config.json"

echo ""
echo "With comprehensive configuration file:"
echo "doc-mcp-generator \\"
echo "  --url https://docs.example.com/ \\"
echo "  --server-name example-docs \\"
echo "  --config examples/config_examples/comprehensive_config.json"

# Environment variable examples
echo ""
echo "🌍 Environment Variables:"

echo ""
echo "Using environment variables:"
echo "export DOC_MCP_MAX_DEPTH=3"
echo "export DOC_MCP_RATE_LIMIT=2.0"
echo "export DOC_MCP_OUTPUT_DIR=./my-servers"
echo "doc-mcp-generator --url https://docs.example.com/ --server-name example-docs"

# Batch processing examples
echo ""
echo "🔄 Batch Processing:"

echo ""
echo "Generate multiple servers:"
echo "#!/bin/bash"
echo "SITES=("
echo "  'https://docs.python.org/3/:python-docs'"
echo "  'https://docs.djangoproject.com/:django-docs'"
echo "  'https://flask.palletsprojects.com/:flask-docs'"
echo ")"
echo ""
echo "for site in \"\${SITES[@]}\"; do"
echo "  IFS=':' read -r url name <<< \"\$site\""
echo "  echo \"Generating MCP server for \$name...\""
echo "  doc-mcp-generator --url \"\$url\" --server-name \"\$name\" --max-depth 3"
echo "done"

# Docker examples
echo ""
echo "🐳 Docker Usage:"

echo ""
echo "Run in Docker container:"
echo "docker run -v \$(pwd):/workspace doc-mcp-generator \\"
echo "  --url https://docs.example.com/ \\"
echo "  --server-name example-docs \\"
echo "  --output-dir /workspace/generated-server"

echo ""
echo "Build and run generated server:"
echo "cd generated-server"
echo "docker build -t my-docs-mcp ."
echo "docker run -p 8000:8000 my-docs-mcp"

# Testing examples
echo ""
echo "🧪 Testing Generated Servers:"

echo ""
echo "Test server locally:"
echo "cd generated-server"
echo "python server.py &"
echo "# Test MCP protocol methods"
echo "# Kill server when done: kill %1"

echo ""
echo "Run server tests:"
echo "cd generated-server"
echo "python -m pytest tests/"

echo ""
echo "Validate server structure:"
echo "cd generated-server"
echo "ls -la  # Check all files are present"
echo "python -m py_compile server.py  # Check syntax"
echo "pip install -r requirements.txt  # Install dependencies"

echo ""
echo "🎉 CLI Examples Complete!"
echo ""
echo "For more information:"
echo "  doc-mcp-generator --help"
echo "  cat README.md"
echo "  python examples/basic_usage.py"