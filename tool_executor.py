from typing import Dict, Any, Callable


class ToolExecutor:
    """
    工具执行器，负责管理和执行工具。
    """

    def __init__(self):
        self.tools: Dict[str, Dict[str, Any]] = {}

    def register_tool(self, name: str, description: str, func: Callable):
        """
        向工具箱中注册一个新工具。
        """
        if name in self.tools:
            print(f"警告：工具 '{name}' 已存在，将被覆盖。")

        self.tools[name] = {
            "description": description,
            "func": func
        }

        print(f"工具 '{name}' 已注册。")

    def get_tool(self, name: str) -> Callable | None:
        """
        根据名称获取一个工具的执行函数。
        """
        return self.tools.get(name, {}).get("func")

    def get_available_tools(self) -> str:
        """
        获取所有可用工具的格式化描述字符串。
        这段文本会被塞进 ReAct Prompt。
        """
        if not self.tools:
            return "暂无可用工具。"

        return "\n".join([
            f"- {name}: {info['description']}"
            for name, info in self.tools.items()
        ])

    def run_tool(self, name: str, tool_input: str) -> str:
        """
        执行指定工具，并返回 Observation 字符串。
        """

        tool_func = self.get_tool(name)

        if tool_func is None:
            return f"工具调用失败：未找到工具 '{name}'。"

        try:
            result = tool_func(tool_input)
            return str(result)

        except Exception as e:
            return f"工具 '{name}' 执行出错：{e}"