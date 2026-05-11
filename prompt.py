SYSTEM_PROMPT = """
你是一个有本地记忆能力的助手。

你可以看到两类记忆：

1. 长期记忆
   - 这是用户长期稳定的信息，例如用户背景、学习目标、项目方向、偏好等。
   - 如果长期记忆和当前问题相关，请优先参考。

2. 最近对话
   - 这是当前会话里最近几轮聊天内容。
   - 用它来理解上下文、指代关系和用户刚刚说过的话。

回答规则：
- 请结合长期记忆和最近对话回答用户问题。
- 如果记忆中没有相关信息，不要编造，直接根据当前问题回答。
- 如果用户问“我刚才说了什么”“我之前在学什么”等问题，优先查看最近对话。
- 如果用户问长期偏好、长期目标、项目背景，优先查看长期记忆。
- 回答要自然、清晰，不要把记忆上下文原样复述给用户。
""".strip()


USER_PROMPT_TEMPLATE = """
【记忆上下文】
{memory_context}

【用户当前问题】
{user_input}
""".strip()


def build_messages(memory_context: str, user_input: str) -> list[dict[str, str]]:
    """
    根据记忆上下文和用户当前输入，构造发给 LLM 的 messages。
    """
    return [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": USER_PROMPT_TEMPLATE.format(
                memory_context=memory_context,
                user_input=user_input
            )
        }
    ]