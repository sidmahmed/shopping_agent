from typing import TypedDict


class AgentState(TypedDict):
    messages: list
    session_id: str
