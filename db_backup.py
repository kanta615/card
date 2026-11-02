# -*- coding: utf-8 -*-
# =============================================
# db_backup.py
# 更新日: 2026-10-25
# 変更履歴:
#   2026-10-25 v0.1 新規作成。DB「card_management」を pg_dump で保存し、結果を backup_status.json に書く
#                   （monitor14 の db_backup_gdrive.py と同じ考え方。画面のタブの行の右端「バックアップ更新」に出る）。
#                   保存先は config.env の BACKUP_DIR（Google ドライブのフォルダも可）。古いものは BACKUP_KEEP 個だけ残す。
# 使い方: python db_backup.py　（毎日動かすときは setup_backup_task.bat で Windows のタスクに登録）
# =============================================
"""DB のバックアップ。パスワードは config.env の DB_PASSWORD を使う（PGPASSWORD として pg_dump に渡す）。"""
import glob
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime

from card_db_config import CARD_DB_CONFIG, read_config_env

APP_DIR = os.path.dirname(os.path.abspath(__file__))
STATUS_FILE = os.path.join(APP_DIR, "backup", "backup_status.json")


def _pg_dump_path(env):
    p = env.get("PG_DUMP")
    if p:
        return p
    found = shutil.which("pg_dump")
    if found:
        return found
    for v in ("18", "17", "16", "15"):                      # 標準のインストール先
        c = r"C:\Program Files\PostgreSQL\%s\bin\pg_dump.exe" % v
        if os.path.exists(c):
            return c
    return "pg_dump"


def write_status(ok, size_mb=None, file=None, error=None):
    os.makedirs(os.path.dirname(STATUS_FILE), exist_ok=True)
    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump({"timestamp": datetime.now().isoformat(timespec="seconds"), "success": ok, "size_mb": size_mb,
                   "file": file, "error": error}, f, ensure_ascii=False, indent=1)


def run():
    env = read_config_env()
    cfg = CARD_DB_CONFIG
    out_dir = env.get("BACKUP_DIR") or os.path.join(APP_DIR, "backup")
    keep = int(env.get("BACKUP_KEEP", "14") or 14)
    os.makedirs(out_dir, exist_ok=True)
    name = "card_management_%s.dump" % datetime.now().strftime("%Y%m%d_%H%M")
    path = os.path.join(out_dir, name)
    cmd = [_pg_dump_path(env), "-h", str(cfg["host"]), "-p", str(cfg["port"]), "-U", cfg["user"], "-F", "c", "-f", path, cfg["dbname"]]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore",
                           env=dict(os.environ, PGPASSWORD=str(cfg["password"])), timeout=600)
    except FileNotFoundError:
        write_status(False, error="pg_dump が見つかりません（config.env の PG_DUMP に pg_dump.exe の場所を書いてください）")
        return 1
    except Exception as e:
        write_status(False, error=str(e))
        return 1
    if r.returncode != 0 or not os.path.exists(path):
        write_status(False, error=(r.stderr or "pg_dump に失敗しました").strip()[:200])
        return 1
    size_mb = round(os.path.getsize(path) / 1024 / 1024, 1)
    for old in sorted(glob.glob(os.path.join(out_dir, "card_management_*.dump")))[:-keep]:   # 古いものを消す
        try:
            os.remove(old)
        except OSError:
            pass
    write_status(True, size_mb=size_mb, file=path)
    print("[バックアップ] %s（%.1fMB）" % (path, size_mb))
    return 0


if __name__ == "__main__":
    sys.exit(run())
