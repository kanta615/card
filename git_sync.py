# -*- coding: utf-8 -*-
# =============================================
# git_sync.py
# 更新日: 2026-10-25
# 変更履歴:
#   2026-10-25 v0.1 新規作成。GitHubタブ用。monitor14.py の GitManager と同じ仕組み（git add → commit → push を1操作で）。
#                   リポジトリの場所・リモート・ブランチは config.env の GIT_REPO_PATH・GIT_REMOTE・GIT_BRANCH から読む。
#                   判定・計算は持たない（ロジックは card_logic.py に一本化）。
# =============================================
"""GitHubタブの「PUSH」ボタン用。パスワード・APIキーの入るファイルは .gitignore で外してある。"""
import os
import subprocess
from datetime import datetime

from card_db_config import read_config_env

APP_DIR = os.path.dirname(os.path.abspath(__file__))


def repo_config():
    e = read_config_env()
    return {"path": e.get("GIT_REPO_PATH") or APP_DIR, "remote": e.get("GIT_REMOTE") or "origin",
            "branch": e.get("GIT_BRANCH") or "main", "label": "Card Management",
            "repo_name": e.get("GIT_REPO_NAME") or "card_management"}


class GitManager:
    """add → commit → push を1操作で実行する（monitor14.py と同じ）。"""

    def __init__(self, repo_path, remote="origin", branch="main"):
        self.repo_path = str(repo_path)
        self.remote = remote
        self.branch = branch

    def _run(self, command):
        return subprocess.run(command, cwd=self.repo_path, shell=True, capture_output=True,
                              text=True, encoding="utf-8", errors="ignore")

    def status(self):
        r = self._run("git status --short")
        if r.returncode != 0:
            return False, r.stderr
        return True, r.stdout.strip().splitlines()

    def changed_count(self):
        ok, data = self.status()
        return len(data) if ok else -1

    def push_all(self):
        """変更なし → 何もしない（OK扱い）。ある場合は add → commit → push。"""
        count = self.changed_count()
        if count == -1:
            return False, "Gitリポジトリを開けません（config.env の GIT_REPO_PATH と、git の設定を確かめてください）"
        if count == 0:
            return True, "変更はありません(PUSH済み)"
        r = self._run("git add .")
        if r.returncode != 0:
            return False, r.stderr.strip() or "git add に失敗しました"
        log = []
        r = self._run('git commit -m "%s"' % datetime.now().strftime("%Y-%m-%d %H:%M"))
        log.append(r.stdout.strip())
        r = self._run("git push %s %s" % (self.remote, self.branch))
        if r.returncode != 0:
            return False, r.stderr.strip() or "git push に失敗しました"
        log.append((r.stdout or r.stderr).strip())
        return True, "\n".join(s for s in log if s)

    def last_commit(self):
        r = self._run('git log -1 --pretty=format:"%h|%s|%cd" --date=format:"%m/%d %H:%M"')
        if r.returncode != 0 or not r.stdout.strip():
            return None
        try:
            sha, msg, when = r.stdout.strip().split("|", 2)
            return {"sha": sha, "message": msg, "when": when}
        except ValueError:
            return None

    def recent_commits(self, n=6):
        """直近 n 件のコミットと、各コミットで変わったファイル（git show --stat 相当）。"""
        r = self._run('git log -n %d --pretty=format:"%%h|%%s|%%cd" --date=format:"%%m/%%d %%H:%%M"' % n)
        if r.returncode != 0 or not r.stdout.strip():
            return []
        out = []
        for line in r.stdout.strip().splitlines():
            try:
                sha, msg, when = line.split("|", 2)
            except ValueError:
                continue
            files = []
            st = self._run("git show --stat --format= %s" % sha)
            if st.returncode == 0:
                files = [l.strip() for l in st.stdout.strip().splitlines() if "|" in l and not l.strip().startswith("(")]
            out.append({"sha": sha, "message": msg, "when": when, "files": files})
        return out


def manager():
    c = repo_config()
    return c, GitManager(c["path"], c["remote"], c["branch"])


def status():
    c, gm = manager()
    return {"label": c["label"], "repo_name": c["repo_name"], "path": c["path"], "branch": c["branch"],
            "changed": gm.changed_count(), "commit": gm.last_commit()}


def push():
    c, gm = manager()
    _, pre = gm.status()
    pre = pre if isinstance(pre, list) else []
    ok, msg = gm.push_all()
    return {"ok": ok, "message": msg, "commit": gm.last_commit() if ok else None, "label": c["label"],
            "changed_before": len(pre), "changed_files": [(l[3:].strip() if len(l) > 3 else l.strip()) for l in pre][:20],
            "checked_at": datetime.now().strftime("%H:%M:%S")}


def history(n=6):
    _, gm = manager()
    return gm.recent_commits(n)
