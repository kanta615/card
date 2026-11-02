# -*- coding: utf-8 -*-
# =============================================
# csv_loader.py
# 更新日: 2026-10-10
# 変更履歴:
#   2026-10-10 v0.1 新規作成。楽天（3行1件・空行区切り）とイオン（4行1件）の明細ファイルを読み、
#                   列をそろえて返す。判定・計算は持たない（ロジックは card_logic.py に一本化）。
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
        if section == "cancel":                        # 返金：マイナスの明細として取り込む
            a = amount(cell(r, "利用金額"))
            if a is None:
                errors.append({"line": ln, "reason": "キャンセルの金額が読めない（%s）" % cell(r, "利用金額")})
                continue
            c = dict(rec, amount=-abs(a), pay="キャンセル")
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
                continue
            inst[key] = dict(rec, amount=total, pay="分割%d回払い" % n, in_range=False, **({"first_pay": first} if first else {}))
            continue
        amt = amount(cell(r, "利用金額"))
        if amt is None:
            errors.append({"line": ln, "reason": "金額が読めない（%s）" % cell(r, "利用金額")})
            continue
        recs.append(dict(rec, amount=amt))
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


def read_card(card, text):
    """カード種別に応じた読み方で読む（どちらの形式かの判定は card_logic.detect_format）。
       戻り値: (recs, errors, notes)"""
    if card == "rakuten":
        if is_enavi_csv(text):
            return read_rakuten_csv(text)
        r, e = read_rakuten(text)
    else:
        if is_aeon_csv(text):
            return read_aeon_csv(text)
        r, e = read_aeon(text)
    return r, e, {"cancel": [], "installments": 0}
