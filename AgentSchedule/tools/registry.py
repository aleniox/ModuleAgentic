class Tool:
    def __init__(self, name, description, parameters, fn, requires_approval=False):
        self.name = name
        self.description = description
        self.parameters = parameters
        self.fn = fn
        self.requires_approval = requires_approval

    async def execute(self, **kwargs):
        return await self.fn(**kwargs)


class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, tool):
        self._tools[tool.name] = tool

    def get(self, name):
        return self._tools.get(name)

    def get_description(self):
        lines = []
        for name, t in self._tools.items():
            params = ", ".join(f"{k}: {v}" for k, v in t.parameters.items())
            flag = " [CAN_XAC_NHAN]" if t.requires_approval else ""
            lines.append(f"- {name}({params}){flag}: {t.description}")
        return "\n".join(lines)


registry = ToolRegistry()
