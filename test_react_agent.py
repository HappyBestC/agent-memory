from react_agent import ReActAgent


def main():
    agent = ReActAgent(max_steps=5)

    print("ReAct Agent 已启动。输入 exit 或 quit 退出。")

    while True:
        question = input("\n你：")

        if question.lower() in ["exit", "quit"]:
            print("已退出。")
            break

        answer = agent.run(question)

        print("\n========== 最终回答 ==========")
        print(answer)
        print(f"\n当前 session_id: {agent.session_id}")


if __name__ == "__main__":
    main()