#!/usr/bin/env python3
"""
Binance Futures Trading Bot - CLI Entry Point.

Provides commands:
  place-order   Place a single market or limit order.
  interactive   Interactive session for placing multiple orders.
  info          Display account information.
  status        Check an existing order's status.
  cancel        Cancel an open order.
  version       Show version information.
"""

import sys
import click
import logging
from tabulate import tabulate

from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.exceptions import TradingBotException, ValidationError

# ------------------------------------------------------------------ #
# Logging bootstrap
# ------------------------------------------------------------------ #
root_logger, order_logger = setup_logging()

root_logger.info("=" * 60)
root_logger.info("Trading Bot CLI Started")
root_logger.info("=" * 60)


# ------------------------------------------------------------------ #
# CLI group
# ------------------------------------------------------------------ #
@click.group()
def cli():
    """Binance Futures Trading Bot CLI - place orders on testnet."""
    pass


# ------------------------------------------------------------------ #
# place-order
# ------------------------------------------------------------------ #
@cli.command('place-order')
@click.option('--symbol', prompt='Trading pair (e.g., BTCUSDT)', help='Symbol to trade')
@click.option(
    '--side',
    prompt='Side (BUY/SELL)',
    type=click.Choice(['BUY', 'SELL'], case_sensitive=False),
)
@click.option(
    '--order-type',
    prompt='Order type (MARKET/LIMIT)',
    type=click.Choice(['MARKET', 'LIMIT'], case_sensitive=False),
)
@click.option('--quantity', prompt='Quantity', help='Order quantity')
@click.option('--price', default=None, help='Price (required for LIMIT orders)')
def place_order(symbol, side, order_type, quantity, price):
    """Place a market or limit order on Binance Futures Testnet."""

    try:
        # If LIMIT order and no price given, prompt for it
        if order_type.upper() == 'LIMIT' and price is None:
            price = click.prompt('Price (required for LIMIT)')

        click.echo("\n" + "=" * 60)
        click.echo("  ORDER REQUEST SUMMARY")
        click.echo("=" * 60)

        request_data = [
            ['Symbol', symbol.upper()],
            ['Side', side.upper()],
            ['Order Type', order_type.upper()],
            ['Quantity', quantity],
            ['Price', price if price else 'Market Price'],
        ]
        click.echo(tabulate(request_data, headers=['Parameter', 'Value'], tablefmt='grid'))

        # Confirm before placing
        if not click.confirm('\nProceed with order placement?'):
            click.echo("Order cancelled.")
            root_logger.info("Order cancelled by user")
            return

        # Place order
        manager = OrderManager()
        response = manager.place_order(symbol, side, order_type, quantity, price)

        # Display response
        _display_order_response(manager, response)

    except ValidationError as exc:
        click.secho(f"\n[X] Validation Error: {exc}", fg='red', bold=True)
        root_logger.error("Validation error: %s", exc)
        sys.exit(1)

    except TradingBotException as exc:
        click.secho(f"\n[X] Error: {exc}", fg='red', bold=True)
        root_logger.error("Trading bot error: %s", exc)
        sys.exit(1)

    except Exception as exc:
        click.secho(f"\n[X] Unexpected error: {exc}", fg='red', bold=True)
        root_logger.error("Unexpected error: %s", exc)
        sys.exit(1)


# ------------------------------------------------------------------ #
# interactive
# ------------------------------------------------------------------ #
@cli.command()
def interactive():
    """Interactive mode for placing orders."""

    click.echo("\n" + "=" * 60)
    click.echo("  BINANCE FUTURES TRADING BOT - INTERACTIVE MODE")
    click.echo("=" * 60 + "\n")

    try:
        manager = OrderManager()

        while True:
            click.echo("\nOptions:")
            click.echo("  1. Place Market Order")
            click.echo("  2. Place Limit Order")
            click.echo("  3. View Account Info")
            click.echo("  4. Check Order Status")
            click.echo("  5. View Order History (session)")
            click.echo("  6. Exit")

            choice = click.prompt(
                "Select option",
                type=click.Choice(['1', '2', '3', '4', '5', '6']),
            )

            if choice == '6':
                click.echo("\nGoodbye!")
                break

            if choice == '3':
                _show_account_info(manager)
                continue

            if choice == '4':
                _check_order_status_interactive(manager)
                continue

            if choice == '5':
                _show_session_history(manager)
                continue

            # --- Place an order ---
            symbol = click.prompt("Symbol (e.g., BTCUSDT)").strip().upper()
            side = click.prompt(
                "Side",
                type=click.Choice(['BUY', 'SELL'], case_sensitive=False),
            ).upper()
            quantity = click.prompt("Quantity")

            order_type = 'MARKET' if choice == '1' else 'LIMIT'
            price = None

            if order_type == 'LIMIT':
                price = click.prompt("Price")

            try:
                response = manager.place_order(symbol, side, order_type, quantity, price)
                _display_order_response(manager, response)
            except TradingBotException as exc:
                click.secho(f"\n[X] Error: {exc}", fg='red', bold=True)
            except Exception as exc:
                click.secho(f"\n[X] Unexpected error: {exc}", fg='red', bold=True)

    except KeyboardInterrupt:
        click.echo("\n\nExiting...")
        root_logger.info("User interrupted interactive mode")

    except Exception as exc:
        click.secho(f"\nError: {exc}", fg='red', bold=True)
        root_logger.error("Interactive mode error: %s", exc)


# ------------------------------------------------------------------ #
# info
# ------------------------------------------------------------------ #
@cli.command()
def info():
    """Display account information."""
    try:
        click.echo("\nFetching account information...")
        manager = OrderManager()
        _show_account_info(manager)
    except Exception as exc:
        click.secho(f"Error: {exc}", fg='red', bold=True)
        root_logger.error("Failed to fetch account info: %s", exc)


# ------------------------------------------------------------------ #
# status
# ------------------------------------------------------------------ #
@cli.command()
@click.option('--symbol', prompt='Symbol', help='Trading pair')
@click.option('--order-id', prompt='Order ID', type=int, help='Binance order ID')
def status(symbol, order_id):
    """Check the status of an existing order."""
    try:
        manager = OrderManager()
        result = manager.client.get_order_status(symbol.upper(), order_id)
        details = manager.get_order_details(result)
        _print_order_table(details)
    except Exception as exc:
        click.secho(f"\n[X] Error: {exc}", fg='red', bold=True)


# ------------------------------------------------------------------ #
# cancel
# ------------------------------------------------------------------ #
@cli.command()
@click.option('--symbol', prompt='Symbol', help='Trading pair')
@click.option('--order-id', prompt='Order ID', type=int, help='Binance order ID')
def cancel(symbol, order_id):
    """Cancel an open order."""
    try:
        manager = OrderManager()
        result = manager.client.cancel_order(symbol.upper(), order_id)
        click.secho(f"\n[OK] Order {order_id} cancelled.", fg='green', bold=True)
        root_logger.info("Order cancelled: %s", order_id)
        details = manager.get_order_details(result)
        _print_order_table(details)
    except Exception as exc:
        click.secho(f"\n[X] Error: {exc}", fg='red', bold=True)


# ------------------------------------------------------------------ #
# version
# ------------------------------------------------------------------ #
@cli.command()
def version():
    """Show version information."""
    click.echo("Trading Bot v1.0.0")
    click.echo("Binance Futures Testnet")


# ------------------------------------------------------------------ #
# Helper display functions
# ------------------------------------------------------------------ #

def _display_order_response(manager: OrderManager, response: dict):
    """Pretty-print an order response to the console."""
    click.echo("\n" + "=" * 60)
    click.echo("  ORDER RESPONSE")
    click.echo("=" * 60)

    details = manager.get_order_details(response)
    _print_order_table(details)

    click.echo("\n" + "=" * 60)
    click.secho("  [OK] Order placed successfully!", fg='green', bold=True)
    click.echo(f"  Order ID: {details['order_id']}")
    click.echo("=" * 60 + "\n")

    root_logger.info("Order placed successfully: %s", details['order_id'])


def _print_order_table(details: dict):
    """Render order details into a formatted table."""
    response_data = [
        ['Order ID', details.get('order_id')],
        ['Status', details.get('status')],
        ['Symbol', details.get('symbol')],
        ['Side', details.get('side')],
        ['Type', details.get('type')],
        ['Quantity', details.get('quantity')],
        ['Executed Qty', details.get('executed_quantity')],
        ['Average Price', details.get('average_price')],
        ['Price', details.get('price')],
        ['Time In Force', details.get('time_in_force')],
    ]
    click.echo(tabulate(response_data, headers=['Field', 'Value'], tablefmt='grid'))


def _show_account_info(manager: OrderManager):
    """Fetch and display account information."""
    account_info = manager.client.get_account_info()

    click.echo("\n" + "=" * 60)
    click.echo("  ACCOUNT INFORMATION")
    click.echo("=" * 60)

    account_data = [
        ['Can Trade', account_info.get('canTrade', False)],
        ['Can Deposit', account_info.get('canDeposit', False)],
        ['Can Withdraw', account_info.get('canWithdraw', False)],
        ['Total Wallet Balance', account_info.get('totalWalletBalance', 'N/A')],
        ['Total Unrealised PnL', account_info.get('totalUnrealizedProfit', 'N/A')],
        ['Available Balance', account_info.get('availableBalance', 'N/A')],
    ]
    click.echo(tabulate(account_data, headers=['Property', 'Value'], tablefmt='grid'))
    root_logger.info("Account info retrieved successfully")


def _check_order_status_interactive(manager: OrderManager):
    """Prompt for order details and display status."""
    symbol = click.prompt("Symbol").strip().upper()
    order_id = click.prompt("Order ID", type=int)
    try:
        result = manager.client.get_order_status(symbol, order_id)
        details = manager.get_order_details(result)
        _print_order_table(details)
    except Exception as exc:
        click.secho(f"\n[X] Error: {exc}", fg='red', bold=True)


def _show_session_history(manager: OrderManager):
    """Display session order history."""
    history = manager.get_order_history()
    if not history:
        click.echo("\nNo orders placed this session.")
        return

    click.echo("\n" + "=" * 60)
    click.echo(f"  SESSION ORDER HISTORY ({len(history)} orders)")
    click.echo("=" * 60)

    rows = []
    for entry in history:
        resp = entry.get('response', {})
        rows.append([
            resp.get('orderId'),
            resp.get('symbol'),
            resp.get('side'),
            resp.get('type'),
            resp.get('status'),
            resp.get('origQty'),
            entry.get('timestamp', ''),
        ])

    click.echo(tabulate(
        rows,
        headers=['Order ID', 'Symbol', 'Side', 'Type', 'Status', 'Qty', 'Time'],
        tablefmt='grid',
    ))


# ------------------------------------------------------------------ #
# Entry point
# ------------------------------------------------------------------ #
if __name__ == '__main__':
    try:
        cli()
    except Exception as exc:
        root_logger.error("Critical error: %s", exc)
        click.secho(f"Critical error: {exc}", fg='red', bold=True)
        sys.exit(1)
