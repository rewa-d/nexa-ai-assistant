
from decimal import Decimal, InvalidOperation


def calculate(a: float, b: float, operation: str) -> str:
    """
    Perform arithmetic and percentage calculations.

    Supported operations:
    - add
    - subtract
    - multiply
    - divide
    - percent
    - percentage_increase
    - percentage_decrease

    For percent:
        a = percentage
        b = total amount

    Example:
        calculate(20, 25941, "percent")
        returns "5188.2"
    """

    try:
        x = Decimal(str(a))
        y = Decimal(str(b))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Both inputs must be valid numbers.")

    operation = operation.strip().lower()

    if operation == "add":
        result = x + y

    elif operation == "subtract":
        result = x - y

    elif operation == "multiply":
        result = x * y

    elif operation == "divide":
        if y == 0:
            raise ValueError("Cannot divide by zero.")
        result = x / y

    elif operation == "percent":
        result = (x / Decimal("100")) * y

    elif operation == "percentage_increase":
        result = x * (Decimal("1") + y / Decimal("100"))

    elif operation == "percentage_decrease":
        result = x * (Decimal("1") - y / Decimal("100"))

    else:
        raise ValueError(
            f"Unsupported operation: {operation}"
        )

    if not result.is_finite():
        raise ValueError("Calculation produced a non-finite result.")

    return format(result.normalize(), "f")
