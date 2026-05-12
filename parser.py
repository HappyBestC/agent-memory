import re


def parser_output(text: str):
    """
    从 LLM 输出中解析 Thought 和 Action。

    期望格式：
    Thought: ...
    Action: ...
    """

    thought_match = re.search(
        r"Thought:\s*(.*?)(?=\nAction:|$)",
        text,
        re.DOTALL
    )

    action_match = re.search(
        r"Action:\s*(.*?)$",
        text,
        re.DOTALL
    )

    thought = thought_match.group(1).strip() if thought_match else None
    action = action_match.group(1).strip() if action_match else None

    return thought, action


def parser_action(action: str):
    """
    从 Action 中解析 tool_name 和 tool_input。

    例如：
    Search[北京邮电大学]
    解析为：
    tool_name = Search
    tool_input = 北京邮电大学
    """

    if not action:
        return None, None

    match = re.match(
        r"(\w+)\[(.*)\]$",
        action,
        re.DOTALL
    )

    tool_name = match.group(1).strip() if match else None
    tool_input = match.group(2).strip() if match else None

    return tool_name, tool_input


def is_finish_action(action: str) -> bool:
    """
    判断 Action 是否是 Finish[...]
    """

    tool_name, tool_input = parser_action(action)

    return tool_name == "Finish"


if __name__ == "__main__":
    text = """
Thought: 用户要查询“北京邮电大学”，这是现实世界信息，应先进行搜索。
Action: Search[北京邮电大学]
"""

    thought, action = parser_output(text)

    print("thought:", thought)
    print("action:", action)

    print("--------------------------")

    tool_name, tool_input = parser_action(action)

    print("tool_name:", tool_name)
    print("tool_input:", tool_input)

    print("--------------------------")

    print("is_finish:", is_finish_action(action))