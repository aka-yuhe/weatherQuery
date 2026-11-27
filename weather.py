import json
import re
from datetime import date as calendar_date
from datetime import datetime, timedelta
from typing import Optional
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo


WEATHER_PARAMETERS = {
    "type": "object",
    "properties": {
        "city": {
            "type": "string",
            "description": "填写城市的英文通用名，例如上海填 Shanghai，东京填 Tokyo。",
        },
        "date": {
            "type": "string",
            "description": "今天填 today，明天填 tomorrow，明确日期用 YYYY-MM-DD。",
            "pattern": r"^(today|tomorrow|[0-9]{4}-[0-9]{2}-[0-9]{2})$",
        },
    },
    "required": ["city", "date"],
}


def get_weather(city: str, date: str) -> dict:
    """按城市查询预报，相对日期按当地时区计算。"""
    if not isinstance(date, str) or not re.fullmatch(
        WEATHER_PARAMETERS["properties"]["date"]["pattern"], date
    ):
        return {"error": "日期应为 today、tomorrow 或 YYYY-MM-DD"}
    is_relative_date = date in ("today", "tomorrow")
    if not is_relative_date:
        try:
            calendar_date.fromisoformat(date)
        except ValueError:
            return {"error": "日期不存在"}

    location = geocode_city(city)
    if location is None:
        return {"city": city, "error": "未找到匹配地点"}

    target_date = date
    if is_relative_date:
        local_today = datetime.now(ZoneInfo(location["timezone"])).date()
        days_ahead = 1 if date == "tomorrow" else 0
        target_date = (local_today + timedelta(days=days_ahead)).isoformat()

    try:
        data = fetch_daily_forecast(
            location["latitude"], location["longitude"], location["timezone"]
        )
    except (URLError, TimeoutError):
        return {
            "city": location["name"],
            "date": target_date,
            "error": "无法获取 Open-Meteo 的天气预报，请稍后再试。",
        }
    forecast = extract_daily_forecast(data, target_date)
    if forecast is None:
        return {"city": location["name"], "date": target_date, "error": "日期不在预报范围内"}

    return {"city": location["name"], "timezone": location["timezone"], **forecast}


def geocode_city(city: str) -> Optional[dict]:
    """返回第一个匹配地点的坐标和时区，查无结果时返回 None。"""
    query = urlencode({"name": city, "count": 1, "language": "en"})
    url = f"https://geocoding-api.open-meteo.com/v1/search?{query}"

    with urlopen(url, timeout=10) as response:
        data = json.load(response)

    results = data.get("results", [])
    if not results:
        return None

    location = results[0]
    return {
        "name": location["name"],
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "timezone": location["timezone"],
    }


def fetch_daily_forecast(
    latitude: float, longitude: float, timezone: str, forecast_days: int = 2
) -> dict:
    """按坐标请求每日预报，日期按传入的时区划分。"""
    query = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "forecast_days": forecast_days,
        "daily": "temperature_2m_min,temperature_2m_max,precipitation_probability_max",
    })
    url = f"https://api.open-meteo.com/v1/forecast?{query}"

    with urlopen(url, timeout=10) as response:
        return json.load(response)


def extract_daily_forecast(data: dict, target_date: str) -> Optional[dict]:
    """按日期提取每日预报，日期不在预报中时返回 None。"""
    daily = data["daily"]
    dates = daily["time"]
    if target_date not in dates:
        return None

    index = dates.index(target_date)
    return {
        "date": target_date,
        "temperature_2m_min": daily["temperature_2m_min"][index],
        "temperature_2m_max": daily["temperature_2m_max"][index],
        "precipitation_probability_max": daily["precipitation_probability_max"][index],
    }
