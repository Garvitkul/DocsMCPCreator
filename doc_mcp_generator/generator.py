"""MCP server generation components."""

import json
import logging
import os
from pathlib import Path
from typing import Dict, Any, List, Optional

from .models import ProcessedContent, MCPServerConfig, GeneratorConfig
from .mcp_templates import MCPServerTemplate

logger = logging.getLogger(__name__)


class MCPServerGenerator:
    """Main generator orchestrator."""
    
    def __init__(self, config: GeneratorConfig):
        self.config = config
        self.protocol_implementer = ProtocolImplementer()
        self.query_handler = QueryHandler()
        self.template = MCPServerTemplate(
            server_name=config.server_name,
            server_description=config.server_description,
            content_source="Generated Documentation",
            version="1.0.0"
        )
    
    def generate_server(self, processed_data: ProcessedContent) -> str:
        """Main generation method."""
        logger.info(f"Generating MCP server: {self.config.server_name}")
        
        # Create output directory
        output_path = Path(self.config.output_dir)
        self.create_server_structure(str(output_path))
        
        # Generate server files
        self._generate_server_files(output_path, processed_data)
        
        # Generate content data file
        self._generate_content_data(output_path, processed_data)
        
        # Generate configuration and deployment files
        self._generate_deployment_files(output_path)
        
        logger.info(f"MCP server generated successfully at: {output_path}")
        return str(output_path)
    
    def create_server_structure(self, output_dir: str):
        """Creates directory structure and files."""
        output_path = Path(output_dir)
        
        # Create main directory
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (output_path / "tests").mkdir(exist_ok=True)
        (output_path / "docs").mkdir(exist_ok=True)
        
        logger.info(f"Created server directory structure at: {output_path}")
    
    def _generate_server_files(self, output_path: Path, processed_data: ProcessedContent):
        """Generate the main server implementation files."""
        
        # Use advanced code generator for modular architecture
        from .code_generator import CodeGenerator
        
        code_generator = CodeGenerator()
        
        # Prepare configuration for code generation
        config = {
            "server_name": self.config.server_name,
            "server_description": self.config.server_description,
            "version": "1.0.0",
            "enable_caching": True,
            "enable_analytics": False,
            "log_level": "INFO"
        }
        
        # Generate modular server code
        generated_files = code_generator.generate_server_code(config, processed_data)
        
        # Validate generated code
        validation_errors = code_generator.validate_generated_code(generated_files)
        if validation_errors:
            logger.warning(f"Code validation warnings: {validation_errors}")
        
        # Write generated files
        code_generator.write_generated_files(output_path, generated_files)
        
        # Also generate the simple monolithic version for backward compatibility
        server_py = self.template.generate_server_py(processed_data)
        with open(output_path / "server_simple.py", "w", encoding="utf-8") as f:
            f.write(server_py)
        
        # Make Python files executable
        for py_file in ["server.py", "server_simple.py"]:
            py_path = output_path / py_file
            if py_path.exists():
                os.chmod(py_path, 0o755)
        
        logger.info("Generated modular server implementation files")
    
    def _generate_content_data(self, output_path: Path, processed_data: ProcessedContent):
        """Generate the content data JSON file."""
        
        # Convert processed content to JSON-serializable format
        content_data = self._serialize_processed_content(processed_data)
        
        # Write content data file
        with open(output_path / "content_data.json", "w", encoding="utf-8") as f:
            json.dump(content_data, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"Generated content data file with {len(content_data['pages'])} pages")
    
    def _generate_deployment_files(self, output_path: Path):
        """Generate deployment and configuration files."""
        
        # Generate requirements.txt
        requirements = self.template.generate_requirements_txt()
        with open(output_path / "requirements.txt", "w", encoding="utf-8") as f:
            f.write(requirements)
        
        # Generate package.json
        package_json = self.template.generate_package_json()
        with open(output_path / "package.json", "w", encoding="utf-8") as f:
            f.write(package_json)
        
        # Generate Dockerfile
        dockerfile = self.template.generate_dockerfile()
        with open(output_path / "Dockerfile", "w", encoding="utf-8") as f:
            f.write(dockerfile)
        
        # Generate docker-compose.yml
        docker_compose = self.template.generate_docker_compose_yml()
        with open(output_path / "docker-compose.yml", "w", encoding="utf-8") as f:
            f.write(docker_compose)
        
        # Generate startup scripts
        startup_script = self.template.generate_startup_script()
        startup_script_path = output_path / "start_server.sh"
        with open(startup_script_path, "w", encoding="utf-8") as f:
            f.write(startup_script)
        # Make executable
        startup_script_path.chmod(0o755)
        
        # Generate Windows startup script
        windows_startup = self.template.generate_windows_startup_script()
        with open(output_path / "start_server.bat", "w", encoding="utf-8") as f:
            f.write(windows_startup)
        
        # Generate MCP configuration
        mcp_config = self.template.generate_mcp_config_json()
        with open(output_path / "mcp_config.json", "w", encoding="utf-8") as f:
            f.write(mcp_config)
        
        # Generate README
        readme = self.template.generate_readme_md()
        with open(output_path / "README.md", "w", encoding="utf-8") as f:
            f.write(readme)
        
        logger.info("Generated deployment and configuration files")
    
    def _serialize_processed_content(self, processed_data: ProcessedContent) -> Dict[str, Any]:
        """Convert ProcessedContent to JSON-serializable format."""
        
        # Serialize pages
        pages_data = []
        for page in processed_data.pages:
            page_data = {
                "url": page.url,
                "title": page.title,
                "content": page.content,
                "sections": page.sections,
                "keywords": page.keywords,
                "code_blocks": [
                    {
                        "language": cb.language,
                        "content": cb.content
                    } for cb in page.code_blocks
                ],
                "cross_references": page.cross_references,
                "metadata": page.metadata
            }
            pages_data.append(page_data)
        
        # Serialize search index
        search_index_data = {
            "keywords": processed_data.search_index.keywords,
            "topics": processed_data.search_index.topics,
            "full_text_index": processed_data.search_index.full_text_index
        }
        
        # Add phrase index if it exists
        if hasattr(processed_data.search_index, 'phrase_index'):
            search_index_data["phrase_index"] = processed_data.search_index.phrase_index
        
        # Serialize hierarchy
        hierarchy_data = {
            "root_sections": processed_data.hierarchy.root_sections,
            "section_tree": processed_data.hierarchy.section_tree,
            "page_sections": processed_data.hierarchy.page_sections
        }
        
        # Serialize metadata
        metadata_data = {
            "total_pages": processed_data.metadata.total_pages,
            "total_sections": processed_data.metadata.total_sections,
            "source_url": processed_data.metadata.source_url,
            "processing_timestamp": processed_data.metadata.processing_timestamp.isoformat(),
            "content_hash": processed_data.metadata.content_hash
        }
        
        # Add additional metadata if it exists
        if hasattr(processed_data.metadata, 'page_summaries'):
            metadata_data["page_summaries"] = processed_data.metadata.page_summaries
        
        if hasattr(processed_data.metadata, 'cross_reference_map'):
            metadata_data["cross_reference_map"] = processed_data.metadata.cross_reference_map
        
        if hasattr(processed_data.metadata, 'section_related_map'):
            metadata_data["section_related_map"] = processed_data.metadata.section_related_map
        
        return {
            "pages": pages_data,
            "search_index": search_index_data,
            "hierarchy": hierarchy_data,
            "metadata": metadata_data,
            "generation_info": {
                "generator_version": "1.0.0",
                "mcp_protocol_version": "0.1.0",
                "generated_at": processed_data.metadata.processing_timestamp.isoformat()
            }
        }


class ProtocolImplementer:
    """Implements MCP protocol methods."""
    
    def implement_mcp_methods(self, server_config: MCPServerConfig) -> Dict[str, str]:
        """Implements required MCP protocol methods."""
        
        # Define the core MCP protocol methods
        methods = {
            "list_resources": self._generate_list_resources_method(),
            "read_resource": self._generate_read_resource_method(),
            "list_tools": self._generate_list_tools_method(),
            "call_tool": self._generate_call_tool_method()
        }
        
        return methods
    
    def _generate_list_resources_method(self) -> str:
        """Generate list_resources method implementation."""
        return '''
        @self.server.list_resources()
        async def list_resources() -> List[Resource]:
            """List available documentation resources."""
            resources = []
            
            if CONTENT_DATA and 'pages' in CONTENT_DATA:
                for page in CONTENT_DATA['pages']:
                    resource = Resource(
                        uri=f"doc://{page['url']}",
                        name=page['title'],
                        description=f"Documentation page: {page['title']}",
                        mimeType="text/plain"
                    )
                    resources.append(resource)
            
            return resources
        '''
    
    def _generate_read_resource_method(self) -> str:
        """Generate read_resource method implementation."""
        return '''
        @self.server.read_resource()
        async def read_resource(uri: str) -> str:
            """Read a specific documentation resource."""
            if not uri.startswith("doc://"):
                raise ValueError(f"Unsupported URI scheme: {uri}")
            
            doc_url = uri[6:]  # Remove "doc://" prefix
            
            if CONTENT_DATA and 'pages' in CONTENT_DATA:
                for page in CONTENT_DATA['pages']:
                    if page['url'] == doc_url:
                        content = f"# {page['title']}\\n\\n{page['content']}"
                        
                        if page.get('code_blocks'):
                            content += "\\n\\n## Code Examples\\n"
                            for code_block in page['code_blocks']:
                                content += f"\\n```{code_block['language']}\\n{code_block['content']}\\n```\\n"
                        
                        return content
            
            raise ValueError(f"Resource not found: {uri}")
        '''
    
    def _generate_list_tools_method(self) -> str:
        """Generate list_tools method implementation."""
        return '''
        @self.server.list_tools()
        async def list_tools() -> List[Tool]:
            """List available tools."""
            return [
                Tool(
                    name="search_documentation",
                    description="Search through the documentation content",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "Maximum number of results to return",
                                "default": 10
                            }
                        },
                        "required": ["query"]
                    }
                ),
                # Additional tools...
            ]
        '''
    
    def _generate_call_tool_method(self) -> str:
        """Generate call_tool method implementation."""
        return '''
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
            """Handle tool calls."""
            if name == "search_documentation":
                return await self.search_documentation(arguments)
            elif name == "get_page_content":
                return await self.get_page_content(arguments)
            elif name == "list_sections":
                return await self.list_sections(arguments)
            elif name == "get_related_pages":
                return await self.get_related_pages(arguments)
            else:
                raise ValueError(f"Unknown tool: {name}")
        '''


class QueryHandler:
    """Handles search and retrieval logic."""
    
    def __init__(self):
        self.search_algorithms = {
            "keyword": self._keyword_search,
            "full_text": self._full_text_search,
            "semantic": self._semantic_search
        }
    
    def handle_query(self, query: str, processed_data: ProcessedContent, 
                    algorithm: str = "keyword", limit: int = 10) -> List[Dict[str, Any]]:
        """Handle search queries against documentation."""
        
        if algorithm not in self.search_algorithms:
            algorithm = "keyword"
        
        search_func = self.search_algorithms[algorithm]
        results = search_func(query, processed_data, limit)
        
        return results
    
    def _keyword_search(self, query: str, processed_data: ProcessedContent, 
                       limit: int) -> List[Dict[str, Any]]:
        """Perform keyword-based search."""
        query_lower = query.lower()
        results = []
        
        # Search through keywords index
        for keyword, page_urls in processed_data.search_index.keywords.items():
            if query_lower in keyword.lower():
                for url in page_urls:
                    # Find the corresponding page
                    for page in processed_data.pages:
                        if page.url == url:
                            results.append({
                                "page": page,
                                "score": 10,  # Keyword match score
                                "match_type": "keyword"
                            })
                            break
        
        # Sort by score and limit
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]
    
    def _full_text_search(self, query: str, processed_data: ProcessedContent, 
                         limit: int) -> List[Dict[str, Any]]:
        """Perform full-text search."""
        query_lower = query.lower()
        results = []
        
        # Search through full-text index
        for url, content in processed_data.search_index.full_text_index.items():
            if query_lower in content.lower():
                # Find the corresponding page
                for page in processed_data.pages:
                    if page.url == url:
                        # Calculate relevance score
                        score = content.lower().count(query_lower)
                        results.append({
                            "page": page,
                            "score": score,
                            "match_type": "full_text"
                        })
                        break
        
        # Sort by score and limit
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]
    
    def _semantic_search(self, query: str, processed_data: ProcessedContent, 
                        limit: int) -> List[Dict[str, Any]]:
        """Perform semantic search (placeholder for future enhancement)."""
        # For now, fall back to keyword search
        # In the future, this could use embeddings or other semantic techniques
        return self._keyword_search(query, processed_data, limit)