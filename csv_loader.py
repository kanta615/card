# -*- coding: utf-8 -*-
# =============================================
# csv_loader.py
# 更新日: 2026-11-15
# 変更履歴:
#   2026-10-10 v0.1 新規作成。楽天（3行1件・空行区切り）とイオン（4行1件）の明細ファイルを読み、
#                   列をそろえて返す。判定・計算は持たない（ロジックは card_logic.py に一本化）。
#   2026-11-15 v1.8 支払月の見出しが複数あるときは、明細のすぐ上の見出しを使う。お支払い予定金額の読み方を直した：ページには前の月の「お支払い金額」（確定）も並ぶので、そのページの支払月の見出しの
#                   すぐ後ろにある金額を選び、「お支払い予定金額」を「お支払い金額」より優先する。「未確定 57,146 円」のように未確定と
#                   金額が並ぶときは、その金額を読む（pay_total_note="未確定"）。
#   2026-11-15 v1.7 e-NAVIのページ：「¥ 6,050金額調整あり」のように金額と「金額調整あり」が1行につながった明細も読む（これまで読めずに
#                   抜けていた）。「金額調整あり」の明細は返金としてマイナスの金額にする。ページの「お支払い予定金額」を読み、
#                   notes["statement"]["pay_total"] に入れる（未確定なら pay_total_note="未確定"）。
#   2026-11-06 v1.6 楽天VISA（rakuten_visa）も、楽天JCBと同じ e-NAVI の形式で読む。
#   2026-10-24 v1.5 ページのコピーの分割払いの「○回目」を、見出しが無いときも k として残す（支払月は card_logic が見分ける）。
#   2026-10-23 v1.4 e-NAVIのCSVの分割払いに、ページと同じ「ご利用金額」（支払総額 − 手数料）を principal として残す。
#   2026-10-11 v1.3 イオンの請求書PDF（ご請求明細書兼ご利用明細書）にも対応。見出しと数字が離れて入っているため、
#                   「イオン…カード（…）」のすぐ後ろの「金額＋お支払い日（年 月 日 曜日）」の並びから読む。
#   2026-10-11 v1.2 楽天カードの請求書PDF（ご利用代金請求明細書）から、請求月・ご請求金額・お支払日だけを読む read_bill_pdf() を追加。
#                   pypdf は日本語（Shift_JIS）の文字を取り違えるため、Shift_JIS として読み直す。
#   2026-10-11 v1.1 e-NAVIのCSVの「当月請求額」を、明細ごとに bill（{支払月: 請求額}）として残す。
#                   請求額はこれを足せばCSVの請求額と一致する（分割払いの手数料込みの月額も同じ）。
#   2026-10-11 v1.0 e-NAVIのCSVの「支払月」（10月など）を、1回払いとキャンセルの行にも first_pay として残す。
#                   楽天は売上の確定日で締めるため、利用日ではなくこの支払月で足すと請求額と一致する。
#                   「11月以降」の行は支払月が決まっていないので残さない（締め日のルールで計算）。
#   2026-10-11 v0.9 楽天e-NAVIの「ご請求額の履歴」のコピー（2026年 09月　425,962円　PDF）を読む read_billing_history() を追加。
#   2026-10-11 v0.8 イオンのページのコピーで、支払回数と利用者が別の項目（「1回」「家族2」）になる形にも対応。
#   2026-10-11 v0.7 イオン（暮らしのマネーサイト）の明細ページのコピーを読む read_aeon_web() を追加。
#                   1件は「（* ）店名 / 年月日 / 金額（円） / 支払回数＋利用者（1回本人・1回家族2）」。
#                   メニューなどの文字や、1件が1行（タブ・空白区切り）にまとまる形も読む。
#   2026-10-11 v0.6 ページのコピーが「1件が1行（タブ区切り・空白区切り）」になるブラウザにも対応。
#                   金額が「786円」の形、利用者が「家族カード」などの形でも読む。
#   2026-10-11 v0.5 楽天e-NAVIの明細ページをコピーした文字（Ctrl+A → Ctrl+C）を読む read_enavi_web() を追加。
#                   日付で始まるまとまり（日付・店名・利用者・支払方法・金額）だけを拾い、メニューなどの文字は無視する。
#   2026-10-11 v0.4 イオンの「ご利用明細」CSV（meisai202609.csv。Shift_JIS、利用日は260712の6桁）に対応。
#                   冒頭の今回ご請求金額・お支払い日も読み、分割・ボーナス払い明細の欄があれば分割払いとして読む。
#   2026-10-11 v0.3 楽天e-NAVIの明細CSV（列見出し付き。enavi202609.csv など）に対応。
#                   1回払いの行は利用日・金額・利用者・支払方法をそのまま読み、分割払いの行（利用金額が「-」）は
#                   支払総額と回数・何回目かを読んで1件にまとめる（同じ分割払いが「10月」「11月以降」に2回出るため）。
#                   「■ご利用キャンセルなど」より下の行は、返金としてマイナスの金額で取り込む（請求額から差し引かれるため）。
#   2026-10-11 v0.2 Shift_JIS のファイルでは円記号が「\」（バックスラッシュ）になるため、金額の読み取りで「\」も外すようにした。
# =============================================
"""楽天カード・イオンカードの明細ファイルを読むだけのモジュール。

ここでは「ファイルを文字にする」「行を区切る」「金額と日付を読み取る」だけを行う。
どのカードの形式か、重複か、どの区分か、といった判定はすべて card_logic.py が行う。
"""
import csv
import io
import re
import unicodedata
from pathlib import Path

ENCODINGS = ("utf-8-sig", "cp932")   # UTF-8（BOM付きも可）→ だめなら Shift_JIS


def read_text(path):
    """ファイルを文字にする。UTF-8 で読めなければ cp932 で読む。"""
    raw = Path(path).read_bytes()
    last = None
    for enc in ENCODINGS:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError as e:
            last = e
    raise last


def lines(text):
    """BOMを外し、改行を LF にそろえて行に分ける（CRLF と LF の混在に対応）。"""
    t = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    return t.split("\n")


def _unquote(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        s = s[1:-1]
    return s


def amount(s):
    """「¥1,993」「"12,271円"」「▲500」などを整数にする。読めなければ None。"""
    t = _unquote(str(s))
    t = re.sub(r"[¥￥\\円,\s]", "", t)          # Shift_JIS では円記号が「\」になる
    t = re.sub(r"^[▲△−-]", "-", t)
    return int(t) if re.fullmatch(r"-?\d+", t) else None


def _ymd(y, m, d):
    return "%s-%02d-%02d" % (y, int(m), int(d))


def read_rakuten(text):
    """楽天：利用日 / 利用店名 / 利用金額 の3行で1件、空行で区切る。
       戻り値: (recs, errors)  recs = [{date, shop_raw, amount, user, pay}]"""
    recs, errors = [], []
    block, start = [], 0

    def flush():
        if not block:
            return
        ln = start + 1
        if len(block) != 3:
            errors.append({"line": ln, "reason": "3行で1件のはずが%d行" % len(block)})
            return
        d, shop, a = (_unquote(x) for x in block)
        m = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", d)
        amt = amount(a)
        if not m:
            errors.append({"line": ln, "reason": "利用日が読めない（%s）" % d})
        elif amt is None:
            errors.append({"line": ln + 2, "reason": "金額が読めない（%s）" % a})
        else:
            recs.append({"date": _ymd(*m.groups()), "shop_raw": shop, "amount": amt, "user": "", "pay": ""})

    for i, l in enumerate(lines(text)):
        if l.strip() == "":
            flush()
            block = []
        else:
            if not block:
                start = i
            block.append(l)
    flush()
    return recs, errors


def read_aeon(text):
    """イオン：利用店名 / 利用日（YYYY年M月D日） / 利用金額 / 支払区分（例: 1回本人） の4行で1件、空行なし。"""
    L = [(l.strip(), i) for i, l in enumerate(lines(text)) if l.strip() != ""]
    recs, errors = [], []
    for k in range(0, len(L), 4):
        g = L[k:k + 4]
        ln = g[0][1] + 1
        if len(g) < 4:
            errors.append({"line": ln, "reason": "4行で1件のはずが%d行" % len(g)})
            break
        shop, d, a, p = (_unquote(x[0]) for x in g)
        m = re.fullmatch(r"(\d{4})年(\d{1,2})月(\d{1,2})日", d)
        amt = amount(a)
        pm = re.fullmatch(r"(.*?回)?\s*(本人|家族.*)", p)
        if not m:
            errors.append({"line": ln + 1, "reason": "利用日が読めない（%s）" % d})
        elif amt is None:
            errors.append({"line": ln + 2, "reason": "金額が読めない（%s）" % a})
        else:
            recs.append({"date": _ymd(*m.groups()), "shop_raw": shop, "amount": amt,
                         "user": pm.group(2) if pm else "",
                         "pay": (pm.group(1) or "") if pm else p})
    return recs, errors


# ── 楽天e-NAVIの明細CSV（列見出し付き） ──────────────────────
ENAVI_HEAD = ("利用日", "利用店名・商品名")


def is_enavi_csv(text):
    """1行目が e-NAVI の列見出し（"利用日","利用店名・商品名",…）なら True。"""
    for l in lines(text):
        if l.strip():
            cells = next(csv.reader([l]))
            return len(cells) >= 2 and tuple(c.strip() for c in cells[:2]) == ENAVI_HEAD
    return False


def _month_to_ym(label, base_ym):
    """「10月」を、base_ym（明細の最終利用月）以降でいちばん近い 'YYYY-MM' にする。"""
    m = re.match(r"(\d{1,2})月", label or "")
    if not m:
        return None
    y, mm = int(base_ym[:4]), int(m.group(1))
    if mm < int(base_ym[5:7]):
        y += 1
    return "%d-%02d" % (y, mm)


def read_rakuten_csv(text):
    """e-NAVI の明細CSVを読む。戻り値: (recs, errors, notes)
       notes = {"cancel": [キャンセル欄の行], "installments": 分割払いの件数}"""
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))
    head = [c.strip() for c in rows[0]]
    col = {name: i for i, name in enumerate(head)}

    def cell(r, name):
        i = col.get(name)
        return r[i].strip() if i is not None and i < len(r) else ""

    recs, errors, cancel, inst = [], [], [], {}
    section = "main"
    plain = [r for r in rows[1:] if re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", cell(r, "利用日")) and amount(cell(r, "利用金額")) is not None]
    base_ym = max(("%s-%02d" % (r[0][:4], int(r[0][5:7].strip("/"))) for r in plain), default="2000-01")
    for ln, r in enumerate(rows[1:], start=2):
        d = cell(r, "利用日")
        if d.startswith("■"):
            section = "cancel" if "キャンセル" in d else d
            continue
        m = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", d)
        if not m:
            continue                                   # 空行・「ご利用金額：」の行など
        shop, user, pay = cell(r, "利用店名・商品名"), cell(r, "利用者"), cell(r, "支払方法")
        rec = {"date": _ymd(*m.groups()), "shop_raw": shop, "user": user, "pay": pay}
        pay_label = cell(r, "支払月")
        bill_ym = _month_to_ym(pay_label, base_ym) if pay_label and "以降" not in pay_label else None
        billed = amount(cell(r, "当月請求額")) if bill_ym else None
        bill = {bill_ym: billed} if bill_ym and billed is not None else None
        if section == "cancel":                        # 返金：マイナスの明細として取り込む
            a = amount(cell(r, "利用金額"))
            if a is None:
                errors.append({"line": ln, "reason": "キャンセルの金額が読めない（%s）" % cell(r, "利用金額")})
                continue
            c = dict(rec, amount=-abs(a), pay="キャンセル", **({"first_pay": bill_ym} if bill_ym else {}))
            if bill_ym:                                # 当月請求額が空なら、請求は元の行（金額調整あり＝0円）で済んでいる
                c["bill"] = {bill_ym: -abs(billed) if billed is not None else 0}
            cancel.append(c)
            recs.append(c)
            continue
        pm = re.match(r"分割(\d+)回払い\((\d+)回目", pay)
        if pm:                                         # 分割払い：支払総額で1件にまとめる
            total = amount(cell(r, "支払総額"))
            if total is None:
                errors.append({"line": ln, "reason": "分割払いの支払総額が読めない（%s）" % cell(r, "支払総額")})
                continue
            n, k = int(pm.group(1)), int(pm.group(2))
            key = (rec["date"], shop, total, n)
            ym = _month_to_ym(cell(r, "支払月"), base_ym)
            first = None
            if ym and "以降" not in cell(r, "支払月"):
                y, mm = int(ym[:4]), int(ym[5:7]) - (k - 1)
                while mm < 1:
                    mm += 12
                    y -= 1
                first = "%d-%02d" % (y, mm)
            if key in inst:
                if first and not inst[key].get("first_pay"):
                    inst[key]["first_pay"] = first
                if bill:
                    inst[key].setdefault("bill", {}).update(bill)
                continue
            fee = amount(cell(r, "手数料/利息"))
            principal = total - fee if fee is not None and 0 <= fee < total else None   # ページの「ご利用金額」
            inst[key] = dict(rec, amount=total, pay="分割%d回払い" % n, in_range=False, **({"first_pay": first} if first else {}),
                             **({"principal": principal} if principal else {}))
            if bill:
                inst[key]["bill"] = dict(bill)
            continue
        amt = amount(cell(r, "利用金額"))
        if amt is None:
            errors.append({"line": ln, "reason": "金額が読めない（%s）" % cell(r, "利用金額")})
            continue
        recs.append(dict(rec, amount=amt, **({"first_pay": bill_ym} if bill_ym else {}), **({"bill": bill} if bill else {})))
    recs.extend(inst.values())
    return recs, errors, {"cancel": cancel, "installments": len(inst)}


# ── イオンの「ご利用明細」CSV ──────────────────────────────
AEON_HEAD = ("ご利用日", "利用者区分", "ご利用先")


def is_aeon_csv(text):
    """先頭が「ご利用カード,…」、または「ご利用日,利用者区分,ご利用先,…」の行があれば True。"""
    for l in lines(text)[:40]:
        cells = [c.strip() for c in next(csv.reader([l]))] if l.strip() else []
        if cells and (cells[0] == "ご利用カード" or tuple(cells[:3]) == AEON_HEAD):
            return True
    return False


def _aeon_date(s):
    s = unicodedata.normalize("NFKC", s).strip()
    m = re.fullmatch(r"(\d{2})(\d{2})(\d{2})", s) or re.fullmatch(r"(\d{4})(\d{2})(\d{2})", s) \
        or re.fullmatch(r"(\d{4})[/年-](\d{1,2})[/月-](\d{1,2})日?", s)
    if not m:
        return None
    y = m.group(1)
    return _ymd(("20" + y) if len(y) == 2 else y, m.group(2), m.group(3))


def read_aeon_csv(text):
    """イオンの「ご利用明細」CSVを読む。戻り値: (recs, errors, notes)"""
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))
    recs, errors, statement = [], [], {}
    section, col = None, {}
    for ln, r in enumerate(rows, start=1):
        cells = [c.strip() for c in r]
        if not any(cells):
            continue
        c0 = cells[0]
        if c0 == "今回ご請求金額":
            statement["total"] = amount(cells[1]) if len(cells) > 1 else None
            continue
        if c0 == "お支払い日":
            statement["pay_date"] = _aeon_date(re.sub(r"\s", "", cells[1])) if len(cells) > 1 else None
            continue
        if c0 == "ご利用日":                               # 見出しの行（通常明細・分割明細のどちらも）
            col = {name: i for i, name in enumerate(cells)}
            section = "inst" if "支払回数" in col else "main"
            continue
        if section is None:
            continue
        d = _aeon_date(c0)
        if not d:
            continue                                       # 「分割・ボーナス払い明細」などの見出し
        get = lambda name: cells[col[name]] if name in col and col[name] < len(cells) else ""
        shop = get("ご利用先")
        if section == "main":
            amt = amount(get("ご利用金額"))
            if amt is None:
                errors.append({"line": ln, "reason": "金額が読めない（%s）" % get("ご利用金額")})
                continue
            pay = unicodedata.normalize("NFKC", get("支払方法"))
            recs.append({"date": d, "shop_raw": shop, "amount": amt, "user": get("利用者区分"), "pay": pay})
        else:                                              # 分割・ボーナス払い：支払総額で1件
            total = amount(get("お支払い総額")) or amount(get("ご利用金額"))
            if total is None:
                errors.append({"line": ln, "reason": "分割払いの金額が読めない"})
                continue
            times = unicodedata.normalize("NFKC", get("支払回数"))
            k = unicodedata.normalize("NFKC", get("今回回数"))
            n = re.search(r"(\d+)\s*回", times)
            rec = {"date": d, "shop_raw": shop, "amount": total, "user": "本人", "in_range": False}
            pay_ym = statement.get("pay_date", "")[:7] if statement.get("pay_date") else None
            if n and int(n.group(1)) > 1:
                rec["pay"] = "分割%d回払い" % int(n.group(1))
                km = re.search(r"(\d+)", k)
                if pay_ym and km:
                    y, mm = int(pay_ym[:4]), int(pay_ym[5:7]) - (int(km.group(1)) - 1)
                    while mm < 1:
                        mm += 12
                        y -= 1
                    rec["first_pay"] = "%d-%02d" % (y, mm)
            else:                                          # ボーナス一括など：今回の支払月に1回
                rec["pay"] = times or "ボーナス払い"
                if pay_ym:
                    rec["first_pay"] = pay_ym
            recs.append(rec)
    inst = sum(1 for x in recs if x.get("in_range") is False)
    return recs, errors, {"cancel": [], "installments": inst, "statement": statement or None}


# ── 楽天e-NAVIの明細ページのコピー（クリップボード） ─────────────────
_DATE_LINE = re.compile(r"\d{4}/\d{1,2}/\d{1,2}")
_YEN_LINE = re.compile(r"[¥￥]\s*-?[\d,]+|-?[\d,]+\s*円")
_YEN_HEAD = re.compile(r"(?P<amt>[¥￥]\s*-?[\d,]+|-?[\d,]+\s*円)\s*(?P<rest>\S.*)")     # 「¥ 6,050金額調整あり」
_PAY_TOTAL = re.compile(r"お支払い?予定金額|お支払い?金額(?!を)(?!合計)|ご請求金額")


def _page_pay_total(L, head_i=None):
    """ページの「お支払い予定金額」：(金額, 注記)。見つからなければ (None, None)。リボの合計などは読まない。
       ページには前の月の「お支払い金額」（確定）も並ぶので、①そのページの支払月の見出し（head_i 行目）のすぐ後ろにあるもの、
       ②「お支払い予定金額」、③最初に見つかったもの、の順に選ぶ。「未確定 57,146 円」は 57,146 円・注記「未確定」。"""
    cands = []
    for i, l in enumerate(L):
        m0 = _PAY_TOTAL.search(l)
        if not m0 or "リボ" in l or "変更" in l:
            continue
        note, amt = None, None
        for s in [l[m0.end():]] + L[i + 1:i + 5]:
            if "未確定" in s:
                note = "未確定"
            m = re.search(r"[¥￥]\s*(-?[\d,]+)|(-?[\d,]+)\s*円", s)
            if m:
                amt = amount(m.group(1) or m.group(2))
                break
            if s and _DATE_LINE.fullmatch(s):          # 明細が始まったら、そこまで
                break
        near = head_i is not None and 0 <= i - head_i <= 8
        cands.append((0 if near else 1, 0 if "予定" in m0.group(0) else 1, i, amt, note))
    if not cands:
        return None, None
    best = sorted(cands)[0]
    return best[3], best[4]


_USER = re.compile(r"(本人|家族)(カード|会員)?\d*")
# 1件が1行にまとまったとき（空白区切り）の読み方
_ONE_LINE = re.compile(r"(?P<date>\d{4}/\d{1,2}/\d{1,2})\s+(?P<shop>.+?)\s+(?P<orig>ご利用金額[：:]\s*[¥￥]?\s*[\d,]+\s+)?"
                       r"(?P<user>(?:本人|家族)(?:カード|会員)?\d*)\s+(?P<pay>\S*払い)\s*(?P<k>\(\d+回目[^)]*\))?\s*"
                       r"(?P<amt>[¥￥]\s*-?[\d,]+|-?[\d,]+\s*円|-)?(?P<rest>.*)$")


def _unfold(raw_lines):
    """タブ区切りや空白区切りで1行にまとまった明細を、1項目1行の形に広げる。"""
    out = []
    for l in raw_lines:
        cells = [c.strip() for c in l.split("\t")] if "\t" in l else [l]
        for c in cells:
            m = _ONE_LINE.fullmatch(c) if _DATE_LINE.match(c) and not _DATE_LINE.fullmatch(c) else None
            if m:
                out += [m.group("date"), m.group("shop")]
                if m.group("orig"):
                    out.append(m.group("orig").strip())
                out += [m.group("user"), m.group("pay")]
                if m.group("k"):
                    out.append(m.group("k"))
                if m.group("amt"):
                    out.append(m.group("amt"))
                if m.group("rest").strip():
                    out.append(m.group("rest").strip())
                out.append("")
            else:
                out.append(c)
        if "\t" in l:
            out.append("")
    return out


def read_enavi_web(text):
    """e-NAVIの明細ページを全選択してコピーした文字を読む。戻り値: (recs, errors, notes)
       1件は「利用日 / 店名 / [ご利用金額：¥…] / 利用者 / 支払方法 / [(n回目)] / 金額 / 支払金額を変更する」。"""
    L = _unfold([unicodedata.normalize("NFKC", l).strip() for l in lines(text)])
    joined = "\n".join(L)
    heads = list(re.finditer(r"(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日\s*(?:\S{0,3})?支払", joined))
    first_row = next((i for i, l in enumerate(L) if _DATE_LINE.fullmatch(l)), len(L))
    before = [h for h in heads if joined[:h.start()].count("\n") < first_row]
    m = (before[-1] if before else heads[0]) if heads else None         # 明細のすぐ上の見出し（前の月の見出しが並んでいても）
    stmt_ym = "%s-%02d" % (m.group(1), int(m.group(2))) if m else None
    head_i = joined[:m.start()].count("\n") if m else None             # 支払月の見出しの行
    starts = [i for i, l in enumerate(L) if _DATE_LINE.fullmatch(l)]
    recs, errors, adjusted, inst = [], [], [], {}
    for n_i, i in enumerate(starts):
        end = starts[n_i + 1] if n_i + 1 < len(starts) else min(len(L), i + 14)
        block = [l for l in L[i + 1:end] if l]
        ui = next((j for j, l in enumerate(block) if _USER.fullmatch(l)), None)
        if ui is None or ui == 0:
            continue                                   # 明細ではない日付（お知らせなど）
        y, mo, d = (int(x) for x in L[i].split("/"))
        rec = {"date": "%d-%02d-%02d" % (y, mo, d), "shop_raw": block[0], "user": _USER.fullmatch(block[ui]).group(1)}
        rest = block[ui + 1:]
        pay = rest[0] if rest else ""
        rec["pay"] = pay
        amt_line = next((l for l in rest[1:] if _YEN_LINE.fullmatch(l) or l in ("-", "−")), None)
        if amt_line is None and rest and _YEN_LINE.fullmatch(rest[0]):     # 支払方法の欄が無い形
            amt_line = rest[0]
        if amt_line is None:                           # 「¥ 6,050金額調整あり」のように、金額の後ろに文字が続く形
            hm = next((_YEN_HEAD.fullmatch(l) for l in rest[1:] if _YEN_HEAD.fullmatch(l)), None)
            if hm:
                amt_line = hm.group("amt")
        orig = next((re.search(r"([\d,]+)", l).group(1) for l in block if l.startswith("ご利用金額")), None)
        pm = re.match(r"分割(\d+)回払い", pay)
        if pm:
            n = int(pm.group(1))
            km = next((re.search(r"(\d+)回目", l) for l in rest if re.search(r"\d+回目", l)), None)
            total = amount(orig) if orig else None
            if total is None:
                errors.append({"line": i + 1, "reason": "分割払いのご利用金額が読めない"})
                continue
            key = (rec["date"], rec["shop_raw"], n)
            if key in inst:
                continue
            r = dict(rec, amount=total, pay="分割%d回払い" % n, in_range=False, weak=True)
            if km:
                r["k"] = int(km.group(1))                   # 何回目か（見出しが無くても残す）
            if stmt_ym and km:
                yy, mm = int(stmt_ym[:4]), int(stmt_ym[5:7]) - (int(km.group(1)) - 1)
                while mm < 1:
                    mm += 12
                    yy -= 1
                r["first_pay"] = "%d-%02d" % (yy, mm)
            inst[key] = r
            continue
        a = amount(amt_line) if amt_line else None
        if a is None:
            errors.append({"line": i + 1, "reason": "金額が読めない（%s %s）" % (L[i], block[0])})
            continue
        if any("金額調整" in l for l in block):        # 金額調整あり＝返金：マイナスの金額にする（符号は取込のときに確かめる）
            a = -abs(a)
            adjusted.append(dict(rec, amount=a))
            recs.append(dict(rec, amount=a, adjust=True))
            continue
        recs.append(dict(rec, amount=a))
    recs.extend(inst.values())
    # ページのコピーにはキャンセル（返金）の欄が無いので、すでにある返金の明細は残す（keep_refunds）
    pay_total, pay_note = _page_pay_total(L, head_i)
    st = {"pay_ym": stmt_ym} if stmt_ym else None
    if st is not None or pay_total is not None or pay_note:
        st = dict(st or {}, pay_total=pay_total, pay_total_note=pay_note)
    return recs, errors, {"cancel": [], "installments": len(inst), "adjusted": adjusted, "keep_refunds": True,
                          "statement": st}


# ── イオン（暮らしのマネーサイト）の明細ページのコピー ──────────────
_JP_DATE = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日")
_AEON_PAY = re.compile(r"(?P<n>\d+)回\s*(?P<user>本人|家族\d*)|(?P<other>(?:ボーナス|リボ)\S*?)\s*(?P<user2>本人|家族\d*)")
_AEON_ONE = re.compile(r"(?:[*＊・•]\s*)?(?P<shop>.+?)\s+(?P<date>\d{4}年\d{1,2}月\d{1,2}日)\s+(?P<amt>-?[\d,]+\s*円|[¥￥]\s*-?[\d,]+)\s+"
                       r"(?P<pay>\S+?(?:\s*(?:本人|家族\d*))?)")


_AEON_FLAT = re.compile(r"(?P<shop>\S.*?)\s+(?P<date>\d{4}年\d{1,2}月\d{1,2}日)\s+(?P<amt>-?[\d,]+\s*円)\s+"
                        r"(?P<pay>\d+回|ボーナス\S*?|リボ\S*?)\s*(?P<user>本人|家族\d*)")


def _strip_bullet(s):
    return re.sub(r"^[*＊・•]\s*", "", s).strip()


def read_aeon_web(text):
    """イオンの明細ページを全選択してコピーした文字を読む。戻り値: (recs, errors, notes)"""
    raw = [l.strip() for l in lines(text)]
    L = []
    for l in raw:                                   # 1件が1行にまとまった形を広げる
        cells = [c.strip() for c in l.split("\t")] if "\t" in l else [l]
        if len(cells) == 1:
            one = len(_JP_DATE.findall(l)) == 1 and not _JP_DATE.fullmatch(l)     # 1行に1件だけのとき
            m = _AEON_ONE.fullmatch(unicodedata.normalize("NFKC", l)) if one else None
            cells = [m.group("shop"), m.group("date"), m.group("amt"), m.group("pay")] if m else cells
        L.extend(cells)
    L = [l for l in L if l]
    recs, errors = [], []
    for i, l in enumerate(L):
        m = _JP_DATE.fullmatch(unicodedata.normalize("NFKC", l))
        if not m or i == 0:
            continue
        shop = _strip_bullet(L[i - 1])
        nxt = [unicodedata.normalize("NFKC", x) for x in L[i + 1:i + 4]]
        a = amount(nxt[0]) if nxt and re.search(r"円|[¥￥]", nxt[0]) else None
        pm = _AEON_PAY.fullmatch(nxt[1]) if len(nxt) > 1 else None
        if pm is None and len(nxt) > 2:             # 「1回」と「家族2」が別の項目になっている形
            pm = _AEON_PAY.fullmatch(nxt[1] + nxt[2])
        if a is None or pm is None:
            if a is not None or pm is not None:
                errors.append({"line": i + 1, "reason": "明細の形が読めない（%s %s）" % (shop, l)})
            continue                                # 日付だけのお知らせなど
        if pm.group("n"):
            pay, user = "%s回" % pm.group("n"), pm.group("user")
        else:
            pay, user = pm.group("other"), pm.group("user2")
        recs.append({"date": _ymd(*m.groups()), "shop_raw": shop, "amount": a, "user": user, "pay": pay})
    if not recs:                                    # 全体が1行につながっている形（最後の手段）
        flat = unicodedata.normalize("NFKC", " ".join(L))
        for m in _AEON_FLAT.finditer(flat):
            d = _JP_DATE.fullmatch(m.group("date"))
            recs.append({"date": _ymd(*d.groups()), "shop_raw": _strip_bullet(m.group("shop")), "amount": amount(m.group("amt")),
                         "user": m.group("user"), "pay": m.group("pay")})
    return recs, errors, {"cancel": [], "installments": 0, "keep_refunds": True}


# ── ご請求額の履歴（月ごとの請求額だけの一覧） ──────────────────
_BILL_LINE = re.compile(r"(\d{4})年\s*(\d{1,2})月\s+([\d,]+)\s*円")


def read_billing_history(text):
    """「2026年 09月　425,962円　PDF」の行を拾う。戻り値: [{'ym': 'YYYY-MM', 'amount': 金額}]（同じ月は最初の行）"""
    out, seen = [], set()
    for l in lines(text):
        for m in _BILL_LINE.finditer(unicodedata.normalize("NFKC", l)):
            ym = "%s-%02d" % (m.group(1), int(m.group(2)))
            if ym not in seen:
                seen.add(ym)
                out.append({"ym": ym, "amount": amount(m.group(3))})
    return sorted(out, key=lambda x: x["ym"])


# ── 請求書PDF（楽天カードのご利用代金請求明細書） ─────────────────
_PDF_BILL = re.compile(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*ご請求金額\s*([\d,]+)\s*円")


def _pdf_text(raw):
    """PDFの文字を取り出す。pypdf が Shift_JIS の日本語を取り違えたときは読み直す。"""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ValueError("PDFを読む部品（pypdf）が入っていません。黒い画面で python -m pip install pypdf を実行してください。")
    import logging
    logging.getLogger("pypdf").setLevel(logging.ERROR)              # 文字コードの警告を出さない
    try:
        text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(raw)).pages)
    except Exception as e:
        raise ValueError("PDFとして読めませんでした（%s）。" % e.__class__.__name__)
    if "ご請求金額" not in text:
        fixed = text.encode("latin-1", errors="ignore").decode("cp932", errors="ignore")   # 楽天：Shift_JIS の取り違えを直す
        if "ご請求金額" in fixed:
            text = fixed
    return text


def _read_aeon_bill(text):
    """イオンの請求書：『イオン○○カード（○○）  29,003202610 2金』の並び（金額・お支払い日）から読む。
       金額は3桁ごとのカンマ区切り（29,003）なので、すぐ後ろの年（2026）と区別できる。"""
    flat = text.replace("\n", "")
    pat = r"イオン[^（\d]*カード（[^）]*）\s*(\d{1,3}(?:,\d{3})*)\s*(20\d{2})\s*(\d{1,2})\s*(\d{1,2})\s*[月火水木金土日]"
    for m in re.finditer(pat, flat):
        mo, dd = int(m.group(3)), int(m.group(4))
        if 1 <= mo <= 12 and 1 <= dd <= 31:
            ym = "%s-%02d" % (m.group(2), mo)
            return {"card": "aeon", "ym": ym, "amount": amount(m.group(1)), "pay_date": "%s-%02d" % (ym, dd)}
    raise ValueError("イオンの請求書から「今回ご請求金額」と「お支払い日」が読み取れませんでした。")


def read_bill_pdf(raw):
    """請求書PDFから {'card', 'ym'（請求月＝支払月）, 'amount'（ご請求金額）, 'pay_date'（お支払日）} を読む。"""
    text = _pdf_text(raw)
    if "楽天カード" not in text and "イオン" in text and "今回ご請求金額" in text:
        return _read_aeon_bill(text)
    m = _PDF_BILL.search(text.replace("\n", ""))
    if not m:
        raise ValueError("このPDFから請求額が見つかりませんでした。楽天カードかイオンカードの請求書か確かめてください。")
    ym = "%s-%02d" % (m.group(1), int(m.group(2)))
    d = re.search(r"%s/%s/(\d{2})" % (m.group(1), "%02d" % int(m.group(2))), text)   # 請求月のお支払日
    return {"card": "rakuten", "ym": ym, "amount": amount(m.group(3)),
            "pay_date": "%s-%s" % (ym, d.group(1)) if d else None}


def read_card(card, text):
    """カード種別に応じた読み方で読む（どちらの形式かの判定は card_logic.detect_format）。
       戻り値: (recs, errors, notes)"""
    if card != "aeon":                                   # 楽天JCB・楽天VISA（どちらも e-NAVI の形式）
        if is_enavi_csv(text):
            return read_rakuten_csv(text)
        r, e = read_rakuten(text)
    else:
        if is_aeon_csv(text):
            return read_aeon_csv(text)
        r, e = read_aeon(text)
    return r, e, {"cancel": [], "installments": 0}
