"""Tool registry. Filled in step 2.

Contract for every tool: fn(state: InvestigationState, **args) -> dict  (ToolResult.model_dump()).
"""

TOOLS: list = []
REGISTRY: dict = {}
