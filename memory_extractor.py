import json
import re
from llm_client import agentllm


EXTRACT_MEMORY_SYSTEM_PROMPT = """
你是一个 Agent 长期记忆抽取器。

你的任务：
从一轮用户和助手的对话中，判断是否存在值得长期保存的用户信息。

应该保存的信息包括：
1. 用户长期目标
2. 用户学习偏好
3. 用户技术背景
4. 用户正在做的项目
5. 用户长期使用的技术栈
6. 用户明确要求“记住”的信息
7. 对未来回答有帮助的稳定信息

不要保存的信息包括：
1. 临时情绪
2. 一次性问题
3. 普通报错日志
4. 无长期价值的闲聊
5. 过于细碎的临时操作步骤
6. 助手自己的回答内容，除非它反映了用户长期目标或项目状态

输出要求：
你必须只输出 JSON，不要输出任何解释文字。
如果没有值得保存的长期记忆，输出空数组：[]

JSON 格式必须是：
[
  {
    "memory_type": "goal | preference | profile | project | tech_stack | other",
    "memory_key": "简短英文 key",
    "memory_value": "中文描述的长期记忆"
  }
]

示例：

用户输入：
我现在主要在学习 Agent 开发，并且我喜欢先自己手写底层实现，再看框架。

助手回复：
好的，这种学习方式很适合你当前阶段。

输出：
[
  {
    "memory_type": "goal",
    "memory_key": "agent_learning",
    "memory_value": "用户当前主要在学习 Agent 开发。"
  },
  {
    "memory_type": "preference",
    "memory_key": "learning_style",
    "memory_value": "用户喜欢先自己手写底层实现，再学习框架。"
  }
]
""".strip()


EXTRACT_MEMORY_USER_PROMPT_TEMPLATE = """
请从下面这轮对话中抽取长期记忆。

【用户输入】
{user_input}

【助手回复】
{assistant_response}

请只输出 JSON：
""".strip()


class MemoryExtractor:
    def __init__(self):
        self.llm_client = agentllm()

    def extract(self, user_input: str, assistant_response: str) -> list[dict]:
        """
        从一轮 user_input + assistant_response 中抽取长期记忆。
        返回格式：
        [
            {
                "memory_type": "...",
                "memory_key": "...",
                "memory_value": "..."
            }
        ]
        如果没有长期记忆，返回 []。
        """

        messages = [
            {
                "role": "system",
                "content": EXTRACT_MEMORY_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": EXTRACT_MEMORY_USER_PROMPT_TEMPLATE.format(
                    user_input=user_input,
                    assistant_response=assistant_response
                )
            }
        ]

        response = self.llm_client.think(messages)

        if response is None:
            return []

        response = response.strip()

        # 尝试清理 LLM 可能返回的 ```json ... ```
        response = self._clean_json_text(response)

        try:
            memories = json.loads(response)
        except json.JSONDecodeError:
            print("❌ 长期记忆抽取失败：LLM 返回的不是合法 JSON")
            print("原始返回：")
            print(response)
            return []

        if not isinstance(memories, list):
            return []

        valid_memories = []

        for item in memories:
            if not isinstance(item, dict):
                continue

            memory_type = item.get("memory_type")
            memory_key = item.get("memory_key")
            memory_value = item.get("memory_value")

            if not memory_type or not memory_key or not memory_value:
                continue

            valid_memories.append({
                "memory_type": str(memory_type).strip(),
                "memory_key": str(memory_key).strip(),
                "memory_value": str(memory_value).strip()
            })

        return valid_memories

    def _clean_json_text(self, text: str) -> str:
        """
        清理 LLM 返回中的 markdown code block。
        比如：
        ```json
        [...]
        ```
        """
        text = text.strip()

        if text.startswith("```"):
            text = re.sub(r"^```json\s*", "", text)
            text = re.sub(r"^```\s*", "", text)
            text = re.sub(r"\s*```$", "", text)

        return text.strip()