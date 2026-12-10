"""Загрузка ролика на YouTube.

Пример:
  python scripts/yt_upload.py video.mp4 --title "Название" --privacy private

Безопасные умолчания: доступ нужно указать явно (--privacy обязателен),
подписчики не уведомляются, пока не задан --notify.
"""
from __future__ import annotations

import argparse
import sys

from googleapiclient.http import MediaFileUpload

from yt_common import youtube


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--title", required=True)
    p.add_argument("--description", default="")
    p.add_argument("--tags", default="", help="через запятую")
    p.add_argument("--privacy", required=True, choices=["private", "unlisted", "public"])
    p.add_argument("--language", default="ru", help="язык звуковой дорожки: ru, fr ...")
    p.add_argument("--notify", action="store_true", help="уведомить подписчиков")
    p.add_argument("--synthetic", action="store_true",
                   help="ролик содержит реалистичный ИИ-контент (клон голоса, липсинк)")
    a = p.parse_args()

    body = {
        "snippet": {
            "title": a.title,
            "description": a.description,
            "tags": [t.strip() for t in a.tags.split(",") if t.strip()],
            "defaultLanguage": a.language,
            "defaultAudioLanguage": a.language,
        },
        "status": {
            "privacyStatus": a.privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": a.synthetic,
        },
    }
    media = MediaFileUpload(a.file, chunksize=8 * 1024 * 1024, resumable=True)
    req = youtube().videos().insert(
        part="snippet,status", body=body, media_body=media, notifySubscribers=a.notify
    )
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"загружено {int(status.progress() * 100)}%")
    print("Готово. id:", resp["id"])
    print("Доступ:", resp["status"]["privacyStatus"])
    print("Ссылка: https://youtu.be/" + resp["id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
