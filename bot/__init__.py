"""
Binance Futures Trading Bot
A Python application for placing orders on Binance Futures Testnet
"""

__version__ = '1.0.0'
__author__ = 'Manish Sharma'

from bot.exceptions import (
    TradingBotException,
    ValidationError,
    APIError,
    AuthenticationError,
    NetworkError,
    OrderPlacementError,
    InvalidOrderError,
)

__all__ = [
    'TradingBotException',
    'ValidationError',
    'APIError',
    'AuthenticationError',
    'NetworkError',
    'OrderPlacementError',
    'InvalidOrderError',
]
