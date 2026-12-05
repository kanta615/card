# -*- coding: utf-8 -*-
# =============================================
# card_view.py
# 更新日: 2026-11-29
# 変更履歴:
#   2026-11-29 v6.8 合算枠（食費＝食品購入費＋外食）：月間分析のブロックに sum を渡す。設定の共同枠に比率（合算枠は区分の合計）を渡す。
#   2026-11-26 v6.7 「分析に加えるか」：分析のタブ（ダッシュボード・明細・カレンダー・月間・週間・年間・過去比較・AI・印刷）は
#                   L.analysis_data() のデータで数える（「加えない」は入らない）。月間分析・年間分析は all=True で全部の支払い
#                   （「分析に加えないものも表示」ボタン）。ルールタブは全部の明細を出し、行ごとに加える／加えないを選ぶ（do_set_include）。
#                   請求額・支払の予定は、これまでどおり全部の明細で数える。
#   2026-10-11 v0.1 新規作成。画面（card_ui.html）からの依頼を受け、card_logic の結果を
#                   表示用のデータ（JSON）に並べ替えて返す窓口。判定・計算は持たない。
#   2026-10-20 v3.7 月ナビ・年のナビの右に出す「本日・残り日数」（today_info）。
#   2026-10-23 v5.0 照合の結果から直す：明細を外す do_delete_txn()（店名を直すのは do_edit_txn を使う）。
#   2026-11-21 v6.6 バックアップがパソコンの中にだけ保存された日は「（Google ドライブには未コピー）」を添える（赤字）。
#   2026-11-15 v6.5 「あと○円/日」は月間・食費・消耗品費だけに出す（L.PER_DAY_UNITS）。
#   2026-11-15 v6.4 ページと照合：ページの「お支払い予定金額」を読み、一覧の合計と比べた結果（同額か、差額）を返す。
#   2026-11-14 v6.3 現金タブ：do_cash（月の一覧と入力用の区分）・do_cash_add・do_cash_update・do_cash_delete。
#   2026-11-10 v6.2 データの遅れを6日に（card_logic.DATA_LAG_DAYS）。説明の注釈を合わせた。
#   2026-11-06 v6.1 楽天VISA（rakuten_visa）を加えた：スキャン・コピペ・照合は楽天JCBと同じ e-NAVI の読み方。請求書PDFは、
#                   楽天の請求書なら、入れた枠（楽天JCB・楽天VISA）のカードとして保存する。
#   2026-11-06 v6.0 バックアップの大きさは、1MB未満なら KB で出す（「0.0MB」と出ていたため）。記録にバイト数が無いときは、
#                   バックアップのファイルそのものの大きさを見る（無ければ「1MB未満」）。
#   2026-11-03 v5.9 明細タブ・ルールタブに、今月の1回払いの件数（this_n_one）を返す（自動で先月に切り替えたあと、今月に戻すため）。
#   2026-11-03 v5.8 NEW は今回・前回の取り込みで新しく増えた明細（is_new(data, t)）。
#   2026-11-03 v5.7 理想ラインを4日遅れ（lag_day）で引き、今月の最初の4日は0％の位置に線を出す。明細・ルール・取込の一覧に NEW（is_new）。
#   2026-11-01 v5.6 印刷タブ：月間分析表・AI分析表それぞれの PDF作成（do_print_month・do_print_ai）とプレビュー（do_preview_month・do_preview_ai）。
#   2026-11-01 v5.5 ルールタブにも、その月の1回払いの件数（n_one）と今月（this_ym）を返す（今月が空なら先月を出すため）。
#   2026-11-01 v5.4 取込タブの一覧のはじめの支払月を default_statement_ym に。明細タブに、その月の1回払いの件数（n_one）を返す。
#   2026-10-31 v5.3 印刷タブ：出力の一覧 do_print_list()、クレジット月間分析表の PDF を作る do_print_month()。
#                   明細タブにタイトル・コメントを出すため、do_list に note・comment を付ける。
#   2026-10-27 v5.2 明細タブの「注目」：明細の行に flag を付け、do_set_flag() で付ける・外す。
#   2026-10-25 v5.1 勘定科目別の利用額は設定タブの順・目標つき（by_unit_targets。分割払いは月々の支払額で数える）。
#                   GitHubタブ（do_git_status・do_git_push・do_git_history）と、バックアップ更新の表示（do_nav の backup）。
#   2026-10-24 v5.0 取込の確認に、ページに合わせて直す分割払いの支払月（inst_fix）を渡す。
#   2026-10-23 v4.9 取込タブの「ページと照合」do_statement_check()（クリップボードのページのコピーと、アプリの一覧を突き合わせる）。
#   2026-10-23 v4.8 取込タブの「取込済みの明細」を、カード会社の明細と同じ一覧にする do_statement()（支払月ごと・請求書PDFの請求額と照合）。
#   2026-10-23 v4.7 カレンダーに「スーパー買い物」（food_days）を付ける。
#   2026-10-23 v4.6 ルールタブの明細も month_ledger（分割払いは月々の支払額の行）で出し、区分を変えられるようにした。
#   2026-10-23 v4.5 明細タブは month_ledger（分割払いは月々の支払額の行）で出す。行に分割の情報（split）を付ける。
#   2026-10-22 v4.4 AI分析を裏側（別のスレッド）で動かす do_ai_start()・do_ai_status()。分析中も画面が固まらず、
#                   「分析中！」の点滅が止まらない。分析中は二重に始めない。
#   2026-10-22 v4.3 AI分析タブ：保存した結果を返す do_ai_get()、「AI分析」ボタンで分析して保存する do_ai_run()。
#   2026-10-22 v4.2 カレンダーの各日に、食費を使った額（food）を付ける（🛒の印）。
#   2026-10-22 v4.1 カレンダーの「一番使った日」を「食品購入額」（food_shop_avg）に変更。
#   2026-10-22 v4.0 カレンダーのメモ（do_save_cal_memo）。
#   2026-10-22 v3.9 ダッシュボードの今月利用額・残金・％は、月間分析の「月間」と同じ数字（month_plain）にした。
#   2026-10-20 v3.8 分析のブロックは unit_block（共同枠の内訳のブロックにも対応）で作る。
#   2026-10-17 v3.6 店名の検索に期間（開始月〜終了月）を追加。検索は明細タブへ移した。
#   2026-10-17 v3.5 月間分析に「あと○円/日」（per_day）、勘定科目別の利用額は共同枠でまとめる（by_unit）。
#   2026-10-17 v3.4 分析のブロックと月額残額を「分析の単位」（区分1つ、または共同枠1つ）で並べる。
#   2026-10-15 v3.3 月間分析の「月間」は繰越を入れない設定の目標で返す（plain）。
#   2026-10-15 v3.2 ルールタブの店名の検索 do_search()（区分ごとにまとめて返す）。
#   2026-10-15 v3.1 月間分析のコメント（do_save_month_comment）と、過去比較タブ（do_past）を追加。
#   2026-10-15 v3.0 明細の店名・金額を手で直す do_edit_txn()。
#   2026-10-15 v2.9 イオンのスキャンにも対応。スキャンで集める行をカードごとに分けた（self.scans）。
#   2026-10-15 v2.8 スキャンで読んだ店名の読み違いを直してから集める（fix_scan_shops）。直した店名を画面に出す（fixed）。
#   2026-10-15 v2.7 スキャンで、読み取った行のほとんどに金額が無いときは「金額の列が写っていない」と知らせる（warn）。
#   2026-10-15 v2.6 スキャンで明細の形に直せなかったときは、外した理由と Claude の返事の最初の部分をその場で出す。
#   2026-10-15 v2.5 スキャンの確かめ用に、Claude の返事を import/ に保存する。取込の確認で0件のときは、その旨を詳しく出す。
#   2026-10-15 v2.4 取込タブの「スキャン」：画面を撮り（capture）、Claude API で行を読み（vision）、
#                   続けて撮った分をまとめてから、コピペと同じ取込の確認へ流す（do_scan・do_scan_plan・do_scan_clear）。
#   2026-10-11 v2.3 年間分析に、確定した直近12か月の科目ごとの平均（rolling）を返す。
#   2026-10-11 v2.2 月間分析の請求額は bills_for_month()（イオンは締め月に出す）。
#   2026-10-11 v2.1 ダッシュボード：本日利用額・残金・先月／次回の請求額（statements）。週間残額を月額残額（月の目標 − 利用）に。
#   2026-10-11 v2.0 年間分析に、各月のコメント（月間分析で書いたもの）を返す。
#   2026-10-11 v1.9 請求書PDFをイオンにも対応。ドロップした枠のカードと請求書のカードが違うときは取り込まない。
#   2026-10-11 v1.8 請求額の合計は、取り込んだカードの分だけでも出す（partial）。合計と予算を比べた判定（verdict）を返す。
#   2026-10-11 v1.7 月間分析の請求額を楽天・イオンの両方と合計で返す（イオンは請求書の読取を作るまで「—」）。
#   2026-10-11 v1.6 ダッシュボードにドロップされた請求書PDFから請求額を読み、請求額の履歴に保存する（do_bill_pdf）。
#   2026-10-11 v1.5 月間分析に、その月の楽天の引き落とし額（請求額）と出どころを返す（bill）。
#   2026-10-11 v1.4 楽天の「コピペ」で、ご請求額の履歴のコピーも受け付ける（明細が無く請求額の行があるとき）。
#   2026-10-11 v1.3 年間分析タブ（do_year）と、月間分析の月ごとのコメント（do_save_month_note）を追加。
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
            "amount": t["amount"], "user": t.get("user", ""), "cat": k["cat"], "rule": rule_text, "split": t.get("split"),
            "flag": t["id"] in data.settings.get("flags", []),
            "new": L.is_new(data, t),
            "uncat": r is None, "manual": t["id"] in data.manual, "pay_n": L.pay_count(t),
            "restored": bool(t.get("restored")), "memo": data.memos.get(t["id"], ""),
            "include": L.in_analysis(data, t["id"])}


def data_today(data):
    """NEW の判定に使う今日（CardApp が持たせる。無ければ本当の今日）。"""
    return getattr(data, "_today", None) or datetime.now().strftime("%Y-%m-%d")


def load_backup_notice():
    """db_backup.py が書く backup/backup_status.json を読み、タブの行の右端の1行にする（monitor14 と同じ考え方）。
       成功: {'text': 'バックアップ更新 2026/10/25 09:30（43MB）', 'ok': True}、失敗: ok=False、ファイル無し: text=''。"""
    res = {"text": "", "ok": None}
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backup", "backup_status.json")
        if not os.path.exists(p):
            return res
        with open(p, encoding="utf-8") as f:
            b = json.load(f)
        when = datetime.fromisoformat(str(b.get("timestamp", "")).strip()).strftime("%Y/%m/%d %H:%M")
        if b.get("success"):
            nb, size = b.get("size_bytes"), b.get("size_mb")
            if nb is None and b.get("file") and os.path.exists(b["file"]):     # 前の版の記録：ファイルの大きさを見る
                nb = os.path.getsize(b["file"])
            if nb is not None:
                st = ("%dKB" % max(1, round(nb / 1024))) if nb < 1024 * 1024 else (
                    "%dMB" % round(nb / 1048576) if nb >= 10 * 1048576 else "%.1fMB" % (nb / 1048576))
            elif size is not None:
                st = "1MB未満" if float(size) < 0.1 else ("%dMB" % int(size) if float(size) >= 10 else "%sMB" % size)
            else:
                st = ""
            res = {"text": "バックアップ更新 %s%s" % (when, "（%s）" % st if st else ""), "ok": True}
            if b.get("drive_ok") is False:                         # パソコンの中には保存できたが、Google ドライブにはまだ
                res = {"text": res["text"] + "（Google ドライブには未コピー）", "ok": False}
        else:
            res = {"text": "バックアップ失敗 %s %s" % (when, str(b.get("error", ""))[:60]), "ok": False}
    except Exception as e:
        print("[load_backup_notice ERROR] %s" % e)
    return res


class CardApp:
    """画面からの依頼を処理する（Qt に依存しないので、テストや確認用サーバーからも使える）。"""

    def __init__(self, cfg=None, today=None):
        self.cfg = cfg
        self._today = today
        self.pending = None          # 取込の確認中の計画
        self.pending_raw = None      # 取込の確認中のファイル原本（確定時に import/ へ保存）
        self.clipboard = None        # クリップボードの文字を返す関数（Card Management.py が Qt のものを渡す）
        self.capture = None          # 画面を撮って PNG のリストを返す関数（Card Management.py が Qt のものを渡す）
        self.vision = None           # 画像のリスト → {'pay_title','rows'}（既定は scan_reader.read_statement_images）
        self.scans = {}              # スキャンで集めた行（カードごと）
        self.ai = None               # facts → レポート（既定は ai_analyzer.analyze。テストでは差し替える）
        self.ai_job = None           # 裏側で動いているAI分析 {'ym', 'running', 'result'}
        self.pdf = None              # HTML → PDF を作る関数（Card Management.py が Qt のものを渡す）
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
            self.data._today = self.today()                      # NEW の判定に使う今日
            fn = getattr(self, "do_" + req["fn"])
            res = fn(**(req.get("args") or {}))
            return json.dumps({"ok": True, "data": res}, ensure_ascii=False, default=str)
        except Exception as e:
            traceback.print_exc()
            return json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False)

    def _ym(self, ym):
        return L.nav_month(self.data, self.today(), ym, 0)["ym"]

    def _ad(self, all=False):
        """分析で使うデータ（L.analysis_data）。all=True なら「分析に加えない」ものも入れた全部の支払い。"""
        return L.analysis_data(self.data, bool(all))

    # ── 月ナビ ─────────────────────────────────────
    def do_nav(self, ym=None, step=0):
        n = L.nav_month(self.data, self.today(), ym or L.ym_of(self.today()), int(step))
        n["today"] = self.today()
        n["days_left"] = L.days_left(self.today())                   # 今月の残り日数（今日を含む）
        n["backup"] = load_backup_notice()                           # タブの行の右端「バックアップ更新」
        n["ingest"] = {c: L.last_date(self.data, c) for c in L.CARDS}
        n["theme"] = self.data.settings["theme"]
        return n

    def do_now(self):
        return self.do_nav(L.ym_of(self.today()), 0)

    # ── ダッシュボード ───────────────────────────────
    def _month_summary(self, ym, d=None):
        d, today = d or self._ad(), self.today()
        M = L.month_summary(d, ym, today)
        a0, b0 = L.month_range(ym)
        M["bar"] = _bar(M["pct"], M["ideal_pct"] if a0 <= self.today() <= b0 and M["ideal_pct"] < 100 else None)
        M["color"] = L.band_color(M["pct"])
        for w in M["weeks"]:
            w["bar"], w["color"] = _bar(w["pct"]), L.band_color(w["pct"])
            w["is_today"] = w["start"] <= today <= w["end"]
        W = M["cur"]
        M["cur"] = dict(W, bar=_bar(W["pct"]), color=L.band_color(W["pct"]), is_today=W["start"] <= today <= W["end"])
        return M

    def do_month_summary(self, ym, all=False):
        """月間（全体）のバーと、各週のバー・一覧（月間分析・週間分析タブで使う）。"""
        ym = self._ym(ym)
        d = self._ad(all)
        P = L.month_plain(d, ym, self.today())               # 月間分析の「月間」：繰越なしの設定の目標
        P["per_day"] = L.per_day_left(P["remain"], ym, self.today())
        a0, b0 = L.month_range(ym)
        cur = a0 <= self.today() <= b0
        P["bar"] = _bar(P["pct"], P["ideal_pct"] if cur and P["ideal_pct"] < 100 else None)   # 最初の遅れの日数（6日）は0％の位置に線
        return dict(self._month_summary(ym, d), ym=ym, plain=P)

    def do_dashboard(self, ym):
        d, today = self._ad(), self.today()
        ym = self._ym(ym)
        M = self._month_summary(ym, d)
        wi = L.default_week(d, ym, today)
        tiles = []                                                  # 月額残額（その月の目標 − 利用）
        for u in L.analysis_units(d):
            b = L.unit_block(d, ym, today, u)
            tiles.append({"cat": u["key"], "remain": b["remain"], "target": b["target"], "actual": b["actual"],
                          "state": b["state"], "pct": b["pct"], "color": L.band_color(b["pct"])})
        imp = L.important(d, ym)
        s = d.settings
        return {"ym": ym, "month": M, "tiles": tiles, "used": L.month_used(d, ym), "billing": L.billing(self.data, today), "stmt": L.statements(self.data, today),
                "plain": L.month_plain(d, ym, today),
                "important": {"tagged": imp["tagged"], "largest": imp["largest"], "threshold": s["important"]},
                "carry_note": {"carry": M["carry"], "on": s["carry_month"], "start": s["carry_start"]}}

    # ── 明細 ──────────────────────────────────────
    def _month_txns(self, ym, card="all"):
        a, b = L.month_range(ym)
        return [t for t in self.data.txns if a <= t["date"] <= b and (card == "all" or t["card"] == card)]

    def _groups(self, txns, d=None):
        d = d or self.data
        return [{"cat": g["cat"], "n": g["n"], "sum": g["sum"], "group": g.get("group"),
                 "items": [_txn_row(d, t) for t in g["items"]]} for g in L.group_by_category(d, txns)]

    def do_list(self, ym, card="all"):
        ym = self._ym(ym)
        d = self._ad()                                          # 「分析に加えない」は入れない（月間分析の利用と同じ）
        txns = L.month_ledger(d, ym, card)                      # 分割払いは、その月に支払う分の行
        s = self.data.settings
        return {"ym": ym, "n": len(txns), "sum": sum(t["amount"] for t in txns), "groups": self._groups(txns, d),
                "n_one": sum(1 for t in txns if not t.get("split")), "this_ym": L.ym_of(self.today()),
                "this_n_one": sum(1 for t in L.month_ledger(self.data, L.ym_of(self.today()), card) if not t.get("split")),
                "note": s.get("month_notes", {}).get(ym, ""), "comment": s.get("month_comments", {}).get(ym, ""),
                "title_max": L.TITLE_MAX}

    # ── 印刷（出力コーナー） ─────────────────────────────────
    def do_print_list(self, ym=None):
        """印刷タブに並べる出力（今後増やすときは、ここに足す）。tab は印刷タブの中のタブ。"""
        ym = self._ym(ym)
        a, b = L.month_range(ym)
        period = "%d年%d月（%d/%d〜%d/%d）" % (int(ym[:4]), int(ym[5:7]), int(a[5:7]), int(a[8:10]), int(b[5:7]), int(b[8:10]))
        saved = self.data.settings.get("ai_reports", {}).get(ym)
        return {"ym": ym, "items": [
            {"key": "month", "tab": "月間分析表", "title": "クレジット月間分析表", "period": period, "ok": True},
            {"key": "ai", "tab": "AI分析表", "title": "クレジットAI分析表", "period": period, "ok": bool(saved),
             "note": ("AI分析 %s" % saved["at"]) if saved else "この月はまだAI分析をしていません（AI分析タブで分析してから作れます）"}]}

    def _print_html(self, key, ym):
        """印刷する HTML（PDF作成とプレビューで同じものを使う）。作れないときは (None, 理由)。"""
        import print_report
        s = self.data.settings
        if key == "month":
            return print_report.month_html(L.print_month_data(self._ad(), ym, self.today())), None
        if key == "ai":
            saved = s.get("ai_reports", {}).get(ym)
            if not saved:
                return None, "%s年%d月はまだAI分析をしていません。先にAI分析タブで分析してください。" % (ym[:4], int(ym[5:7]))
            return print_report.ai_html(ym, saved, self.today(), s.get("month_notes", {}).get(ym, ""),
                                        s.get("month_comments", {}).get(ym, "")), None
        return None, "その帳票はありません。"

    PRINT_NAMES = {"month": "クレジット月間分析表", "ai": "クレジットAI分析表"}

    def _print_pdf(self, key, ym):
        ym = self._ym(ym)
        html, why = self._print_html(key, ym)
        if html is None:
            return {"ok": False, "message": why}
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "print", "%s_%s.pdf" % (self.PRINT_NAMES[key], ym))
        if not self.pdf:
            return {"ok": False, "message": "このアプリでは PDF を作れません（Card Management.py から起動してください）。"}
        try:
            self.pdf(html, path)
        except Exception as e:
            traceback.print_exc()
            return {"ok": False, "message": "PDFを作れませんでした（%s）。" % e}
        return {"ok": True, "path": path, "message": "PDFを作っています。できたら自動で開きます：%s" % path}

    def do_print_month(self, ym=None):
        """クレジット月間分析表（A4縦1枚・白黒）の PDF を作る。できたら PDF を開く。"""
        return self._print_pdf("month", ym)

    def do_print_ai(self, ym=None):
        """クレジットAI分析表（A4縦1枚・白黒）の PDF を作る。"""
        return self._print_pdf("ai", ym)

    def _preview(self, key, ym):
        ym = self._ym(ym)
        html, why = self._print_html(key, ym)
        return {"ok": html is not None, "html": html, "message": why}

    def do_preview_month(self, ym=None):
        return self._preview("month", ym)

    def do_preview_ai(self, ym=None):
        return self._preview("ai", ym)

    def do_edit_txn(self, id, shop=None, amount=None):
        try:
            t, learned = L.edit_txn(self.data, id, shop=shop, amount=amount)
        except ValueError as e:
            return {"ok": False, "message": str(e)}
        self.save()
        msg = "「%s」 %s に直しました。" % (t["shop_raw"], "¥{:,}".format(t["amount"]))
        if learned:
            msg += "次回からのスキャンで「%s」と読まれたときは、自動で「%s」に直します。" % learned
        return {"ok": True, "message": msg}

    def do_delete_txn(self, id):
        try:
            t = L.delete_txn(self.data, id)
        except ValueError as e:
            return {"ok": False, "message": str(e)}
        self.save()
        return {"ok": True, "message": "%s　%s　¥{:,} を外しました。".format(t["amount"]) % (t["date"].replace("-", "/"), t.get("shop_raw") or t["shop"])}

    def do_set_flag(self, id, on):
        on = L.set_flag(self.data, id, bool(on))
        self.save()
        return {"ok": True, "flag": on}

    def do_save_memo(self, id, memo):
        memo = (memo or "").strip()
        if self._hidden_cash(id):                              # 分析に加えない現金のメモは現金の側に持つ
            L.update_cash(self.data, id, memo=memo)
            self.save()
            return True
        if memo:
            self.data.memos[id] = memo
        else:
            self.data.memos.pop(id, None)
        storage.save_memo(id, memo, self.cfg)
        return True

    # ── 週間分析・月間分析 ────────────────────────────
    def _blocks(self):
        units = L.analysis_units(self.data)                     # 科目の並びは設定だけで決まる
        out = [{"title": u["title"], "cats": u["cats"], "cat": u["key"], "members": u["cats"] if u["group"] else None,
                "member_of": u.get("member_of"), "sum": u.get("sum", False), "unit": u} for u in units]
        if len(units) > 1:
            allc = list(dict.fromkeys(c for u in units for c in u["cats"]))
            out.append({"title": "%d科目合計" % len([u for u in units if not u.get("member_of")]), "cats": allc, "cat": None,
                        "members": None, "member_of": None, "unit": {"cats": allc}})
        return out

    def do_week(self, ym, wk=None):
        d, today = self._ad(), self.today()
        ym = self._ym(ym)
        if wk is None:
            wk = L.default_week(d, ym, today)
        chips = [{"no": w["no"], "start": w["start"], "end": w["end"], "is_today": w["start"] <= today <= w["end"]}
                 for w in L.weeks(d, ym, 0, L.ref_date(ym, today))]
        blocks = []
        for b in self._blocks():
            W = L.unit_block(d, ym, today, b["unit"], int(wk))
            blocks.append(dict(b, state=W["state"], pct=W["pct"], color=L.band_color(W["pct"]), actual=W["actual"],
                               target=W["target"], carry=W["carry"], remain=W["remain"], month_base=W["month_base"],
                               bar=_bar(W["pct"], W["ideal_pct"]),
                               input=L.cat_base(d, ym, b["cat"]) if b["cat"] else None))
        return {"ym": ym, "wk": int(wk), "chips": chips, "blocks": blocks}

    def do_month(self, ym, all=False):
        d, today = self._ad(all), self.today()
        ym = self._ym(ym)
        ref = L.ref_date(ym, today)
        a, b_end = L.month_range(ym)
        info = {"dim": L.dim(ym), "state": "future" if ref is None else ("cur" if ref < b_end else "past"),
                "day": int(ref[8:10]) if ref else 0}
        info["lag_day"] = L.lag_day(ym, today)                    # 明細は DATA_LAG_DAYS（6日）遅れで入るので、理想ラインはこの日までで引く
        info["lag"] = L.DATA_LAG_DAYS
        info["ideal"] = round(info["lag_day"] / info["dim"] * 100) if info["state"] == "cur" else None
        blocks = []
        for b in self._blocks():
            M = L.unit_block(d, ym, today, b["unit"])
            blocks.append(dict(b, cmp=L.month_compare(d, ym, b["cats"]), days=L.use_days(d, a, b_end, b["cats"]),
                               per_day=L.per_day_left(M["remain"], ym, today) if b["unit"].get("key") in L.PER_DAY_UNITS else None, group_actual=M.get("group_actual"), **{k: M[k] for k in ("state", "pct", "actual", "target", "carry", "remain", "base")},
                               color=L.band_color(M["pct"]), bar=_bar(M["pct"], M["ideal_pct"]),
                               input=L.cat_base(d, ym, b["cat"]) if b["cat"] else None))
        bill = L.bills_for_month(self.data, ym)                  # 請求額は全部の明細のまま
        known = [c for c in L.CARDS if bill[c]["src"] in ("pdf", "history")]
        bill_total = sum(bill[c]["amount"] for c in known) if known else None     # 取り込んだカードの分の合計
        budget = L.base_target(d, ym)                                            # 予算＝全体の月間目標
        return {"ym": ym, "info": info, "blocks": blocks, "note": d.settings.get("month_notes", {}).get(ym, ""),
                "comment": d.settings.get("month_comments", {}).get(ym, ""), "title_max": L.TITLE_MAX, "bill": bill, "bill_total": bill_total,
                "bill_partial": 0 < len(known) < len(L.CARDS), "bill_known": known, "budget": budget,
                "verdict": L.bill_verdict(bill_total, budget), "all": bool(all),
                "n_excluded": L.excluded_count(self.data, ym)}

    def do_bill_pdf(self, name, b64, card=None):
        """請求書PDF：請求月とご請求金額だけを読み、請求額の履歴に保存する（明細は変えない）。"""
        raw = base64.b64decode(b64)
        try:
            b = csv_loader.read_bill_pdf(raw)
        except ValueError as e:
            return {"ok": False, "file": name, "message": str(e)}
        except Exception as e:
            return {"ok": False, "file": name, "message": "PDFを読めませんでした（%s）。" % e}
        if card and L.card_kind(card) == b["card"]:             # 楽天の請求書は、入れた枠（楽天JCB・楽天VISA）のカードとして保存
            b = dict(b, card=card)
        elif card and b["card"] != card:
            name_ = "楽天（JCB・VISA）" if b["card"] == "rakuten" else L.CARDS[b["card"]]
            return {"ok": False, "file": name, "message": "これは%sカードの請求書です。%sの枠に入れてください。" % (name_, name_)}
        old = self.data.settings.get("billing_history", {}).get(b["card"], {}).get(b["ym"])
        L.set_billing_history(self.data, b["card"], [b], src="pdf")
        self.save()
        try:                                                    # 原本を import/ に保管
            os.makedirs(IMPORT_DIR, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            with open(os.path.join(IMPORT_DIR, "%s_%s_請求書_%s.pdf" % (stamp, b["card"], b["ym"])), "wb") as f:
                f.write(raw)
        except Exception as e:
            print("[import 保管エラー] %s" % e)
        return dict(b, ok=True, file=name, old=old)

    def do_save_cal_memo(self, ym, text):
        L.set_cal_memo(self.data, ym, text)
        self.save()
        return True

    # ── AI分析 ───────────────────────────────────────
    # ── GitHub（monitor14 と同じ：add → commit → push） ─────────────────────
    def do_git_status(self):
        import git_sync
        try:
            return git_sync.status()
        except Exception as e:
            return {"changed": -1, "commit": None, "error": str(e)}

    def do_git_push(self):
        import git_sync
        try:
            r = git_sync.push()
            print("[GitHub] PUSH %s: %s" % ("OK" if r["ok"] else "NG", r["message"]))
            return r
        except Exception as e:
            traceback.print_exc()
            return {"ok": False, "message": str(e), "commit": None}

    def do_git_history(self):
        import git_sync
        try:
            return git_sync.history(6)
        except Exception:
            return []

    # ── 現金（手入力） ────────────────────────────────────
    def do_cash(self, ym=None):
        ym = self._ym(ym)
        r = L.cash_list(self.data, ym)
        return dict(r, ym=ym, today=self.today(), categories=self.data.settings["categories"])

    def do_cash_add(self, date, shop, cat, amount, include=True, memo="", flag=False):
        try:
            cid = L.add_cash(self.data, date, shop, cat, amount, include, memo, flag)
        except ValueError as e:
            return {"ok": False, "message": str(e)}
        self.save()
        return {"ok": True, "id": cid, "ym": date[:7]}

    def do_cash_update(self, id, **f):
        try:
            r = L.update_cash(self.data, id, **f)
        except ValueError as e:
            return {"ok": False, "message": str(e)}
        self.save()
        return {"ok": True, "row": r}

    def do_cash_delete(self, id):
        try:
            x = L.delete_cash(self.data, id)
        except ValueError as e:
            return {"ok": False, "message": str(e)}
        self.save()
        return {"ok": True, "message": "%s　%s　¥{:,} を消しました。".format(x["amount"]) % (x["date"].replace("-", "/"), x.get("shop_raw") or x["shop"])}

    def do_statement(self, card="rakuten", pay_ym=None):
        """取込タブ：カード会社の明細ページと同じ並びの一覧（支払月ごと）。請求書PDF・明細書の請求額があれば照合する。"""
        d, today = self.data, self.today()
        months = L.statement_months(d, card, today)
        pay_ym = pay_ym if pay_ym in months else L.default_statement_ym(d, card, today)
        S = L.statement_rows(d, card, pay_ym)
        row = lambda t: {"id": t["id"], "date": t["date"], "shop_raw": t.get("shop_raw") or t["shop"], "user": t.get("user", ""),
                         "pay": t.get("pay") or "1回払い", "amount": t["amount"], "cat": L.classify(d, t)["cat"], "new": L.is_new(d, t)}
        bill = d.settings.get("billing_history", {}).get(card, {}).get(pay_ym)
        return {"card": card, "pay_ym": pay_ym, "months": months, "pay_date": L.pay_date(card, pay_ym),
                "closed": pay_ym < L.open_pay_ym(card, today),
                "one": [row(t) for t in S["one"]],
                "inst": [dict(row(x["txn"]), part=x["part"], k=x["k"], n=x["n"], used=x["used"],
                              principal=x["txn"].get("principal") or x["txn"]["amount"]) for x in S["inst"]],
                "total": S["total"], "n": S["n"], "one_sum": S["one_sum"], "inst_sum": S["inst_sum"],
                "bill": bill, "bill_src": d.settings.get("billing_src", {}).get(card, {}).get(pay_ym)}

    def do_statement_check(self, card="rakuten", pay_ym=None, text=None):
        """ページと照合：クリップボードのページのコピーを読み、アプリの一覧と1件ずつ突き合わせる（取り込みはしない）。"""
        if text is None:
            text = self.clipboard() if self.clipboard else ""
        if not (text or "").strip():
            return {"ok": False, "message": "クリップボードが空です。カード会社の明細ページで Ctrl+A → Ctrl+C してから押してください。"}
        reader = csv_loader.read_aeon_web if card == "aeon" else csv_loader.read_enavi_web
        try:
            recs, errors, notes = reader(text)
        except Exception as e:
            return {"ok": False, "message": "ページを読み取れませんでした（%s）。" % e}
        if not recs:
            return {"ok": False, "message": "クリップボードに%sの明細が見つかりませんでした。" % L.CARDS[card]}
        page_ym = (notes.get("statement") or {}).get("pay_ym")
        if not page_ym and L.card_kind(card) == "rakuten":              # 見出しが無いコピー：明細から支払月を見分ける
            page_ym = L._best_ym([r for r in recs if L.pay_count(r) <= 1], card)
        pay_ym = page_ym or pay_ym or L.open_pay_ym(card, self.today())
        st = notes.get("statement") or {}
        c = L.compare_statement(self.data, card, pay_ym, recs, pay_total=st.get("pay_total"))
        return dict(c, ok=True, card=card, pay_ym=pay_ym, page_ym=page_ym, pay_total_note=st.get("pay_total_note"))

    def do_ai_get(self, ym):
        """保存してあるその月のAI分析の結果（無ければ None）。"""
        ym = self._ym(ym)
        job = self.ai_job or {}
        return {"ym": ym, "saved": self.data.settings.get("ai_reports", {}).get(ym),
                "n_transactions": sum(1 for t in self._ad().txns if t["date"][:7] == ym),
                "running": bool(job.get("running")), "running_ym": job.get("ym") if job.get("running") else None}

    def do_ai_start(self, ym):
        """AI分析を裏側で始める（すぐに戻る）。分析中なら二重には始めない。"""
        import threading
        ym = self._ym(ym)
        if self.ai_job and self.ai_job.get("running"):
            return {"ok": False, "running": True, "message": "%sを分析中です。終わるまでお待ちください。" % self.ai_job["ym"]}
        job = {"ym": ym, "running": True, "result": None}
        self.ai_job = job

        def work():
            try:
                job["result"] = self.do_ai_run(ym)
            except Exception as e:
                traceback.print_exc()
                job["result"] = {"ok": False, "message": "AI分析でエラーになりました（%s）。" % e}
            finally:
                job["running"] = False
        threading.Thread(target=work, daemon=True).start()
        return {"ok": True, "running": True, "ym": ym}

    def do_ai_status(self):
        """裏側のAI分析の様子。終わっていれば結果も返す。"""
        job = self.ai_job or {}
        return {"running": bool(job.get("running")), "ym": job.get("ym"), "result": None if job.get("running") else job.get("result")}

    def do_ai_run(self, ym):
        """その月を分析して保存する（「AI分析」「もう一度分析」ボタン）。"""
        ym = self._ym(ym)
        facts = L.ai_facts(self._ad(), ym, self.today())
        if not facts["n_transactions"]:
            return {"ok": False, "message": "この月の明細がまだありません。"}
        try:
            if self.ai is None:
                import ai_analyzer
                self.ai = ai_analyzer.analyze
            report = self.ai(facts)
        except ValueError as e:
            return {"ok": False, "message": str(e)}
        except Exception as e:
            traceback.print_exc()
            return {"ok": False, "message": "AI分析でエラーになりました（%s）。" % e}
        import ai_analyzer
        L.save_ai_report(self.data, ym, report, facts, model=ai_analyzer.MODEL)
        self.save()
        return {"ok": True, "ym": ym, "saved": self.data.settings["ai_reports"][ym]}

    def do_save_month_comment(self, ym, text):
        L.set_month_comment(self.data, ym, text)
        self.save()
        return True

    def do_past(self, year=None):
        """過去比較：今年・去年・一昨年。"""
        y = year or self.today()[:4]
        return L.past_compare(self._ad(), y, today=self.today())

    def do_save_month_note(self, ym, text):
        L.set_month_note(self.data, ym, text)
        self.save()
        return True

    # ── 年間分析 ─────────────────────────────────────
    def do_year(self, year=None, step=0, all=False):
        d, today = self._ad(all), self.today()
        ys = L.years(d, today)
        y = year if year in ys else today[:4] if today[:4] in ys else ys[-1]
        i = min(len(ys) - 1, max(0, ys.index(y) + int(step)))
        y = ys[i]
        res = L.year_summary(d, y, today)
        res["rolling"] = L.rolling_avg(d, today, res["cats"])
        notes = d.settings.get("month_notes", {})
        for m in res["months"]:
            m["note"] = notes.get(m["ym"], "")
        res.update({"has_prev": i > 0, "has_next": i < len(ys) - 1, "this_year": today[:4], "all": bool(all),
                    "today": today, "days_left": L.days_left(today),
                    "ingest": {c: L.last_date(d, c) for c in L.CARDS}})
        return res

    # ── カレンダー（支払額） ──────────────────────────────
    def do_calendar(self, ym):
        import calendar as _cal
        d, today = self._ad(), self.today()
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
                            "food": L.food_amount(d, e["items"]) if e else 0,
                            "by_card": e["by_card"] if e else {},
                            "items": [_txn_row(d, t) for t in e["items"]] if e else []})
            weeks.append(row)
        used = L.month_used(d, ym)
        big = max(du.items(), key=lambda kv: kv[1]["total"]) if du else None
        return {"ym": ym, "weeks": weeks, "total": used["sum"], "n": used["n"], "by_card": used["by_card"],
                "n_days": len(du), "avg": round(used["sum"] / len(du)) if du else 0,
                "food_meal": L.food_per_meal(d, today), "memo": d.settings.get("cal_memos", {}).get(ym, ""),
                "max_day": {"date": big[0], "total": big[1]["total"]} if big else None,
                "food_shop": L.food_shop_avg(d, ym), "food_days": L.food_days_avg(d, ym)}

    def do_cat_chart(self, ym, card="all", all=False):
        """勘定科目別の利用額（月間分析タブの一番下のグラフ）。"""
        ym = self._ym(ym)
        d = self._ad(all)
        txns = L.month_ledger(d, ym, card)                    # 月間の利用と同じ数え方（分割払いは月々の支払額）
        return {"ym": ym, "cats": L.by_unit_targets(d, txns, ym), "n": len(txns), "sum": sum(t["amount"] for t in txns),
                "with_target": card == "all"}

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

    # ── スキャン（ブラウザに表示した明細ページを画像で読む） ─────────────────
    SCAN_SITE = {"rakuten": "e-NAVI", "rakuten_visa": "e-NAVI", "aeon": "暮らしのマネーサイト"}

    def _scan(self, card):
        return self.scans.setdefault(card, {"rows": [], "pay_title": None, "shots": 0})

    def do_scan(self, card="rakuten"):
        """画面を1回撮って読み取り、そのカードのこれまでのスキャンの行に足す。"""
        if card not in self.SCAN_SITE:
            return {"ok": False, "message": "このカードのスキャンには対応していません。"}
        if not self.capture:
            return {"ok": False, "message": "このアプリでは画面を撮れません（Card Management.py から起動してください）。"}
        import scan_reader
        try:
            shots = self.capture()
            if self.vision is None:
                self.vision = lambda imgs, c: scan_reader.read_statement_images(imgs, card=c)
            res = self.vision(shots, card)
        except ValueError as e:
            return {"ok": False, "message": str(e)}
        except Exception as e:
            traceback.print_exc()
            return {"ok": False, "message": "画像の読み取りでエラーになりました（%s）。" % e}
        try:                                                    # 撮った画像と Claude の返事を import/ に保管（確かめ用）
            os.makedirs(IMPORT_DIR, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            for i, b in enumerate(shots, 1):
                with open(os.path.join(IMPORT_DIR, "%s_%s_scan_%d.png" % (stamp, card, i)), "wb") as f:
                    f.write(b)
            if scan_reader.last_reply:
                with open(os.path.join(IMPORT_DIR, "%s_%s_scan_reply.txt" % (stamp, card)), "w", encoding="utf-8") as f:
                    f.write(scan_reader.last_reply)
        except Exception as e:
            print("[import 保管エラー] %s" % e)
        sc = self._scan(card)
        res["rows"], fixed = L.fix_scan_shops(self.data, res["rows"], card)          # 店名の読み違いを直す
        sc["rows"], added = L.merge_scan_rows(sc["rows"], res["rows"])
        sc["pay_title"] = sc["pay_title"] or res.get("pay_title")
        sc["shots"] += 1
        rows = sc["rows"]
        dates = sorted(str(scan_reader.norm_date(r.get("date")) or r.get("date")) for r in rows)
        no_amt = sum(1 for r in res["rows"] if scan_reader.norm_amount(r.get("amount")) is None and scan_reader.norm_amount(r.get("orig_amount")) is None)
        warn = None
        if res["rows"] and no_amt * 2 > len(res["rows"]):
            warn = ("読み取った%d行のうち%d行に金額がありません。画像に金額の列が写っていないようです。"
                    "ブラウザを画面の中央に表示し、明細が右端まで見える状態にしてから撮り直してください。" % (len(res["rows"]), no_amt))
        return {"ok": True, "card": card, "shots": sc["shots"], "read": len(res["rows"]), "added": added, "n": len(rows),
                "from": dates[0] if dates else None, "to": dates[-1] if dates else None, "pay_title": sc["pay_title"],
                "last": [{"date": r["date"], "shop": r["shop"], "amount": r.get("amount")} for r in res["rows"][-3:]], "warn": warn,
                "fixed": [{"from": a, "to": b} for a, b in dict(fixed).items()]}

    def do_scan_plan(self, card="rakuten"):
        """集めた行を、コピペと同じ取込の確認へ流す。"""
        import scan_reader
        sc = self._scan(card)
        if not sc["rows"]:
            return {"ok": False, "message": "まだスキャンした明細がありません。"}
        text = scan_reader.rows_to_text(card, sc["rows"], sc["pay_title"])
        reader = csv_loader.read_aeon_web if card == "aeon" else csv_loader.read_enavi_web
        name = "スキャン_%s画面" % self.SCAN_SITE[card]
        p = L.plan_import(self.data, card, name, text, reader=reader)
        if not p["ok"]:
            if "読み取れる明細" in p.get("message", ""):
                why = scan_reader.skipped[:3]
                detail = " ／ ".join("%s：%s" % (s["reason"], json.dumps(s["row"], ensure_ascii=False)[:120]) for s in why)
                p = dict(p, message="スキャンで集めた%d行を明細の形に直せませんでした。%s　Claude の返事の最初：%s"
                                    % (len(sc["rows"]), detail, scan_reader.last_reply[:300].replace("\n", " ")))
            return p
        self.pending, self.pending_raw = p, (name + ".txt", text.encode("utf-8"))
        self.scans.pop(card, None)
        return dict(self._plan_summary(p, card, "スキャン（%sの明細ページの画像）" % self.SCAN_SITE[card]), clip=True)

    def do_scan_clear(self, card=None):
        if card:
            self.scans.pop(card, None)
        else:
            self.scans = {}
        return True

    def do_plan_clipboard(self, card, text=None):
        """取込タブの「コピペ」：クリップボードの文字（e-NAVIの明細ページを全選択してコピーしたもの）を読む。"""
        site = {"rakuten": ("e-NAVI", csv_loader.read_enavi_web), "rakuten_visa": ("e-NAVI", csv_loader.read_enavi_web),
                "aeon": ("暮らしのマネーサイト", csv_loader.read_aeon_web)}
        if card not in site:
            return {"ok": False, "message": "このカードのコピペには対応していません。"}
        sname, reader = site[card]
        if text is None:
            text = self.clipboard() if self.clipboard else ""
        if not (text or "").strip():
            return {"ok": False, "message": "クリップボードが空です。%sの明細ページで Ctrl+A → Ctrl+C を押してから、もう一度押してください。" % sname}
        name = "クリップボード_%s画面" % sname
        if L.card_kind(card) == "rakuten" and not csv_loader.read_enavi_web(text)[0]:
            hist = csv_loader.read_billing_history(text)
            if hist:                                           # ご請求額の履歴のコピー
                self.pending, self.pending_raw = {"kind": "history", "card": card, "items": hist}, (name + "_請求額.txt", text.encode("utf-8"))
                return {"ok": True, "kind": "history", "card": card, "file": "クリップボード（ご請求額の履歴）",
                        "items": L.plan_billing_history(self.data, card, hist)}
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
                "statement": p.get("statement"), "sum": sum(r["amount"] for r in p["add"]), "adjusted": short(p.get("adjusted", [])), "adjust_sign": p.get("adjust_sign", -1),
                "pay_total": (p.get("statement") or {}).get("pay_total"),
                "dropped": short(sorted(p.get("dropped", []), key=lambda x: (x["date"], -x["amount"]), reverse=True)),
                "inst_fix": p.get("inst_fix", [])}

    def do_commit_import(self):
        p = self.pending
        if not p:
            return {"ok": False, "message": "確認中の取込がありません。"}
        if p.get("kind") == "history":                          # 請求額の履歴
            L.set_billing_history(self.data, p["card"], p["items"])
            self.save()
            self.pending = self.pending_raw = None
            return {"ok": True, "kind": "history", "card": p["card"], "n": len(p["items"])}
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
        a = self._ad(True)                                      # 全部の明細（「分析に加えない」も出して、ここで切り替える）
        txns = L.month_ledger(a, ym, card)                      # 分割払いは、その月に支払う分の行（区分を変えられる）
        return {"ym": ym, "rules": stats, "n_ui": len(d.custom_rules), "categories": d.settings["categories"],
                "n": len(txns), "sum": sum(t["amount"] for t in txns), "groups": self._groups(txns, a),
                "out_sum": sum(t["amount"] for t in txns if not L.in_analysis(d, t["id"])),
                "n_one": sum(1 for t in txns if not t.get("split")), "this_ym": L.ym_of(self.today()),
                "this_n_one": sum(1 for t in L.month_ledger(self.data, L.ym_of(self.today()), card) if not t.get("split"))}

    def do_search(self, q, card="all", ym_from=None, ym_to=None):
        ym_from, ym_to = ym_from or ym_to, ym_to or ym_from
        if ym_from and ym_to and ym_from > ym_to:
            ym_from, ym_to = ym_to, ym_from
        d_from = L.month_range(ym_from)[0] if ym_from else None
        d_to = L.month_range(ym_to)[1] if ym_to else None
        hits = L.search_txns(self.data, q, card, d_from=d_from, d_to=d_to)
        return {"q": q, "n": len(hits), "sum": sum(t["amount"] for t in hits), "groups": self._groups(hits),
                "categories": self.data.settings["categories"], "limited": len(hits) >= 300,
                "from": ym_from, "to": ym_to}

    def do_months(self):
        return {"months": L.months(self.data, self.today()), "this": L.ym_of(self.today())}

    def do_set_include(self, id, on):
        """ルールタブの「分析に加えるか」。"""
        try:
            on = L.set_in_analysis(self.data, id, bool(on))
        except ValueError as e:
            return {"ok": False, "message": str(e)}
        self.save()
        return {"ok": True, "include": on}

    def _hidden_cash(self, id):
        return any(x["id"] == id for x in self.data.settings.get("cash_hidden", []))

    def do_change_category(self, id, shop, cat, mode):
        if mode == "one" and self._hidden_cash(id):            # 分析に加えない現金は、現金の区分を直す
            L.update_cash(self.data, id, cat=cat)
            self.save()
            return {"mode": "one", "message": "現金「%s」の区分を %s に変更しました。" % (shop, cat)}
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
        gs = [dict(g, members=L.group_members(d, g), amount_calc=L.group_default(d, g), ratio=L.group_ratio(d, g)) for g in L.groups(d)]
        return {"ym": ym, "s": s, "groups": gs, "months": L.months(d, self.today()), "check": L.target_check(d),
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
