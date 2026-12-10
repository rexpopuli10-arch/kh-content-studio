"""Общий доступ к YouTube API: читает токен из secrets/, при обновлении сохраняет атомарно."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parent.parent
TOKEN = ROOT / "secrets" / "youtube_token.json"


def _save(creds: Credentials) -> None:
    fd, tmp = tempfile.mkstemp(dir=TOKEN.parent, prefix=".yt_token_")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(creds.to_json())
    os.replace(tmp, TOKEN)


def credentials() -> Credentials:
    if not TOKEN.exists():
        raise SystemExit("Нет токена. Сначала: python scripts/yt_auth.py")
    creds = Credentials.from_authorized_user_file(str(TOKEN))
    if not creds.valid:
        creds.refresh(Request())
        _save(creds)
    return creds


def youtube():
    return build("youtube", "v3", credentials=credentials(), cache_discovery=False)


def analytics():
    return build("youtubeAnalytics", "v2", credentials=credentials(), cache_discovery=False)
