
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime, timezone

import requests


API_URL = "https://open.er-api.com/v6/latest"


def convert_currency(
    amount: float,
    from_currency: str,
    to_currency: str
) -> str:
    """Convert currencies using the latest available exchange rates."""

    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError):
        return "Currency error: Invalid amount."

    if not value.is_finite() or value < 0:
        return "Currency error: Amount must be a non-negative finite number."

    if not isinstance(from_currency, str) or not isinstance(to_currency, str):
        return "Currency error: Currency codes must be text."

    source = from_currency.strip().upper()
    target = to_currency.strip().upper()

    if (
        len(source) != 3
        or len(target) != 3
        or not source.isalpha()
        or not target.isalpha()
    ):
        return "Currency error: Use three-letter currency codes."

    if source == target:
        return f"{value} {source} = {value} {target}. No conversion needed."

    try:
        response = requests.get(
            f"{API_URL}/{source}",
            timeout=10
        )
        response.raise_for_status()

        data = response.json()

        if data.get("result") != "success":
            return "Currency error: Exchange-rate provider rejected the request."

        rates = data.get("rates", {})

        if target not in rates:
            return f"Currency error: Unsupported target currency '{target}'."

        rate = Decimal(str(rates[target]))

        converted = (value * rate).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        timestamp = data.get("time_last_update_unix")

        if timestamp is not None:
            rate_date = datetime.fromtimestamp(
                timestamp,
                tz=timezone.utc
            ).strftime("%d %B %Y")
        else:
            rate_date = "Not provided"

        return (
            f"{value} {source} = {converted} {target}. "
            f"Reference rate: 1 {source} = {rate} {target}. "
            f"Last updated: {rate_date}. "
            "Bank or card rates and fees may differ."
        )

    except (
        requests.RequestException,
        ValueError,
        InvalidOperation,
        OverflowError
    ) as error:
        return f"Currency conversion unavailable: {error}"
