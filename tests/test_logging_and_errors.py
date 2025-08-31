"""Tests for logging and error handling functionality."""

import logging
import pytest
import tempfile
import time
from pathlib import Path
from unittest.mock import patch, MagicMock

from doc_mcp_generator.logging_config import (
    LoggingManager, ColoredFormatter, StructuredFormatter,
    ErrorHandler, LoggedOperation, logged_operation
)
from doc_mcp_generator.error_handling import (
    RobustErrorHandler, ErrorInfo, ErrorCategory, ErrorSeverity,
    RetryStrategy, CircuitBreaker, ErrorCollector,
    ScrapingErrorHandler, ProcessingErrorHandler
)


class TestLoggingManager:
    """Test logging manager functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.logging_manager = LoggingManager(self.temp_dir, "test_app")
    
    def test_setup_logging_basic(self):
        """Test basic logging setup."""
        self.logging_manager.setup_logging(
            level="DEBUG",
            console_output=True,
            file_output=True
        )
        
        # Check that log files are created
        assert (Path(self.temp_dir) / "test_app.log").exists()
        assert (Path(self.temp_dir) / "test_app_errors.log").exists()
        assert (Path(self.temp_dir) / "test_app_debug.log").exists()
        
        # Test logging
        logger = self.logging_manager.get_logger("test")
        logger.info("Test message")
        logger.error("Test error")
        
        # Check that messages were written to files
        with open(Path(self.temp_dir) / "test_app.log", "r") as f:
            content = f.read()
            assert "Test message" in content
    
    def test_colored_formatter(self):
        """Test colored formatter."""
        formatter = ColoredFormatter('%(levelname)s - %(message)s')
        
        # Create test log record
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="Test message", args=(), exc_info=None
        )
        
        formatted = formatter.format(record)
        assert "INFO" in formatted
        assert "Test message" in formatted
    
    def test_structured_formatter(self):
        """Test structured JSON formatter."""
        formatter = StructuredFormatter()
        
        record = logging.LogRecord(
            name="test", level=logging.ERROR, pathname="test.py", lineno=42,
            msg="Test error", args=(), exc_info=None
        )
        
        formatted = formatter.format(record)
        
        import json
        log_data = json.loads(formatted)
        
        assert log_data["level"] == "ERROR"
        assert log_data["message"] == "Test error"
        assert log_data["line"] == 42
        assert "timestamp" in log_data
    
    def test_performance_logging(self):
        """Test performance logging."""
        self.logging_manager.setup_logging()
        
        self.logging_manager.log_performance(
            "test_operation", 1.5,
            pages_processed=100,
            memory_used="50MB"
        )
        
        # Check that performance log was created
        with open(Path(self.temp_dir) / "test_app.log", "r") as f:
            content = f.read()
            assert "Performance: test_operation completed in 1.50s" in content
    
    def test_scraping_stats_logging(self):
        """Test scraping statistics logging."""
        self.logging_manager.setup_logging()
        
        stats = {
            'total_pages_scraped': 150,
            'total_pages_failed': 5,
            'success_rate': 0.967
        }
        
        self.logging_manager.log_scraping_stats(stats)
        
        with open(Path(self.temp_dir) / "test_app.log", "r") as f:
            content = f.read()
            assert "Scraping completed - Pages: 150" in content
            assert "Success Rate: 96.70%" in content
    
    def test_context_filter(self):
        """Test context filter functionality."""
        self.logging_manager.setup_logging()
        
        # Add context
        self.logging_manager.add_context_filter(
            session_id="test-123",
            user="test_user"
        )
        
        logger = self.logging_manager.get_logger("test")
        logger.info("Test with context")
        
        # Context should be added to log records
        # (This would need more complex testing to verify the context is actually added)


class TestErrorHandler:
    """Test error handler functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.error_handler = ErrorHandler()
    
    def test_handle_error_basic(self):
        """Test basic error handling."""
        test_error = ValueError("Test error")
        
        result = self.error_handler.handle_error(
            test_error,
            context="test context",
            operation="test_operation"
        )
        
        assert result is False  # No recovery strategy registered
        assert "ValueError:test_operation" in self.error_handler.error_counts
        assert self.error_handler.error_counts["ValueError:test_operation"] == 1
    
    def test_recovery_strategy(self):
        """Test error recovery strategy."""
        def recovery_strategy(error, context, **kwargs):
            return True  # Simulate successful recovery
        
        self.error_handler.register_recovery_strategy(ValueError, recovery_strategy)
        
        test_error = ValueError("Recoverable error")
        result = self.error_handler.handle_error(
            test_error,
            operation="test_recovery"
        )
        
        assert result is True  # Recovery should succeed
    
    def test_network_error_handling(self):
        """Test network error handling."""
        # Test timeout error
        timeout_error = TimeoutError("Request timeout")
        should_retry = self.error_handler.handle_network_error(timeout_error, "https://example.com", 0)
        assert should_retry is True
        
        # Test after max retries
        should_retry = self.error_handler.handle_network_error(timeout_error, "https://example.com", 3)
        assert should_retry is False
    
    def test_error_summary(self):
        """Test error summary generation."""
        # Generate some errors
        errors = [
            ValueError("Error 1"),
            ValueError("Error 2"),
            TypeError("Error 3"),
            ConnectionError("Error 4")
        ]
        
        for error in errors:
            self.error_handler.handle_error(error, operation="test")
        
        summary = self.error_handler.get_error_summary()
        
        assert summary['total_errors'] == 4
        assert summary['error_types'] == 3  # ValueError, TypeError, ConnectionError
        assert 'ValueError' in summary['most_common_error']


class TestLoggedOperation:
    """Test logged operation context manager."""
    
    def test_successful_operation(self):
        """Test logging of successful operation."""
        with patch('doc_mcp_generator.logging_config.logging.getLogger') as mock_logger:
            mock_log = MagicMock()
            mock_logger.return_value = mock_log
            
            with LoggedOperation("test_operation"):
                time.sleep(0.1)  # Simulate work
            
            # Check that start and completion were logged
            assert mock_log.info.call_count == 2
            start_call = mock_log.info.call_args_list[0]
            end_call = mock_log.info.call_args_list[1]
            
            assert "Starting operation: test_operation" in start_call[0][0]
            assert "Completed operation: test_operation" in end_call[0][0]
    
    def test_failed_operation(self):
        """Test logging of failed operation."""
        with patch('doc_mcp_generator.logging_config.logging.getLogger') as mock_logger:
            mock_log = MagicMock()
            mock_logger.return_value = mock_log
            
            with pytest.raises(ValueError):
                with LoggedOperation("test_operation"):
                    raise ValueError("Test error")
            
            # Check that start and failure were logged
            assert mock_log.info.call_count == 1  # Start
            assert mock_log.error.call_count == 1  # Failure
            
            error_call = mock_log.error.call_args_list[0]
            assert "Failed operation: test_operation" in error_call[0][0]


class TestRobustErrorHandler:
    """Test robust error handler functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.error_handler = RobustErrorHandler()
    
    def test_error_info_creation(self):
        """Test error info creation."""
        error = ValueError("Test error")
        
        error_info = self.error_handler.handle_error(
            error,
            operation="test_op",
            context={"key": "value"},
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.HIGH
        )
        
        assert error_info.error_type == "ValueError"
        assert error_info.category == ErrorCategory.VALIDATION
        assert error_info.severity == ErrorSeverity.HIGH
        assert error_info.operation == "test_op"
        assert error_info.context["key"] == "value"
    
    def test_error_collection(self):
        """Test error collection and analysis."""
        errors = [
            (ValueError("Error 1"), ErrorCategory.VALIDATION, ErrorSeverity.LOW),
            (ConnectionError("Error 2"), ErrorCategory.NETWORK, ErrorSeverity.MEDIUM),
            (FileNotFoundError("Error 3"), ErrorCategory.STORAGE, ErrorSeverity.HIGH),
        ]
        
        for error, category, severity in errors:
            self.error_handler.handle_error(error, category=category, severity=severity)
        
        summary = self.error_handler.get_error_summary()
        
        assert summary["total_errors"] == 3
        assert summary["error_types"] == 3
        assert ErrorCategory.VALIDATION.value in summary["category_breakdown"]
        assert ErrorSeverity.HIGH.value in summary["severity_breakdown"]
    
    def test_recovery_handler_registration(self):
        """Test recovery handler registration and execution."""
        def custom_recovery(error, context):
            return True
        
        self.error_handler.register_recovery_handler(ValueError, custom_recovery)
        
        error_info = self.error_handler.handle_error(ValueError("Test"))
        assert error_info.recoverable is True


class TestRetryStrategy:
    """Test retry strategy functionality."""
    
    def test_exponential_backoff(self):
        """Test exponential backoff calculation."""
        strategy = RetryStrategy(base_delay=1.0, exponential_backoff=True, jitter=False)
        
        delay1 = strategy.get_delay(0)  # First retry
        delay2 = strategy.get_delay(1)  # Second retry
        delay3 = strategy.get_delay(2)  # Third retry
        
        assert delay1 == 1.0
        assert delay2 == 2.0
        assert delay3 == 4.0
    
    def test_linear_backoff(self):
        """Test linear backoff calculation."""
        strategy = RetryStrategy(base_delay=2.0, exponential_backoff=False, jitter=False)
        
        delay1 = strategy.get_delay(0)
        delay2 = strategy.get_delay(1)
        delay3 = strategy.get_delay(2)
        
        assert delay1 == 2.0
        assert delay2 == 2.0
        assert delay3 == 2.0
    
    def test_max_delay_limit(self):
        """Test maximum delay limit."""
        strategy = RetryStrategy(base_delay=1.0, max_delay=5.0, exponential_backoff=True, jitter=False)
        
        delay = strategy.get_delay(10)  # Would be 1024 without limit
        assert delay == 5.0
    
    def test_should_retry(self):
        """Test retry decision logic."""
        strategy = RetryStrategy(max_retries=3)
        
        # Should retry for retryable errors
        assert strategy.should_retry(0, ConnectionError()) is True
        assert strategy.should_retry(2, TimeoutError()) is True
        
        # Should not retry after max attempts
        assert strategy.should_retry(3, ConnectionError()) is False
        
        # Should not retry for non-retryable errors
        assert strategy.should_retry(0, ValueError()) is False


class TestCircuitBreaker:
    """Test circuit breaker functionality."""
    
    def test_circuit_breaker_states(self):
        """Test circuit breaker state transitions."""
        breaker = CircuitBreaker(failure_threshold=2, recovery_timeout=1)
        
        @breaker
        def failing_function():
            raise ConnectionError("Test error")
        
        # Initially closed
        assert breaker.state == "CLOSED"
        
        # First failure
        with pytest.raises(ConnectionError):
            failing_function()
        assert breaker.state == "CLOSED"
        assert breaker.failure_count == 1
        
        # Second failure - should open circuit
        with pytest.raises(ConnectionError):
            failing_function()
        assert breaker.state == "OPEN"
        
        # Should raise circuit breaker exception
        with pytest.raises(Exception, match="Circuit breaker is OPEN"):
            failing_function()
    
    def test_circuit_breaker_recovery(self):
        """Test circuit breaker recovery."""
        breaker = CircuitBreaker(failure_threshold=1, recovery_timeout=0.1)
        
        call_count = 0
        
        @breaker
        def sometimes_failing_function():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ConnectionError("First call fails")
            return "success"
        
        # First call fails, opens circuit
        with pytest.raises(ConnectionError):
            sometimes_failing_function()
        assert breaker.state == "OPEN"
        
        # Wait for recovery timeout
        time.sleep(0.2)
        
        # Should succeed and close circuit
        result = sometimes_failing_function()
        assert result == "success"
        assert breaker.state == "CLOSED"


class TestSpecializedErrorHandlers:
    """Test specialized error handlers."""
    
    def test_scraping_error_handler(self):
        """Test scraping-specific error handling."""
        handler = ScrapingErrorHandler()
        
        # Test that scraping-specific strategies are set up
        assert "network" in handler.retry_strategies
        assert handler.retry_strategies["network"].max_retries == 3
    
    def test_processing_error_handler(self):
        """Test processing-specific error handling."""
        handler = ProcessingErrorHandler()
        
        # Test that processing-specific strategies are set up
        assert "processing" in handler.retry_strategies
        
        # Test memory error handling
        memory_error = MemoryError("Out of memory")
        error_info = handler.handle_error(
            memory_error,
            category=ErrorCategory.PROCESSING,
            severity=ErrorSeverity.HIGH
        )
        
        assert error_info.error_type == "MemoryError"
        assert error_info.category == ErrorCategory.PROCESSING


class TestErrorCollector:
    """Test error collector functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.collector = ErrorCollector()
    
    def test_error_collection(self):
        """Test error collection and counting."""
        errors = [
            ErrorInfo("ValueError", ErrorCategory.VALIDATION, ErrorSeverity.LOW, 
                     "Error 1", {}, time.time(), "op1"),
            ErrorInfo("ValueError", ErrorCategory.VALIDATION, ErrorSeverity.MEDIUM,
                     "Error 2", {}, time.time(), "op2"),
            ErrorInfo("ConnectionError", ErrorCategory.NETWORK, ErrorSeverity.HIGH,
                     "Error 3", {}, time.time(), "op3"),
        ]
        
        for error in errors:
            self.collector.add_error(error)
        
        assert len(self.collector.errors) == 3
        assert self.collector.error_counts["ValueError"] == 2
        assert self.collector.error_counts["ConnectionError"] == 1
        assert self.collector.category_counts[ErrorCategory.VALIDATION] == 2
        assert self.collector.severity_counts[ErrorSeverity.HIGH] == 1
    
    def test_error_filtering(self):
        """Test error filtering by category and severity."""
        errors = [
            ErrorInfo("Error1", ErrorCategory.NETWORK, ErrorSeverity.LOW, "", {}, time.time(), ""),
            ErrorInfo("Error2", ErrorCategory.STORAGE, ErrorSeverity.HIGH, "", {}, time.time(), ""),
            ErrorInfo("Error3", ErrorCategory.NETWORK, ErrorSeverity.MEDIUM, "", {}, time.time(), ""),
        ]
        
        for error in errors:
            self.collector.add_error(error)
        
        network_errors = self.collector.get_errors_by_category(ErrorCategory.NETWORK)
        assert len(network_errors) == 2
        
        high_severity_errors = self.collector.get_errors_by_severity(ErrorSeverity.HIGH)
        assert len(high_severity_errors) == 1
    
    def test_summary_generation(self):
        """Test error summary generation."""
        # Add some test errors
        errors = [
            ErrorInfo("ValueError", ErrorCategory.VALIDATION, ErrorSeverity.CRITICAL, 
                     "Critical error", {}, time.time(), "op1", recoverable=True),
            ErrorInfo("TypeError", ErrorCategory.PROCESSING, ErrorSeverity.LOW,
                     "Minor error", {}, time.time(), "op2", recoverable=False),
        ]
        
        for error in errors:
            self.collector.add_error(error)
        
        summary = self.collector.get_summary()
        
        assert summary["total_errors"] == 2
        assert summary["error_types"] == 2
        assert summary["critical_error_rate"] == 0.5
        assert summary["recovery_rate"] == 0.5
        assert len(summary["recent_errors"]) == 2