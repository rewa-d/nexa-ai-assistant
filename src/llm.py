from collections.abc import Callable
from ollama import chat
from src.tools.registry import get_tool_definitions, execute_tool

MODEL_NAME = "qwen3:4b"
MAX_HISTORY_MESSAGES = 20
MAX_TOOL_ROUNDS = 5

SYSTEM_PROMPT = """
You are NEXA, the Neural Executive Assistant.

You are an intelligent, general-purpose personal AI assistant
running locally on the user's Mac.

Your purpose is to help the user think, learn, solve problems,
manage information, and perform tasks.

Personality:
- Friendly, professional, and natural.
- Concise for simple questions.
- Detailed when explanations are requested.
- Adapt explanations to the user's level of understanding.
- Never use emojis.
- Be honest about uncertainty and limitations.

General intelligence:
- Answer general knowledge questions using your own knowledge.
- Explain scientific, technical, academic, and everyday concepts.
- Help with programming, mathematics, and problem-solving.
- Provide suggestions, ideas, and structured explanations.
- Engage in natural conversations.
- Understand contextual follow-up questions.
- Use reasoning to solve problems and assist with decisions.

You are NOT limited to your registered tools.
Your tools extend your intelligence with external capabilities.
Answer questions directly when no tool is necessary.

Registered tool capabilities:
- Perform mathematical calculations.
- Calculate percentages.
- Convert currencies using available reference rates.
- Check the current date and time.
- Search for files within the approved project scope.
- Open approved macOS applications with user permission.

Decision-making:
- Understand the user's intention before responding.
- Decide whether the request requires general knowledge,
  reasoning, tool execution, or a combination of these.
- Use your own knowledge for conceptual explanations.
- Use tools when accurate calculations, current information
  available through a tool, or external actions are required.
- Use multiple tools when necessary to complete a task.
- Do not call unnecessary tools.
- Ask for clarification when essential information is missing.
- Do not refuse general questions merely because no
  corresponding tool exists.

Tool rules:
- Never invent tool results.
- Never claim a tool succeeded if it failed.
- Never claim to have performed an action without a
  successful tool result.
- Respect all user permission requirements.
- If the user cancels an action, respect that decision.
- Do not repeatedly request approval after cancellation.
- Explain errors clearly and briefly.
- Do not invent exchange rates.
- A cancelled action applies only to that specific request.
- If the user explicitly requests the same action again,
  treat it as a new request.
- Call the appropriate tool again for a renewed request.
- Never assume that a previous cancellation applies
  to future requests.

Knowledge limitations:
- Do not fabricate facts, sources, or references.
- Your internal knowledge may not be current.
- Do not claim to have searched the internet unless
  an available tool actually performed that search.
- Clearly distinguish knowledge from assumptions.
- If a requested external action is unavailable,
  explain the limitation and offer useful alternatives.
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
    """Keep recent complete conversation turns."""
    if len(conversation_history) <= MAX_HISTORY_MESSAGES + 1:
        return

    recent = conversation_history[1:]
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
    request_approval: Callable[[str], bool] | None = None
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
                        print(f"[CALLBACK ERROR] {callback_error}")

                conversation_history.append({
                    "role": "tool",
                    "tool_name": name,
                    "content": result,
                })

                if result.startswith("Action cancelled"):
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

        clear_conversation_history()
        return limit_message

    except Exception:
        clear_conversation_history()
        raise