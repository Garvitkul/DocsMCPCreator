"""Comprehensive error handling and recovery strategies."""

import logging
import time
import functools
from typing import Any, Callable, Dict, List, Optional, Type, Union
from dataclasses import dataclass
from enum import Enum


class ErrorSeverity(Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories for classification."""
    NETWORK = "network"
    PARSING = "parsing"
    STORAGE = "storage"
    VALIDATION = "validation"
    CONFIGURATION = "configuration"
    PROCESSING = "processing"
    GENERATION = "generation"
    UNKNOWN = "unknown"


@dataclass
class ErrorInfo:
    """Structured error information."""
    error_type: str
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    context: Dict[str, Any]
    timestamp: float
    operation: str
    recoverable: bool = False
    retry_count: int = 0
    max_retries: int = 3


class RetryStrategy:
    """Configurable retry strategy."""
    
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0, 
                 max_delay: float = 60.0, exponential_backoff: bool = True,
                 jitter: bool = True):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_backoff = exponential_backoff
        self.jitter = jitter
    
    def get_delay(self, attempt: int) -> float:
        """Calculate delay for retry attempt."""
        if self.exponential_backoff:
            delay = self.base_delay * (2 ** attempt)
        else:
            delay = self.base_delay
        
        # Apply maximum delay limit
        delay = min(delay, self.max_delay)
        
        # Add jitter to prevent thundering herd
        if self.jitter:
            import random
            delay *= (0.5 + random.random() * 0.5)
        
        return delay
    
    def should_retry(self, attempt: int, error: Exception) -> bool:
        """Determine if operation should be retried."""
        if attempt >= self.max_retries:
            return False
        
        # Check if error type is retryable
        retryable_errors = (
            ConnectionError,
            TimeoutError,
            OSError,
        )
        
        # Add specific HTTP errors
        try:
            import requests
            retryable_errors += (
                requests.exceptions.Timeout,
                requests.exceptions.ConnectionError,
                requests.exceptions.HTTPError,
            )
        except ImportError:
            pass
        
        return isinstance(error, retryable_errors)


class CircuitBreaker:
    """Circuit breaker pattern for preventing cascading failures."""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60,
                 expected_exception: Type[Exception] = Exception):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def __call__(self, func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if self.state == "OPEN":
                if self._should_attempt_reset():
                    self.state = "HALF_OPEN"
                else:
                    raise Exception("Circuit breaker is OPEN")
            
            try:
                result = func(*args, **kwargs)
                self._on_success()
                return result
            except self.expected_exception as e:
                self._on_failure()
                raise e
        
        return wrapper
    
    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt to reset."""
        return (
            self.last_failure_time and
            time.time() - self.last_failure_time >= self.recovery_timeout
        )
    
    def _on_success(self):
        """Handle successful operation."""
        self.failure_count = 0
        self.state = "CLOSED"
    
    def _on_failure(self):
        """Handle failed operation."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"


class ErrorCollector:
    """Collects and analyzes errors for reporting."""
    
    def __init__(self):
        self.errors: List[ErrorInfo] = []
        self.error_counts: Dict[str, int] = {}
        self.category_counts: Dict[ErrorCategory, int] = {}
        self.severity_counts: Dict[ErrorSeverity, int] = {}
    
    def add_error(self, error_info: ErrorInfo):
        """Add an error to the collection."""
        self.errors.append(error_info)
        
        # Update counts
        self.error_counts[error_info.error_type] = self.error_counts.get(error_info.error_type, 0) + 1
        self.category_counts[error_info.category] = self.category_counts.get(error_info.category, 0) + 1
        self.severity_counts[error_info.severity] = self.severity_counts.get(error_info.severity, 0) + 1
    
    def get_summary(self) -> Dict[str, Any]:
        """Get error summary statistics."""
        total_errors = len(self.errors)
        
        if total_errors == 0:
            return {"total_errors": 0}
        
        # Calculate rates
        critical_rate = self.severity_counts.get(ErrorSeverity.CRITICAL, 0) / total_errors
        recoverable_count = sum(1 for e in self.errors if e.recoverable)
        recovery_rate = recoverable_count / total_errors
        
        return {
            "total_errors": total_errors,
            "error_types": len(self.error_counts),
            "most_common_error": max(self.error_counts.items(), key=lambda x: x[1])[0],
            "category_breakdown": {cat.value: count for cat, count in self.category_counts.items()},
            "severity_breakdown": {sev.value: count for sev, count in self.severity_counts.items()},
            "critical_error_rate": critical_rate,
            "recovery_rate": recovery_rate,
            "recent_errors": [
                {
                    "type": e.error_type,
                    "message": e.message,
                    "operation": e.operation,
                    "timestamp": e.timestamp
                }
                for e in sorted(self.errors, key=lambda x: x.timestamp, reverse=True)[:5]
            ]
        }
    
    def get_errors_by_category(self, category: ErrorCategory) -> List[ErrorInfo]:
        """Get errors filtered by category."""
        return [e for e in self.errors if e.category == category]
    
    def get_errors_by_severity(self, severity: ErrorSeverity) -> List[ErrorInfo]:
        """Get errors filtered by severity."""
        return [e for e in self.errors if e.severity == severity]


class RobustErrorHandler:
    """Comprehensive error handler with multiple strategies."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        self.error_collector = ErrorCollector()
        self.retry_strategies: Dict[str, RetryStrategy] = {}
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.recovery_handlers: Dict[Type[Exception], Callable] = {}
        
        # Set up default retry strategies
        self._setup_default_strategies()
    
    def _setup_default_strategies(self):
        """Set up default retry strategies for common operations."""
        self.retry_strategies.update({
            "network": RetryStrategy(max_retries=3, base_delay=1.0, exponential_backoff=True),
            "storage": RetryStrategy(max_retries=2, base_delay=0.5, exponential_backoff=False),
            "parsing": RetryStrategy(max_retries=1, base_delay=0.1, exponential_backoff=False),
            "processing": RetryStrategy(max_retries=2, base_delay=2.0, exponential_backoff=True),
        })
    
    def register_recovery_handler(self, exception_type: Type[Exception], 
                                 handler: Callable[[Exception, Dict[str, Any]], bool]):
        """Register a recovery handler for specific exception type."""
        self.recovery_handlers[exception_type] = handler
    
    def handle_error(self, error: Exception, operation: str = "", 
                    context: Dict[str, Any] = None, 
                    category: ErrorCategory = ErrorCategory.UNKNOWN,
                    severity: ErrorSeverity = ErrorSeverity.MEDIUM) -> ErrorInfo:
        """Handle an error with comprehensive logging and analysis."""
        
        context = context or {}
        
        # Create error info
        error_info = ErrorInfo(
            error_type=type(error).__name__,
            category=category,
            severity=severity,
            message=str(error),
            context=context,
            timestamp=time.time(),
            operation=operation,
            recoverable=self._is_recoverable(error, category)
        )
        
        # Add to collection
        self.error_collector.add_error(error_info)
        
        # Log the error
        self._log_error(error_info, error)
        
        # Attempt recovery if handler exists
        if type(error) in self.recovery_handlers:
            try:
                recovered = self.recovery_handlers[type(error)](error, context)
                if recovered:
                    self.logger.info(f"Successfully recovered from {error_info.error_type} in {operation}")
                    error_info.recoverable = True
            except Exception as recovery_error:
                self.logger.error(f"Recovery handler failed: {recovery_error}")
        
        return error_info
    
    def _is_recoverable(self, error: Exception, category: ErrorCategory) -> bool:
        """Determine if an error is potentially recoverable."""
        
        # Network errors are often recoverable
        if category == ErrorCategory.NETWORK:
            return True
        
        # Storage errors might be recoverable
        if category == ErrorCategory.STORAGE:
            return isinstance(error, (FileNotFoundError, PermissionError))
        
        # Validation errors are usually not recoverable
        if category == ErrorCategory.VALIDATION:
            return False
        
        # Check specific error types
        recoverable_types = (
            ConnectionError,
            TimeoutError,
            FileNotFoundError,
            PermissionError,
        )
        
        return isinstance(error, recoverable_types)
    
    def _log_error(self, error_info: ErrorInfo, error: Exception):
        """Log error with appropriate level and context."""
        
        log_level = {
            ErrorSeverity.LOW: logging.WARNING,
            ErrorSeverity.MEDIUM: logging.ERROR,
            ErrorSeverity.HIGH: logging.ERROR,
            ErrorSeverity.CRITICAL: logging.CRITICAL,
        }.get(error_info.severity, logging.ERROR)
        
        extra_info = {
            'error_category': error_info.category.value,
            'error_severity': error_info.severity.value,
            'operation': error_info.operation,
            'recoverable': error_info.recoverable,
            **error_info.context
        }
        
        self.logger.log(
            log_level,
            f"Error in {error_info.operation}: {error_info.message}",
            exc_info=True,
            extra=extra_info
        )
    
    def with_retry(self, strategy_name: str = "default"):
        """Decorator for adding retry logic to functions."""
        
        def decorator(func):
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                strategy = self.retry_strategies.get(strategy_name, RetryStrategy())
                last_error = None
                
                for attempt in range(strategy.max_retries + 1):
                    try:
                        return func(*args, **kwargs)
                    except Exception as e:
                        last_error = e
                        
                        if not strategy.should_retry(attempt, e):
                            break
                        
                        if attempt < strategy.max_retries:
                            delay = strategy.get_delay(attempt)
                            self.logger.warning(
                                f"Attempt {attempt + 1} failed for {func.__name__}, "
                                f"retrying in {delay:.2f}s: {str(e)}"
                            )
                            time.sleep(delay)
                
                # All retries exhausted
                error_info = self.handle_error(
                    last_error,
                    operation=func.__name__,
                    context={"retry_attempts": strategy.max_retries + 1}
                )
                raise last_error
            
            return wrapper
        return decorator
    
    def with_circuit_breaker(self, name: str, failure_threshold: int = 5, 
                           recovery_timeout: int = 60):
        """Decorator for adding circuit breaker pattern."""
        
        if name not in self.circuit_breakers:
            self.circuit_breakers[name] = CircuitBreaker(
                failure_threshold=failure_threshold,
                recovery_timeout=recovery_timeout
            )
        
        def decorator(func):
            return self.circuit_breakers[name](func)
        
        return decorator
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get comprehensive error summary."""
        return self.error_collector.get_summary()


# Specific error handlers for different components
class ScrapingErrorHandler(RobustErrorHandler):
    """Specialized error handler for web scraping operations."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        super().__init__(logger)
        self._setup_scraping_handlers()
    
    def _setup_scraping_handlers(self):
        """Set up scraping-specific error handlers."""
        
        # Network error recovery
        def handle_network_error(error: Exception, context: Dict[str, Any]) -> bool:
            url = context.get('url', '')
            
            # Log the specific network issue
            if 'timeout' in str(error).lower():
                self.logger.warning(f"Timeout accessing {url}, will retry with longer timeout")
                return True
            elif 'connection' in str(error).lower():
                self.logger.warning(f"Connection failed for {url}, will retry")
                return True
            
            return False
        
        # HTTP error recovery
        def handle_http_error(error: Exception, context: Dict[str, Any]) -> bool:
            try:
                import requests
                if isinstance(error, requests.exceptions.HTTPError):
                    status_code = error.response.status_code
                    url = context.get('url', '')
                    
                    if status_code == 429:  # Rate limited
                        self.logger.warning(f"Rate limited for {url}, will retry with delay")
                        time.sleep(5)  # Wait before retry
                        return True
                    elif status_code in [502, 503, 504]:  # Server errors
                        self.logger.warning(f"Server error {status_code} for {url}, will retry")
                        return True
            except ImportError:
                pass
            
            return False
        
        # Register handlers
        self.register_recovery_handler(ConnectionError, handle_network_error)
        self.register_recovery_handler(TimeoutError, handle_network_error)
        
        try:
            import requests
            self.register_recovery_handler(requests.exceptions.HTTPError, handle_http_error)
            self.register_recovery_handler(requests.exceptions.Timeout, handle_network_error)
            self.register_recovery_handler(requests.exceptions.ConnectionError, handle_network_error)
        except ImportError:
            pass


class ProcessingErrorHandler(RobustErrorHandler):
    """Specialized error handler for content processing operations."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        super().__init__(logger)
        self._setup_processing_handlers()
    
    def _setup_processing_handlers(self):
        """Set up processing-specific error handlers."""
        
        # Memory error recovery
        def handle_memory_error(error: Exception, context: Dict[str, Any]) -> bool:
            self.logger.warning("Memory error encountered, attempting garbage collection")
            import gc
            gc.collect()
            return True
        
        # Encoding error recovery
        def handle_encoding_error(error: Exception, context: Dict[str, Any]) -> bool:
            self.logger.warning("Encoding error, will try with different encoding")
            # This would need to be handled at the calling level
            return False
        
        self.register_recovery_handler(MemoryError, handle_memory_error)
        self.register_recovery_handler(UnicodeDecodeError, handle_encoding_error)
        self.register_recovery_handler(UnicodeEncodeError, handle_encoding_error)


# Convenience functions
def create_error_handler(component: str = "default") -> RobustErrorHandler:
    """Create appropriate error handler for component."""
    
    logger = logging.getLogger(f"doc_mcp_generator.{component}")
    
    if component == "scraper":
        return ScrapingErrorHandler(logger)
    elif component == "processor":
        return ProcessingErrorHandler(logger)
    else:
        return RobustErrorHandler(logger)


# Global error handler instance
_global_error_handler = None

def get_global_error_handler() -> RobustErrorHandler:
    """Get or create global error handler."""
    global _global_error_handler
    
    if _global_error_handler is None:
        _global_error_handler = RobustErrorHandler()
    
    return _global_error_handler