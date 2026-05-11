from agent import Agent


def main():
    agent = Agent()

    print("Agent 已启动。输入 exit 或 quit 退出。")

    while True:
        user_input = input("\n你：")

        if user_input.lower() in ["exit", "quit"]:
            print("已退出。")
            break

        answer = agent.run(user_input)

        print("\n助手：", answer)
        print(f"\n当前 session_id: {agent.session_id}")


if __name__ == "__main__":
    main()