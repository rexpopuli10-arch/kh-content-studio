"""Проверка доступа к странице Facebook и Instagram без изменений: страница, посты,
комментарии, статистика, срок жизни токена, привязка Instagram."""
from __future__ import annotations

import datetime as dt
import sys
import urllib.error

from meta_auth import GRAPH, get, read_env


def main() -> int:
    env = read_env()
    page_id, tok = env.get("META_PAGE_ID"), env.get("META_PAGE_ACCESS_TOKEN")
    if not page_id or not tok:
        print("Нет токена страницы. Сначала: python scripts/meta_auth.py")
        return 2

    dbg = get(f"{GRAPH}/debug_token", {
        "input_token": tok,
        "access_token": f"{env['META_APP_ID']}|{env['META_APP_SECRET']}",
    })["data"]
    exp = dbg.get("expires_at", 0)
    print("Токен страницы действителен:", dbg.get("is_valid"), "| истекает:",
          "никогда" if not exp else dt.datetime.fromtimestamp(exp).date())
    print("Права:", ", ".join(sorted(dbg.get("scopes", []))))

    page = get(f"{GRAPH}/{page_id}", {
        "fields": "name,fan_count,followers_count,instagram_business_account{id,username,followers_count,media_count}",
        "access_token": tok,
    })
    print(f"Страница: {page['name']} | подписчиков: {page.get('followers_count')}")

    posts = get(f"{GRAPH}/{page_id}/posts", {
        "fields": "message,created_time,comments.summary(true).limit(0)",
        "limit": "3", "access_token": tok,
    }).get("data", [])
    print("Последние посты:")
    for p in posts:
        n = p.get("comments", {}).get("summary", {}).get("total_count")
        print(f"  - {p['created_time'][:10]} | комментариев: {n} | {(p.get('message') or '(без текста)')[:60]!r}")

    try:
        ins = get(f"{GRAPH}/{page_id}/insights", {
            "metric": "page_post_engagements", "period": "days_28", "access_token": tok,
        }).get("data", [])
        val = ins[0]["values"][-1]["value"] if ins else None
        print("Статистика (вовлечённость за 28 дней):", val)
    except urllib.error.HTTPError as e:
        print("Статистика: запрос отклонён —", e.read().decode("utf-8", "replace")[:200])

    ig = page.get("instagram_business_account")
    if ig:
        print(f"Instagram: @{ig.get('username')} | подписчиков: {ig.get('followers_count')} | публикаций: {ig.get('media_count')}")
    else:
        print("Instagram: к странице НЕ привязан профессиональный аккаунт")
    return 0


if __name__ == "__main__":
    sys.exit(main())
