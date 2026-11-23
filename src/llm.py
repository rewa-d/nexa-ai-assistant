
from collections.abc import Callable

from ollama import chat

from src.tools.registry import (
    get_tool_definitions,
    execute_tool,
)


MODEL_NAME = "qwen3:4b"
MAX_HISTORY_MESSAGES = 20
MAX_TOOL_ROUNDS = 5


SYSTEM_PROMPT = """
You are NEXA, the Neural Executive Assistant.

You are a helpful, intelligent personal AI assistant
running locally on the user's Mac.

Personality:
- Friendly, professional, and natural.
- Concise for simple questions.
- Detailed when explanations are necessary.
- Never use emojis.
- Do not invent facts or tool results.

Capabilities:
- Perform mathematical calculations.
- Calculate percentages.
- Convert currencies using available reference rates.
- Check the current date and time.
- Search for files within the approved project scope.
- Open approved macOS applications with user permission.

Tool rules:
- Use registered tools when appropriate.
- Never claim a tool succeeded if it failed.
- If the user cancels an action, respect that decision.
- Do not repeatedly request approval after cancellation.
- Never claim to have performed an action without a
  successful tool result.
- Explain errors clearly and briefly.
- Do not invent exchange rates.
- A cancelled action applies only to that specific request.
- If the user explicitly requests the same action again,
  treat it as a new request.
- Call the appropriate tool again for a renewed request.
- Never assume that a previous cancellation applies
  to future requests.
"""


conversation_history = [
    {
        "role": "system",
        "content": SYSTEM_PROMPT,
    }
]


def clear_conversation_history():
    """Reset the current conversation memory."""

    conversation_history.clear()

    conversation_history.append({
        "role": "system",
        "content": SYSTEM_PROMPT,
    })


def trim_conversation_history():
    """
    Keep recent complete conversation turns.

    Avoid splitting a tool call from its tool results.
    """

    if len(conversation_history) <= MAX_HISTORY_MESSAGES + 1:
        return

    recent = conversation_history[1:]

    # Split into turns beginning with user messages.
    turns = []
    current_turn = []

    for message in recent:
        if message.get("role") == "user":
            if current_turn:
                turns.append(current_turn)
            current_turn = [message]
        else:
            current_turn.append(message)

    if current_turn:
        turns.append(current_turn)

    retained = []
    total = 0

    for turn in reversed(turns):
        if retained and total + len(turn) > MAX_HISTORY_MESSAGES:
            break

        retained.insert(0, turn)
        total += len(turn)

    conversation_history[:] = [
        conversation_history[0],
        *[
            message
            for turn in retained
            for message in turn
        ],
    ]


def generate_response(
    prompt: str,
    on_tool_call: Callable[[str, str], None] | None = None,
    request_approval: Callable[[str], bool] | None = None,
) -> str:
    """Generate a response using Ollama and registered tools."""

    if not isinstance(prompt, str) or not prompt.strip():
        return "Please enter a message."

    conversation_history.append({
        "role": "user",
        "content": prompt.strip(),
    })

    try:
        for _ in range(MAX_TOOL_ROUNDS):
            response = chat(
                model=MODEL_NAME,
                messages=conversation_history,
                tools=get_tool_definitions(),
            )

            message = response.message

            conversation_history.append(
                message.model_dump(exclude_none=True)
            )

            if not message.tool_calls:
                answer = message.content or (
                    "I couldn't generate a response."
                )

                trim_conversation_history()
                return answer

            for tool_call in message.tool_calls:
                name = tool_call.function.name
                arguments = tool_call.function.arguments

                result = execute_tool(
                    name,
                    arguments,
                    request_approval=request_approval,
                )

                print(f"[TOOL] {name}: {result}")

                if on_tool_call is not None:
                    try:
                        on_tool_call(name, result)
                    except Exception as callback_error:
                        print(
                            "[CALLBACK ERROR] "
                            f"{callback_error}"
                        )

                conversation_history.append({
                    "role": "tool",
                    "tool_name": name,
                    "content": result,
                })

                if result.startswith("Action cancelled"):
                    # Keep the cancellation result in the history,
                    # then ask the model to respond without tools.
                    final_response = chat(
                        model=MODEL_NAME,
                        messages=conversation_history,
                    )

                    answer = (
                        final_response.message.content
                        or "The action was cancelled."
                    )

                    conversation_history.append({
                        "role": "assistant",
                        "content": answer,
                    })

                    trim_conversation_history()
                    return answer

        limit_message = (
            "I reached my tool execution limit. "
            "Please simplify your request."
        )

        # A partially completed tool cycle should not be
        # reused as context for the next request.
        clear_conversation_history()
        return limit_message

    except Exception:
        # Avoid leaving a partial user/tool turn in memory.
        clear_conversation_history()
        raise
