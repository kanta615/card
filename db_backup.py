# -*- coding: utf-8 -*-
# =============================================
# db_backup.py
# 更新日: 2026-11-20
# 変更履歴:
#   2026-11-20 v0.4 アプリを起動したときに動かす run_on_startup()：今日まだ成功していなければ、少し待ってから（Google ドライブの
#                   準備を待つ）バックアップする。保存先のドライブが無ければ、5分おきに6回までやり直す。1日1回だけ成功すればよい。
#   2026-11-20 v0.3 どこで止まっても「バックアップ失敗（理由）」を残す（保存先の G: ドライブが無い・config.env が読めない など、
#                   これまでは何も残さずに止まり、画面には前回の成功の日時が出たままだった）。動いた記録を backup\backup_log.txt に足す。
#   2026-11-06 v0.2 ファイルの大きさをバイト数（size_bytes）でも記録する（1MB未満を「0.0MB」ではなく KB で出すため）。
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


def write_status(ok, size_mb=None, file=None, error=None, size_bytes=None):
    os.makedirs(os.path.dirname(STATUS_FILE), exist_ok=True)
    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump({"timestamp": datetime.now().isoformat(timespec="seconds"), "success": ok, "size_mb": size_mb,
                   "size_bytes": size_bytes, "file": file, "error": error}, f, ensure_ascii=False, indent=1)


def size_text(n):
    """ファイルの大きさを読みやすく：1MB未満は KB、10MB以上は整数の MB。"""
    if n < 1024 * 1024:
        return "%dKB" % max(1, round(n / 1024))
    mb = n / 1024 / 1024
    return "%dMB" % round(mb) if mb >= 10 else "%.1fMB" % mb


LOG_FILE = os.path.join(APP_DIR, "backup", "backup_log.txt")


def log(msg):
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg))
    except OSError:
        pass


def main():
    """どこで止まっても、失敗の理由を backup_status.json と backup_log.txt に残す。"""
    log("開始")
    try:
        rc = run()
    except Exception as e:
        rc = 1
        write_status(False, error="%s: %s" % (type(e).__name__, e))
    st = {}
    try:
        with open(STATUS_FILE, encoding="utf-8") as f:
            st = json.load(f)
    except Exception:
        pass
    log("成功 %s" % st.get("file") if rc == 0 else "失敗 %s" % st.get("error"))
    return rc


def run():
    env = read_config_env()
    cfg = CARD_DB_CONFIG
    out_dir = env.get("BACKUP_DIR") or os.path.join(APP_DIR, "backup")
    keep = int(env.get("BACKUP_KEEP", "14") or 14)
    drive = os.path.splitdrive(out_dir)[0]
    if drive and not os.path.exists(drive + os.sep):
        write_status(False, error="保存先のドライブ %s が見つかりません（Google ドライブのアプリが起動していないかもしれません）" % drive)
        return 1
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
    size_bytes = os.path.getsize(path)
    size_mb = round(size_bytes / 1024 / 1024, 1)
    for old in sorted(glob.glob(os.path.join(out_dir, "card_management_*.dump")))[:-keep]:   # 古いものを消す
        try:
            os.remove(old)
        except OSError:
            pass
    write_status(True, size_mb=size_mb, file=path, size_bytes=size_bytes)
    print("[バックアップ] %s（%s）" % (path, size_text(size_bytes)))
    return 0


def done_today():
    """今日すでにバックアップに成功しているか。"""
    try:
        with open(STATUS_FILE, encoding="utf-8") as f:
            st = json.load(f)
        return bool(st.get("success")) and str(st.get("timestamp", ""))[:10] == datetime.now().strftime("%Y-%m-%d")
    except Exception:
        return False


def run_on_startup(first_wait=120, retries=6, interval=300, sleep=None):
    """アプリを起動したときに裏側で呼ぶ。今日まだ成功していなければ、first_wait 秒待ってからバックアップする。
       保存先のドライブ（Google ドライブ）がまだ無いなど失敗したら、interval 秒おきに retries 回までやり直す。"""
    import time
    sleep = sleep or time.sleep
    if done_today():
        log("起動時：今日はもう成功しているので、しない")
        return 0
    sleep(first_wait)
    for i in range(retries):
        if done_today():
            return 0
        if main() == 0:
            return 0
        if i < retries - 1:
            sleep(interval)
    return 1


if __name__ == "__main__":
    sys.exit(main())
