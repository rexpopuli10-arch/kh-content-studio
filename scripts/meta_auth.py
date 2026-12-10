"""Получение бессрочного токена страницы Facebook и идентификатора Instagram.

Запуск: python scripts/meta_auth.py [--no-browser]
Нужны в secrets/.env: META_APP_ID, META_APP_SECRET.
Пишет в secrets/.env: META_USER_TOKEN, META_PAGE_ID, META_PAGE_ACCESS_TOKEN,
META_IG_USER_ID. Значения токенов на экран не выводит.
"""
from __future__ import annotations

import json
import secrets as pysecrets
import sys
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ENV = Path(__file__).resolve().parent.parent / "secrets" / ".env"
PORT = 53682
# Опубликованное приложение Meta принимает только HTTPS-адрес возврата: служебная
# страница на GitHub Pages пересылает код входа локальному скрипту на этот порт.
REDIRECT = "https://rexpopuli10-arch.github.io/kh-content-studio/oauth.html"
GRAPH = "https://graph.facebook.com/v21.0"
SCOPES = [
    "pages_show_list", "pages_read_engagement", "pages_manage_posts",
    "pages_read_user_content", "pages_manage_engagement", "read_insights",
    "instagram_basic", "instagram_content_publish", "instagram_manage_comments",
    "instagram_manage_insights", "business_management",
    # удаление своих публикаций, личные сообщения, подписка страницы на события
    "instagram_manage_contents", "instagram_manage_messages", "pages_manage_metadata",
]


def read_env() -> dict[str, str]:
    env = {}
    if ENV.exists():
        for line in ENV.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def write_env(updates: dict[str, str]) -> None:
    lines = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    seen, out = set(), []
    for line in lines:
        key = line.split("=", 1)[0].strip() if "=" in line else None
        if key in updates:
            out.append(f"{key}={updates[key]}")
            seen.add(key)
        else:
            out.append(line)
    out += [f"{k}={v}" for k, v in updates.items() if k not in seen]
    tmp = ENV.with_suffix(".tmp")
    tmp.write_text("\n".join(out) + "\n", encoding="utf-8")
    tmp.replace(ENV)


def get(url: str, params: dict[str, str]) -> dict:
    with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(params), timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    env = read_env()
    app_id, app_secret = env.get("META_APP_ID"), env.get("META_APP_SECRET")
    if not app_id or not app_secret:
        print("В secrets/.env нет META_APP_ID или META_APP_SECRET")
        return 2

    state = pysecrets.token_urlsafe(16)
    result: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # не писать адреса с кодом в журнал
            pass

        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state", [""])[0] == state and "code" in q:
                result["code"] = q["code"][0]
                msg = "Готово. Это окно можно закрыть."
            else:
                result["error"] = q.get("error_description", ["нет кода"])[0]
                msg = "Вход не выполнен."
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(msg.encode("utf-8"))

    url = "https://www.facebook.com/v21.0/dialog/oauth?" + urllib.parse.urlencode({
        "client_id": app_id, "redirect_uri": REDIRECT, "state": state,
        "response_type": "code", "scope": ",".join(SCOPES),
    })
    print("Откройте ссылку для входа:", url, flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)

    server = HTTPServer(("localhost", PORT), Handler)
    server.timeout = 600
    while not result:
        server.handle_request()
    server.server_close()
    if "code" not in result:
        print("Ошибка входа:", result.get("error"))
        return 1

    short = get(f"{GRAPH}/oauth/access_token", {
        "client_id": app_id, "client_secret": app_secret,
        "redirect_uri": REDIRECT, "code": result["code"],
    })["access_token"]
    long_lived = get(f"{GRAPH}/oauth/access_token", {
        "grant_type": "fb_exchange_token", "client_id": app_id,
        "client_secret": app_secret, "fb_exchange_token": short,
    })["access_token"]
    pages = get(f"{GRAPH}/me/accounts", {
        "fields": "id,name,access_token,instagram_business_account{id,username}",
        "access_token": long_lived,
    }).get("data", [])
    if not pages:
        print("Страниц не найдено: при входе не выбрана ни одна страница")
        write_env({"META_USER_TOKEN": long_lived})
        return 1

    print("Доступные страницы:")
    for p in pages:
        ig = p.get("instagram_business_account")
        print(f"  - {p['name']} (id {p['id']}); Instagram:",
              f"@{ig.get('username')} (id {ig['id']})" if ig else "не привязан")
    page = pages[0]
    updates = {
        "META_USER_TOKEN": long_lived,
        "META_PAGE_ID": page["id"],
        "META_PAGE_ACCESS_TOKEN": page["access_token"],
    }
    ig = page.get("instagram_business_account")
    if ig:
        updates["META_IG_USER_ID"] = ig["id"]
    write_env(updates)
    print("Записано в secrets/.env:", ", ".join(updates))
    return 0


if __name__ == "__main__":
    sys.exit(main())
