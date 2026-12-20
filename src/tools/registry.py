from collections.abc import Callable

from src.tools.calculator import calculate
from src.tools.currency_converter import convert_currency
from src.tools.date_time import get_current_datetime
from src.tools.file_search import search_files
from src.tools.app_launcher import open_application
from src.tools.email_tools import (
    search_emails,
    analyze_email_thread
)

AVAILABLE_TOOLS: dict[str, Callable] = {
    "calculate": calculate,
    "get_current_datetime": get_current_datetime,
    "search_files": search_files,
    "open_application": open_application,
    "convert_currency": convert_currency,
    "search_emails": search_emails,
    "analyze_email_thread": analyze_email_thread
}

APPROVAL_REQUIRED = {"open_application"}

EMAIL_TOOLS = {
    "search_emails",
    "analyze_email_thread"
}

def get_tool_definitions() -> list[Callable]:
    """Return the tools available to Ollama."""
    return list(AVAILABLE_TOOLS.values())

def execute_tool(
    name: str,
    arguments: dict,
    request_approval: Callable[[str], bool] | None = None
) -> str:
    """Execute a registered tool with validated arguments."""

    tool = AVAILABLE_TOOLS.get(name)

    if tool is None:
        return f"Tool error: Unknown tool '{name}'."

    if not isinstance(arguments, dict):
        return "Tool error: Arguments must be a dictionary."

    if name in APPROVAL_REQUIRED:
        app_name = str(
            arguments.get("app_name")
            or arguments.get("application_name")
            or arguments.get("name")
            or "the requested application"
        )

        if request_approval is None:
            return (
                "Action cancelled: User approval is required "
                "before launching an application."
            )

        try:
            approved = request_approval(
                f"NEXA wants to open {app_name}.\n\n"
                "Do you want to allow this action?"
            )
        except Exception:
            return (
                "Action cancelled: Approval could not be obtained."
            )

        if approved is not True:
            return "Action cancelled by the user."

    try:
        result = tool(**arguments)
        return str(result)

    except Exception as error:
        if name in EMAIL_TOOLS:
            return (
                f"Tool error in '{name}': "
                f"{type(error).__name__}. "
                "The email operation could not be completed."
            )

        return (
            f"Tool error in '{name}': "
            f"{type(error).__name__}: {error}"
        )