"""Tool-interface ablation harness for a local code-navigation agent.

The model, system prompt, tool names, tool descriptions and decoding settings
are held fixed. Only the *rendering* of tool output (``InterfaceConfig``)
changes between conditions.
"""
from .config import CONDITIONS, InterfaceConfig, RunConfig, get_conditions

__all__ = ["CONDITIONS", "InterfaceConfig", "RunConfig", "get_conditions"]
__version__ = "0.1.0"
