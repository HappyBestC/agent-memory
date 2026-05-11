from memory_mysql import MemoryV2
from llm_client import agentllm
from prompt import build_messages
from memory_extractor import MemoryExtractor


class Agent:
    def __init__(self):
        # 1. 初始化记忆系统
        self.memory = MemoryV2()

        # 2. 初始化主 LLM 客户端
        self.llm_client = agentllm()

        # 3. 初始化长期记忆抽取器
        self.memory_extractor = MemoryExtractor()

        # 4. 当前会话 id
        # 第一次用户输入时再创建 session
        self.session_id = None

    def run(self, user_input: str) -> str:
        """
        执行一轮对话：

        1. 如果没有 session，就创建 session
        2. 读取记忆上下文
        3. 构造 messages
        4. 调用 LLM
        5. 保存 user 消息
        6. 保存 assistant 消息
        7. 调用长期记忆抽取器
        8. 如果抽取到长期记忆，就写入 long_term_memories
        9. 返回助手回复
        """

        # 1. 第一次对话时创建新会话
        if self.session_id is None:
            self.session_id = self.memory.create_session()

        # 2. 读取当前 session 的记忆上下文
        memory_context = self.memory.get_context_for_llm(
            session_id=self.session_id,
            limit=10
        )

        # 3. 构造发给主 LLM 的 messages
        messages = build_messages(
            memory_context=memory_context,
            user_input=user_input
        )

        # 4. 调用主 LLM，生成回答
        llm_response = self.llm_client.think(messages)

        if llm_response is None:
            return "模型调用出错，无返回值"

        # 5. 保存用户消息
        user_message_id = self.memory.add_message(
            session_id=self.session_id,
            role="user",
            content=user_input
        )

        # 6. 保存助手消息
        self.memory.add_message(
            session_id=self.session_id,
            role="assistant",
            content=llm_response
        )

        # 7. 调用长期记忆抽取器
        extracted_memories = self.memory_extractor.extract(
            user_input=user_input,
            assistant_response=llm_response
        )

        # 8. 如果抽取到了长期记忆，写入 long_term_memories 表
        for memory_item in extracted_memories:
            self.memory.upsert_long_term_memory(
                memory_type=memory_item["memory_type"],
                memory_key=memory_item["memory_key"],
                memory_value=memory_item["memory_value"],
                source_message_id=user_message_id
            )

        # 9. 返回助手回复
        return llm_response