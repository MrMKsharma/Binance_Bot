"""Order management logic – orchestrates validation, placement, and logging."""

import logging
from datetime import datetime, timezone

from bot.client import BinanceClient
from bot.validators import OrderValidator
from bot.exceptions import ValidationError, OrderPlacementError

logger = logging.getLogger(__name__)
order_logger = logging.getLogger('order_logger')


class OrderManager:
    """
    Manages order placement and processing.

    Coordinates between the validator, the API client, and the
    order-specific logger to ensure every order is validated,
    placed, and logged in a consistent way.
    """

    def __init__(self):
        self.client = BinanceClient()
        self.order_history: list[dict] = []

    # ------------------------------------------------------------------ #
    # Core order methods
    # ------------------------------------------------------------------ #

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity,
        price=None,
    ) -> dict:
        """
        Place a market or limit order.

        Args:
            symbol: Trading pair (e.g. 'BTCUSDT').
            side: 'BUY' or 'SELL'.
            order_type: 'MARKET' or 'LIMIT'.
            quantity: Order quantity.
            price: Order price (required for LIMIT orders).

        Returns:
            dict: Order response from Binance (contains orderId, status, etc.).

        Raises:
            ValidationError: If any parameter fails validation.
            OrderPlacementError: If the API call fails for a non-validation reason.
        """
        try:
            # Validate all inputs
            validated = OrderValidator.validate_all(
                symbol, side, order_type, quantity, price,
            )
            logger.info("Order validation passed: %s", validated)

            # Place order via API
            response = self.client.place_order(
                validated['symbol'],
                validated['side'],
                validated['order_type'],
                validated['quantity'],
                validated['price'],
            )

            # Log order details to the dedicated order log
            self._log_order_response(response, validated)

            # Store in local history
            self.order_history.append({
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'request': validated,
                'response': response,
            })

            return response

        except ValidationError:
            # Re-raise validation errors as-is
            raise

        except Exception as exc:
            logger.error("Order placement failed: %s", exc)
            order_logger.error("Order placement failed: %s", exc)
            raise OrderPlacementError(f"Failed to place order: {exc}") from exc

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _log_order_response(self, response: dict, request_params: dict) -> None:
        """Log detailed order response information to the order logger."""
        order_summary = {
            'orderId': response.get('orderId'),
            'symbol': response.get('symbol'),
            'side': response.get('side'),
            'type': response.get('type'),
            'status': response.get('status'),
            'quantity': response.get('origQty'),
            'executed_quantity': response.get('executedQty'),
            'average_price': response.get('avgPrice'),
            'price': response.get('price'),
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

        order_logger.info("ORDER PLACED | Summary: %s", order_summary)
        order_logger.debug("Full API Response: %s", response)

    @staticmethod
    def get_order_details(response: dict) -> dict:
        """
        Extract and format key details from an order response.

        Args:
            response: Raw order response from Binance API.

        Returns:
            dict with human-friendly field names.
        """
        return {
            'order_id': response.get('orderId'),
            'symbol': response.get('symbol'),
            'side': response.get('side'),
            'type': response.get('type'),
            'status': response.get('status'),
            'quantity': response.get('origQty'),
            'executed_quantity': response.get('executedQty', '0'),
            'average_price': response.get('avgPrice', 'N/A'),
            'price': response.get('price', 'N/A'),
            'client_order_id': response.get('clientOrderId'),
            'time_in_force': response.get('timeInForce', 'N/A'),
            'update_time': response.get('updateTime'),
        }

    def get_order_history(self) -> list[dict]:
        """Return a copy of the in-memory order history."""
        return list(self.order_history)
