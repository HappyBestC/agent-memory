import os
import requests
from dotenv import load_dotenv
from serpapi import SerpApiClient

load_dotenv()


def search(query: str) -> str:
    """
    基于 SerpApi 的网页搜索工具。

    输入：
        query: 搜索关键词

    输出：
        搜索结果文本，作为 Observation 返回给 Agent。
    """

    print(f"🔍 正在执行 [SerpApi] 网页搜索: {query}")

    try:
        api_key = os.getenv("SERPAPI_API_KEY")

        if not api_key:
            return "错误：SERPAPI_API_KEY 未在 .env 文件中配置。"

        params = {
            "engine": "google",
            "q": query,
            "api_key": api_key,
            "gl": "cn",
            "hl": "zh-cn",
        }

        client = SerpApiClient(params)
        results = client.get_dict()

        if "answer_box_list" in results:
            return "\n".join(results["answer_box_list"])

        if "answer_box" in results and "answer" in results["answer_box"]:
            return results["answer_box"]["answer"]

        if "knowledge_graph" in results and "description" in results["knowledge_graph"]:
            return results["knowledge_graph"]["description"]

        if "organic_results" in results and results["organic_results"]:
            snippets = []

            for i, res in enumerate(results["organic_results"][:3]):
                title = res.get("title", "")
                snippet = res.get("snippet", "")
                link = res.get("link", "")

                snippets.append(
                    f"[{i + 1}] {title}\n{snippet}\n{link}"
                )

            return "\n\n".join(snippets)

        return f"没有找到关于「{query}」的信息。"

    except Exception as e:
        return f"搜索时发生错误：{e}"


def get_weather(city: str) -> str:
    """
    通过 wttr.in 查询城市当前天气。

    输入：
        city: 城市名，例如 Beijing、Shanghai、深圳

    输出：
        天气描述文本，作为 Observation 返回给 Agent。
    """

    print(f"🌤 正在查询天气: {city}")

    url = f"https://wttr.in/{city}?format=j1"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()

        current_condition = data["current_condition"][0]
        weather_desc = current_condition["weatherDesc"][0]["value"]
        temp_c = current_condition["temp_C"]
        feels_like_c = current_condition.get("FeelsLikeC", "")
        humidity = current_condition.get("humidity", "")
        wind_kmph = current_condition.get("windspeedKmph", "")

        return (
            f"{city}当前天气：{weather_desc}，"
            f"气温 {temp_c}℃，"
            f"体感温度 {feels_like_c}℃，"
            f"湿度 {humidity}%，"
            f"风速 {wind_kmph} km/h。"
        )

    except requests.exceptions.RequestException as e:
        return f"错误：查询天气时遇到网络问题 - {e}"

    except (KeyError, IndexError, ValueError) as e:
        return f"错误：解析天气数据失败，可能是城市名称无效 - {e}"