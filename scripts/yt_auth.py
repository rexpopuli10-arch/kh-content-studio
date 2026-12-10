"""Получение refresh-токена YouTube. Запуск: python -I scripts/yt_auth.py

Читает OAuth-клиент из secrets/youtube_client.json (скачивается в Google Cloud),
открывает браузер для входа и согласия, пишет токен в secrets/youtube_token.json.
Значения ключей и токенов на экран не выводит.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIENT = ROOT / "secrets" / "youtube_client.json"
TOKEN = ROOT / "secrets" / "youtube_token.json"

# Минимум для задач проекта: загрузка, комментарии (чтение и ответы), статистика.
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def main() -> int:
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        print("Нет библиотеки: pip install google-auth-oauthlib google-api-python-client")
        return 2
    if not CLIENT.exists():
        print(f"Нет файла клиента: {CLIENT.relative_to(ROOT)}")
        return 2

    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
    # access_type=offline + prompt=consent — чтобы Google точно выдал refresh-токен.
    # --no-browser: не открывать браузер по умолчанию, а напечатать ссылку —
    # удобно, когда вход выполняется в конкретном профиле браузера.
    creds = flow.run_local_server(
        port=0,
        access_type="offline",
        prompt="consent",
        open_browser="--no-browser" not in sys.argv,
        timeout_seconds=600,
    )
    if not creds.refresh_token:
        print("Google не выдал refresh-токен. Отзовите доступ приложения и повторите.")
        return 1

    # Атомарная запись: сначала во временный файл, затем замена.
    fd, tmp = tempfile.mkstemp(dir=TOKEN.parent, prefix=".yt_token_")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(creds.to_json())
    os.replace(tmp, TOKEN)

    granted = sorted(json.loads(creds.to_json()).get("scopes", []))
    print("Токен сохранён:", TOKEN.relative_to(ROOT))
    print("Выданные права:")
    for scope in granted:
        print("  -", scope.rsplit("/", 1)[-1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
