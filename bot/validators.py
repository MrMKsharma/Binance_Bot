"""Input validation utilities for trading order parameters."""

import re
import logging
from bot.exceptions import ValidationError

logger = logging.getLogger(__name__)


class OrderValidator:
    """Validates trading order parameters."""

    # Valid symbol pattern: uppercase alphanumeric, 2-20 chars
    SYMBOL_PATTERN = re.compile(r'^[A-Z0-9]{2,20}$')

    # Minimum order quantity and price
    MIN_QUANTITY = 0.001
    MIN_PRICE = 0.00000001

    VALID_SIDES = ['BUY', 'SELL']
    VALID_ORDER_TYPES = ['MARKET', 'LIMIT', 'STOP', 'STOP_MARKET']

    # ------------------------------------------------------------------ #
    # Individual validators
    # ------------------------------------------------------------------ #

    @staticmethod
    def validate_symbol(symbol: str) -> str:
        """
        Validate trading pair symbol.

        Args:
            symbol: Trading pair (e.g. 'BTCUSDT').

        Returns:
            Upper-cased, validated symbol string.

        Raises:
            ValidationError: If the symbol is empty or has an invalid format.
        """
        if not symbol:
            raise ValidationError("Symbol cannot be empty")

        symbol = symbol.strip().upper()

        if not OrderValidator.SYMBOL_PATTERN.match(symbol):
            raise ValidationError(
                f"Invalid symbol format: {symbol}. "
                "Expected format: BTCUSDT, ETHUSDT, etc."
            )

        logger.debug("Symbol validated: %s", symbol)
        return symbol

    @staticmethod
    def validate_side(side: str) -> str:
        """
        Validate order side (BUY/SELL).

        Args:
            side: 'BUY' or 'SELL'.

        Returns:
            Upper-cased, validated side string.

        Raises:
            ValidationError: If the side is invalid.
        """
        if not side:
            raise ValidationError("Side cannot be empty")

        side = side.strip().upper()

        if side not in OrderValidator.VALID_SIDES:
            raise ValidationError(
                f"Invalid side: {side}. Must be one of: {OrderValidator.VALID_SIDES}"
            )

        logger.debug("Side validated: %s", side)
        return side

    @staticmethod
    def validate_order_type(order_type: str) -> str:
        """
        Validate order type (MARKET/LIMIT/STOP/STOP_MARKET).

        Args:
            order_type: Type of order.

        Returns:
            Upper-cased, validated order type string.

        Raises:
            ValidationError: If the order type is invalid.
        """
        if not order_type:
            raise ValidationError("Order type cannot be empty")

        order_type = order_type.strip().upper()

        if order_type not in OrderValidator.VALID_ORDER_TYPES:
            raise ValidationError(
                f"Invalid order type: {order_type}. "
                f"Must be one of: {OrderValidator.VALID_ORDER_TYPES}"
            )

        logger.debug("Order type validated: %s", order_type)
        return order_type

    @staticmethod
    def validate_quantity(quantity_str, order_type: str = None) -> float:
        """
        Validate order quantity.

        Args:
            quantity_str: Quantity value (string or numeric).
            order_type: Optional order type for context-specific rules.

        Returns:
            Validated quantity as float.

        Raises:
            ValidationError: If the quantity is not a positive number above minimum.
        """
        try:
            quantity = float(quantity_str)
        except (ValueError, TypeError):
            raise ValidationError(
                f"Quantity must be a valid number, got: {quantity_str}"
            )

        if quantity < OrderValidator.MIN_QUANTITY:
            raise ValidationError(
                f"Quantity too small. Minimum: {OrderValidator.MIN_QUANTITY}, "
                f"got: {quantity}"
            )

        logger.debug("Quantity validated: %s", quantity)
        return quantity

    @staticmethod
    def validate_price(price_str, order_type: str = 'MARKET') -> float | None:
        """
        Validate order price (required for LIMIT orders).

        Args:
            price_str: Price value (string or numeric). Can be None for MARKET.
            order_type: 'MARKET' or 'LIMIT'.

        Returns:
            Validated price as float, or None for MARKET orders.

        Raises:
            ValidationError: If the price is missing for LIMIT or not a valid number.
        """
        if order_type.upper() == 'MARKET':
            return None  # Price not required for market orders

        if not price_str:
            raise ValidationError("Price is required for LIMIT orders")

        try:
            price = float(price_str)
        except (ValueError, TypeError):
            raise ValidationError(
                f"Price must be a valid number, got: {price_str}"
            )

        if price < OrderValidator.MIN_PRICE:
            raise ValidationError(
                f"Price too small. Minimum: {OrderValidator.MIN_PRICE}, "
                f"got: {price}"
            )

        logger.debug("Price validated: %s", price)
        return price

    # ------------------------------------------------------------------ #
    # Aggregate validator
    # ------------------------------------------------------------------ #

    @staticmethod
    def validate_all(
        symbol: str,
        side: str,
        order_type: str,
        quantity,
        price=None,
    ) -> dict:
        """
        Validate all order parameters at once.

        Args:
            symbol: Trading pair.
            side: BUY or SELL.
            order_type: MARKET or LIMIT.
            quantity: Order quantity.
            price: Order price (required for LIMIT).

        Returns:
            dict with validated 'symbol', 'side', 'order_type', 'quantity', 'price'.

        Raises:
            ValidationError: On first invalid parameter.
        """
        validated_type = OrderValidator.validate_order_type(order_type)
        return {
            'symbol': OrderValidator.validate_symbol(symbol),
            'side': OrderValidator.validate_side(side),
            'order_type': validated_type,
            'quantity': OrderValidator.validate_quantity(quantity, validated_type),
            'price': OrderValidator.validate_price(price, validated_type),
        }
