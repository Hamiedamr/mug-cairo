"""Module-level graph export referenced by langgraph.json for `uv run langgraph dev`."""

from mug_cairo_agent.agent.factory import AgentFactory

graph = AgentFactory.create_for_studio()
