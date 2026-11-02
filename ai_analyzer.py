# -*- coding: utf-8 -*-
# =============================================
# ai_analyzer.py
# 更新日: 2026-10-22
# 変更履歴:
#   2026-10-22 v0.1 新規作成。AI分析タブの「AI分析」ボタン用。card_logic.ai_facts() が計算した事実（数字はすべて確か）を
#                   Claude API に渡し、まとめ・科目ごとの診断・3か月の流れ・無駄遣いの候補・良かった点・来月への提案を
#                   決まった形（JSON）で書いてもらう。判定・計算は持たない（数字はアプリが出したものだけを使わせる）。
# =============================================
"""月の明細の読み解きを Claude に頼む。APIキーは scan_reader と同じく config.env の CLAUDE_API_KEY。"""
import json
import re

MODEL = "claude-sonnet-4-6"          # ai_comment.py・scan_reader.py と同じモデル

PROMPT = """あなたは家計のアドバイザーです。下の facts は、ある家庭のクレジットカード（楽天・イオン）の1か月分の利用を、
家計管理アプリがきちんと計算した事実です。これを読み解いて、無駄遣いがないかを日本語でやさしく伝えてください。

大事な決まり:
- 金額・回数・％は、facts にある数字だけを使う。自分で足し算や平均をして新しい数字を作らない。
- 「来月への提案」の効果だけは、facts の数字から「約○円」と簡単に見積もってよい（見積もりと分かる書き方にする）。
- 店名と金額しか分からないので、何を買ったかは決めつけない。memos・notes（タイトル・コメント・メモ）があれば手がかりにする。
- 責めない言い方にする。予算内の科目や、先月より減った科目はきちんとほめる。
- target が 0 や null の科目は「目標なし」として扱い、使いすぎとは言わない。members がある科目は、いくつかの区分で予算を一緒に使う「共同枠」。
- state が「途中の月」なら、まだ月の途中であることをふまえて書く（days_passed / days_in_month）。

次の形の JSON だけを返してください（説明文やコードの囲みは付けない）。

{"summary": ["今月のまとめを3行で（1行40文字くらいまで）", "…", "…"],
 "trend": "直近3か月の流れの読み解き（増えている科目・減っている科目）を2〜3文で",
 "categories": [{"name": "facts.units の name", "verdict": "good か warn か bad",
                 "comment": "この科目の診断を1〜2文で", "points": ["気づいた点（店名や回数を入れて）", "…"]}],
 "waste": [{"title": "無駄遣いの候補の見出し", "detail": "なぜそう思うか（店名・回数・金額）", "amount": 1234}],
 "good": ["良かった点", "…"],
 "next_month": [{"action": "来月やってみること", "effect": "約○円減らせる見込み など"}]}

- categories は facts.units の順に、全部入れる。verdict は good（予算内・問題なし）、warn（気をつけたい）、bad（使いすぎ）。
- waste は大きい順に3〜6件。amount はその候補に関わる金額（facts の数字）。無ければ空の配列。
- next_month は3〜5件。
"""


def _api_key():
    from scan_reader import _api_key as k
    return k()


def analyze(facts, api_key=None, model=MODEL):
    """facts を Claude に渡し、レポート（辞書）を返す。"""
    try:
        import anthropic
    except ImportError:
        raise ValueError("Claude API の部品（anthropic）が入っていません。黒い画面で python -m pip install anthropic を実行してください。")
    client = anthropic.Anthropic(api_key=api_key or _api_key())
    body = json.dumps(facts, ensure_ascii=False)
    msg = client.messages.create(model=model, max_tokens=6000,
                                 messages=[{"role": "user", "content": PROMPT + "\n\nfacts:\n" + body}])
    text = "".join(getattr(b, "text", "") for b in msg.content)
    return parse_report(text)


def parse_report(text):
    """Claude の返事（JSON。```で囲まれていても可）をレポートの辞書にそろえる。"""
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        raise ValueError("AI の返事を読み取れませんでした（返事が JSON ではありません）。")
    r = json.loads(m.group(0))
    as_list = lambda v: v if isinstance(v, list) else ([v] if v else [])
    cats = []
    for c in as_list(r.get("categories")):
        if isinstance(c, dict) and c.get("name"):
            v = str(c.get("verdict", "warn")).lower()
            cats.append({"name": str(c["name"]), "verdict": v if v in ("good", "warn", "bad") else "warn",
                         "comment": str(c.get("comment", "")), "points": [str(p) for p in as_list(c.get("points"))]})
    waste = []
    for w in as_list(r.get("waste")):
        if isinstance(w, dict) and w.get("title"):
            try:
                amt = int(str(w.get("amount", "")).replace(",", "").replace("円", "").replace("¥", "")) if w.get("amount") not in (None, "") else None
            except ValueError:
                amt = None
            waste.append({"title": str(w["title"]), "detail": str(w.get("detail", "")), "amount": amt})
    nxt = [{"action": str(n.get("action", "")), "effect": str(n.get("effect", ""))}
           for n in as_list(r.get("next_month")) if isinstance(n, dict) and n.get("action")]
    return {"summary": [str(s) for s in as_list(r.get("summary"))][:5], "trend": str(r.get("trend", "")),
            "categories": cats, "waste": waste, "good": [str(g) for g in as_list(r.get("good"))], "next_month": nxt}
