"""Кладёт значение из буфера обмена в secrets/.env под заданным именем.

Запуск: python scripts/secret_from_clipboard.py META_APP_SECRET
Значение не печатается — выводится только его длина. Буфер после записи очищается.
Нужен, чтобы секрет со страницы настроек попал в файл, минуя экран и чат.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ENV = Path(__file__).resolve().parent.parent / "secrets" / ".env"


def set_env(key: str, value: str) -> None:
    lines = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    out, done = [], False
    for line in lines:
        if line.startswith(key + "="):
            out.append(f"{key}={value}")
            done = True
        else:
            out.append(line)
    if not done:
        out.append(f"{key}={value}")
    ENV.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2 or not re.fullmatch(r"[A-Z0-9_]+", sys.argv[1]):
        print("Использование: secret_from_clipboard.py ИМЯ_ПЕРЕМЕННОЙ")
        return 2
    value = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
        capture_output=True, text=True,
    ).stdout.strip()
    if not value or "\n" in value or " " in value:
        print("В буфере нет подходящего значения (пусто, пробелы или несколько строк)")
        return 1
    set_env(sys.argv[1], value)
    subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ' '"])
    print(f"{sys.argv[1]} записан, длина {len(value)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
