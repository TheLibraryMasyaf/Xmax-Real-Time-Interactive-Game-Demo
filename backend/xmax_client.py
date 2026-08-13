"""Xmax API 客户端 — 用于签发临时 API 密钥"""
import requests
from config import XMAX_PERMANENT_API_KEY, XMAX_API_BASE, TEMP_KEY_EXPIRE_SECONDS, TEMP_KEY_POINTS_LIMIT


def create_temporary_api_key() -> dict:
    """
    使用永久 API Key 签发临时 API Key（供浏览器端 SDK 使用）
    返回: { "temporaryApiKey", "expireTimestamp", "uid" }
    """
    response = requests.post(
        f"{XMAX_API_BASE}/temporary-api-key",
        headers={
            "Content-Type": "application/json",
            "X-Api-Key": XMAX_PERMANENT_API_KEY,
        },
        json={
            "expireSeconds": TEMP_KEY_EXPIRE_SECONDS,
            "pointsLimit": TEMP_KEY_POINTS_LIMIT,
        },
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()
    if not data.get("success"):
        raise RuntimeError(f"临时密钥签发失败: {data.get('message', 'unknown error')}")

    d = data["data"]
    return {
        "temporaryApiKey": d["temporaryApiKey"],
        "expireTimestamp": d["expireTimestamp"],
        "uid": d["uid"],
    }
