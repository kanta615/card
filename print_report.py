# -*- coding: utf-8 -*-
# =============================================
# print_report.py
# 更新日: 2026-11-06
# 変更履歴:
#   2026-11-06 v0.4 請求額の行を、カードの数に合わせて並べる（楽天JCB ＋ 楽天VISA ＋ イオン）。
#   2026-11-01 v0.3 「クレジットAI分析表」（AI分析の結果の A4縦1枚・白黒）の ai_html() を追加（見本。印刷タブへはまだ組み込まない）。
#   2026-10-31 v0.2 横幅を90％にして中央に寄せた。余白は Card Management.py の PDF 作成側（Qt）で付ける（@page の余白は0）。
#   2026-10-31 v0.1 新規作成。印刷タブの「クレジット月間分析表」の A4縦1枚・白黒のページ（HTML）を作る。
#                   中身の数字は card_logic.print_month_data() が計算したもの。ここは見た目だけ（判定・計算は持たない）。
# =============================================
"""A4縦1枚・白黒。色は使わず、黒・グレーの濃さと記号（▲・○）で表す。"""
from html import escape

WD = "月火水木金土日"


def _yen(v):
    return "—" if v is None else ("−¥{:,}".format(-v) if v < 0 else "¥{:,}".format(v))


def _num(v):
    return "—" if v is None else ("−{:,}".format(-v) if v < 0 else "{:,}".format(v))


def _jdate(s, wd=False):
    from datetime import date
    y, m, d = int(s[:4]), int(s[5:7]), int(s[8:10])
    return "%d年%d月%d日%s" % (y, m, d, "（%s）" % WD[date(y, m, d).weekday()] if wd else "")


def _md(s):
    return "%d/%d" % (int(s[5:7]), int(s[8:10]))


def _bar(pct):
    """達成率の10目盛りの棒（白黒）。100％を超えたら右端に▲。"""
    if pct is None:
        return '<span class="nb">目標なし</span>'
    n = max(0, min(10, round(pct / 10)))
    return '<span class="bar">%s%s</span>%s' % ("█" * n, "░" * (10 - n), "▲" if pct > 100 else "")


CSS = """
@page { size: A4 portrait; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; color: #000; background: #fff;
  font-family: "Yu Gothic UI", "Yu Gothic", "Meiryo", "Hiragino Sans", "Noto Sans CJK JP", sans-serif; font-size: 9pt; line-height: 1.35; }
.page { width: 90%; margin: 0 auto; }
.hdr { text-align: right; font-size: 7.5pt; color: #333; border-bottom: .4pt solid #000; padding-bottom: 1mm; }
h1 { font-size: 15pt; margin: 2.5mm 0 1mm; letter-spacing: .5pt; }
h1 small { font-size: 10pt; font-weight: 400; margin-left: 3mm; }
h2 { font-size: 10pt; margin: 3.2mm 0 1.2mm; padding: .6mm 1.5mm; border-left: 2.2pt solid #000; background: #e9e9e9; }
.sum { display: grid; grid-template-columns: 1fr 1fr; gap: 1mm 6mm; border: .6pt solid #000; padding: 2mm 3mm; }
.sum .big { font-size: 13pt; font-weight: 700; }
.sum .lbl { font-size: 8pt; color: #333; }
.verdict { grid-column: 1 / -1; border-top: .4pt dashed #000; padding-top: 1mm; font-weight: 700; }
table { width: 100%; border-collapse: collapse; }
th, td { border: .4pt solid #000; padding: .55mm 1.2mm; }
th { background: #d9d9d9; font-weight: 700; font-size: 8pt; text-align: center; }
td.n { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
td.c { text-align: center; white-space: nowrap; }
tr.over td { background: #ececec; font-weight: 700; }
.bar { font-family: "MS Gothic", "Osaka-Mono", monospace; letter-spacing: -.5pt; font-size: 8pt; }
.nb { font-size: 7.5pt; color: #444; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 0 4mm; }
.two table td { font-size: 8.5pt; }
.flag td { font-size: 8.5pt; }
.foot { margin-top: 3.5mm; border: 1.2pt solid #000; padding: 2mm 3mm; }
.foot .t { font-size: 11pt; font-weight: 700; margin: .5mm 0 1mm; }
.foot .cm { white-space: pre-wrap; font-size: 9pt; }
.foot .cm.small { font-size: 7.5pt; }
.note { font-size: 7pt; color: #333; margin-top: .8mm; }
"""


def month_html(D):
    t = D["total"]
    pd = t["per_day"]
    names = D.get("card_names") or {"rakuten": "楽天", "aeon": "イオン"}
    bills = " ＋ ".join("%s %s" % (names[c], _yen(D["bills"][c]["amount"])) for c in names if c in D["bills"]) + " ＝ <b>%s</b>" % _yen(D["bill_total"])
    verdict = {"good": "○ GOOD！よくできました！（請求額の合計が予算 %s 以内）" % _yen(D["budget"]),
               "bad": "▲ 残念！反省してください（請求額の合計が予算 %s を %s オーバー）" % (
                   _yen(D["budget"]), _yen((D["bill_total"] or 0) - D["budget"]))}.get(D["verdict"], "請求書PDFを取り込むと、予算と比べた判定が出ます")
    s = ['<!doctype html><html lang="ja"><head><meta charset="utf-8"><title>クレジット月間分析表 %s</title><style>%s</style></head><body><div class="page">'
         % (escape(D["ym"]), CSS)]
    s.append('<div class="hdr">%s 印刷</div>' % _jdate(D["printed"]))
    s.append('<h1>クレジット月間分析表<small>%d年%d月（%s〜%s）</small></h1>' % (int(D["ym"][:4]), int(D["ym"][5:7]), _md(D["from"]), _md(D["to"])))
    # ① 月の概要
    s.append('<h2>① 月の概要</h2><div class="sum">')
    s.append('<div><div class="lbl">利用 ／ 目標 ／ 残り</div><span class="big">%s</span> ／ %s ／ <b>%s</b></div>' % (_yen(t["actual"]), _yen(t["target"]), _yen(t["remain"])))
    s.append('<div><div class="lbl">達成率</div><span class="big">%d％</span> %s%s</div>' % (
        t["pct"], _bar(t["pct"]), "　あと %s/日（残り%d日）" % (_yen(pd["per_day"]), pd["days"]) if pd and not pd["over"] else ""))
    s.append('<div style="grid-column:1/-1"><div class="lbl">請求額（楽天は支払月、イオンは締め月で表示）</div>%s</div>' % bills)
    s.append('<div class="verdict">%s</div></div>' % escape(verdict))
    # ② 科目別の達成状況
    s.append('<h2>② 科目別の達成状況</h2><table><tr><th>科目</th><th>目標</th><th>利用</th><th>残り</th><th>達成率</th><th>棒（10目盛り）</th><th>先月</th><th>昨年</th><th>判定</th></tr>')
    for u in D["units"]:
        judge = "▲超過" if u["over"] else ("○" if u["pct"] is not None else "—")
        name = escape(u["name"]) + ('<span class="nb">（%s）</span>' % escape(u["member_of"]) if u.get("member_of") else "")
        s.append('<tr%s><td>%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td><td>%s</td><td class="n">%s</td><td class="n">%s</td><td class="c">%s</td></tr>' % (
            ' class="over"' if u["over"] else "", name, _num(u["target"] or None), _num(u["actual"]), _num(u["remain"]),
            "%d％" % u["pct"] if u["pct"] is not None else "—", _bar(u["pct"]), _num(u["prev"]), _num(u["last_year"]), judge))
    s.append('</table>')
    # ③ 勘定科目別の利用額（2列）
    cats = D["cats"]
    half = (len(cats) + 1) // 2

    def ctab(rows):
        h = ['<table><tr><th>区分</th><th>件数</th><th>利用額</th><th>目標</th><th>超過</th></tr>']
        for c in rows:
            h.append('<tr%s><td>%s</td><td class="n">%d</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td></tr>' % (
                ' class="over"' if c["over"] else "", escape(c["cat"]), c["n"], _num(c["sum"]),
                _num(c["target"]) if c["target"] else "—", ("▲" + _num(c["over"])) if c["over"] else ""))
        h.append('</table>')
        return "".join(h)
    s.append('<h2>③ 勘定科目別の利用額</h2><div class="two"><div>%s</div><div>%s</div></div>' % (ctab(cats[:half]), ctab(cats[half:]) if cats[half:] else ""))
    # ④ 注目の明細
    s.append('<h2>④ 注目の明細</h2>')
    if D["flagged"]:
        s.append('<table class="flag"><tr><th>利用日</th><th>カード</th><th>店名</th><th>金額</th><th>メモ</th></tr>')
        for f in D["flagged"]:
            s.append('<tr><td class="c">%s</td><td class="c">%s</td><td>%s</td><td class="n">%s</td><td>%s</td></tr>' % (
                _md(f["date"]), escape(f["card"]), escape(f["shop"]), _num(f["amount"]), escape(f["memo"])))
        s.append('</table>')
        if D["flagged_more"]:
            s.append('<div class="note">ほかに %d 件（明細タブで確認できます）</div>' % D["flagged_more"])
    else:
        s.append('<div class="note">この月に「注目」を付けた明細はありません。</div>')
    # 総括（フッター）
    cm = D["comment"] or "（コメントはまだ書かれていません）"
    s.append('<div class="foot"><div class="lbl">総括</div><div class="t">%s</div><div class="cm%s">%s</div></div>' % (
        escape(D["title"] or "（タイトルなし）"), " small" if len(cm) > 220 else "", escape(cm)))
    s.append('</div></body></html>')
    return "".join(s)


AI_CSS = CSS + """
body { font-size: 8.6pt; }
h2 { margin: 2.4mm 0 1mm; }
.sumlist { margin: 0; padding-left: 5mm; font-size: 9.6pt; line-height: 1.5; }
.trend { margin: 0 0 1mm; }
.diag td { padding: .45mm 1mm; }
.diag td.cm { font-size: 8pt; line-height: 1.3; }
.diag td.cm .pt { display: block; font-size: 7.3pt; color: #333; }
.waste { display: grid; grid-template-columns: 1fr 1fr; gap: .8mm 5mm; margin: 0; padding: 0; list-style: none; counter-reset: w; }
.waste li { border-bottom: .3pt dotted #000; padding-bottom: .5mm; counter-increment: w; }
.waste li::before { content: counter(w) ". "; font-weight: 700; }
.waste .amt { float: right; font-weight: 700; }
.waste .dt { display: block; font-size: 7.6pt; color: #333; }
.box { border: .6pt solid #000; padding: 1.2mm 2.2mm; }
.box ul { margin: 0; padding-left: 4.5mm; }
.box li { margin-bottom: .5mm; }
.box .ef { display: block; font-size: 7.6pt; color: #333; }
.ainote { font-size: 6.8pt; color: #333; text-align: right; margin-top: .8mm; }
"""
VERDICT_MARK = {"good": "○ 良い", "warn": "△ 注意", "bad": "▲ 使いすぎ"}


def ai_html(ym, saved, printed, title="", comment=""):
    """AI分析の保存結果（saved：report と facts）を、A4縦1枚・白黒の「クレジットAI分析表」にする。"""
    R, F = saved["report"], saved.get("facts", {})
    units = F.get("units", [])
    months = sorted((units[0].get("history_3m") or {}).keys())[-2:] if units else []     # 直近2か月＋この月で3か月
    diag = {c["name"]: c for c in R.get("categories", [])}
    from datetime import date
    y, m = int(ym[:4]), int(ym[5:7])
    last = (date(y + (m == 12), m % 12 + 1, 1) - date.resolution).day
    s = ['<!doctype html><html lang="ja"><head><meta charset="utf-8"><title>クレジットAI分析表 %s</title><style>%s</style></head><body><div class="page">' % (escape(ym), AI_CSS)]
    s.append('<div class="hdr">%s 印刷　／　AI分析 %s</div>' % (_jdate(printed), escape(saved.get("at", ""))))
    s.append('<h1>クレジットAI分析表<small>%d年%d月（%d/1〜%d/%d）</small></h1>' % (y, m, m, m, last))
    # ① まとめ
    s.append('<h2>① この月のまとめ</h2><ul class="sumlist">%s</ul>' % "".join("<li>%s</li>" % escape(x) for x in R.get("summary", [])))
    # ② 科目ごとの流れと診断（数字はアプリ、診断はAI）
    s.append('<h2>② 科目ごとの流れと診断</h2><p class="trend">%s</p>' % escape(R.get("trend", "")))
    s.append('<table class="diag"><tr><th style="width:12%%">科目</th>%s<th style="width:9%%">この月</th><th style="width:8%%">目標</th><th style="width:7%%">達成率</th><th style="width:10%%">判定</th><th>AIの診断</th></tr>'
             % "".join('<th style="width:8%%">%d月</th>' % int(x[5:7]) for x in months))
    for u in units:
        c = diag.get(u["name"], {})
        bad = c.get("verdict") == "bad" or (u.get("pct") is not None and u["pct"] > 100)
        pts = "　".join("・" + escape(p) for p in c.get("points", [])[:2])
        s.append('<tr%s><td>%s</td>%s<td class="n"><b>%s</b></td><td class="n">%s</td><td class="n">%s</td><td class="c">%s</td><td class="cm">%s%s</td></tr>' % (
            ' class="over"' if bad else "", escape(u["name"]),
            "".join('<td class="n">%s</td>' % _num((u.get("history_3m") or {}).get(x)) for x in months),
            _num(u.get("actual")), _num(u["target"]) if u.get("target") else "なし",
            ("%d％" % u["pct"]) if u.get("pct") is not None else "—",
            VERDICT_MARK.get(c.get("verdict"), "—"), escape(c.get("comment", "")), '<span class="pt">%s</span>' % pts if pts else ""))
    s.append('</table>')
    # ③ 無駄遣いの候補（2列）
    s.append('<h2>③ 無駄遣いの候補</h2>')
    if R.get("waste"):
        s.append('<ol class="waste">%s</ol>' % "".join('<li><b>%s</b>%s<span class="dt">%s</span></li>' % (
            escape(w["title"]), '<span class="amt">%s</span>' % _yen(w["amount"]) if w.get("amount") is not None else "", escape(w["detail"])) for w in R["waste"][:6]))
    else:
        s.append('<div class="note">目立った無駄遣いの候補はありませんでした。</div>')
    # ④ 良かった点 ／ ⑤ 来月への提案
    s.append('<div class="two"><div><h2>④ 良かった点</h2><div class="box"><ul>%s</ul></div></div>' % ("".join("<li>%s</li>" % escape(g) for g in R.get("good", [])[:4]) or "<li>—</li>"))
    s.append('<div><h2>⑤ 来月への提案</h2><div class="box"><ul>%s</ul></div></div></div>' % ("".join(
        '<li><b>%s</b><span class="ef">%s</span></li>' % (escape(n["action"]), escape(n["effect"])) for n in R.get("next_month", [])[:5]) or "<li>—</li>"))
    # 総括
    cm = comment or "（コメントはまだ書かれていません）"
    s.append('<div class="foot"><div class="lbl">総括</div><div class="t">%s</div><div class="cm%s">%s</div></div>' % (
        escape(title or "（タイトルなし）"), " small" if len(cm) > 200 else "", escape(cm)))
    s.append('<div class="ainote">②の診断・③〜⑤の文章は AI（Claude）による読み解きです。金額・回数・％はアプリが計算した数字です。</div>')
    s.append('</div></body></html>')
    return "".join(s)
