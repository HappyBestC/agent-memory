from llm_client import agentllm
from memory_mysql import MemoryV2
from memory_extractor import MemoryExtractor
from react_prompt import REACT_PROMPT_TEMPLATE
from parser import parser_output, parser_action
from tool_executor import ToolExecutor
from tools import search, get_weather


class ReActAgent:
    def __init__(self, max_steps: int = 5):
        # 1. 初始化 LLM
        self.llm_client = agentllm()

        # 2. 初始化记忆系统
        self.memory = MemoryV2()

        # 3. 初始化长期记忆抽取器
        self.memory_extractor = MemoryExtractor()

        # 4. 初始化工具执行器
        self.tool_executor = ToolExecutor()

        # 5. 注册工具
        self._register_tools()

        # 6. 最大推理步数
        self.max_steps = max_steps

        # 7. 当前 session id
        self.session_id = None

    def _register_tools(self):
        """
        注册 ReAct Agent 可以使用的工具。
        """

        self.tool_executor.register_tool(
            name="Search",
            description=(
                "Search[query]：网页搜索工具。"
                "用于查询现实世界事实、新闻、百科信息等，但不要用于当前天气。"
            ),
            func=search
        )

        self.tool_executor.register_tool(
            name="Weather",
            description=(
                "Weather[city]：天气查询工具。"
                "用于查询某个城市的当前天气。"
            ),
            func=get_weather
        )

    def run(self, question: str) -> str:
        """
        执行一次 ReAct Agent 对话。

        流程：
        1. 创建 session
        2. 读取记忆
        3. 构造 ReAct prompt
        4. LLM 输出 Thought / Action
        5. 解析 Action
        6. 如果 Finish，保存对话并返回
        7. 如果是工具调用，执行工具并把 Observation 放入 history
        8. 循环直到 Finish 或达到最大步数
        """

        # 第一次运行时创建新 session
        if self.session_id is None:
            self.session_id = self.memory.create_session()

        # 本轮 ReAct 临时历史，不等于数据库长期历史
        react_history = []

        final_answer = None

        for step in range(1, self.max_steps + 1):
            print(f"\n========== ReAct Step {step} ==========")

            # 1. 读取数据库中的记忆上下文
            memory_context = self.memory.get_context_for_llm(
                session_id=self.session_id,
                limit=10
            )

            # 2. 获取工具描述
            tools_desc = self.tool_executor.get_available_tools()

            # 3. 拼接 ReAct history
            history_text = "\n".join(react_history) if react_history else "暂无。"

            # 4. 构造 prompt
            prompt = REACT_PROMPT_TEMPLATE.format(
                tools=tools_desc,
                memory_context=memory_context,
                question=question,
                history=history_text
            )

            messages = [
                {
                    "role": "user",
                    "content": prompt
                }
            ]

            # 5. 调用 LLM
            llm_output = self.llm_client.think(messages)

            if llm_output is None:
                final_answer = "模型调用出错，无返回值。"
                break

            print("\n--- LLM Output ---")
            print(llm_output)

            # 6. 解析 Thought / Action
            thought, action = parser_output(llm_output)

            print("\n--- Parsed ---")
            print("Thought:", thought)
            print("Action:", action)

            if not action:
                final_answer = "模型输出格式错误：没有解析到 Action。"
                break

            # 7. 解析 tool_name / tool_input
            tool_name, tool_input = parser_action(action)

            print("Tool Name:", tool_name)
            print("Tool Input:", tool_input)

            if not tool_name:
                final_answer = "模型输出格式错误：Action 格式不正确。"
                break

            # 8. 如果是 Finish，得到最终答案
            if tool_name == "Finish":
                final_answer = tool_input
                break

            # 9. 执行工具
            observation = self.tool_executor.run_tool(
                name=tool_name,
                tool_input=tool_input
            )

            print("\n--- Observation ---")
            print(observation)

            # 10. 把本轮 Thought / Action / Observation 写入临时 history
            react_history.append(f"Thought: {thought}")
            react_history.append(f"Action: {action}")
            react_history.append(f"Observation: {observation}")

        # 如果超过最大步数仍没有 Finish
        if final_answer is None:
            final_answer = "已达到最大推理步数，但没有得到最终答案。"

        # 11. 保存 user 消息
        user_message_id = self.memory.add_message(
            session_id=self.session_id,
            role="user",
            content=question
        )

        # 12. 保存 assistant 最终回答
        self.memory.add_message(
            session_id=self.session_id,
            role="assistant",
            content=final_answer
        )

        # 13. 抽取长期记忆
        extracted_memories = self.memory_extractor.extract(
            user_input=question,
            assistant_response=final_answer
        )

        # 14. 写入长期记忆
        for memory_item in extracted_memories:
            self.memory.upsert_long_term_memory(
                memory_type=memory_item["memory_type"],
                memory_key=memory_item["memory_key"],
                memory_value=memory_item["memory_value"],
                source_message_id=user_message_id
            )

        return final_answer