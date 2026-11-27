WEATHER_PARAMETERS = {
    "type": "object",
    "properties": {
        "city": {"type": "string"},
    },
    "required": ["city"],
}


def get_weather(city: str) -> dict:
    """根据城市名返回固定的模拟天气。"""
    if city == "上海":
        return {"city": "上海", "condition": "小雨", "temperature_c": 18}

    return {"error": "暂无该城市的模拟天气"}
