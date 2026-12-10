"""Проверка доступа без изменений на канале: канал, последние ролики, комментарии, статистика."""
from __future__ import annotations

import datetime as dt
import sys

from yt_common import analytics, youtube


def main() -> int:
    yt = youtube()
    ch = yt.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()
    if not ch.get("items"):
        print("Канал не найден для этого аккаунта")
        return 1
    item = ch["items"][0]
    stats = item["statistics"]
    print("Канал:", item["snippet"]["title"])
    print("Подписчиков:", stats.get("subscriberCount"), "| роликов:", stats.get("videoCount"),
          "| просмотров:", stats.get("viewCount"))

    uploads = item["contentDetails"]["relatedPlaylists"]["uploads"]
    vids = yt.playlistItems().list(part="snippet", playlistId=uploads, maxResults=3).execute()
    print("Последние ролики:")
    for v in vids.get("items", []):
        print("  -", v["snippet"]["title"][:70])

    threads = yt.commentThreads().list(
        part="snippet", allThreadsRelatedToChannelId=item["id"], maxResults=3, order="time"
    ).execute()
    print("Комментарии читаются:", len(threads.get("items", [])), "шт. в выборке")

    end = dt.date.today()
    start = end - dt.timedelta(days=28)
    rep = analytics().reports().query(
        ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(),
        metrics="views,estimatedMinutesWatched,subscribersGained",
    ).execute()
    row = (rep.get("rows") or [[None, None, None]])[0]
    print(f"Статистика за 28 дней: просмотров {row[0]}, минут просмотра {row[1]}, новых подписчиков {row[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
