"""Custom exception classes for the trading bot."""


class TradingBotException(Exception):
    """Base exception for trading bot."""
    pass


class ValidationError(TradingBotException):
    """Raised when input validation fails."""
    pass


class APIError(TradingBotException):
    """Raised when API request fails."""
    pass


class AuthenticationError(APIError):
    """Raised when API authentication fails."""
    pass


class NetworkError(APIError):
    """Raised when network request fails."""
    pass


class OrderPlacementError(TradingBotException):
    """Raised when order placement fails."""
    pass


class InvalidOrderError(TradingBotException):
    """Raised when order parameters are invalid."""
    pass
