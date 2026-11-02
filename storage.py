# -*- coding: utf-8 -*-
# =============================================
# storage.py
# 更新日: 2026-10-23
# 変更履歴:
#   2026-10-10 v0.1 新規作成。PostgreSQL のDB「card_management」への保存と読出し。
#                   接続は monitor14 と同じ方式（connect_timeout=3、with _db_cursor() で必ずクローズ）。
#                   判定・計算は持たない（ロジックは card_logic.py に一本化）。
#   2026-10-11 v0.2 書き出し（to_export）と読み込み（from_export）を追加。
#                   プレビュー（card_monitor_preview.html）の「書き出す」で出したJSONも読み込める。
#   2026-10-23 v0.7 ページ・CSVでの並び順（seq）を card_txns に保存する列を追加（既存のテーブルにも自動で追加）。
#   2026-10-23 v0.6 分割払いの「ご利用金額」（principal）を card_txns に保存する列を追加（既存のテーブルにも自動で追加）。
#   2026-10-15 v0.5 日本語版 Windows の PostgreSQL は、つなぐ前のエラー（パスワード違いなど）を Shift_JIS で返すため、
#                   psycopg2 が「'utf-8' codec can't decode byte」で止まり本当の理由が見えなかった。
#                   その文を Shift_JIS で読み直して、本当のエラー（パスワード認証に失敗しました など）として出す。
#   2026-10-11 v0.4 明細ごとの請求額（bill：{支払月: 当月請求額}）を保存する列を追加（既存のテーブルにも自動で追加）。
#   2026-10-11 v0.3 分割払いの1回目の支払月（first_pay）を card_txns に保存する列を追加（既存のテーブルにも自動で追加）。
# =============================================
"""Card Management の保存層。

card_logic.CardData（明細・メモ・手動修正・追加ルール・重複ログ・取込履歴・設定）を
DBのテーブルと相互に変換するだけで、中身の判定はしない。
"""
import json
from contextlib import contextmanager

import psycopg2
import psycopg2.extras

import card_logic

TABLES = ["card_txns", "card_memos", "card_manual", "card_rules", "card_dup_log",
          "card_allow", "card_import_log", "card_settings"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS card_txns (
    id          TEXT PRIMARY KEY,
    card        TEXT NOT NULL,
    use_date    DATE NOT NULL,
    shop        TEXT NOT NULL,
    shop_raw    TEXT NOT NULL,
    amount      INTEGER NOT NULL,
    user_name   TEXT NOT NULL DEFAULT '',
    pay         TEXT NOT NULL DEFAULT '',
    file        TEXT NOT NULL DEFAULT '',
    imported_at TEXT NOT NULL DEFAULT '',
    restored    BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS card_txns_date ON card_txns (use_date);
ALTER TABLE card_txns ADD COLUMN IF NOT EXISTS first_pay TEXT NOT NULL DEFAULT '';
ALTER TABLE card_txns ADD COLUMN IF NOT EXISTS principal INTEGER NOT NULL DEFAULT 0;
ALTER TABLE card_txns ADD COLUMN IF NOT EXISTS seq INTEGER NOT NULL DEFAULT -1;
ALTER TABLE card_txns ADD COLUMN IF NOT EXISTS bill TEXT NOT NULL DEFAULT '';
CREATE TABLE IF NOT EXISTS card_memos (
    txn_id     TEXT PRIMARY KEY,
    memo       TEXT NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS card_manual (
    txn_id     TEXT PRIMARY KEY,
    cat        TEXT NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS card_rules (
    id         TEXT PRIMARY KEY,
    priority   INTEGER NOT NULL,
    match_type TEXT NOT NULL DEFAULT 'partial',
    match_text TEXT NOT NULL,
    cat        TEXT NOT NULL,
    kind       TEXT NOT NULL DEFAULT 'ui',
    created_at TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS card_dup_log (
    id        TEXT PRIMARY KEY,
    card      TEXT NOT NULL,
    use_date  DATE NOT NULL,
    shop      TEXT NOT NULL,
    shop_raw  TEXT NOT NULL,
    amount    INTEGER NOT NULL,
    user_name TEXT NOT NULL DEFAULT '',
    pay       TEXT NOT NULL DEFAULT '',
    file      TEXT NOT NULL DEFAULT '',
    dup_at    TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS card_allow (
    dup_key TEXT PRIMARY KEY,
    cnt     INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS card_import_log (
    no      SERIAL PRIMARY KEY,
    at      TEXT NOT NULL,
    card    TEXT NOT NULL,
    file    TEXT NOT NULL,
    added   INTEGER NOT NULL,
    removed INTEGER,
    dup     INTEGER NOT NULL,
    err     INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS card_settings (
    id   INTEGER PRIMARY KEY CHECK (id = 1),
    body JSONB NOT NULL,
    seq  INTEGER NOT NULL
);
"""


# ── 接続（monitor14 と同じ書き方） ─────────────────────────
def _config(cfg=None):
    if cfg is None:
        from card_db_config import CARD_DB_CONFIG
        cfg = CARD_DB_CONFIG
    c = dict(cfg)
    c.setdefault("connect_timeout", 3)
    return c


class DBConnectError(Exception):
    """DBにつなげなかったときのエラー（PostgreSQL の日本語のメッセージを読める形にしたもの）。"""


def _connect(params):
    """psycopg2.connect の文字化け対策つき。日本語のエラー文（Shift_JIS）を読み直して DBConnectError にする。"""
    try:
        return psycopg2.connect(**params)
    except UnicodeDecodeError as e:
        raw = e.object if isinstance(e.object, (bytes, bytearray)) else b""
        text = bytes(raw).decode("cp932", errors="replace").strip()
        raise DBConnectError("PostgreSQL からのエラー: %s" % (text or e))


def _db_connect(cfg=None):
    """psycopg2 接続を作る唯一の入口（必ず connect_timeout 付き）。"""
    return _connect(_config(cfg))


@contextmanager
def _db_cursor(cfg=None):
    """使い方: with _db_cursor() as (conn, cur): ...  例外の有無に関わらず必ずクローズする。"""
    conn = _db_connect(cfg)
    try:
        cur = conn.cursor()
        try:
            yield conn, cur
        finally:
            try:
                cur.close()
            except Exception:
                pass
    finally:
        try:
            conn.close()
        except Exception:
            pass


# ── DBとテーブルの用意 ───────────────────────────────
def create_database(cfg=None):
    """DB「card_management」が無ければ作る（同じサーバーの postgres DB に一度つないで作成）。"""
    c = _config(cfg)
    name = c["dbname"]
    admin = dict(c, dbname="postgres")
    conn = _connect(admin)
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
            if cur.fetchone():
                return False
            cur.execute('CREATE DATABASE "%s" ENCODING \'UTF8\' TEMPLATE template0' % name.replace('"', ''))
            return True
    finally:
        conn.close()


def ensure_tables(cfg=None):
    """テーブルが無ければ作る（起動時に毎回呼んでよい）。"""
    with _db_cursor(cfg) as (conn, cur):
        cur.execute(SCHEMA)
        conn.commit()


# ── 読出し ─────────────────────────────────────────
def _d(v):
    return v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else str(v)


def load(cfg=None):
    """DBの内容を CardData にして返す。DBが空なら初期状態の CardData。"""
    data = card_logic.CardData()
    with _db_cursor(cfg) as (conn, cur):
        cur.execute("SELECT id, card, use_date, shop, shop_raw, amount, user_name, pay, file, imported_at, restored, first_pay, bill, principal, seq "
                    "FROM card_txns ORDER BY use_date, id")
        for r in cur.fetchall():
            t = {"id": r[0], "card": r[1], "date": _d(r[2]), "shop": r[3], "shop_raw": r[4], "amount": r[5],
                 "user": r[6], "pay": r[7], "file": r[8], "imported_at": r[9]}
            if r[10]:
                t["restored"] = True
            if r[11]:
                t["first_pay"] = r[11]
            if r[12]:
                t["bill"] = json.loads(r[12])
            if r[13]:
                t["principal"] = r[13]
            if r[14] is not None and r[14] >= 0:
                t["seq"] = r[14]
            data.txns.append(t)
        cur.execute("SELECT txn_id, memo FROM card_memos")
        data.memos = dict(cur.fetchall())
        cur.execute("SELECT txn_id, cat FROM card_manual")
        data.manual = dict(cur.fetchall())
        cur.execute("SELECT id, match_text, cat, created_at, updated_at FROM card_rules ORDER BY priority")
        for r in cur.fetchall():
            rule = {"id": r[0], "match": r[1], "cat": r[2], "ui": True, "added": r[3]}
            if r[4]:
                rule["updated"] = r[4]
            data.custom_rules.append(rule)
        cur.execute("SELECT id, card, use_date, shop, shop_raw, amount, user_name, pay, file, dup_at FROM card_dup_log ORDER BY dup_at, id")
        data.dups = [{"id": r[0], "card": r[1], "date": _d(r[2]), "shop": r[3], "shop_raw": r[4], "amount": r[5],
                      "user": r[6], "pay": r[7], "file": r[8], "dup_at": r[9]} for r in cur.fetchall()]
        cur.execute("SELECT dup_key, cnt FROM card_allow")
        data.allow = dict(cur.fetchall())
        cur.execute("SELECT at, card, file, added, removed, dup, err FROM card_import_log ORDER BY no DESC")
        data.log = [{"at": r[0], "card": r[1], "file": r[2], "add": r[3], "removed": r[4], "dup": r[5], "err": r[6]}
                    for r in cur.fetchall()]
        cur.execute("SELECT body, seq FROM card_settings WHERE id = 1")
        row = cur.fetchone()
        if row:
            data.settings = row[0] if isinstance(row[0], dict) else json.loads(row[0])
            data.seq = row[1]
    return data.ensure()


# ── 保存 ─────────────────────────────────────────
def save(data, cfg=None):
    """CardData をまるごと保存する（1つのトランザクションで入れ替え。途中で失敗したら何も変わらない）。
       明細は数百〜数千件の想定なので、取込・ルール追加・設定変更のたびに全体を保存してよい。"""
    with _db_cursor(cfg) as (conn, cur):
        try:
            cur.execute("TRUNCATE " + ", ".join(TABLES) + " RESTART IDENTITY")
            ex = psycopg2.extras.execute_values
            if data.txns:
                ex(cur, "INSERT INTO card_txns (id, card, use_date, shop, shop_raw, amount, user_name, pay, file, imported_at, restored, first_pay, bill, principal, seq) VALUES %s",
                   [(t["id"], t["card"], t["date"], t["shop"], t.get("shop_raw", t["shop"]), t["amount"], t.get("user", ""),
                     t.get("pay", ""), t.get("file", ""), t.get("imported_at", ""), bool(t.get("restored")), t.get("first_pay", ""),
                     json.dumps(t["bill"], ensure_ascii=False) if t.get("bill") else "", int(t.get("principal") or 0),
                     int(t["seq"]) if t.get("seq") is not None else -1)
                    for t in data.txns])
            if data.memos:
                ex(cur, "INSERT INTO card_memos (txn_id, memo) VALUES %s", list(data.memos.items()))
            if data.manual:
                ex(cur, "INSERT INTO card_manual (txn_id, cat) VALUES %s", list(data.manual.items()))
            if data.custom_rules:
                ex(cur, "INSERT INTO card_rules (id, priority, match_text, cat, kind, created_at, updated_at) VALUES %s",
                   [(r["id"], i, r["match"], r["cat"], "ui", r.get("added", ""), r.get("updated", ""))
                    for i, r in enumerate(data.custom_rules)])
            if data.dups:
                ex(cur, "INSERT INTO card_dup_log (id, card, use_date, shop, shop_raw, amount, user_name, pay, file, dup_at) VALUES %s",
                   [(d["id"], d["card"], d["date"], d["shop"], d.get("shop_raw", d["shop"]), d["amount"], d.get("user", ""),
                     d.get("pay", ""), d.get("file", ""), d.get("dup_at", "")) for d in data.dups])
            if data.allow:
                ex(cur, "INSERT INTO card_allow (dup_key, cnt) VALUES %s", list(data.allow.items()))
            if data.log:
                ex(cur, "INSERT INTO card_import_log (at, card, file, added, removed, dup, err) VALUES %s",
                   [(l["at"], l["card"], l["file"], l["add"], l.get("removed"), l["dup"], l["err"]) for l in reversed(data.log)])
            cur.execute("INSERT INTO card_settings (id, body, seq) VALUES (1, %s, %s)",
                        (json.dumps(data.settings, ensure_ascii=False), data.seq))
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def save_memo(txn_id, memo, cfg=None):
    """メモ1件だけを保存する（一覧で打ち込むたびに呼ぶ軽い保存）。空なら削除。"""
    with _db_cursor(cfg) as (conn, cur):
        if memo:
            cur.execute("INSERT INTO card_memos (txn_id, memo) VALUES (%s, %s) "
                        "ON CONFLICT (txn_id) DO UPDATE SET memo = EXCLUDED.memo, updated_at = now()", (txn_id, memo))
        else:
            cur.execute("DELETE FROM card_memos WHERE txn_id = %s", (txn_id,))
        conn.commit()


def counts(cfg=None):
    """各テーブルの件数（動作確認用）。"""
    out = {}
    with _db_cursor(cfg) as (conn, cur):
        for t in TABLES:
            cur.execute("SELECT COUNT(*) FROM " + t)
            out[t] = cur.fetchone()[0]
    return out


# ── 書き出しと読み込み（設定タブ「7 データの保管」） ─────────────────
def to_export(data):
    """CardData を JSON にできる辞書にする。"""
    return {"format": "card_management", "version": 1, "txns": data.txns, "dups": data.dups, "log": data.log,
            "allow": data.allow, "memos": data.memos, "manual": data.manual,
            "custom_rules": data.custom_rules, "settings": data.settings, "seq": data.seq}


_PREVIEW_SETTINGS = {"defaultTarget": "default_target", "carryStart": "carry_start", "weekStart": "week_start",
                     "catDefault": "cat_default", "catTargets": "cat_targets", "carryMonth": "carry_month",
                     "carryWeek": "carry_week", "analysisCats": "analysis_cats", "catAlias": "cat_alias"}


def from_export(obj):
    """書き出したJSON（このアプリ、またはプレビュー）を CardData に戻す。"""
    if not isinstance(obj, dict) or not isinstance(obj.get("txns"), list) or "settings" not in obj:
        raise ValueError("このツールのバックアップではないようです。")
    d = card_logic.CardData()
    preview = obj.get("format") != "card_management"

    def txn(t):
        t = dict(t)
        if preview:
            if "shopRaw" in t:
                t["shop_raw"] = t.pop("shopRaw")
            if "importedAt" in t:
                t["imported_at"] = t.pop("importedAt")
            if "dupAt" in t:
                t["dup_at"] = t.pop("dupAt")
        return t

    d.txns = [txn(t) for t in obj["txns"]]
    d.dups = [txn(t) for t in obj.get("dups", [])]
    d.log = list(obj.get("log", []))
    d.allow = dict(obj.get("allow", {}))
    d.memos = dict(obj.get("memos", {}))
    d.manual = dict(obj.get("manual", {}))
    d.custom_rules = list(obj.get("custom_rules", obj.get("customRules", [])))
    st = dict(obj["settings"])
    if preview:
        st = {_PREVIEW_SETTINGS.get(k, k): v for k, v in st.items()}
    d.settings = st
    d.seq = int(obj.get("seq", 1))
    if d.txns:      # 通し番号が既存のIDより小さくならないようにする
        nums = [int(t["id"][1:]) for t in d.txns + d.dups if str(t.get("id", ""))[1:].isdigit()]
        d.seq = max([d.seq] + [n + 1 for n in nums])
    return d.ensure()
