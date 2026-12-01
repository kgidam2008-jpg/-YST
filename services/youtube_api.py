import json
import os
import sys
from pathlib import Path as pt
from urllib.parse import urlparse, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from dotenv import load_dotenv

if getattr(sys, "frozen", False):
    ROOT = pt(sys.executable).resolve().parent
else:
    ROOT = pt(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

API_KEY = os.getenv("YOUTUBE_API_KEY")
API_URL = "https://www.googleapis.com/youtube/v3"

def request_api(endpoint, params):
    if not API_KEY:
        raise ValueError("YouTube API 키를 찾을 수 없습니다.")

    params["key"] = API_KEY
    url = f"{API_URL}/{endpoint}?{urlencode(params)}"

    request = Request(
        url,
        headers={"Accept": "application/json"}
    )

    try:
        with urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as e:
        try:
            error = json.loads(e.read().decode("utf-8"))
            message = error["error"]["message"]
        except Exception:
            message = str(e)

        raise ValueError(f"YouTube API 오류: {message}")

    except URLError:
        raise ValueError("YouTube 서버에 연결할 수 없습니다.")


def get_channel(channel_id=None, handle=None):
    params = {
        "part": "snippet",
        "maxResults": 1
    }

    if channel_id:
        params["id"] = channel_id
    elif handle:
        params["forHandle"] = handle.lstrip("@")
    else:
        raise ValueError("채널 ID 또는 핸들이 필요합니다.")

    data = request_api("channels", params)
    items = data.get("items", [])

    if not items:
        raise ValueError("YouTube 채널을 찾을 수 없습니다.")

    item = items[0]
    snippet = item["snippet"]

    return {
        "channel_id": item["id"],
        "title": snippet.get("title", ""),
        "youtube_description": snippet.get("description", ""),
        "thumbnail_url": (
            snippet.get("thumbnails", {})
            .get("high", {})
            .get("url")
        ),
        "channel_url": (
            f"https://www.youtube.com/channel/{item['id']}"
        )
    }

def search_channel(query):
    data = request_api("search", {
        "part": "snippet",
        "type": "channel",
        "q": query,
        "maxResults": 5
    })

    items = data.get("items", [])

    if not items:
        raise ValueError("해당 채널을 찾을 수 없습니다.")
    if len(items) > 1:
        raise ValueError(
            "여러 채널이 검색되었습니다. "
            "정확한 @핸들 또는 /channel/ 주소를 사용해 주세요."
        )

    channel_id = items[0]["id"]["channelId"]
    return get_channel(channel_id=channel_id)

def resolve_channel(url):
    url = url.strip()

    if not url:
        raise ValueError("YouTube 채널 주소를 입력해 주세요.")
    if "://" not in url:
        url = "https://" + url

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()

    if host not in (
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com"
    ):
        raise ValueError("올바른 YouTube 주소가 아닙니다.")
    path = parsed.path.strip("/")

    if path.startswith("@"):
        return get_channel(handle=path[1:].split("/")[0])
    if path.startswith("channel/"):
        channel_id = path.split("/")[1]
        return get_channel(channel_id=channel_id)
    if path.startswith(("c/", "user/")):
        query = path.split("/", 1)[1]
        return search_channel(query)
    raise ValueError("지원하지 않는 채널 URL 형식입니다.")