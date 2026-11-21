# -*- coding: utf-8 -*-
# =============================================
# scan_reader.py
# 更新日: 2026-11-15
# 変更履歴:
#   2026-11-15 v1.0 楽天の行に「金額調整あり」があれば adjusted: true で受け取り、コピペと同じく「金額調整あり」を添えた文字に直す。
#   2026-11-06 v0.9 楽天VISA（rakuten_visa）は、楽天JCBと同じ e-NAVI の読み方をする。
#   2026-10-15 v0.5 イオン（暮らしのマネーサイト）の明細ページにも対応。Claude への指示をカードごとに分け（PROMPTS）、
#                   読み取った行はイオンのコピペと同じ形（店名／年月日／金額円／1回本人）に直す rows_to_aeon_text() を追加。
#   2026-10-15 v0.4 指示に「見えない項目は推し量らず null」を加えた（列が写っていないのに利用者を本人と推し量っていたため）。
#   2026-10-15 v0.3 項目名の違いにも対応（利用日・利用店名・利用金額・price など。JSON の配列だけの返事も可）。
#                   明細の形に直せなかった行は、その理由を skipped に残す（画面に出して確かめられるように）。
#   2026-10-15 v0.2 Claude の返事の書き方の違いに強くした。日付（2026-10-13・2026年10月13日・10/13 など）、
#                   金額（"¥1,235" のような文字）、利用者（家族カード など）、支払方法（1回 など）をそろえてから直す。
#                   以前は日付が「/」区切りでないと、取込の確認で「読み取れる明細がありませんでした」になっていた。
#                   確かめ用に、Claude の返事をそのまま last_reply に残す。
#   2026-10-15 v0.1 新規作成。取込タブの「スキャン」用。ブラウザに表示した楽天e-NAVIの明細ページの
#                   画面キャプチャ（画像）を Claude API に送り、明細の行を読み取ってもらう。
#                   読み取った行は、コピペと同じ形の文字（read_enavi_web で読める形）に直して返す。
#                   判定・計算は持たない（ロジックは card_logic.py に一本化）。
# =============================================
"""画面キャプチャ → Claude API → 明細の行。

田島さんの ai_comment.py と同じく anthropic の SDK と Claude API を使う。
APIキーは card_api_config.py の CLAUDE_API_KEY に書く（GitHub には上げない）。
"""
import base64
import json
import re
import unicodedata
from datetime import date as _date

last_reply = ""                       # 確かめ用：直近の Claude の返事（そのままの文字）

MODEL = "claude-sonnet-4-6"          # ai_comment.py と同じモデル

PROMPT = """これは楽天カード e-NAVI の「ご利用明細」ページを写した画面キャプチャです。
複数枚あるときは、同じ画面を上から順に切り分けたもの、または続けて撮った画面です。

明細の表の「行」だけを読み取り、次の形の JSON だけを返してください（説明文やコードの囲みは付けない）。

{"pay_title": "2026年10月27日お支払い分 のように画面にある支払日の見出し。無ければ null",
 "rows": [
   {"date": "YYYY/MM/DD",
    "shop": "利用店名（画面の表記のまま。半角カナもそのまま）",
    "user": "本人 または 家族",
    "pay": "支払方法（画面の表記のまま。例: 1回払い / 分割5回払い）",
    "times": "分割払いの (4回目) の数字。無ければ null",
    "amount": 1668,
    "orig_amount": "分割払いの「ご利用金額：¥12,800」の数字。無ければ null",
    "adjusted": "金額の横や下に「金額調整あり」と書かれていれば true、無ければ false"}
 ]}

決まり:
- amount は円の整数（¥やカンマは外す）。分割払いで金額が「-」の行は null。「金額調整あり」の行も、画面の数字のまま（プラス）で入れる。
- 画像の境目や、続けて撮った画面で同じ行が重なって写っていたら、1回だけ入れる。
- 端が切れて読めない行、明細ではない文字（メニュー・合計・お知らせ）は入れない。
- 読めない字を推測で補わない。自信のない行は入れない。
- 画像に写っていない列（利用者・支払方法・利用金額など）は、推し量らずに null にする。
"""


def _api_key():
    try:
        from card_api_config import CLAUDE_API_KEY
    except ImportError:
        raise ValueError("card_api_config.py がありません。Claude API のキーを書いたファイルを置いてください。")
    if not CLAUDE_API_KEY or "ここに" in CLAUDE_API_KEY:
        raise ValueError("card_api_config.py に Claude API のキー（CLAUDE_API_KEY）を書いてください。")
    return CLAUDE_API_KEY


PROMPT_AEON = """これはイオンカード（暮らしのマネーサイト）の「ご利用明細」ページを写した画面キャプチャです。
複数枚あるときは、同じ画面を上から順に切り分けたもの、または続けて撮った画面です。
明細は1件ごとに「ご利用先（店名）／ご利用日（2026年10月12日）／金額（3,542円）／支払回数と利用者（1回本人・1回家族2）」の順に並んでいます。

明細の「行」だけを読み取り、次の形の JSON だけを返してください（説明文やコードの囲みは付けない）。

{"pay_title": null,
 "rows": [
   {"date": "YYYY/MM/DD",
    "shop": "ご利用先（画面の表記のまま。全角はそのまま）",
    "user": "本人 または 家族1・家族2 のように画面の表記のまま",
    "pay": "支払回数（例: 1回 / 3回 / リボ）",
    "amount": 3542}
 ]}

決まり:
- amount は円の整数（円やカンマは外す）。
- 画像の境目や、続けて撮った画面で同じ行が重なって写っていたら、1回だけ入れる。
- 端が切れて読めない行、明細ではない文字（メニュー・合計・お知らせ）は入れない。
- 読めない字を推測で補わない。自信のない行は入れない。
- 画像に写っていない項目は、推し量らずに null にする。
"""

PROMPTS = {"rakuten": PROMPT, "aeon": PROMPT_AEON}


def read_statement_images(images, api_key=None, model=MODEL, card="rakuten"):
    """画像（PNGのバイト列のリスト）を Claude API に送り、{'pay_title', 'rows'} を返す。"""
    try:
        import anthropic
    except ImportError:
        raise ValueError("Claude API の部品（anthropic）が入っていません。黒い画面で python -m pip install anthropic を実行してください。")
    if not images:
        raise ValueError("画面を撮れませんでした。")
    content = [{"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                            "data": base64.b64encode(b).decode("ascii")}} for b in images]
    content.append({"type": "text", "text": PROMPTS.get(card, PROMPT)})
    client = anthropic.Anthropic(api_key=api_key or _api_key())
    msg = client.messages.create(model=model, max_tokens=8000, messages=[{"role": "user", "content": content}])
    text = "".join(getattr(b, "text", "") for b in msg.content)
    global last_reply
    last_reply = text
    return parse_reply(text)


# Claude が項目名を変えて返したときの言いかえ（左が正式な名前）
_KEYS = {"date": ("date", "利用日", "use_date", "day", "日付", "ご利用日"),
         "shop": ("shop", "利用店名", "store", "merchant", "name", "店名", "ご利用先", "利用店名・商品名"),
         "user": ("user", "利用者", "member", "利用者区分"),
         "pay": ("pay", "支払方法", "payment", "method", "支払い方法", "支払回数", "支払区分"),
         "times": ("times", "回目", "count", "installment_no"),
         "amount": ("amount", "利用金額", "price", "value", "金額", "ご利用金額※", "当月請求額"),
         "orig_amount": ("orig_amount", "ご利用金額", "original_amount", "principal")}


def _norm_keys(r):
    out = {}
    for k, names in _KEYS.items():
        for n in names:
            if n in r and r[n] not in (None, ""):
                out[k] = r[n]
                break
    if "amount" not in out:                          # 金額らしい数字の項目を探す（最後の手段）
        for k, v in r.items():
            if k not in sum(_KEYS.values(), ()) and isinstance(v, (int, float, str)) and norm_amount(v) not in (None, 0) \
                    and not re.search(r"\d{4}[/\-年]", str(v)):
                out["amount"] = v
                break
    return out


def parse_reply(text):
    """Claude の返事（JSON。```で囲まれていても可。配列だけでも可）を {'pay_title','rows'} にする。"""
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    m = re.search(r"[\{\[].*[\}\]]", t, re.S)
    if not m:
        raise ValueError("画像から明細を読み取れませんでした（返事が JSON ではありません）。")
    data = json.loads(m.group(0))
    if isinstance(data, list):
        data = {"rows": data}
    raw = data.get("rows") or data.get("items") or data.get("明細") or data.get("transactions") or []
    rows = [_norm_keys(r) for r in raw if isinstance(r, dict)]
    rows = [r for r in rows if r.get("date") and r.get("shop")]
    return {"pay_title": data.get("pay_title") or data.get("支払日"), "rows": rows}


def norm_date(s, year=None):
    """2026/10/13・2026-10-13・2026年10月13日・2026.10.13・10/13（年なし）などを 'YYYY/MM/DD' にそろえる。"""
    t = unicodedata.normalize("NFKC", str(s or "")).strip()
    m = re.search(r"(\d{4})\s*[/\-.年]\s*(\d{1,2})\s*[/\-.月]\s*(\d{1,2})", t)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.search(r"(\d{1,2})\s*[/\-.月]\s*(\d{1,2})", t)
        if not m:
            return None
        y, mo, d = (year or _date.today().year), int(m.group(1)), int(m.group(2))
    try:
        return _date(y, mo, d).strftime("%Y/%m/%d")
    except ValueError:
        return None


def norm_amount(v):
    """1235・"1,235"・"¥ 1,235"・"1,235円" などを整数に。読めない・「-」は None。"""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return int(v)
    t = re.sub(r"[¥￥円,\s]", "", unicodedata.normalize("NFKC", str(v)))
    return int(t) if re.fullmatch(r"-?\d+", t) else None


def norm_user(v):
    t = unicodedata.normalize("NFKC", str(v or ""))
    return "本人" if "本人" in t else "家族"


def norm_pay(v):
    t = unicodedata.normalize("NFKC", str(v or "")).replace(" ", "")
    m = re.search(r"分割(\d+)回", t)
    if m:
        return "分割%s回払い" % m.group(1)
    return "1回払い" if (not t or re.fullmatch(r"1回(払い)?", t)) else t


skipped = []                          # 直前の rows_to_enavi_text で外した行と理由（確かめ用）


def rows_to_enavi_text(rows, pay_title=None):
    """読み取った行を、コピペ（e-NAVIの明細ページのコピー）と同じ並びの文字に直す。
       こうしておけば、読み取りの決まり（csv_loader.read_enavi_web）を1か所で共有できる。"""
    out = []
    del skipped[:]
    if pay_title:
        out += [str(pay_title), ""]
    for r in rows:
        date = norm_date(r.get("date"))
        shop = re.sub(r"[\t\r\n]+", " ", str(r.get("shop") or "")).strip()
        if not date or not shop:
            skipped.append({"row": r, "reason": "日付か店名が読めない"})
            continue                                 # 日付か店名が読めない行は入れない
        pay = norm_pay(r.get("pay"))
        amt = norm_amount(r.get("amount"))
        orig = norm_amount(r.get("orig_amount"))
        times = re.sub(r"\D", "", str(r.get("times") or ""))
        if not times:                                # 「分割5回払い(4回目)」のように支払方法に入っていた場合
            mt = re.search(r"(\d+)回目", unicodedata.normalize("NFKC", str(r.get("pay") or "")))
            times = mt.group(1) if mt else ""
        if pay.startswith("分割"):
            if orig is None:
                orig = amt                           # 分割の行で金額だけ返ってきたときは、それをご利用金額とみなす
            if orig is None:
                skipped.append({"row": r, "reason": "分割払いのご利用金額が読めない"})
                continue
        elif amt is None:
            skipped.append({"row": r, "reason": "金額が読めない"})
            continue                                 # 1回払いで金額が読めない行は入れない
        out += [date, shop]
        if pay.startswith("分割"):
            out.append("ご利用金額：¥{:,}".format(orig))
        out += [norm_user(r.get("user")), pay]
        if pay.startswith("分割") and times:
            out.append("(%s回目)" % times)
        out.append("-" if pay.startswith("分割") else "¥ {:,}".format(amt))
        if r.get("adjusted") in (True, "true", "True", 1) and not pay.startswith("分割"):
            out.append("金額調整あり")                   # 返金かどうかは、取込のときにお支払い金額と照らして決める
        out += ["支払金額を変更する", "", ""]
    return "\n".join(out)


def rows_to_aeon_text(rows, pay_title=None):
    """イオンの読み取った行を、イオンのコピペ（暮らしのマネーサイトの明細ページのコピー）と同じ並びの文字に直す。
       読み取りの決まりは csv_loader.read_aeon_web を共有する。"""
    out = []
    del skipped[:]
    for r in rows:
        date = norm_date(r.get("date"))
        shop = re.sub(r"[\t\r\n]+", " ", str(r.get("shop") or "")).strip()
        amt = norm_amount(r.get("amount"))
        if not date or not shop:
            skipped.append({"row": r, "reason": "日付か店名が読めない"})
            continue
        if amt is None:
            skipped.append({"row": r, "reason": "金額が読めない"})
            continue
        u = unicodedata.normalize("NFKC", str(r.get("user") or "")).replace(" ", "")
        mu = re.search(r"(本人|家族\d*)", u)
        user = mu.group(1) if mu else "本人"
        pay = unicodedata.normalize("NFKC", str(r.get("pay") or "")).replace(" ", "")
        mp = re.search(r"(\d+)回", pay)
        pay = "%s回" % mp.group(1) if mp else (pay if re.match(r"(ボーナス|リボ)", pay) else "1回")
        y, mo, d = date.split("/")
        out += [shop, "%d年%d月%d日" % (int(y), int(mo), int(d)), "{:,}円".format(amt), pay + user, ""]
    return "\n".join(out)


def rows_to_text(card, rows, pay_title=None):
    return rows_to_aeon_text(rows, pay_title) if card == "aeon" else rows_to_enavi_text(rows, pay_title)
