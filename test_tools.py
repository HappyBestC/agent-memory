from tool_executor import ToolExecutor
from tools import search, get_weather


def main():
    # 1. 初始化工具执行器
    tool_executor = ToolExecutor()

    # 2. 注册 Search 工具
    tool_executor.register_tool(
        name="Search",
        description=(
            "Search[query]：网页搜索工具。"
            "用于查询现实世界事实、新闻、百科信息等，但不要用于当前天气。"
        ),
        func=search
    )

    # 3. 注册 Weather 工具
    tool_executor.register_tool(
        name="Weather",
        description=(
            "Weather[city]：天气查询工具。"
            "用于查询某个城市的当前天气。"
        ),
        func=get_weather
    )

    # 4. 查看工具列表
    print("\n========== 可用工具 ==========")
    print(tool_executor.get_available_tools())

    # 5. 测试 Weather
    print("\n========== 测试 Weather 工具 ==========")
    weather_result = tool_executor.run_tool(
        name="Weather",
        tool_input="Beijing"
    )
    print(weather_result)

    # 6. 测试 Search
    print("\n========== 测试 Search 工具 ==========")
    search_result = tool_executor.run_tool(
        name="Search",
        tool_input="北京邮电大学"
    )
    print(search_result)


if __name__ == "__main__":
    main()