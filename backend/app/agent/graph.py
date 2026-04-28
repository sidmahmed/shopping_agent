from functools import lru_cache

from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver

from backend.app.llm.client import get_llm
from backend.app.agent.tools import ALL_TOOLS
from backend.app.agent.system_prompt import SYSTEM_PROMPT

memory = MemorySaver()


@lru_cache(maxsize=1)
def build_agent():
    return create_agent(
        model=get_llm(),
        tools=ALL_TOOLS,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=memory,
    )
