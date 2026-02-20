"""Logging configuration for the trading bot."""

import logging
import os
from logging.handlers import RotatingFileHandler


def setup_logging(log_level=None):
    """
    Configure logging for application and order-specific logs.

    Sets up three handlers:
      - RotatingFileHandler for general app logs (logs/app.log)
      - RotatingFileHandler for order-specific logs (logs/orders.log)
      - StreamHandler for console output

    Args:
        log_level: Optional override for the log level (e.g. 'DEBUG').
                   Defaults to LOG_LEVEL env var or 'INFO'.

    Returns:
        tuple: (root_logger, order_logger)
    """
    # Determine log level
    if log_level is None:
        log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    numeric_level = getattr(logging, log_level, logging.INFO)

    # Create logs directory if it doesn't exist
    log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs')
    os.makedirs(log_dir, exist_ok=True)

    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Prevent duplicate handlers on repeated calls
    if root_logger.handlers:
        return root_logger, logging.getLogger('order_logger')

    # ----- File handler: general app logs -----
    app_log_file = os.path.join(log_dir, 'app.log')
    app_handler = RotatingFileHandler(
        app_log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding='utf-8',
    )
    app_handler.setLevel(logging.DEBUG)

    # ----- File handler: order-specific logs -----
    order_log_file = os.path.join(log_dir, 'orders.log')
    order_handler = RotatingFileHandler(
        order_log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding='utf-8',
    )
    order_handler.setLevel(logging.INFO)

    # ----- Console handler -----
    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)

    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

    app_handler.setFormatter(formatter)
    order_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # Attach handlers to root logger
    root_logger.addHandler(app_handler)
    root_logger.addHandler(console_handler)

    # Order-specific logger (child inherits root handlers; add dedicated handler)
    order_logger = logging.getLogger('order_logger')
    order_logger.addHandler(order_handler)

    return root_logger, order_logger
