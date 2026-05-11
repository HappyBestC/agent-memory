import os
from openai import OpenAI
from dotenv import load_dotenv
from typing import List, Dict
# from Prompt import INFO_AGENT_PROMPT
# from Parser import parser_output, parser_action

# 加载 .env 文件中的环境变量
load_dotenv()


class agentllm:

    def __init__(self,model:str = None,api_key:str = None ,base_url:str = None,timeout:int = None):
        """
        创建llm客户端
        1.导入配置
        2.检验参数是否合法
        3.根据配置创建llm
        """
        self.model = model or os.getenv("LLM_MODEL_ID")
        self.api_key = api_key or os.getenv("LLM_API_KEY")
        self.base_url = base_url or os.getenv("LLM_BASE_URL")
        self.timeout = timeout or int(os.getenv("LLM_TIMEOUT",60)) #根据参数赋值，参数为空根据系统变量，要是都没有，默认60
        if not all([self.model,self.api_key,self.base_url]):
            raise ValueError("请检查配置文件，模型ID、API密钥和服务地址必须被提供或在.env文件中定义")
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=self.timeout) #创建llm客户端

    def think(self,messages:List[dict[str,str]],temperature:float = 0) -> str:
        """
        思考函数
        接收参数（用户提问的问题）
        返回llm的回答
        """
        print(f" 正在调用 {self.model} 模型...") #告知正在使用的模型
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages = messages,
                temperature = temperature,
                stream = True
            )
            print("----------模型响应成功----------")
            collected_content = []
            for chunk in response:
                content = chunk.choices[0].delta.content or ""
                print(content,end="",flush=True) #实时的连续输出content的内容，不用换行
                collected_content.append(content) #把这个块的内容拼接到总的内容上
            # print()#换行
            return "".join(collected_content)

        except Exception as e:
            print(f"模型在调用api时发生错误:{e}")
            return None



# if __name__ == "__main__":
#     try:
#         llm = agentllm()
#         test_messages = [
#             {"role" : "system" , "content":INFO_AGENT_PROMPT},
#             {"role" : "user", "content":"帮我查询北京邮电大学"}
#         ]
#         print("-------------调用llm-------------")
#         response_text = llm.think(test_messages)
#         print("--------------------------------")
#         thought, action = parser_output(response_text)
#         tool_name, tool_input = parser_action(action)
#         print("thought:", thought)
#         print("action:", action)
#         print("tool_name:", tool_name)
#         print("tool_input:", tool_input)
#         # if response_text:
#         #     print(response_text)
#     except ValueError as e:
#         print(e)