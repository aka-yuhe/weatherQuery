import json
import os

from openai import OpenAI

from weather import WEATHER_PARAMETERS, get_weather

tool_handlers = {
    "get_weather": get_weather,
}



def main():
    client = OpenAI(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url="https://api.deepseek.com",
        timeout=15.0,
        max_retries=0,
    )
## 第一次请求
    city_system_message = {
        "role": "system",
        "content": (
            "根据用户的问题和对话历史确定要查询的城市。"
            "如果无法确定城市，不要猜测，也不要调用工具。"
            "请用中文询问用户想查询哪个城市，等待用户补充。"
        ),
    }
    user_message = {
        "role": "user",
        "content": "请用天气工具查询明天的天气预报。",
    }
    response = client.chat.completions.create(
        model=os.environ["DEEPSEEK_MODEL"],
        messages=[city_system_message, user_message],
        max_tokens=256,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "description": "查询指定城市和日期的天气预报",
                    "parameters": WEATHER_PARAMETERS,
                },
            }
        ],
        extra_body={"thinking": {"type": "disabled"}},
    )
    message = response.choices[0].message
    print("message:", message)
    print("content:", message.content)
    print("tool_calls:", message.tool_calls)
    #print(response.usage)
    #print(response.choices[0].finish_reason)

    if not message.tool_calls:
        return
## 处理call id、 方法名、入参
    tool_call = message.tool_calls[0]
    function = tool_call.function
    tool_name = function.name
    arguments = json.loads(function.arguments)
    print("tool_name:", tool_name)
    print("arguments:", arguments)

## 拿到方法返回值
    function_output = tool_handlers[tool_name](arguments["city"], arguments["date"])
    print("function_output:", function_output)

## 带着id 和返回值 二次请求
    #   1、带上用户的问题，因为二次请求的时候不知道上一次请求用户问了啥
    #   2、带上模型第一次给的工具调用
    #   3、拿着id和方法返回值
    response2 = client.chat.completions.create(
        model=os.environ["DEEPSEEK_MODEL"],
        messages=[
            {
                "role": "system",
                "content": "根据工具结果回答。如果工具返回错误，直接说明该错误，避免推测其他原因。",
            },
            user_message,
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": tool_call.id,
                        "type": "function",
                        "function": {
                            "name": tool_call.function.name,
                            "arguments": tool_call.function.arguments,
                        },
                    },
                ],
            },
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(function_output, ensure_ascii=False),
            },
        ],
        max_tokens=256,
        extra_body={"thinking": {"type": "disabled"}},
    )

    print(response2.choices[0].message.content)



if __name__ == "__main__":
    main()
