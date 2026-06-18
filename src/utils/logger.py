"""
Logging configuration for Hebosa Lead Discovery System
"""
import sys
import os
from loguru import logger


def setup_logger(log_level: str = "INFO", log_file: str = "logs/hebosa.log"):
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    logger.remove()

    # Console output
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan> - <level>{message}</level>",
        level=log_level,
        colorize=True,
    )

    # File output
    logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name} - {message}",
        level=log_level,
        rotation="10 MB",
        retention="30 days",
        compression="zip",
    )

    return logger
