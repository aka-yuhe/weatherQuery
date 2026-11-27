import json
import logging
import os
from pathlib import Path

from openai import OpenAI

from weather import WEATHER_PARAMETERS, get_weather


MAX_MODEL_REQUESTS = 4
LOG_PATH = Path(__file__).with_name("mainloop.log")
logger = logging.getLogger(__name__)
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市和日期的天气预报",
            "parameters": WEATHER_PARAMETERS,
        },
    }
]


def main():
    logging.basicConfig(
        filename=LOG_PATH,
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    client = OpenAI(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url="https://api.deepseek.com",
        timeout=15.0,
        max_retries=0,
    )
    model = os.environ["DEEPSEEK_MODEL"]
    messages = [
        {
            "role": "system",
            "content": (
                "请用中文回答。结合当前问题和对话历史确定城市。"
                "缺少城市时先询问用户，不要猜测或调用工具。"
                "根据工具结果回答天气问题，工具返回错误时直接说明。"
            ),
        }
    ]

    user_turn = 0
    while True:
        try:
            question = input("你（输入 exit 退出）：").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if question.lower() == "exit":
            return
        if not question:
            continue

        user_turn += 1
        messages.append({"role": "user", "content": question})

        for round_number in range(1, MAX_MODEL_REQUESTS + 1):
            logger.info("用户轮次=%d 模型请求=%d 开始", user_turn, round_number)
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                tools=TOOLS,
                max_tokens=256,
                extra_body={"thinking": {"type": "disabled"}},
            )
            message = response.choices[0].message
            logger.info(
                "用户轮次=%d 模型请求=%d 工具调用数=%d",
                user_turn, round_number, len(message.tool_calls or []),
            )
            if not message.tool_calls:
                logger.info(
                    "用户轮次=%d 模型请求=%d 结束原因=%s",
                    user_turn, round_number,
                    "收到文本" if message.content else "无文本且无工具调用",
                )
                content = message.content or "模型未返回文本。"
                messages.append({"role": "assistant", "content": content})
                print(content)
                break

            messages.append({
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
                    }
                    for tool_call in message.tool_calls
                ],
            })
            for tool_call in message.tool_calls:
                function = tool_call.function
                city = None
                if function.name != "get_weather":
                    result = {"error": "未知工具"}
                else:
                    try:
                        arguments = json.loads(function.arguments)
                    except json.JSONDecodeError:
                        arguments = None
                    if (
                        isinstance(arguments, dict)
                        and isinstance(arguments.get("city"), str)
                        and isinstance(arguments.get("date"), str)
                    ):
                        city = arguments["city"]
                        result = get_weather(city, arguments["date"])
                    else:
                        result = {"error": "天气工具需要有效的 city 和 date 参数"}

                logger.info(
                    "用户轮次=%d 模型请求=%d 调用ID=%r 工具=%r 城市=%r 日期=%r 最高降水概率=%r 错误=%r",
                    user_turn, round_number, tool_call.id, function.name, city,
                    result.get("date"), result.get("precipitation_probability_max"),
                    result.get("error"),
                )
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                })
        else:
            logger.warning("用户轮次=%d 结束原因=达到模型请求上限", user_turn)
            print("已达到本轮模型请求次数上限。")


if __name__ == "__main__":
    main()
