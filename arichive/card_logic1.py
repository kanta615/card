# -*- coding: utf-8 -*-
# =============================================
# card_logic.py
# 更新日: 2026-10-10
# 変更履歴:
#   2026-10-10 v0.1 新規作成。プレビュー v1.0（card_monitor_preview.html）の JS の Logic を Python へ移植。
#                   店名の正規化、仕分け（手動修正 > 画面で追加したルール > 追加ルール > 初期ルール）、
#                   置き換え方式の取込計画、分割払いの支払月按分、目標・繰越・週の区切り、
#                   達成率・残り・バーの色と理想ライン、重要タグ、区分名の変更をここに一本化。
#   2026-10-11 v0.2 設定タブの変更（目標・繰越・重要タグ・週の始まり・分析科目・区分・表示）を
#                   update_settings() に集約。入力の確かめ（最重要は重要以上など）もここで行う。
#   2026-10-11 v0.3 表示の初期値を「light」（シルバー系）に。古いデータの「auto」も light として扱う。
# =============================================
"""Card Management のロジック層（唯一の判定・計算の置き場所）。

画面（Card Management.py の HTML/JS）・読込（csv_loader.py）・保存（storage.py）は
ロジックを持たず、ここが返した値を表示・保存するだけにする（FX でいうインジの役割）。
日付はすべて 'YYYY-MM-DD' の文字列、月は 'YYYY-MM' の文字列で扱う。
"""
import copy
import math
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime

import csv_loader

CARDS = {"rakuten": "楽天", "aeon": "イオン"}
UNCAT = "未分類"
CATEGORIES = ["食費", "日用品", "交通費", "衣料", "交際費", "サブスク", "事業経費",
              "嗜好品", "車両費", "通信費", "生活費", "医療"]

# 勘定ルール（上から順に照合し、最初に一致したもので決める。照合は正規化後の店名に対する部分一致）
RULES = [
    # 追加ルール（初期ルールより優先）
    {"id": "R27", "match": "クリーマ", "cat": "衣料"},
    {"id": "R28", "match": "阪神・にしのみや", "cat": "食費"},
    {"id": "R29", "match": "イー デパート", "cat": "交際費"},
    {"id": "R30", "match": "スクエア ウミノキ", "cat": "嗜好品"},
    {"id": "R31", "match": "モンテメール", "cat": "生活費"},
    {"id": "R32", "match": "エビスタ", "cat": "食費"},
    {"id": "R33", "match": "ららぽーと甲子園", "cat": "生活費"},
    {"id": "R34", "match": "ヤマダストア", "cat": "食費"},
    {"id": "R35", "match": "ANTHROPIC", "cat": "サブスク"},
    {"id": "R36", "match": "スクエア マジア", "cat": "嗜好品"},
    {"id": "R37", "match": "CLUB GNU", "cat": "嗜好品"},
    # 初期ルール
    {"id": "R01", "match": "ヒヨウゴイカダイガクビヨ", "cat": "医療"},
    {"id": "R02", "match": "ダイエー", "cat": "食費"},
    {"id": "R03", "match": "ライフ", "cat": "食費"},
    {"id": "R04", "match": "ビツグビーンズ", "cat": "食費"},
    {"id": "R05", "match": "ギヨウムスーパー", "cat": "食費"},
    {"id": "R06", "match": "セブンーイレブン", "cat": "食費"},
    {"id": "R07", "match": "ファミリーマート", "cat": "食費"},
    {"id": "R08", "match": "ローソン", "cat": "食費"},
    {"id": "R09", "match": "ブーランジエリー", "cat": "食費"},
    {"id": "R10", "match": "タリーズ", "cat": "食費"},
    {"id": "R11", "match": "ウーバーイーツ", "cat": "食費"},
    {"id": "R12", "match": "オトワズシ", "cat": "食費"},
    {"id": "R13", "match": "ウエルシア", "cat": "日用品"},
    {"id": "R14", "match": "ダイソー", "cat": "日用品"},
    {"id": "R15", "match": "ニトリ", "cat": "日用品"},
    {"id": "R16", "match": "無印良品", "cat": "日用品"},
    {"id": "R17", "match": "ジーユー", "cat": "日用品"},
    {"id": "R18", "match": "アマゾン", "cat": "日用品"},
    {"id": "R19", "match": "ゴーアプリ", "cat": "交通費"},
    {"id": "R20", "match": "タイムズカー", "cat": "車両費"},
    {"id": "R21", "match": "ドコモ", "cat": "通信費"},
    {"id": "R22", "match": "povo", "cat": "通信費"},
    {"id": "R23", "match": "ネツトフリツクス", "cat": "サブスク"},
    {"id": "R24", "match": "NETFLIX", "cat": "サブスク"},
    {"id": "R25", "match": "アツプルドツトコム", "cat": "サブスク"},
    {"id": "R26", "match": "ロリポツプ", "cat": "事業経費"},
]
MANUAL_RULE = {"id": "手動", "match": "", "manual": True}

# 達成率の色帯（グレーは100%超の禁止エリア専用）
BANDS = [
    {"from": 0, "to": 15, "color": "#7B5CD6"}, {"from": 15, "to": 30, "color": "#4F5BD5"},
    {"from": 30, "to": 50, "color": "#2F8FE0"}, {"from": 50, "to": 70, "color": "#2BB673"},
    {"from": 70, "to": 85, "color": "#F2C230"}, {"from": 85, "to": 93, "color": "#F28C28"},
    {"from": 93, "to": 100, "color": "#E5484D"},
]
FORBID_COLOR = "forbid"     # 画面側で禁止エリア（グレーの斜線）として描く印
PCT_ZERO_TARGET = 999       # 目標0円で利用がある場合の印


def default_settings():
    return {
        "default_target": 300000, "targets": {},
        "carry_month": True, "carry_week": True, "carry_start": "2026-09",
        "week_start": 1,                         # 1=月曜始まり、0=日曜始まり
        "important": 30000, "top": 100000,
        "cat_default": {"食費": 170000, "日用品": 40000, "嗜好品": 10000, "生活費": 10000},
        "cat_targets": {},
        "categories": list(CATEGORIES),
        "analysis_cats": ["食費", "日用品", "嗜好品", "生活費"],
        "cat_alias": {},                         # 区分名の変更（元の名前 → いまの名前）
        "theme": "light",
    }


@dataclass
class CardData:
    """保存されるデータ一式（storage.py が DB と相互変換する）。"""
    txns: list = field(default_factory=list)          # 明細
    dups: list = field(default_factory=list)          # ファイル内の重複で外した明細
    log: list = field(default_factory=list)           # 取込の履歴（新しい順）
    allow: dict = field(default_factory=dict)         # 復元で許可した重複キー → 許可件数
    memos: dict = field(default_factory=dict)         # 明細ID → メモ
    manual: dict = field(default_factory=dict)        # 明細ID → 手動で決めた区分
    custom_rules: list = field(default_factory=list)  # ルールタブで追加したルール（新しい順）
    settings: dict = field(default_factory=default_settings)
    seq: int = 1                                      # 明細IDの通し番号

    def ensure(self):
        """古いデータにも設定項目をそろえる。"""
        base = default_settings()
        for k, v in base.items():
            self.settings.setdefault(k, copy.deepcopy(v))
        if self.settings.get("theme") not in ("light", "dark"):
            self.settings["theme"] = "light"
        return self


# ── 小道具 ───────────────────────────────────────────
def js_round(x):
    """JS の Math.round と同じ丸め（0.5 は正の方向へ）。プレビューと数字を一致させるため。"""
    return math.floor(x + 0.5)


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def to_date(s):
    return date(int(s[0:4]), int(s[5:7]), int(s[8:10]))


def ym_of(d):
    return d[:7]


def dim(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    nxt = date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    return (nxt - date(y, m, 1)).days


def prev_ym(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return "%d-12" % (y - 1) if m == 1 else "%d-%02d" % (y, m - 1)


def next_ym(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return "%d-01" % (y + 1) if m == 12 else "%d-%02d" % (y, m + 1)


def month_range(ym):
    return "%s-01" % ym, "%s-%02d" % (ym, dim(ym))


def js_dow(d):
    """曜日（JS と同じく 日=0〜土=6）。"""
    return (to_date(d).weekday() + 1) % 7


# ── 店名の正規化・形式の判定・重複キー ─────────────────────
def norm_shop(s):
    # 半角ハイフンの長音（ダイエ-）だけを「ー」に直す。全角の区切り（ヤマダストア－）はそのまま
    t = re.sub(r"([\u30A0-\u30FF\uFF66-\uFF9F])-", r"\1ー", s)
    t = unicodedata.normalize("NFKC", t)
    t = re.sub(r"^JCB国内利用\s*JCB\s*", "", t)
    t = re.sub(r"(\s+\d{4,})+$", "", t)          # 末尾の店舗番号（複数並ぶ場合も）
    return re.sub(r"\s+", " ", t).strip()


def detect_format(text):
    """ファイルの形式を見分ける（取込枠の取り違え検知）。'rakuten' / 'aeon' / None"""
    L = [x.strip() for x in csv_loader.lines(text) if x.strip()]
    if not L:
        return None
    if re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", L[0]):
        return "rakuten"
    if len(L) > 1 and re.fullmatch(r"\d{4}年\d{1,2}月\d{1,2}日", L[1]):
        return "aeon"
    return None


def txn_key(r):
    """重複判定キー：カード種別＋利用日＋店名＋金額（イオンは利用者も）。"""
    return "|".join([r["card"], r["date"], r["shop"], str(r["amount"]),
                     r.get("user", "") if r["card"] == "aeon" else ""])


# ── 仕分け ──────────────────────────────────────────
def alias(data, cat):
    return data.settings["cat_alias"].get(cat, cat)


def all_rules(data):
    return list(data.custom_rules) + RULES


def rule_kind(r):
    if r.get("ui"):
        return "画面で追加"
    return "追加" if int(r["id"][1:]) >= 27 else "初期"


def classify(data, t):
    """戻り値: {'cat': 区分, 'rule': 当てはまったルール（手動なら MANUAL_RULE、なしなら None）}"""
    if t.get("id") and t["id"] in data.manual:
        return {"cat": data.manual[t["id"]], "rule": MANUAL_RULE}
    s = t["shop"].lower()
    for r in all_rules(data):
        if unicodedata.normalize("NFKC", r["match"]).lower() in s:
            return {"cat": alias(data, r["cat"]), "rule": r}
    return {"cat": UNCAT, "rule": None}


def add_rule(data, shop, cat):
    """ルールタブで区分を変えたとき（同じ店すべて）：その店名の部分一致ルールを先頭に追加する。"""
    r = next((x for x in data.custom_rules if x["match"] == shop), None)
    if r:
        r["cat"], r["updated"] = cat, now_str()
        data.custom_rules = [r] + [x for x in data.custom_rules if x is not r]
    else:
        nxt = 1 + max([0] + [int(x["id"][1:]) for x in all_rules(data)])
        r = {"id": "R%02d" % nxt, "match": shop, "cat": cat, "ui": True, "added": now_str()}
        data.custom_rules.insert(0, r)
    hits = sum(1 for t in data.txns if classify(data, t)["rule"] is r)
    return {"rule": r, "hits": hits}


def set_manual(data, txn_id, cat):
    data.manual[txn_id] = cat


def clear_manual(data, txn_id):
    data.manual.pop(txn_id, None)


def rule_stats(data):
    rules = all_rules(data)
    st = {id(r): {"n": 0, "sum": 0} for r in rules}
    for t in data.txns:
        r = classify(data, t)["rule"]
        if r is not None and id(r) in st:
            st[id(r)]["n"] += 1
            st[id(r)]["sum"] += t["amount"]
    return [{"rule": r, "kind": rule_kind(r), "cat": alias(data, r["cat"]), **st[id(r)]} for r in rules]


def by_category(data, txns):
    m = {}
    for t in txns:
        c = classify(data, t)["cat"]
        g = m.setdefault(c, {"cat": c, "n": 0, "sum": 0})
        g["n"] += 1
        g["sum"] += t["amount"]
    return sorted(m.values(), key=lambda g: (g["cat"] == UNCAT, -g["sum"]))


def group_by_category(data, txns):
    out = []
    for g in by_category(data, txns):
        items = [t for t in txns if classify(data, t)["cat"] == g["cat"]]
        items.sort(key=lambda t: (t["date"], t["amount"]), reverse=True)
        out.append({**g, "items": items})
    return out


# ── 取込（置き換え方式） ───────────────────────────────
def plan_import(data, card, file_name, text):
    """ファイルの期間内にある同じカードの明細を外し、ファイルの内容で入れ替える計画を作る（保存はしない）。"""
    fmt = detect_format(text)
    if fmt is None:
        return {"ok": False, "message": "このファイルは楽天・イオンどちらの明細形式とも一致しません。ダウンロードしたファイルか確認してください。"}
    if fmt != card:
        return {"ok": False, "message": "このファイルは%sカードの形式です。%sカードの枠に入れてください。" % (CARDS[fmt], CARDS[fmt])}
    recs0, errors = csv_loader.read_card(card, text)
    if not recs0:
        return {"ok": False, "message": "読み取れる明細がありませんでした。"}
    recs = [dict(r, card=card, shop=norm_shop(r["shop_raw"]), file=file_name) for r in recs0]
    d_from = min(r["date"] for r in recs)
    d_to = max(r["date"] for r in recs)
    remove = [x for x in data.txns if x["card"] == card and d_from <= x["date"] <= d_to]
    # ファイル内の重複（同じ内容が2行）は1件だけ残す。復元で許可した分は残す
    have, add, dup = {}, [], []
    for r in recs:
        k = txn_key(r)
        if have.get(k, 0) >= 1 + data.allow.get(k, 0):
            dup.append(r)
        else:
            add.append(r)
            have[k] = have.get(k, 0) + 1
    # メモ・手動修正の引き継ぎ先を、同じ内容の明細で探す
    pool = {}
    for x in remove:
        pool.setdefault(txn_key(x), []).append(x)
    for r in add:
        q = pool.get(txn_key(r))
        if q:
            r["from"] = q.pop(0)["id"]
    kept = {r["from"] for r in add if r.get("from")}
    lost = [x for x in remove if x["id"] not in kept and (x["id"] in data.memos or x["id"] in data.manual)]
    carried = sum(1 for r in add if r.get("from") and (r["from"] in data.memos or r["from"] in data.manual))
    return {"ok": True, "card": card, "file": file_name, "from": d_from, "to": d_to,
            "add": add, "dup": dup, "remove": remove, "lost": lost, "carried": carried, "errors": errors}


def commit_import(data, plan, at=None):
    """plan_import の計画を data に反映する（storage.py が保存する）。"""
    at = at or now_str()
    ids = {x["id"] for x in plan["remove"]}
    data.txns = [x for x in data.txns if x["id"] not in ids]
    for r in plan["add"]:
        rec = {k: v for k, v in r.items() if k != "from"}
        nid = "t%d" % data.seq
        data.seq += 1
        src = r.get("from")
        if src:
            if src in data.memos:
                data.memos[nid] = data.memos[src]
            if src in data.manual:
                data.manual[nid] = data.manual[src]
        data.txns.append(dict(rec, id=nid, imported_at=at))
    for i in ids:
        data.memos.pop(i, None)
        data.manual.pop(i, None)
    for r in plan["dup"]:
        rec = {k: v for k, v in r.items() if k != "from"}
        data.dups.append(dict(rec, id="d%d" % data.seq, dup_at=at))
        data.seq += 1
    data.log.insert(0, {"at": at, "card": plan["card"], "file": plan["file"], "add": len(plan["add"]),
                        "removed": len(plan["remove"]), "dup": len(plan["dup"]), "err": len(plan["errors"])})


def restore_dup(data, dup_id):
    """ファイル内の重複で外した明細を戻す。以後そのキーは1件多く許可する。"""
    i = next((k for k, d in enumerate(data.dups) if d["id"] == dup_id), None)
    if i is None:
        return False
    d = data.dups.pop(i)
    k = txn_key(d)
    data.allow[k] = data.allow.get(k, 0) + 1
    rec = {kk: v for kk, v in d.items() if kk not in ("id", "dup_at")}
    data.txns.append(dict(rec, id="t%d" % data.seq, restored=True, imported_at=now_str()))
    data.seq += 1
    return True


def last_date(data, card):
    ds = [x["date"] for x in data.txns if x["card"] == card]
    return max(ds) if ds else None


# ── 分割払い（2回以上は支払月に按分） ─────────────────────
def pay_count(t):
    m = re.search(r"(\d+)\s*回", str(t.get("pay") or ""))
    return int(m.group(1)) if m else 1


def first_pay_ym(t):
    """楽天：利用月の翌月27日。イオン：10日締め・翌月2日払い（11日以降は翌々月）。"""
    ym = next_ym(ym_of(t["date"]))
    if t["card"] == "aeon" and int(t["date"][8:10]) > 10:
        ym = next_ym(ym)
    return ym


def ledger(data):
    """集計用の明細（分割払いを支払月に按分したもの）。一覧の表示は元の data.txns を使う。"""
    out = []
    for t in data.txns:
        n = pay_count(t)
        if n <= 1:
            out.append(t)
            continue
        ym, day = first_pay_ym(t), ("02" if t["card"] == "aeon" else "27")
        part = t["amount"] // n
        for k in range(1, n + 1):
            amt = t["amount"] - part * (n - 1) if k == 1 else part
            out.append(dict(t, date="%s-%s" % (ym, day), amount=amt, split={"k": k, "n": n, "used": t["date"]}))
            ym = next_ym(ym)
    return out


# ── 期間・目標・繰越 ─────────────────────────────────
def months(data, today):
    s = {ym_of(t["date"]) for t in ledger(data)}
    s.add(ym_of(today))
    return sorted(s)


def nav_month(data, today, ym, step):
    ms = months(data, today)
    cur = ym if ym in ms else (ym_of(today) if ym_of(today) in ms else ms[-1])
    i = min(len(ms) - 1, max(0, ms.index(cur) + step))
    return {"ym": ms[i], "has_prev": i > 0, "has_next": i < len(ms) - 1}


def actual(data, d_from, d_to, cats=None):
    """期間の利用額。cats を渡すとその区分だけ。"""
    tot = 0
    for t in ledger(data):
        if d_from <= t["date"] <= d_to and (cats is None or classify(data, t)["cat"] in cats):
            tot += t["amount"]
    return tot


def base_target(data, ym):
    s = data.settings
    return s["targets"].get(ym, s["default_target"])


def month_target(data, ym):
    base = base_target(data, ym)
    s = data.settings
    if not s["carry_month"] or ym <= s["carry_start"]:
        return {"base": base, "carry": 0, "target": base}
    p = prev_ym(ym)
    prev = month_target(data, p)
    carry = prev["target"] - actual(data, *month_range(p))
    return {"base": base, "carry": carry, "target": base + carry}


def cat_base(data, ym, cat):
    s = data.settings
    v = s["cat_targets"].get(ym, {}).get(cat)
    return v if v is not None else s["cat_default"].get(cat, 0)


def cat_month_target(data, ym, cat):
    base = cat_base(data, ym, cat)
    s = data.settings
    if not s["carry_month"] or ym <= s["carry_start"]:
        return {"base": base, "carry": 0, "target": base}
    p = prev_ym(ym)
    prev = cat_month_target(data, p, cat)
    carry = prev["target"] - actual(data, *month_range(p), cats=[cat])
    return {"base": base, "carry": carry, "target": base + carry}


def ref_date(ym, today):
    a, b = month_range(ym)
    if today < a:
        return None
    return b if today > b else today


def weeks(data, ym, m_target, ref, cats=None):
    """月を週に分け、各週の目標（日割り＋前週の繰越）・実績・残り・達成率を返す。"""
    n = dim(ym)
    ws = []
    for d in range(1, n + 1):
        ds = "%s-%02d" % (ym, d)
        if d == 1 or js_dow(ds) == data.settings["week_start"]:
            ws.append({"start": ds, "end": ds, "days": 0})
        ws[-1]["end"] = ds
        ws[-1]["days"] += 1
    acc = 0
    for i, w in enumerate(ws):
        w["base"] = m_target - acc if i == len(ws) - 1 else js_round(m_target * w["days"] / n)
        acc += w["base"]
    for i, w in enumerate(ws):
        w["no"] = i + 1
        w["state"] = "future" if (ref is None or ref < w["start"]) else ("past" if ref > w["end"] else "cur")
        w["actual"] = actual(data, w["start"], w["end"], cats)
        prev = ws[i - 1] if i > 0 else None
        w["carry"] = (prev["target"] - prev["actual"]) if (data.settings["carry_week"] and prev and prev["state"] == "past") else 0
        w["target"] = w["base"] + w["carry"]
        w["remain"] = w["target"] - w["actual"]
        w["pct"] = pct(w["actual"], w["target"])
    return ws


def pct(used, target):
    if target > 0:
        return used / target * 100
    return PCT_ZERO_TARGET if used > 0 else 0


def month_summary(data, ym, today):
    """ダッシュボードの月間・今週・全週・カード別。"""
    mt = month_target(data, ym)
    a, b = month_range(ym)
    act = actual(data, a, b)
    ref = ref_date(ym, today)
    elapsed = int(ref[8:10]) if ref else 0
    ws = weeks(data, ym, mt["target"], ref)
    cur = next((w for w in ws if w["state"] == "cur"), ws[-1])
    led = [t for t in ledger(data) if a <= t["date"] <= b]
    by_card = [{"card": c, "sum": sum(t["amount"] for t in led if t["card"] == c),
                "n": sum(1 for t in led if t["card"] == c)} for c in CARDS]
    return dict(mt, actual=act, remain=mt["target"] - act, pct=pct(act, mt["target"]),
                ideal_pct=elapsed / dim(ym) * 100, ref=ref, weeks=ws, cur=cur, by_card=by_card)


def analysis_cats(data):
    s = data.settings
    return [c for c in s["analysis_cats"] if c in s["categories"]]


def default_week(data, ym, today):
    ws = weeks(data, ym, 0, ref_date(ym, today))
    for i, w in enumerate(ws):
        if w["state"] == "cur":
            return i
    return 0 if all(w["state"] == "future" for w in ws) else len(ws) - 1


def week_block(data, ym, today, cats, wk_index):
    """週間分析の1本分（科目1つ、または複数科目の合計）。"""
    base = sum(cat_month_target(data, ym, c)["base"] for c in cats)
    target = sum(cat_month_target(data, ym, c)["target"] for c in cats)
    ref = ref_date(ym, today)
    ws = weeks(data, ym, target, ref, cats)
    w = ws[min(len(ws) - 1, max(0, wk_index))]
    ideal = None
    if w["state"] == "cur":
        ideal = (int(ref[8:10]) - int(w["start"][8:10]) + 1) / w["days"] * 100
    return dict(w, month_base=base, month_target=target, ideal_pct=ideal)


def month_block(data, ym, today, cats):
    """月間分析の1本分。"""
    mts = [cat_month_target(data, ym, c) for c in cats]
    base, carry, target = (sum(m[k] for m in mts) for k in ("base", "carry", "target"))
    ref = ref_date(ym, today)
    a, b = month_range(ym)
    act = actual(data, a, b, cats)
    state = "future" if ref is None else ("cur" if ref < b else "past")
    return {"base": base, "carry": carry, "target": target, "actual": act, "remain": target - act,
            "state": state, "pct": pct(act, target),
            "ideal_pct": int(ref[8:10]) / dim(ym) * 100 if state == "cur" else None}


def important(data, ym):
    a, b = month_range(ym)
    s = data.settings
    lst = [t for t in ledger(data) if a <= t["date"] <= b]
    tagged = [dict(t, level="最重要" if t["amount"] >= s["top"] else "重要") for t in lst if t["amount"] >= s["important"]]
    tagged.sort(key=lambda t: -t["amount"])
    largest = sorted(lst, key=lambda t: -t["amount"])[:5]
    return {"tagged": tagged, "largest": largest}


# ── レインボーバー ─────────────────────────────────────
def band_color(p):
    if p > 100:
        return FORBID_COLOR
    for b in BANDS:
        if p < b["to"]:
            return b["color"]
    return BANDS[-1]["color"]


def bar_model(p):
    """バーの塗り分け。0〜100%は色帯、100〜150%はグレー（禁止エリア）。"""
    p = max(0, p)
    segs = [{"from": b["from"], "to": min(b["to"], p), "color": b["color"]} for b in BANDS if b["from"] < min(p, 100)]
    return {"segs": segs, "over": min(p, 150) if p > 100 else None, "beyond": p > 150}


# ── 設定 ──────────────────────────────────────────
def rename_category(data, old, new):
    s = data.settings
    new = new.strip()
    if not new or new == old or new in s["categories"]:
        return False
    for k in list(s["cat_alias"]):
        if s["cat_alias"][k] == old:
            s["cat_alias"][k] = new
    if any(r["cat"] == old for r in RULES) and old not in s["cat_alias"]:
        s["cat_alias"][old] = new
    for r in data.custom_rules:
        if r["cat"] == old:
            r["cat"] = new
    for i in list(data.manual):
        if data.manual[i] == old:
            data.manual[i] = new
    s["categories"] = [new if c == old else c for c in s["categories"]]
    s["analysis_cats"] = [new if c == old else c for c in s["analysis_cats"]]
    if old in s["cat_default"]:
        s["cat_default"][new] = s["cat_default"].pop(old)
    for m in s["cat_targets"].values():
        if old in m:
            m[new] = m.pop(old)
    return True


def target_check(data):
    s = data.settings
    total = sum(s["cat_default"].get(c, 0) for c in s["categories"])
    return {"sum": total, "over": total > s["default_target"]}


def update_settings(data, ym, action, p):
    """設定タブ・各分析タブからの変更をまとめて受ける。戻り値: (成功したか, 画面に出す文)"""
    s = data.settings

    def num(v):
        if v in (None, ""):
            return None
        try:
            return max(0, int(v))
        except (TypeError, ValueError):
            return None

    if action == "targets":
        for k, v in (p.get("defaults") or {}).items():
            v = num(v)
            if k == "__all":
                if v is not None:
                    s["default_target"] = v
            elif v is None:
                s["cat_default"].pop(k, None)
            else:
                s["cat_default"][k] = v
        for k, v in (p.get("month") or {}).items():
            v = num(v)
            if k == "__all":
                if v is None:
                    s["targets"].pop(ym, None)
                else:
                    s["targets"][ym] = v
            else:
                m = s["cat_targets"].setdefault(ym, {})
                if v is None:
                    m.pop(k, None)
                else:
                    m[k] = v
        return True, "目標を保存しました。"
    if action == "month_target":            # ダッシュボードの「月間目標（基本）」
        v = num(p.get("value"))
        if v is None:
            return False, "金額を数字で入れてください。"
        s["targets"][ym] = v
        return True, "月間目標を保存しました。"
    if action == "cat_target":              # 週間・月間分析の各ブロックの「月間目標」
        v = num(p.get("value"))
        if v is None:
            return False, "金額を数字で入れてください。"
        s["cat_targets"].setdefault(ym, {})[p["cat"]] = v
        return True, "%sの月間目標を保存しました。" % p["cat"]
    if action == "carry":
        for k in ("carry_month", "carry_week"):
            if k in p:
                s[k] = bool(p[k])
        if p.get("carry_start"):
            s["carry_start"] = p["carry_start"]
        return True, "繰越の設定を変えました。"
    if action == "important":
        a, b = num(p.get("important")), num(p.get("top"))
        if a is None or b is None:
            return False, "金額を数字で入れてください。"
        if b < a:
            return False, "最重要の金額は、重要の金額以上にしてください。"
        s["important"], s["top"] = a, b
        return True, "重要タグの金額を保存しました。"
    if action == "week_start":
        s["week_start"] = 0 if int(p.get("value", 1)) == 0 else 1
        return True, "週の始まりを変えました。"
    if action == "theme":
        if p.get("value") in ("light", "dark"):
            s["theme"] = p["value"]
        return True, "表示を変えました。"
    if action == "analysis_toggle":
        c, on = p["cat"], bool(p.get("on"))
        ac = analysis_cats(data)
        s["analysis_cats"] = (ac + [c]) if on and c not in ac else [x for x in ac if x != c or on]
        return True, "分析に出す科目を変えました。"
    if action == "analysis_move":
        s["analysis_cats"] = _move(analysis_cats(data), int(p["index"]), int(p["dir"]))
        return True, "並び順を変えました。"
    if action == "category_move":
        s["categories"] = _move(s["categories"], int(p["index"]), int(p["dir"]))
        return True, "区分の並び順を変えました。"
    if action == "category_rename":
        if rename_category(data, p["old"], p["new"]):
            return True, "区分「%s」を「%s」に変えました。" % (p["old"], p["new"].strip())
        return False, "その名前は使えません（空欄か、同じ名前の区分があります）。"
    if action == "category_add":
        v = (p.get("name") or "").strip()
        if not v or v in s["categories"]:
            return False, "新しい区分の名前を入れてください（同じ名前は追加できません）。"
        s["categories"].append(v)
        return True, "区分「%s」を追加しました。ルールタブの区分の選択肢に出ます。" % v
    return False, "不明な操作です。"


def _move(arr, i, d):
    j = i + d
    if not (0 <= i < len(arr)) or not (0 <= j < len(arr)):
        return list(arr)
    a = list(arr)
    a[i], a[j] = a[j], a[i]
    return a
