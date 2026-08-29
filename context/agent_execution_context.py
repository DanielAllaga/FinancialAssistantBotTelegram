from dataclasses import dataclass
from typing import Optional


@dataclass
class AgentExecutionContext:
    """
    Request-scoped context shared across the agent execution pipeline.

    Each Telegram request receives its own instance.
    This prevents execution metadata from leaking between concurrent requests.
    """

    selected_agent: Optional[str] = None