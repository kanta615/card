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
#   2026-10-11 v0.4 支払の予定（支払日ごとの金額、次回支払）と、先月・昨年との比較を追加。
#                   支払日：楽天は末日締め・翌月27日、イオンは10日締め・翌月2日。土日なら翌月曜にずらす（祝日は未対応）。
#   2026-10-11 v0.5 カレンダーは「利用日ごとの利用額」を出す方針に変更（daily_usage を追加）。
#                   月ナビは支払の予定月まで広げるのをやめ、利用のある月〜今月に戻した。
#   2026-10-11 v0.6 区分に「ドラッグストア」「保険」を追加（既存のデータにも1回だけ追加）。
#                   カレンダーの金額の色分け（1万円超・2万円超）の判定 day_level() を追加。
#   2026-10-11 v0.7 締め日ごとの集計 billing()（楽天：1日〜末日、イオン：11日〜翌月10日）と、
#                   食費1回分 food_per_meal()（過去60日の食費 ÷ 60日 ÷ 3回）を追加。
#   2026-10-11 v0.8 楽天e-NAVIの明細CSVに対応。置き換える期間は1回払いの利用日だけで決め、
#                   分割払い（購入日が昔）は同じ購入だけを入れ替える。分割払いの1回目の支払月を明細から読む（first_pay）。
#                   締め日ごとの集計に、その支払日に払う分割払いの分を足すようにした。
#                   e-NAVIで増えた本人分のルール E01〜E06 を追加（保険3本・オプテージ・電気・ガス）。
#                   「エネクスライフサービスデンキ」が「ライフ」（食費）に当たらないよう、ライフより上に置く。
#   2026-10-11 v0.9 区分「Amazon」を追加し、アマゾンのルール（R18）を Amazon に。区分「医療」を「医療費」に改名。
#                   区分の並びを指定の順に変更し、明細タブ・ルールタブの区分の並びをこの順に固定（金額順をやめた）。
#                   既存のデータにも1回だけ反映する。イオンの「ご利用明細」CSV（meisai202609.csv）の形式判定を追加。
#   2026-10-11 v1.0 クリップボード（e-NAVIの明細ページのコピー）からの取込に対応（plan_import に reader を渡せるようにした）。
#                   分割払いは「同じ利用日・店名・回数」を同じ購入とみなす。ページのコピーの分割払い（支払総額が無い）は、
#                   すでにある分割払い（CSVで取り込んだもの）を上書きしない。
#   2026-10-11 v1.2 分析に出す科目の初期値を「食費・Amazon・ドラッグストア・日用品・生活費」に（既存のデータにも1回だけ反映）。
#                   その科目を使った日数 use_days() を追加（月間分析の「利用回数」）。
#   2026-10-11 v1.1 取込の計画に「ファイル（コピー）に無いので外れる明細」（dropped）を追加。
#                   コピーが一部だけだったときに、消える明細を確定前に確かめられるようにするため。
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
CATEGORIES = ["食費", "ドラッグストア", "Amazon", "嗜好品", "日用品", "生活費", "事業経費", "交通費",
              "車両費", "医療費", "通信費", "保険", "サブスク", "衣料", "交際費"]
# 2026-10-11 に指定された並び（既存のデータにも1回だけ反映する。ここに無い区分は後ろに元の順で並べる）
CATEGORY_ORDER_V2 = ["食費", "ドラッグストア", "Amazon", "嗜好品", "日用品", "生活費", "事業経費", "交通費",
                     "車両費", "医療費", "通信費", "保険", "サブスク"]
# あとから足した区分（既存のデータには1回だけ追加する。区分名を変えたあとに勝手に戻らないよう印を付ける）
ADDED_CATEGORIES = [("ドラッグストア", "日用品"), ("保険", "医療費"), ("Amazon", "ドラッグストア")]     # (追加する区分, この区分のすぐ後ろに置く)

# 週間分析・月間分析・週間残額に出す科目（2026-10-11 指定。既存のデータにも1回だけ反映）
ANALYSIS_V2 = ["食費", "Amazon", "ドラッグストア", "日用品", "生活費"]

# カレンダーの金額の色分け（1日の利用額）
DAY_LEVELS = [(20000, "high"), (10000, "mid")]                   # 2万円超＝赤、1万円超＝ホワイトイエロー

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
    # e-NAVIの明細CSVで増えた本人分（2026-10-11）
    {"id": "E01", "match": "オリツクスセイメイ", "cat": "保険"},
    {"id": "E02", "match": "少額短期保険", "cat": "保険"},
    {"id": "E03", "match": "チューリッヒ", "cat": "保険"},
    {"id": "E04", "match": "オプテージ", "cat": "通信費"},
    {"id": "E05", "match": "エネクスライフサービス", "cat": "生活費"},
    {"id": "E06", "match": "大阪ガス", "cat": "生活費"},
    # 初期ルール
    {"id": "R01", "match": "ヒヨウゴイカダイガクビヨ", "cat": "医療費"},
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
    {"id": "R18", "match": "アマゾン", "cat": "Amazon"},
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
        "analysis_cats": list(ANALYSIS_V2),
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
        done = self.settings.setdefault("added_categories", [])     # 古いデータには無い → ここで1回だけ追加
        if "rename_医療" not in done:                               # 「医療」→「医療費」（1回だけ）
            cats = self.settings["categories"]
            if "医療" in cats and "医療費" not in cats:
                _rename_raw(self, "医療", "医療費")
            done.append("rename_医療")
        for name, after in ADDED_CATEGORIES:
            if name in done:
                continue
            cats = self.settings["categories"]
            if name not in cats:
                i = cats.index(after) + 1 if after in cats else len(cats)
                cats.insert(i, name)
            done.append(name)
        if "order_v2" not in done:                                  # 指定の並び（1回だけ。あとで▲▼で変えても戻さない）
            cats = self.settings["categories"]
            head = [c for c in CATEGORY_ORDER_V2 if c in cats]
            self.settings["categories"] = head + [c for c in cats if c not in head]
            done.append("order_v2")
        if "analysis_v2" not in done:                               # 分析に出す科目（1回だけ。あとで設定で変えても戻さない）
            self.settings["analysis_cats"] = [c for c in ANALYSIS_V2 if c in self.settings["categories"]]
            done.append("analysis_v2")
        return self


def _rename_raw(data, old, new):
    """区分名の置き換え（ルールの中の名前は card_logic 側で変えたので、保存データ側だけを直す）。"""
    s = data.settings
    s["categories"] = [new if c == old else c for c in s["categories"]]
    s["analysis_cats"] = [new if c == old else c for c in s.get("analysis_cats", [])]
    for r in data.custom_rules:
        if r.get("cat") == old:
            r["cat"] = new
    for i in list(data.manual):
        if data.manual[i] == old:
            data.manual[i] = new
    if old in s.get("cat_default", {}):
        s["cat_default"][new] = s["cat_default"].pop(old)
    for m in s.get("cat_targets", {}).values():
        if old in m:
            m[new] = m.pop(old)
    for k in list(s.get("cat_alias", {})):
        if s["cat_alias"][k] == old:
            s["cat_alias"][k] = new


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
    if re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", L[0]) or csv_loader.is_enavi_csv(text):
        return "rakuten"
    if csv_loader.is_aeon_csv(text):
        return "aeon"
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
    return "初期" if r["id"].startswith("R") and int(r["id"][1:]) < 27 else "追加"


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
        nxt = 1 + max([0] + [int(x["id"][1:]) for x in all_rules(data) if x["id"].startswith("R")])   # E01〜はe-NAVI用の別番号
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
    """明細タブ・ルールタブ用：区分の並び（設定の順）にまとめる。未分類はいちばん下。"""
    order = {c: i for i, c in enumerate(data.settings["categories"])}
    out = []
    groups = sorted(by_category(data, txns), key=lambda g: (g["cat"] == UNCAT, order.get(g["cat"], len(order)), -g["sum"]))
    for g in groups:
        items = [t for t in txns if classify(data, t)["cat"] == g["cat"]]
        items.sort(key=lambda t: (t["date"], t["amount"]), reverse=True)
        out.append({**g, "items": items})
    return out


# ── 取込（置き換え方式） ───────────────────────────────
def plan_import(data, card, file_name, text, reader=None):
    """ファイルの期間内にある同じカードの明細を外し、ファイルの内容で入れ替える計画を作る（保存はしない）。
       reader を渡すと形式の判定を飛ばしてそれで読む（クリップボードのページのコピーなど）。"""
    if reader is None:
        fmt = detect_format(text)
        if fmt is None:
            return {"ok": False, "message": "このファイルは楽天・イオンどちらの明細形式とも一致しません。ダウンロードしたファイルか確認してください。"}
        if fmt != card:
            return {"ok": False, "message": "このファイルは%sカードの形式です。%sカードの枠に入れてください。" % (CARDS[fmt], CARDS[fmt])}
        recs0, errors, notes = csv_loader.read_card(card, text)
    else:
        recs0, errors, notes = reader(text)
    if not recs0:
        return {"ok": False, "message": "読み取れる明細がありませんでした。"}
    recs = [dict({k: v for k, v in r.items() if k not in ("in_range", "weak")}, card=card, shop=norm_shop(r["shop_raw"]),
                 file=file_name, _range=r.get("in_range", True), _weak=r.get("weak", False)) for r in recs0]
    sig = lambda x: (x["date"], x["shop"], pay_count(x))          # 分割払いは「利用日・店名・回数」で同じ購入とみなす
    have_sig = {sig(x) for x in data.txns if x["card"] == card and pay_count(x) > 1}
    recs = [r for r in recs if not (r["_weak"] and sig(r) in have_sig)]   # ページのコピーの分割払いは既存を上書きしない
    # 置き換える期間は、通常の明細（1回払いなど）の利用日だけで決める。
    # 分割払いの行は購入日が昔なので期間に含めず、同じ購入（同じ内容）だけを入れ替える。
    ranged = [r for r in recs if r["_range"]] or recs
    d_from = min(r["date"] for r in ranged)
    d_to = max(r["date"] for r in ranged)
    out_sigs = {sig(r) for r in recs if not r["_range"]}
    keep_refunds = notes.get("keep_refunds")                       # ページのコピー：返金の明細は残す
    remove = [x for x in data.txns if x["card"] == card and
              ((d_from <= x["date"] <= d_to and pay_count(x) <= 1 and not (keep_refunds and x.get("pay") == "キャンセル"))
               or (pay_count(x) > 1 and sig(x) in out_sigs))]
    for r in recs:
        r.pop("_range", None)
        r.pop("_weak", None)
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
    dropped = [x for x in remove if x["id"] not in kept]           # ファイルに同じ明細が無く、確定すると消えるもの
    lost = [x for x in remove if x["id"] not in kept and (x["id"] in data.memos or x["id"] in data.manual)]
    carried = sum(1 for r in add if r.get("from") and (r["from"] in data.memos or r["from"] in data.manual))
    return {"ok": True, "card": card, "file": file_name, "from": d_from, "to": d_to,
            "add": add, "dup": dup, "remove": remove, "lost": lost, "carried": carried, "errors": errors, "dropped": dropped,
            "cancel": [dict(c, shop=norm_shop(c["shop_raw"])) for c in notes["cancel"]], "installments": notes["installments"],
            "statement": notes.get("statement"), "adjusted": [dict(a, shop=norm_shop(a["shop_raw"])) for a in notes.get("adjusted", [])]}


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
    """楽天：利用月の翌月27日。イオン：10日締め・翌月2日払い（11日以降は翌々月）。
       明細に1回目の支払月が書かれている場合（e-NAVIの分割払い）はそれを使う。"""
    if t.get("first_pay"):
        return t["first_pay"]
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
    """月ナビで行ける月：利用のある月〜今月（間の月も飛ばさない）。"""
    s = {ym_of(t["date"]) for t in ledger(data)}
    s.add(ym_of(today))
    lo, hi = min(s), max(s)
    out, ym = [], lo                      # 間の月も飛ばさずに並べる
    while ym <= hi:
        out.append(ym)
        ym = next_ym(ym)
    return out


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


# ── 支払の予定（カレンダー・次回支払） ─────────────────────
PAY_DAY = {"rakuten": 27, "aeon": 2}


def pay_date(card, ym):
    """その月の支払日。土日なら次の月曜にずらす（祝日は未対応）。"""
    d = date(int(ym[:4]), int(ym[5:7]), PAY_DAY[card])
    while d.weekday() >= 5:
        d = date.fromordinal(d.toordinal() + 1)
    return d.isoformat()


def payments(data):
    """支払の予定を {支払日: {'total': 合計, 'by_card': {カード: 金額}}} で返す。
       1回払いは締め日のルールで支払月を決め、分割払いは回数で割って各支払月に置く。"""
    out = {}
    for t in data.txns:
        n = pay_count(t)
        ym = first_pay_ym(t)
        part = t["amount"] // n
        for k in range(1, n + 1):
            amt = t["amount"] - part * (n - 1) if k == 1 else part
            d = pay_date(t["card"], ym)
            e = out.setdefault(d, {"total": 0, "by_card": {}})
            e["total"] += amt
            e["by_card"][t["card"]] = e["by_card"].get(t["card"], 0) + amt
            ym = next_ym(ym)
    return out


def next_payment(data, today):
    """今日以降でいちばん近い支払日と金額。カードごとの次回も返す。"""
    pays = payments(data)
    future = sorted(d for d, e in pays.items() if d >= today and e["total"] != 0)
    by_card = {}
    for c in CARDS:
        dc = next((d for d in future if pays[d]["by_card"].get(c)), None)
        by_card[c] = {"date": dc, "amount": pays[dc]["by_card"][c]} if dc else None
    if not future:
        return {"date": None, "total": 0, "by_card": {}, "each": by_card}
    d0 = future[0]
    return {"date": d0, "total": pays[d0]["total"], "by_card": pays[d0]["by_card"], "each": by_card}


def payment_month(data, ym):
    """カレンダー用：その月の支払日ごとの金額と、月の合計・カード別の合計。"""
    a, b = month_range(ym)
    days = {d: e for d, e in payments(data).items() if a <= d <= b}
    tot = {c: sum(e["by_card"].get(c, 0) for e in days.values()) for c in CARDS}
    return {"days": days, "total": sum(tot.values()), "by_card": tot, "n_days": len(days)}


# ── 先月・昨年との比較（週間分析・月間分析） ─────────────────
def has_data(data, ym):
    a, b = month_range(ym)
    return any(a <= t["date"] <= b for t in ledger(data))


def year_ago(ym):
    return "%d-%s" % (int(ym[:4]) - 1, ym[5:7])


def month_compare(data, ym, cats):
    """先月・昨年同月の利用額（データが無い月は None）。"""
    out = {}
    for k, m in (("prev", prev_ym(ym)), ("last_year", year_ago(ym))):
        out[k] = actual(data, *month_range(m), cats=cats) if has_data(data, m) else None
    return out


def week_compare(data, ym, cats, wk_no):
    """先月・昨年同月の「同じ第n週」の利用額（その月にデータが無い、または第n週が無ければ None）。"""
    out = {}
    for k, m in (("prev", prev_ym(ym)), ("last_year", year_ago(ym))):
        if not has_data(data, m):
            out[k] = None
            continue
        ws = weeks(data, m, 0, None)
        w = ws[wk_no - 1] if 0 < wk_no <= len(ws) else None
        out[k] = actual(data, w["start"], w["end"], cats) if w else None
    return out


# ── 利用日ごとの利用額（カレンダー） ─────────────────────
def daily_usage(data, ym):
    """{利用日: {'total': 合計, 'n': 件数, 'by_card': {カード: 金額}, 'items': [明細]}}。明細タブと同じ元の明細で数える。"""
    a, b = month_range(ym)
    out = {}
    for t in sorted(data.txns, key=lambda x: (x["date"], -x["amount"])):
        if not (a <= t["date"] <= b):
            continue
        e = out.setdefault(t["date"], {"total": 0, "n": 0, "by_card": {}, "items": []})
        e["total"] += t["amount"]
        e["n"] += 1
        e["by_card"][t["card"]] = e["by_card"].get(t["card"], 0) + t["amount"]
        e["items"].append(t)
    return out


def month_used(data, ym):
    """明細タブと同じ数え方（元の明細・利用日）での、その月の利用合計とカード別。"""
    a, b = month_range(ym)
    lst = [t for t in data.txns if a <= t["date"] <= b]
    return {"sum": sum(t["amount"] for t in lst), "n": len(lst),
            "by_card": {c: sum(t["amount"] for t in lst if t["card"] == c) for c in CARDS}}


def day_level(total):
    """カレンダーの1日の利用額の色分け：2万円超 'high'（赤）、1万円超 'mid'（ホワイトイエロー）、それ以外 'normal'。"""
    for limit, level in DAY_LEVELS:
        if total > limit:
            return level
    return "normal"


# ── 締め日ごとの集計（ダッシュボードの次回支払） ───────────────
CLOSING_DAY = {"rakuten": None, "aeon": 10}       # None＝末日締め


def _shift_month(y, m, k):
    m += k
    while m > 12:
        m -= 12
        y += 1
    while m < 1:
        m += 12
        y -= 1
    return y, m


def cycle(card, ref, offset=0):
    """ref（日付）を含む締め期間から offset 期ずらした期間。
       楽天：1日〜末日（翌月27日払い）。イオン：11日〜翌月10日（その翌月2日払い）。"""
    y, m, d = int(ref[:4]), int(ref[5:7]), int(ref[8:10])
    cd = CLOSING_DAY[card]
    if cd is None:
        y, m = _shift_month(y, m, offset)
        ym = "%d-%02d" % (y, m)
        start, end = month_range(ym)
    else:
        if d <= cd:                          # 10日までは前の月の11日から始まる期間
            y, m = _shift_month(y, m, -1)
        y, m = _shift_month(y, m, offset)
        ey, em = _shift_month(y, m, 1)
        start, end = "%d-%02d-%02d" % (y, m, cd + 1), "%d-%02d-%02d" % (ey, em, cd)
    py, pm = _shift_month(int(end[:4]), int(end[5:7]), 1)
    return {"start": start, "end": end, "pay_date": pay_date(card, "%d-%02d" % (py, pm))}


def cycle_amount(data, card, start, end, pay_dt=None):
    """締め期間の金額：その期間に使った1回払いの合計 ＋ その支払日に払う分割払いの分。"""
    lst = [t for t in data.txns if t["card"] == card and start <= t["date"] <= end and pay_count(t) <= 1]
    inst = 0
    if pay_dt:
        for t in data.txns:
            n = pay_count(t)
            if t["card"] != card or n <= 1:
                continue
            ym, part = first_pay_ym(t), t["amount"] // n
            for k in range(1, n + 1):
                if pay_date(card, ym) == pay_dt:
                    inst += t["amount"] - part * (n - 1) if k == 1 else part
                ym = next_ym(ym)
    return {"amount": sum(t["amount"] for t in lst) + inst, "n": len(lst), "installment": inst}


def billing(data, today):
    """カードごとの「今月（締め前の期間）」「先月（締め済みの期間）」と、本日時点の次回支払。
       次回支払：先月の期間の支払日がまだ来ていなければそれ、来ていれば今月の期間（締め前で増えていく）。"""
    out, total = {}, 0
    for c in CARDS:
        cur, prev = cycle(c, today, 0), cycle(c, today, -1)
        cur.update(cycle_amount(data, c, cur["start"], cur["end"], cur["pay_date"]))
        prev.update(cycle_amount(data, c, prev["start"], prev["end"], prev["pay_date"]))
        nxt = dict(prev, closed=True) if prev["pay_date"] >= today else dict(cur, closed=False)
        out[c] = {"cur": cur, "prev": prev, "next": nxt}
        total += nxt["amount"]
    return {"cards": out, "next_total": total, "today": today}


# ── 食費1回分（カレンダー） ─────────────────────────────
def food_per_meal(data, today, days=60, meals=3, cat="食費"):
    """過去 days 日（今日を含む）の食費をすべて合計し、days で割り、さらに meals 回で割った金額。"""
    t0 = date.fromordinal(to_date(today).toordinal() - (days - 1)).isoformat()
    total = sum(t["amount"] for t in data.txns if t0 <= t["date"] <= today and classify(data, t)["cat"] == cat)
    return {"value": js_round(total / days / meals), "total": total, "from": t0, "to": today, "days": days, "meals": meals}


def use_days(data, d_from, d_to, cats):
    """その期間に、その科目を使った日数（同じ日に何件あっても1日。明細タブと同じ元の明細で数える）。"""
    return len({t["date"] for t in data.txns if d_from <= t["date"] <= d_to and t["amount"] > 0
                and classify(data, t)["cat"] in cats})
