# Documentation MCP Generator

A powerful tool that automatically generates MCP (Model Context Protocol) servers from documentation websites. Transform any documentation site into a searchable, AI-accessible knowledge base for your local LLMs.

## 🚀 Features

- **Intelligent Web Scraping**: Automatically crawls and extracts content from documentation sites
- **MCP Server Generation**: Creates fully functional MCP servers with search capabilities  
- **Advanced Content Processing**: Structures content with hierarchical organization and cross-references
- **Multiple Search Methods**: Keyword, full-text, topic-based, and phrase search
- **Code Block Extraction**: Preserves and indexes code examples with language detection
- **Configurable Crawling**: Customizable depth, rate limiting, and content filtering
- **Production Ready**: Generated servers include Docker support, testing, and deployment configs
- **Local LLM Integration**: Works with Ollama, Claude Desktop, and other MCP-compatible clients

## 📦 Installation

```bash
pip install doc-mcp-generator
```

## 🎯 Quick Start

### Basic Usage

```bash
# Generate an MCP server from documentation
doc-mcp-generator \
  --url https://docs.example.com \
  --server-name example-docs \
  --server-description "Example Documentation Server"
```

### Test Mode (Recommended for first use)

```bash
# Use test mode to bypass robots.txt and SSL issues
doc-mcp-generator \
  --url https://kubernetes.io/docs/ \
  --server-name k8s-docs \
  --server-description "Kubernetes Documentation" \
  --test-mode \
  --verbose
```

## 🔧 Configuration Options

| Option | Description | Default |
|--------|-------------|---------|
| `--url` | Documentation URL to scrape | Required |
| `--server-name` | Name for the MCP server | Required |
| `--server-description` | Description of the server | "" |
| `--output-dir` | Output directory | `./generated_mcp_server` |
| `--max-depth` | Maximum crawl depth (1-10) | 5 |
| `--rate-limit` | Requests per second (0.1-10.0) | 1.0 |
| `--exclude-patterns` | CSS selectors to exclude | [] |
| `--include-patterns` | CSS selectors to include | [] |
| `--no-robots-txt` | Ignore robots.txt restrictions | False |
| `--test-mode` | Enable test mode (bypasses robots.txt, reduces limits) | False |
| `--user-agent` | Custom user agent | `DocumentationMCPGenerator/0.1.0` |
| `--verbose` | Enable verbose output | False |

## 🦙 Using with Ollama

### Step 1: Generate Your MCP Server

```bash
doc-mcp-generator \
  --url https://kubernetes.io/docs/ \
  --server-name k8s-docs \
  --server-description "Kubernetes Documentation" \
  --test-mode
```

### Step 2: Set Up the Generated Server

```bash
cd generated_mcp_server
pip install -r requirements.txt

# Test the server (should start without errors)
./start_server.sh
# Press Ctrl+C to stop
```

### Step 3: Connect to Ollama

**For Open WebUI:**
Add to your MCP configuration (`~/.open-webui/mcp.json`):

```json
{
  "mcpServers": {
    "k8s-docs": {
      "command": "/full/path/to/generated_mcp_server/start_server.sh",
      "args": [],
      "env": {},
      "disabled": false,
      "autoApprove": [
        "search_documentation",
        "get_page_content"
      ]
    }
  }
}
```

**Note:** Always use the `start_server.sh` script instead of calling `server.py` directly for better reliability.

### Step 4: Ask Questions!

Once connected, ask your Ollama models:
- "How do I create a Kubernetes deployment with 3 replicas?"
- "Show me examples of Kubernetes services"
- "What are the best practices for pod security?"
- "How do I troubleshoot a CrashLoopBackOff error?"

## 🏗️ Generated MCP Server Features

### Core Components
- **Server Implementation**: Full MCP protocol compliance
- **Search Engine**: Multiple search algorithms and indexing
- **Content Management**: Structured content storage and retrieval
- **Configuration System**: Flexible configuration management

### Search Capabilities
1. **Keyword Search**: Find pages containing specific terms
2. **Full-Text Search**: Search through all content
3. **Topic Search**: Browse by documentation sections
4. **Phrase Search**: Find exact phrases and expressions
5. **Code Search**: Search within code blocks and examples

### Deployment Ready
- **Docker Support**: Complete containerization setup
- **Requirements Management**: Automatic dependency handling
- **Testing Suite**: Comprehensive test coverage
- **Documentation**: Setup and usage instructions

## 🔌 MCP Client Compatibility

Works with any MCP-compatible client:
- **Claude Desktop** - Add to MCP servers configuration
- **Open WebUI** - Configure as MCP server
- **Ollama integrations** - Direct MCP protocol support
- **Cline/Continue** - Development environment integration
- **Custom clients** - Standard MCP protocol

## 📚 Example Use Cases

### Kubernetes Documentation
```bash
doc-mcp-generator \
  --url https://kubernetes.io/docs/ \
  --server-name k8s-docs \
  --test-mode \
  --max-depth 3
```

### Python Documentation
```bash
doc-mcp-generator \
  --url https://docs.python.org/3/tutorial/ \
  --server-name python-tutorial \
  --test-mode
```

### Custom Documentation
```bash
doc-mcp-generator \
  --url https://your-company-docs.com \
  --server-name company-docs \
  --exclude-patterns "nav" "footer" ".sidebar" \
  --test-mode
```

## 🛠️ Troubleshooting

### Common Issues

**SSL Certificate Errors:**
```bash
# Use test mode to bypass SSL issues
doc-mcp-generator --url https://example.com --test-mode
```

**Robots.txt Blocking:**
```bash
# Bypass robots.txt restrictions
doc-mcp-generator --url https://example.com --no-robots-txt
```

**Generated Server Errors:**
- Check that all dependencies are installed: `pip install -r requirements.txt`
- Verify the content_data.json file exists in the server directory
- Use `--verbose` flag to see detailed error messages

## 🧪 Development

### Setup Development Environment

```bash
# Clone the repository
git clone https://github.com/Garvitkul/DocsMCPCreator.git
cd DocsMCPCreator

# Install in development mode
pip install -e .
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=doc_mcp_generator

# Run specific test categories
pytest tests/unit/
pytest tests/integration/
```

## 🤝 Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built on the [Model Context Protocol (MCP)](https://github.com/modelcontextprotocol/python-sdk)
- Inspired by the need for better AI-accessible documentation
- Thanks to all contributors and the open-source community

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/Garvitkul/DocsMCPCreator/issues)
- **Repository**: [GitHub Repository](https://github.com/Garvitkul/DocsMCPCreator)

---

**Transform any documentation into an AI-accessible knowledge base for your local LLMs!** 🚀