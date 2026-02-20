"""Binance Futures Testnet API client wrapper."""

import hashlib
import hmac
import json
import logging
import os
import time
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from bot.exceptions import APIError, AuthenticationError, NetworkError

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)


class BinanceClient:
    """
    Binance Futures Testnet API client.

    Handles authentication (HMAC-SHA256 signature), HTTP request
    construction, response parsing, and error translation into
    domain-specific exceptions.
    """

    # Default request timeout in seconds
    DEFAULT_TIMEOUT = 15

    def __init__(self):
        """
        Initialise the client.

        Reads BINANCE_API_KEY, BINANCE_API_SECRET, and optionally
        BINANCE_TESTNET_URL from environment variables / .env file.

        Raises:
            AuthenticationError: If API key or secret is missing.
        """
        self.base_url = os.getenv(
            'BINANCE_TESTNET_URL',
            'https://testnet.binancefuture.com',
        )
        self.api_key = os.getenv('BINANCE_API_KEY')
        self.api_secret = os.getenv('BINANCE_API_SECRET')

        if not self.api_key or not self.api_secret:
            raise AuthenticationError(
                "Missing API credentials. "
                "Set BINANCE_API_KEY and BINANCE_API_SECRET in your .env file."
            )

        self.session = requests.Session()
        self.session.headers.update({
            'X-MBX-APIKEY': self.api_key,
        })

        logger.info("Binance client initialised. Base URL: %s", self.base_url)

    # ------------------------------------------------------------------ #
    # Signature
    # ------------------------------------------------------------------ #

    def _generate_signature(self, query_string: str) -> str:
        """Generate HMAC-SHA256 signature for the given query string."""
        return hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()

    # ------------------------------------------------------------------ #
    # Low-level request helpers
    # ------------------------------------------------------------------ #

    def _signed_request(self, method: str, endpoint: str, params: dict | None = None) -> dict:
        """
        Make a signed request to the Binance API.

        Adds a timestamp and HMAC-SHA256 signature to the query string,
        then dispatches with the given HTTP method.

        Args:
            method: HTTP method ('GET' or 'POST').
            endpoint: API endpoint path (e.g. '/fapi/v1/order').
            params: Optional dict of query / body parameters.

        Returns:
            Parsed JSON response dict.

        Raises:
            APIError / AuthenticationError / NetworkError on failure.
        """
        if params is None:
            params = {}

        params['timestamp'] = int(time.time() * 1000)
        # Recvwindow helps with clock-skew tolerance
        params.setdefault('recvWindow', 5000)

        query_string = urlencode(params)
        signature = self._generate_signature(query_string)
        url = f"{self.base_url}{endpoint}?{query_string}&signature={signature}"

        logger.debug("%s request to: %s", method, url)

        try:
            if method == 'GET':
                response = self.session.get(url, timeout=self.DEFAULT_TIMEOUT)
            elif method == 'POST':
                response = self.session.post(url, timeout=self.DEFAULT_TIMEOUT)
            elif method == 'DELETE':
                response = self.session.delete(url, timeout=self.DEFAULT_TIMEOUT)
            else:
                raise APIError(f"Unsupported HTTP method: {method}")

            return self._handle_response(response)

        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise NetworkError(f"Failed to connect to Binance API: {exc}") from exc

        except requests.exceptions.Timeout as exc:
            logger.error("Request timeout: %s", exc)
            raise NetworkError(f"Request timed out: {exc}") from exc

        except requests.exceptions.RequestException as exc:
            logger.error("Request error: %s", exc)
            raise APIError(f"API request failed: {exc}") from exc

    def _handle_response(self, response: requests.Response) -> dict:
        """
        Parse and validate an API response.

        Raises:
            AuthenticationError: On HTTP 401.
            APIError: On any 4xx / 5xx status.
        """
        logger.debug("Response status: %d", response.status_code)

        try:
            data = response.json()
        except json.JSONDecodeError:
            logger.error("Invalid JSON response: %s", response.text[:500])
            raise APIError("Invalid JSON response from API")

        if response.status_code == 401:
            logger.error("Authentication failed: Invalid API credentials")
            raise AuthenticationError("Invalid API credentials")

        if response.status_code >= 400:
            error_msg = data.get('msg', 'Unknown error')
            error_code = data.get('code', response.status_code)
            logger.error("API error %s: %s", error_code, error_msg)
            raise APIError(f"API error {error_code}: {error_msg}")

        logger.debug("Successful response received")
        return data

    # ------------------------------------------------------------------ #
    # Public API methods
    # ------------------------------------------------------------------ #

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        **extra_params,
    ) -> dict:
        """
        Place an order on Binance Futures Testnet.

        Args:
            symbol: Trading pair (e.g. 'BTCUSDT').
            side: 'BUY' or 'SELL'.
            order_type: 'MARKET' or 'LIMIT'.
            quantity: Order quantity.
            price: Order price (required for LIMIT).
            **extra_params: Additional order parameters.

        Returns:
            Order response dict from Binance.
        """
        params: dict = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity,
        }

        if order_type == 'LIMIT':
            params['timeInForce'] = 'GTC'
            if price is not None:
                params['price'] = price

        if order_type in ('STOP', 'STOP_MARKET') and 'stopPrice' not in extra_params:
            if price is not None:
                params['stopPrice'] = price

        params.update(extra_params)

        logger.info(
            "Placing %s %s order: %s × %s",
            order_type, side, symbol, quantity,
        )
        logger.debug("Order parameters: %s", params)

        response = self._signed_request('POST', '/fapi/v1/order', params)

        logger.info("Order placed successfully. ID: %s", response.get('orderId'))
        return response

    def get_account_info(self) -> dict:
        """Fetch account information from Binance Futures Testnet."""
        logger.info("Fetching account information")
        return self._signed_request('GET', '/fapi/v2/account')

    def get_order_status(self, symbol: str, order_id: int) -> dict:
        """
        Get the status of a previously placed order.

        Args:
            symbol: Trading pair.
            order_id: Binance order ID.

        Returns:
            Order status dict.
        """
        params = {
            'symbol': symbol,
            'orderId': order_id,
        }
        logger.info("Fetching order status: %s", order_id)
        return self._signed_request('GET', '/fapi/v1/order', params)

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """
        Cancel an existing order.

        Args:
            symbol: Trading pair.
            order_id: Binance order ID.

        Returns:
            Cancellation response dict.
        """
        params = {
            'symbol': symbol,
            'orderId': order_id,
        }
        logger.info("Cancelling order: %s", order_id)
        return self._signed_request('DELETE', '/fapi/v1/order', params)

    def get_open_orders(self, symbol: str | None = None) -> list:
        """
        Get all open orders, optionally filtered by symbol.

        Args:
            symbol: Optional trading pair filter.

        Returns:
            List of open order dicts.
        """
        params = {}
        if symbol:
            params['symbol'] = symbol
        logger.info("Fetching open orders (symbol=%s)", symbol or 'ALL')
        return self._signed_request('GET', '/fapi/v1/openOrders', params)

    def get_ticker_price(self, symbol: str) -> dict:
        """
        Get current ticker price for a symbol (no auth required).

        Args:
            symbol: Trading pair.

        Returns:
            Ticker data dict.
        """
        url = f"{self.base_url}/fapi/v1/ticker/price?symbol={symbol}"
        logger.debug("Fetching ticker price: %s", symbol)
        try:
            response = self.session.get(url, timeout=self.DEFAULT_TIMEOUT)
            return response.json()
        except Exception as exc:
            logger.error("Failed to fetch ticker price: %s", exc)
            raise APIError(f"Failed to fetch ticker price: {exc}") from exc
