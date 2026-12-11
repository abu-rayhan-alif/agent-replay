"""Optional framework adapters.

Core AgentReplay never imports OpenAI, LangChain, or other vendor SDKs. Install
extras such as ``pip install agentreplay[openai]`` and import adapters from this
namespace explicitly.
"""

from __future__ import annotations

from agentreplay.integrations.base import Adapter, AdapterInfo

__all__ = ["Adapter", "AdapterInfo"]

# Vendor adapters are imported explicitly, e.g.:
#   from agentreplay.integrations.openai import instrument_openai
#   from agentreplay.integrations.langchain import AgentReplayCallbackHandler
