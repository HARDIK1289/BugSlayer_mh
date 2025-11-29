import structlog
import logging
from backend.app.config.settings import settings
import sys

# Attempting the most stable path for the Console Renderer
try:
    from structlog.dev import ConsoleRenderer
except ImportError:
    # Fallback for very old structlog versions if the 'dev' module doesn't exist
    from structlog.processors import ConsoleRenderer

def setup_logging():
    """Initializes basic logging for stability."""
    
    log_level = logging.DEBUG if settings.DEBUG else logging.INFO
    
    # 1. Configure Python's standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level
    )

    # 2. Define the Processor Chain
    processors = [
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        # Use the imported ConsoleRenderer or JSONRenderer
        ConsoleRenderer() if settings.DEBUG else structlog.processors.JSONRenderer(),
    ]

    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    return structlog.get_logger("groundtruth_engine")

logger = setup_logging()