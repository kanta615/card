# -*- coding: utf-8 -*-
# =============================================
# card_view.py
# 更新日: 2026-10-11
# 変更履歴:
#   2026-10-11 v0.1 新規作成。画面（card_ui.html）からの依頼を受け、card_logic の結果を
#                   表示用のデータ（JSON）に並べ替えて返す窓口。判定・計算は持たない。
#   2026-10-11 v1.2 月間分析の各ブロックに利用回数（その科目を使った日数）を追加。
#                   勘定科目別の利用額のグラフを月間分析タブへ移した（do_cat_chart）。
#   2026-10-11 v1.1 イオンのコピペ（暮らしのマネーサイトの明細ページのコピー）に対応。
#   2026-10-11 v1.0 コピペで明細が見つからないとき、クリップボードの中身（文字数と先頭）を表示し、
#                   中身を import/ に「clipboard_読めなかった_日時.txt」として保存する（原因を確かめるため）。
#   2026-10-11 v0.9 取込の確認に「ファイル（コピー）に無いので外れる明細」を出す。
#   2026-10-11 v0.8 取込タブの「コピペ」（クリップボードの e-NAVI 明細ページの文字）を追加（do_plan_clipboard）。
#                   月間・今週の集計を do_month_summary に分け、月間分析・週間分析タブから使えるようにした。
#   2026-10-11 v0.7 取込の確認に、イオンの「ご利用明細」CSVの今回ご請求金額・お支払い日を出す。
#   2026-10-11 v0.6 取込の確認に、楽天e-NAVIのキャンセル（返金）と分割払いの件数を出す。
#   2026-10-11 v0.5 ダッシュボードに締め日ごとの集計（本日時点）、カレンダーに食費1回分を追加。
#   2026-10-11 v0.4 カレンダーの各日に色分け（level）を付けた。手動修正の呼び名を「イレギュラー処理」に。
#   2026-10-11 v0.3 ダッシュボードの次回支払は「その月の明細の合計」を出す。週間分析の先月・昨年の比較を外した（月間分析は残す）。
#                   カレンダーは利用日ごとの利用額と、その日の明細を返すように変更。
#   2026-10-11 v0.2 ダッシュボードに次回支払、週間・月間分析に先月・昨年の比較、カレンダータブ（do_calendar）を追加。
# =============================================
"""画面と card_logic・storage の間の窓口（CardApp）。

画面の JS は api('関数名', {引数}) を呼ぶだけで、ここが card_logic を呼んで結果を返す。
ここで行うのは「並べる・名前を付ける・保存を呼ぶ」だけで、金額の計算や区分の判定は
すべて card_logic.py に任せる（ロジックの一元管理）。
"""
import base64
import json
import os
import traceback
from datetime import date, datetime

import card_logic as L
import csv_loader
import storage

HERE = os.path.dirname(os.path.abspath(__file__))
IMPORT_DIR = os.path.join(HERE, "import")


def _bar(p, ideal=None):
    m = L.bar_model(p)
    m["ideal"] = ideal
    return m


def _txn_row(data, t):
    k = L.classify(data, t)
    r = k["rule"]
    if r is None:
        rule_text = "該当ルールなし"
    elif r.get("manual"):
        rule_text = "イレギュラー処理（手動）"
    else:
        rule_text = "%s 部分一致「%s」" % (r["id"], r["match"])
    return {"id": t["id"], "date": t["date"], "card": t["card"], "shop": t["shop"], "shop_raw": t.get("shop_raw", ""),
            "amount": t["amount"], "user": t.get("user", ""), "cat": k["cat"], "rule": rule_text,
            "uncat": r is None, "manual": t["id"] in data.manual, "pay_n": L.pay_count(t),
            "restored": bool(t.get("restored")), "memo": data.memos.get(t["id"], "")}


class CardApp:
    """画面からの依頼を処理する（Qt に依存しないので、テストや確認用サーバーからも使える）。"""

    def __init__(self, cfg=None, today=None):
        self.cfg = cfg
        self._today = today
        self.pending = None          # 取込の確認中の計画
        self.pending_raw = None      # 取込の確認中のファイル原本（確定時に import/ へ保存）
        self.clipboard = None        # クリップボードの文字を返す関数（Card Management.py が Qt のものを渡す）
        storage.ensure_tables(cfg)
        self.data = storage.load(cfg)

    # ── 共通 ──────────────────────────────────────
    def today(self):
        return self._today or date.today().isoformat()

    def save(self):
        storage.save(self.data, self.cfg)

    def api(self, request_json):
        """画面からの依頼を1つ処理し、JSON文字列で返す。失敗しても画面が固まらないよう必ず返す。"""
        try:
            req = json.loads(request_json)
            fn = getattr(self, "do_" + req["fn"])
            res = fn(**(req.get("args") or {}))
            return json.dumps({"ok": True, "data": res}, ensure_ascii=False, default=str)
        except Exception as e:
            traceback.print_exc()
            return json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False)

    def _ym(self, ym):
        return L.nav_month(self.data, self.today(), ym, 0)["ym"]

    # ── 月ナビ ─────────────────────────────────────
    def do_nav(self, ym=None, step=0):
        n = L.nav_month(self.data, self.today(), ym or L.ym_of(self.today()), int(step))
        n["today"] = self.today()
        n["ingest"] = {c: L.last_date(self.data, c) for c in L.CARDS}
        n["theme"] = self.data.settings["theme"]
        return n

    def do_now(self):
        return self.do_nav(L.ym_of(self.today()), 0)

    # ── ダッシュボード ───────────────────────────────
    def _month_summary(self, ym):
        d, today = self.data, self.today()
        M = L.month_summary(d, ym, today)
        M["bar"] = _bar(M["pct"], M["ideal_pct"] if 0 < M["ideal_pct"] < 100 else None)
        M["color"] = L.band_color(M["pct"])
        for w in M["weeks"]:
            w["bar"], w["color"] = _bar(w["pct"]), L.band_color(w["pct"])
            w["is_today"] = w["start"] <= today <= w["end"]
        W = M["cur"]
        M["cur"] = dict(W, bar=_bar(W["pct"]), color=L.band_color(W["pct"]), is_today=W["start"] <= today <= W["end"])
        return M

    def do_month_summary(self, ym):
        """月間（全体）のバーと、各週のバー・一覧（月間分析・週間分析タブで使う）。"""
        ym = self._ym(ym)
        return dict(self._month_summary(ym), ym=ym)

    def do_dashboard(self, ym):
        d, today = self.data, self.today()
        ym = self._ym(ym)
        M = self._month_summary(ym)
        wi = L.default_week(d, ym, today)
        tiles = []
        for c in L.analysis_cats(d):
            b = L.week_block(d, ym, today, [c], wi)
            tiles.append({"cat": c, "remain": b["remain"], "target": b["target"], "actual": b["actual"],
                          "state": b["state"], "pct": b["pct"], "color": L.band_color(b["pct"]),
                          "no": b["no"], "start": b["start"], "end": b["end"], "is_today": b["start"] <= today <= b["end"]})
        imp = L.important(d, ym)
        s = d.settings
        return {"ym": ym, "month": M, "tiles": tiles, "used": L.month_used(d, ym), "billing": L.billing(d, today),
                "important": {"tagged": imp["tagged"], "largest": imp["largest"], "threshold": s["important"]},
                "carry_note": {"carry": M["carry"], "on": s["carry_month"], "start": s["carry_start"]}}

    # ── 明細 ──────────────────────────────────────
    def _month_txns(self, ym, card="all"):
        a, b = L.month_range(ym)
        return [t for t in self.data.txns if a <= t["date"] <= b and (card == "all" or t["card"] == card)]

    def _groups(self, txns):
        return [{"cat": g["cat"], "n": g["n"], "sum": g["sum"],
                 "items": [_txn_row(self.data, t) for t in g["items"]]} for g in L.group_by_category(self.data, txns)]

    def do_list(self, ym, card="all"):
        ym = self._ym(ym)
        txns = self._month_txns(ym, card)
        return {"ym": ym, "n": len(txns), "sum": sum(t["amount"] for t in txns), "groups": self._groups(txns)}

    def do_save_memo(self, id, memo):
        memo = (memo or "").strip()
        if memo:
            self.data.memos[id] = memo
        else:
            self.data.memos.pop(id, None)
        storage.save_memo(id, memo, self.cfg)
        return True

    # ── 週間分析・月間分析 ────────────────────────────
    def _blocks(self):
        ac = L.analysis_cats(self.data)
        out = [{"title": c, "cats": [c], "cat": c} for c in ac]
        if len(ac) > 1:
            out.append({"title": "%d科目合計" % len(ac), "cats": ac, "cat": None})
        return out

    def do_week(self, ym, wk=None):
        d, today = self.data, self.today()
        ym = self._ym(ym)
        if wk is None:
            wk = L.default_week(d, ym, today)
        chips = [{"no": w["no"], "start": w["start"], "end": w["end"], "is_today": w["start"] <= today <= w["end"]}
                 for w in L.weeks(d, ym, 0, L.ref_date(ym, today))]
        blocks = []
        for b in self._blocks():
            W = L.week_block(d, ym, today, b["cats"], int(wk))
            blocks.append(dict(b, state=W["state"], pct=W["pct"], color=L.band_color(W["pct"]), actual=W["actual"],
                               target=W["target"], carry=W["carry"], remain=W["remain"], month_base=W["month_base"],
                               bar=_bar(W["pct"], W["ideal_pct"]),
                               input=L.cat_base(d, ym, b["cat"]) if b["cat"] else None))
        return {"ym": ym, "wk": int(wk), "chips": chips, "blocks": blocks}

    def do_month(self, ym):
        d, today = self.data, self.today()
        ym = self._ym(ym)
        ref = L.ref_date(ym, today)
        a, b_end = L.month_range(ym)
        info = {"dim": L.dim(ym), "state": "future" if ref is None else ("cur" if ref < b_end else "past"),
                "day": int(ref[8:10]) if ref else 0}
        info["ideal"] = round(info["day"] / info["dim"] * 100) if info["state"] == "cur" else None
        blocks = []
        for b in self._blocks():
            M = L.month_block(d, ym, today, b["cats"])
            blocks.append(dict(b, cmp=L.month_compare(d, ym, b["cats"]), days=L.use_days(d, a, b_end, b["cats"]), **{k: M[k] for k in ("state", "pct", "actual", "target", "carry", "remain", "base")},
                               color=L.band_color(M["pct"]), bar=_bar(M["pct"], M["ideal_pct"]),
                               input=L.cat_base(d, ym, b["cat"]) if b["cat"] else None))
        return {"ym": ym, "info": info, "blocks": blocks}

    # ── カレンダー（支払額） ──────────────────────────────
    def do_calendar(self, ym):
        import calendar as _cal
        d, today = self.data, self.today()
        ym = self._ym(ym)
        y, m = int(ym[:4]), int(ym[5:7])
        du = L.daily_usage(d, ym)
        weeks = []
        for wk in _cal.Calendar(firstweekday=0).monthdatescalendar(y, m):     # 月曜始まり（monitor14と同じ）
            row = []
            for day in wk:
                k = day.isoformat()
                e = du.get(k) if day.month == m else None
                row.append({"date": k, "day": day.day, "wd": day.weekday(), "in_month": day.month == m,
                            "today": k == today, "total": e["total"] if e else None, "n": e["n"] if e else 0,
                            "level": L.day_level(e["total"]) if e else None,
                            "by_card": e["by_card"] if e else {},
                            "items": [_txn_row(d, t) for t in e["items"]] if e else []})
            weeks.append(row)
        used = L.month_used(d, ym)
        big = max(du.items(), key=lambda kv: kv[1]["total"]) if du else None
        return {"ym": ym, "weeks": weeks, "total": used["sum"], "n": used["n"], "by_card": used["by_card"],
                "n_days": len(du), "avg": round(used["sum"] / len(du)) if du else 0,
                "food_meal": L.food_per_meal(d, today),
                "max_day": {"date": big[0], "total": big[1]["total"]} if big else None}

    def do_cat_chart(self, ym, card="all"):
        """勘定科目別の利用額（月間分析タブの一番下のグラフ）。"""
        ym = self._ym(ym)
        txns = self._month_txns(ym, card)
        return {"ym": ym, "cats": L.by_category(self.data, txns), "n": len(txns), "sum": sum(t["amount"] for t in txns)}

    # ── 取込 ──────────────────────────────────────
    def do_imports(self, ym, card="all", cat=None):
        d = self.data
        ym = self._ym(ym)
        panes = {}
        for c in L.CARDS:
            last = next((l for l in d.log if l["card"] == c), None)
            ds = sorted(t["date"] for t in d.txns if t["card"] == c)
            panes[c] = {"last": last, "first": ds[0] if ds else None, "end": ds[-1] if ds else None, "n": len(ds)}
        txns = self._month_txns(ym, card)
        cats = L.by_category(d, txns)
        if cat and not any(g["cat"] == cat for g in cats):
            cat = None
        rows = [_txn_row(d, t) for t in txns if not cat or L.classify(d, t)["cat"] == cat]
        rows.sort(key=lambda r: (r["date"], r["amount"]), reverse=True)
        dups = sorted(d.dups, key=lambda x: (x.get("dup_at", ""), x["date"]), reverse=True)
        return {"ym": ym, "panes": panes, "log": d.log, "dups": dups, "cats": cats, "cat": cat,
                "n": len(txns), "sum": sum(t["amount"] for t in txns), "rows": rows}

    def do_plan_import(self, card, name, b64):
        raw = base64.b64decode(b64)
        text = None
        for enc in csv_loader.ENCODINGS:
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            return {"ok": False, "message": "文字コードが読めません（UTF-8 でも Shift_JIS でもありません）。"}
        p = L.plan_import(self.data, card, name, text)
        if not p["ok"]:
            self.pending = self.pending_raw = None
            return p
        self.pending, self.pending_raw = p, (name, raw)
        return self._plan_summary(p, card, name)

    def do_plan_clipboard(self, card, text=None):
        """取込タブの「コピペ」：クリップボードの文字（e-NAVIの明細ページを全選択してコピーしたもの）を読む。"""
        site = {"rakuten": ("e-NAVI", csv_loader.read_enavi_web), "aeon": ("暮らしのマネーサイト", csv_loader.read_aeon_web)}
        if card not in site:
            return {"ok": False, "message": "このカードのコピペには対応していません。"}
        sname, reader = site[card]
        if text is None:
            text = self.clipboard() if self.clipboard else ""
        if not (text or "").strip():
            return {"ok": False, "message": "クリップボードが空です。%sの明細ページで Ctrl+A → Ctrl+C を押してから、もう一度押してください。" % sname}
        name = "クリップボード_%s画面" % sname
        p = L.plan_import(self.data, card, name, text, reader=reader)
        if not p["ok"]:
            self.pending = self.pending_raw = None
            saved = ""
            try:                                                    # 原因を確かめられるよう中身を保存
                os.makedirs(IMPORT_DIR, exist_ok=True)
                fn = "clipboard_読めなかった_%s.txt" % datetime.now().strftime("%Y%m%d_%H%M%S")
                with open(os.path.join(IMPORT_DIR, fn), "w", encoding="utf-8") as f:
                    f.write(text)
                saved = "（中身を import フォルダの %s に保存しました）" % fn
            except Exception as e:
                print("[clipboard 保存エラー] %s" % e)
            head = " ".join(text.split())[:80]
            return {"ok": False, "message": "クリップボードに%sの明細が見つかりませんでした。"
                    "クリップボードの中身：%d文字「%s%s」%s。%sの明細の表の上を一度クリックしてから Ctrl+A → Ctrl+C を押し、もう一度押してください。"
                    % (L.CARDS[card], len(text), head, "…" if len(text) > 80 else "", saved, sname)}
        self.pending, self.pending_raw = p, (name + ".txt", text.encode("utf-8"))
        return dict(self._plan_summary(p, card, "クリップボード（%sの明細ページ）" % sname), clip=True)

    def _plan_summary(self, p, card, name):
        short = lambda arr: [{"date": r["date"], "shop": r["shop"], "amount": r["amount"]} for r in arr]
        return {"ok": True, "card": card, "file": name, "from": p["from"], "to": p["to"], "add": len(p["add"]),
                "remove": len(p["remove"]), "dup": short(p["dup"]), "lost": short(p["lost"]),
                "carried": p["carried"], "errors": p["errors"],
                "cancel": short(p.get("cancel", [])), "installments": p.get("installments", 0),
                "statement": p.get("statement"), "sum": sum(r["amount"] for r in p["add"]), "adjusted": short(p.get("adjusted", [])),
                "dropped": short(sorted(p.get("dropped", []), key=lambda x: (x["date"], -x["amount"]), reverse=True))}

    def do_commit_import(self):
        p = self.pending
        if not p:
            return {"ok": False, "message": "確認中の取込がありません。"}
        L.commit_import(self.data, p)
        self.save()
        try:                                        # 原本を import/ に日付付きで保管
            os.makedirs(IMPORT_DIR, exist_ok=True)
            name, raw = self.pending_raw
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            with open(os.path.join(IMPORT_DIR, "%s_%s_%s" % (stamp, p["card"], os.path.basename(name))), "wb") as f:
                f.write(raw)
        except Exception as e:
            print("[import 保管エラー] %s" % e)
        self.pending = self.pending_raw = None
        return {"ok": True, "add": len(p["add"]), "remove": len(p["remove"]), "card": p["card"]}

    def do_cancel_import(self):
        self.pending = self.pending_raw = None
        return True

    def do_restore_dup(self, id):
        ok = L.restore_dup(self.data, id)
        if ok:
            self.save()
        return ok

    # ── ルール ─────────────────────────────────────
    def do_rules(self, ym, card="all"):
        d = self.data
        ym = self._ym(ym)
        stats = [{"id": s["rule"]["id"], "match": s["rule"]["match"], "cat": s["cat"], "kind": s["kind"],
                  "n": s["n"], "sum": s["sum"], "when": s["rule"].get("updated") or s["rule"].get("added", "")}
                 for s in L.rule_stats(d)]
        txns = self._month_txns(ym, card)
        return {"ym": ym, "rules": stats, "n_ui": len(d.custom_rules), "categories": d.settings["categories"],
                "n": len(txns), "sum": sum(t["amount"] for t in txns), "groups": self._groups(txns)}

    def do_change_category(self, id, shop, cat, mode):
        if mode == "one":
            L.set_manual(self.data, id, cat)
            self.save()
            return {"mode": "one", "message": "イレギュラー処理：「%s」のこの1件だけを %s に変更しました。ほかの明細とルールは変わりません。" % (shop, cat)}
        res = L.add_rule(self.data, shop, cat)
        self.save()
        r = res["rule"]
        return {"mode": "rule", "rule_id": r["id"],
                "message": "%s 部分一致「%s」→ %s をルールの先頭に追加しました。%d件の明細がこのルールで仕分けられています。" % (r["id"], shop, cat, res["hits"])}

    def do_clear_manual(self, id):
        L.clear_manual(self.data, id)
        self.save()
        return True

    # ── 設定 ──────────────────────────────────────
    def do_settings(self, ym):
        d = self.data
        ym = self._ym(ym)
        s = d.settings
        ac = L.analysis_cats(d)
        return {"ym": ym, "s": s, "months": L.months(d, self.today()), "check": L.target_check(d),
                "analysis": ac, "rest": [c for c in s["categories"] if c not in ac],
                "month_targets": dict({"__all": s["targets"].get(ym)}, **s["cat_targets"].get(ym, {}))}

    def do_update_settings(self, ym, action, payload):
        ok, msg = L.update_settings(self.data, self._ym(ym), action, payload or {})
        if ok:
            self.save()
        return {"ok": ok, "message": msg}

    def do_export(self):
        return json.dumps(storage.to_export(self.data), ensure_ascii=False)

    def do_import_backup(self, text):
        d = storage.from_export(json.loads(text))
        self.data = d
        self.save()
        return {"n": len(d.txns)}

    def do_clear_all(self):
        self.data = L.CardData().ensure()
        self.save()
        return True
