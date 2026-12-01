import sys
from pathlib import Path as pt
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from config.settings import DATA_DIR

if getattr(sys, "frozen", False):
    ROOT = pt(sys.executable).resolve().parent
else:
    ROOT = pt(__file__).resolve().parent.parent

CLIENT_FILE = ROOT / "client_secret.json"
TOKEN_FILE = DATA_DIR / "youtube_token.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly"
]

def get_credentials():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    credentials = None

    if TOKEN_FILE.exists():
        credentials = Credentials.from_authorized_user_file(
            str(TOKEN_FILE),
            SCOPES
        )
    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
    if not credentials or not credentials.valid:
        if not CLIENT_FILE.exists():
            raise FileNotFoundError(
                f"client_secret.json 파일을 찾을 수 없습니다.\n"
                f"파일 위치: {CLIENT_FILE}"
            )

        flow = InstalledAppFlow.from_client_secrets_file(
            str(CLIENT_FILE),
            SCOPES
        )

        credentials = flow.run_local_server(
            host="127.0.0.1",
            bind_addr="127.0.0.1",
            port=0,
            open_browser=True
        )

    TOKEN_FILE.write_text(
        credentials.to_json(),
        encoding="utf-8"
    )

    return credentials


def get_youtube():
    credentials = get_credentials()

    return build(
        "youtube",
        "v3",
        credentials=credentials
    )


def get_subscriptions():
    youtube = get_youtube()

    channels = []
    page_token = None

    while True:
        response = youtube.subscriptions().list(
            part="snippet,contentDetails",
            mine=True,
            maxResults=50,
            pageToken=page_token
        ).execute()

        for item in response.get("items", []):
            snippet = item["snippet"]
            resource = snippet["resourceId"]
            channel_id = resource["channelId"]

            channels.append({
                "channel_id": channel_id,
                "title": snippet.get("title", ""),
                "thumbnail_url": (
                    snippet.get("thumbnails", {})
                    .get("high", {})
                    .get("url")
                ),
                "channel_url": (
                    f"https://www.youtube.com/channel/{channel_id}"
                )
            })
        page_token = response.get("nextPageToken")

        if not page_token:
            break
    return channels