"""Comprehensive logging configuration for Documentation MCP Generator."""

import logging
import logging.handlers
import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime


class ColoredFormatter(logging.Formatter):
    """Custom formatter with color support for console output."""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'      # Reset
    }
    
    def format(self, record):
        # Add color to levelname
        if hasattr(record, 'levelname') and record.levelname in self.COLORS:
            colored_levelname = (
                f"{self.COLORS[record.levelname]}{record.levelname}{self.COLORS['RESET']}"
            )
            record.levelname = colored_levelname
        
        return super().format(record)


class StructuredFormatter(logging.Formatter):
    """Structured JSON formatter for machine-readable logs."""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'lineno', 'funcName', 'created',
                          'msecs', 'relativeCreated', 'thread', 'threadName',
                          'processName', 'process', 'getMessage', 'exc_info',
                          'exc_text', 'stack_info']:
                log_entry[key] = value
        
        import json
        return json.dumps(log_entry)


class LoggingManager:
    """Manages logging configuration for the entire application."""
    
    def __init__(self, log_dir: str = "logs", app_name: str = "doc_mcp_generator"):
        self.log_dir = Path(log_dir)
        self.app_name = app_name
        self.log_dir.mkdir(exist_ok=True)
        
        # Create log files
        self.main_log_file = self.log_dir / f"{app_name}.log"
        self.error_log_file = self.log_dir / f"{app_name}_errors.log"
        self.debug_log_file = self.log_dir / f"{app_name}_debug.log"
        
        self._configured = False
    
    def setup_logging(self, level: str = "INFO", 
                     console_output: bool = True,
                     file_output: bool = True,
                     structured_logs: bool = False,
                     max_file_size: int = 10 * 1024 * 1024,  # 10MB
                     backup_count: int = 5) -> None:
        """Set up comprehensive logging configuration."""
        
        if self._configured:
            return
        
        # Convert string level to logging constant
        numeric_level = getattr(logging, level.upper(), logging.INFO)
        
        # Get root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)  # Capture all levels
        
        # Clear existing handlers
        root_logger.handlers.clear()
        
        # Console handler
        if console_output:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(numeric_level)
            
            if structured_logs:
                console_formatter = StructuredFormatter()
            else:
                console_formatter = ColoredFormatter(
                    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
                )
            
            console_handler.setFormatter(console_formatter)
            root_logger.addHandler(console_handler)
        
        # File handlers
        if file_output:
            # Main log file (INFO and above)
            main_handler = logging.handlers.RotatingFileHandler(
                self.main_log_file,
                maxBytes=max_file_size,
                backupCount=backup_count,
                encoding='utf-8'
            )
            main_handler.setLevel(logging.INFO)
            main_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
            )
            main_handler.setFormatter(main_formatter)
            root_logger.addHandler(main_handler)
            
            # Error log file (ERROR and above)
            error_handler = logging.handlers.RotatingFileHandler(
                self.error_log_file,
                maxBytes=max_file_size,
                backupCount=backup_count,
                encoding='utf-8'
            )
            error_handler.setLevel(logging.ERROR)
            error_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s\n'
                'Exception: %(exc_info)s\n'
            )
            error_handler.setFormatter(error_formatter)
            root_logger.addHandler(error_handler)
            
            # Debug log file (DEBUG and above) - only if debug level
            if numeric_level <= logging.DEBUG:
                debug_handler = logging.handlers.RotatingFileHandler(
                    self.debug_log_file,
                    maxBytes=max_file_size,
                    backupCount=backup_count,
                    encoding='utf-8'
                )
                debug_handler.setLevel(logging.DEBUG)
                debug_formatter = logging.Formatter(
                    '%(asctime)s - %(name)s - %(levelname)s - %(module)s.%(funcName)s:%(lineno)d - %(message)s'
                )
                debug_handler.setFormatter(debug_formatter)
                root_logger.addHandler(debug_handler)
        
        # Set specific logger levels
        self._configure_component_loggers()
        
        self._configured = True
        
        # Log initial message
        logger = logging.getLogger(__name__)
        logger.info(f"Logging configured - Level: {level}, Console: {console_output}, "
                   f"File: {file_output}, Structured: {structured_logs}")
    
    def _configure_component_loggers(self):
        """Configure specific loggers for different components."""
        
        # Set urllib3 to WARNING to reduce noise
        logging.getLogger("urllib3").setLevel(logging.WARNING)
        logging.getLogger("requests").setLevel(logging.WARNING)
        
        # Set component-specific levels
        component_levels = {
            "doc_mcp_generator.scraper": logging.INFO,
            "doc_mcp_generator.processor": logging.INFO,
            "doc_mcp_generator.generator": logging.INFO,
            "doc_mcp_generator.storage": logging.INFO,
            "doc_mcp_generator.url_utils": logging.WARNING,
        }
        
        for logger_name, level in component_levels.items():
            logging.getLogger(logger_name).setLevel(level)
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get a logger with the specified name."""
        return logging.getLogger(name)
    
    def add_context_filter(self, **context):
        """Add context information to all log messages."""
        
        class ContextFilter(logging.Filter):
            def __init__(self, **ctx):
                super().__init__()
                self.context = ctx
            
            def filter(self, record):
                for key, value in self.context.items():
                    setattr(record, key, value)
                return True
        
        # Add filter to all handlers
        context_filter = ContextFilter(**context)
        root_logger = logging.getLogger()
        
        for handler in root_logger.handlers:
            handler.addFilter(context_filter)
    
    def log_performance(self, operation: str, duration: float, **kwargs):
        """Log performance metrics."""
        perf_logger = logging.getLogger(f"{self.app_name}.performance")
        
        extra_info = {
            'operation': operation,
            'duration_seconds': duration,
            'performance_metric': True,
            **kwargs
        }
        
        perf_logger.info(f"Performance: {operation} completed in {duration:.2f}s", extra=extra_info)
    
    def log_scraping_stats(self, stats: Dict[str, Any]):
        """Log scraping statistics."""
        stats_logger = logging.getLogger(f"{self.app_name}.scraping_stats")
        
        stats_logger.info(
            f"Scraping completed - Pages: {stats.get('total_pages_scraped', 0)}, "
            f"Failed: {stats.get('total_pages_failed', 0)}, "
            f"Success Rate: {stats.get('success_rate', 0):.2%}",
            extra={'scraping_stats': stats}
        )
    
    def cleanup_old_logs(self, max_age_days: int = 30):
        """Clean up old log files."""
        try:
            from datetime import timedelta
            cutoff_time = datetime.now() - timedelta(days=max_age_days)
            
            cleaned_count = 0
            for log_file in self.log_dir.glob("*.log*"):
                if log_file.is_file():
                    file_time = datetime.fromtimestamp(log_file.stat().st_mtime)
                    if file_time < cutoff_time:
                        log_file.unlink()
                        cleaned_count += 1
            
            if cleaned_count > 0:
                logger = logging.getLogger(__name__)
                logger.info(f"Cleaned up {cleaned_count} old log files")
                
        except Exception as e:
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to cleanup old logs: {e}")


class ErrorHandler:
    """Centralized error handling with categorization and recovery strategies."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        self.error_counts = {}
        self.recovery_strategies = {}
    
    def register_recovery_strategy(self, error_type: type, strategy_func):
        """Register a recovery strategy for a specific error type."""
        self.recovery_strategies[error_type] = strategy_func
    
    def handle_error(self, error: Exception, context: str = "", 
                    operation: str = "", **kwargs) -> bool:
        """Handle an error with logging and potential recovery."""
        
        error_type = type(error)
        error_key = f"{error_type.__name__}:{operation}"
        
        # Track error frequency
        self.error_counts[error_key] = self.error_counts.get(error_key, 0) + 1
        
        # Log the error with context
        extra_info = {
            'error_type': error_type.__name__,
            'operation': operation,
            'context': context,
            'error_count': self.error_counts[error_key],
            **kwargs
        }
        
        self.logger.error(
            f"Error in {operation}: {str(error)}" + (f" (Context: {context})" if context else ""),
            exc_info=True,
            extra=extra_info
        )
        
        # Attempt recovery if strategy exists
        if error_type in self.recovery_strategies:
            try:
                recovery_result = self.recovery_strategies[error_type](error, context, **kwargs)
                if recovery_result:
                    self.logger.info(f"Successfully recovered from {error_type.__name__} in {operation}")
                    return True
            except Exception as recovery_error:
                self.logger.error(f"Recovery strategy failed for {error_type.__name__}: {recovery_error}")
        
        return False
    
    def handle_network_error(self, error: Exception, url: str = "", retry_count: int = 0):
        """Handle network-related errors with retry logic."""
        import requests
        
        if isinstance(error, requests.exceptions.Timeout):
            self.logger.warning(f"Timeout error for URL: {url} (attempt {retry_count + 1})")
            return retry_count < 3  # Allow up to 3 retries
        
        elif isinstance(error, requests.exceptions.ConnectionError):
            self.logger.warning(f"Connection error for URL: {url} (attempt {retry_count + 1})")
            return retry_count < 2  # Allow up to 2 retries
        
        elif isinstance(error, requests.exceptions.HTTPError):
            status_code = getattr(error.response, 'status_code', None)
            if status_code in [429, 503, 504]:  # Rate limit or server errors
                self.logger.warning(f"HTTP {status_code} error for URL: {url} (attempt {retry_count + 1})")
                return retry_count < 3
            else:
                self.logger.error(f"HTTP {status_code} error for URL: {url} - not retrying")
                return False
        
        return False
    
    def handle_parsing_error(self, error: Exception, content: str = "", url: str = ""):
        """Handle content parsing errors."""
        self.logger.error(
            f"Parsing error for URL: {url}",
            extra={
                'error_type': 'parsing_error',
                'url': url,
                'content_length': len(content),
                'content_preview': content[:200] if content else ""
            }
        )
        return False  # Don't retry parsing errors
    
    def handle_storage_error(self, error: Exception, operation: str = "", file_path: str = ""):
        """Handle storage-related errors."""
        import errno
        
        if isinstance(error, PermissionError):
            self.logger.error(f"Permission denied for {operation}: {file_path}")
            return False
        
        elif isinstance(error, FileNotFoundError):
            self.logger.warning(f"File not found for {operation}: {file_path}")
            # Try to create parent directories
            try:
                Path(file_path).parent.mkdir(parents=True, exist_ok=True)
                return True  # Retry after creating directories
            except Exception:
                return False
        
        elif isinstance(error, OSError) and error.errno == errno.ENOSPC:
            self.logger.critical(f"No space left on device for {operation}: {file_path}")
            return False
        
        return False
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of all errors encountered."""
        total_errors = sum(self.error_counts.values())
        
        return {
            'total_errors': total_errors,
            'error_types': len(self.error_counts),
            'error_breakdown': dict(self.error_counts),
            'most_common_error': max(self.error_counts.items(), key=lambda x: x[1]) if self.error_counts else None
        }


def setup_logging_from_config(config: Dict[str, Any]) -> LoggingManager:
    """Set up logging from configuration dictionary."""
    
    log_config = config.get('logging', {})
    
    logging_manager = LoggingManager(
        log_dir=log_config.get('log_dir', 'logs'),
        app_name=log_config.get('app_name', 'doc_mcp_generator')
    )
    
    logging_manager.setup_logging(
        level=log_config.get('level', 'INFO'),
        console_output=log_config.get('console_output', True),
        file_output=log_config.get('file_output', True),
        structured_logs=log_config.get('structured_logs', False),
        max_file_size=log_config.get('max_file_size', 10 * 1024 * 1024),
        backup_count=log_config.get('backup_count', 5)
    )
    
    return logging_manager


def get_default_logging_config() -> Dict[str, Any]:
    """Get default logging configuration."""
    return {
        'logging': {
            'level': 'INFO',
            'console_output': True,
            'file_output': True,
            'structured_logs': False,
            'log_dir': 'logs',
            'app_name': 'doc_mcp_generator',
            'max_file_size': 10 * 1024 * 1024,  # 10MB
            'backup_count': 5
        }
    }


# Context managers for operation logging
class LoggedOperation:
    """Context manager for logging operations with timing."""
    
    def __init__(self, operation_name: str, logger: Optional[logging.Logger] = None, **context):
        self.operation_name = operation_name
        self.logger = logger or logging.getLogger(__name__)
        self.context = context
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        self.logger.info(f"Starting operation: {self.operation_name}", extra=self.context)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (datetime.now() - self.start_time).total_seconds()
        
        if exc_type is None:
            self.logger.info(
                f"Completed operation: {self.operation_name} in {duration:.2f}s",
                extra={**self.context, 'duration': duration, 'success': True}
            )
        else:
            self.logger.error(
                f"Failed operation: {self.operation_name} after {duration:.2f}s - {exc_val}",
                exc_info=True,
                extra={**self.context, 'duration': duration, 'success': False}
            )


# Decorator for automatic error handling and logging
def logged_operation(operation_name: str = None, logger: logging.Logger = None):
    """Decorator for automatic operation logging."""
    
    def decorator(func):
        import functools
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            op_logger = logger or logging.getLogger(func.__module__)
            
            with LoggedOperation(op_name, op_logger):
                return func(*args, **kwargs)
        
        return wrapper
    return decorator