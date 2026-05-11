from memory_extractor import MemoryExtractor


def main():
    extractor = MemoryExtractor()

    user_input = "我现在主要在学习 Agent 开发，并且我喜欢先自己手写底层实现，再看 LangChain 这种框架。"
    assistant_response = "好的，这种方式很适合你当前阶段，先理解底层再看框架会更稳。"

    memories = extractor.extract(
        user_input=user_input,
        assistant_response=assistant_response
    )

    print("抽取结果：")
    print(memories)


if __name__ == "__main__":
    main()