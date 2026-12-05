# -*- coding: utf-8 -*-
# =============================================
# tests/test_card_logic.py
# 更新日: 2026-11-15
# 変更履歴:
#   2026-10-10 v0.1 新規作成。仕様書 v0.3「12. テストの基準値」を R1.csv・ion.csv で確かめる。
#   2026-10-17 v3.9 店名の検索で横棒の文字の違いを同じに扱うことと、期間での絞り込みを追加。
#   2026-11-15 v7.3 「あと○円/日」の残り日数を、今日を含めた月末までの日数に戻した（期待値を直した）。
#   2026-11-15 v7.2 前の月の「お支払い金額」が並ぶページでも、その月の「お支払い予定金額（未確定）」を読むことを追加。
#   2026-11-15 v7.1 ページの「¥ 6,050金額調整あり」（返金＝マイナス）と「お支払い予定金額」の照合を追加。
#   2026-11-14 v7.0 現金の手入力（add_cash・update_cash・delete_cash・cash_list）を追加。
#   2026-11-10 v6.9 データの遅れを6日に：理想ラインと「あと○円/日」の期待値を直した。
#   2026-11-06 v6.8 楽天VISA（rakuten_visa）を加えた：期待値を直し、VISAの取込・置き換え・請求書PDFのテストを追加。
#   2026-11-04 v6.7 分割払いの月々の支払額は、その請求のご利用月（支払月の1か月前）に数える：期待値を直し、テストを追加。
#   2026-11-04 v6.6 締めのあとのご利用を前の支払月に入れない（rule_pay_ym・fp_fix_v1）を追加。
#   2026-11-03 v6.5 理想ラインの4日遅れ（lag_day・per_day_left）、NEW（is_new）、取り込み直しで最初の取込日時を引き継ぐことを追加。
#   2026-11-01 v6.4 印刷のクレジットAI分析表（print_report.ai_html）を追加。
#   2026-11-01 v6.3 取込タブのはじめの支払月（default_statement_ym：月が替わった直後に空の締め前の月を開かない）を追加。
#   2026-10-31 v6.2 印刷タブのクレジット月間分析表（print_month_data と A4のページ）を追加。
#   2026-10-27 v6.1 明細タブの「注目」（set_flag）を追加。
#   2026-10-25 v6.0 分析の並び（analysis_v6：食費・消耗品費・嗜好品費・コスメ・電化製品家具費・衣料・通信費・保険…）を追加。
#   2026-10-25 v5.9 勘定科目別の利用額（設定タブの順・目標と超過：by_unit_targets）を追加。
#   2026-10-24 v5.8 電化製品家具費を消耗品費から独立させた（共同枠の区分・分析の単位・表示順の期待値を直した）。
#   2026-10-24 v5.7 店名が切れて出るページ（イオン：ヤマダストア－ニシノミヤ）でも、照合で一致し、取込で二重にならないことを追加。
#   2026-10-24 v5.6 イオンの照合（ページの期間で突き合わせる）と、イオンのページは支払月を決めないことを追加。
#   2026-10-24 v5.5 見出しの無いページのコピーでも、分割払いの1回目の支払月を直せることを追加。
#   2026-10-24 v5.4 分割払いの1回目の支払月のずれ：照合で見つけ（inst_missing）、コピペでページに合わせて直す（inst_fix）ことを追加。
#   2026-10-23 v5.3 支払月の見出しの無いページのコピーでも、月末の利用（9/30）がページの支払月に移ることを追加。
#   2026-10-23 v5.2 一覧の並び順（ページと同じ：seq）と、明細を外す（delete_txn）を追加。
#   2026-10-23 v5.1 照合の読み違いらしい組・別の支払月の印と、ページの支払月への移動を追加。
#   2026-10-23 v5.0 「ページと照合」（compare_statement）を追加。
#   2026-10-23 v4.9 取込タブの一覧（statement_rows）：e-NAVIのCSVとページのコピー（11/27払い）で、ページと同じ件数・合計になること。
#   2026-10-23 v4.8 カレンダーの「スーパー買い物」（🛒の日の食費の平均：food_days_avg）を追加。
#   2026-10-23 v4.7 明細タブの明細（分割払いは月々の行：month_ledger）が、月間分析の利用と一致することを追加。
#   2026-10-22 v4.6 AI分析（事実の計算 ai_facts・返事の読み取り parse_report・保存 save_ai_report）を追加。
#   2026-10-22 v4.5 カレンダーの🛒用の食費の合計（food_amount）を追加。
#   2026-10-22 v4.4 カレンダーの食品購入額（決めたスーパーの1回平均・日数：food_shop_avg）を追加。
#   2026-10-22 v4.3 「30日で」（per_30）とカレンダーのメモ（set_cal_memo）を追加。
#   2026-10-22 v4.2 カレンダーの食費（2人の1日・1人の1日・1人の1回）と、先々月の請求額（statements の prev2）を追加。
#   2026-10-20 v4.1 ダイエーの仕分け（エスエム・グルメ＝食費、ほか＝日用品）、分析の並び、電化製品家具費の内訳ブロックを追加。
#                   これまでの基準値のテストは、前のダイエーの仕分け（すべて食費）で確かめる。
#   2026-10-20 v4.0 店名が少し短い明細（端が切れた店名）も見つける検索と、検索のタグを追加。
#   2026-10-20 v3.9 店名の検索（横棒の文字の違い・期間）と、月の残り日数（days_left）を追加。
#   2026-10-17 v3.8 保険の独立、区分の表示順（display_order）、1日あたりの残り（per_day_left）、共同枠でまとめた科目別の利用額（by_unit）を追加。
#   2026-10-17 v3.7 共同枠（消耗品費・旅費交通費・嗜好品費）を追加。これまでの基準値のテストは共同枠なしで確かめる。
#   2026-10-17 v3.6 区分名「電化製品家具費」と、予算表の改訂版（特別枠4つ各22％・交際費8％）に合わせた。
#   2026-10-17 v3.5 予算表（全体 230,000円・比率）と、比率からの初期値の計算を追加。既存の基準値は旧の目標で確かめる。
#   2026-10-15 v3.4 月が替わったら繰越をリセット（10月の目標・第2週の食費の基準値を、繰越なしの値に直した）。
#   2026-10-15 v3.3 区分「電化製品家具費」と、月間分析の「月間」（繰越を入れない目標：month_plain）を追加。
#   2026-10-15 v3.2 100％超の2段の色（forbid・forbid2）と、店名の検索（search_txns）を追加。
#   2026-10-15 v3.1 区分「コスメ」、月のタイトル（20文字）とコメント、過去比較（past_compare）を追加。
#   2026-10-15 v3.0 明細を手で直す（edit_txn）と、スキャンの読み違いを覚えて次回直すことを追加。
#   2026-10-15 v2.9 イオンのスキャン（Claude の返事 → イオンのコピペと同じ文字 → 取込）を追加。
#   2026-10-15 v2.8 スキャンの店名の読み違いの直し（fix_scan_shops）を追加。
#   2026-10-15 v2.7 1件1行（タブ区切り）のページのコピー（enavi_web_copy_202611.txt）と、Claude の返事の書き方の違いを追加。
#   2026-10-15 v2.6 スキャン（画像の読み取り結果 → コピペと同じ文字 → 取込）と、続けて撮った行のまとめを追加。
#   2026-10-11 v2.5 分析科目の「光熱費」→「嗜好品」、達成表の科目、確定した直近12か月の平均（rolling_avg）を追加。
#   2026-10-11 v2.4 年間分析の超過額（over_use・科目の over_amt）と科目ごとの月平均（cat_avg）を追加。
#   2026-10-11 v2.3 月間分析の請求額（イオンは締め月に出す：bills_for_month）を追加。
#   2026-10-11 v2.2 ダッシュボードの先月・今月の請求額（statements）と、明細書CSVの請求額の保存を追加。
#   2026-10-11 v2.1 イオンの請求書PDF（aeon_statement_202610.pdf）を追加。
#   2026-10-11 v2.0 請求額と予算の比べ（bill_verdict）を追加。
#   2026-10-11 v1.9 楽天の請求書PDF（rakuten_statement_202608.pdf・202609.pdf）から請求額を読むことを追加。
#   2026-10-11 v1.8 続きの2か月のCSV（売上の確定が遅れた明細を含む）を、どの順で読んでも請求額が一致することを追加。
#   2026-10-11 v1.7 e-NAVIのCSVの支払月で足した請求額が、CSVの10月請求額 ¥361,016 と一致することを追加。
#   2026-10-11 v1.6 楽天のご請求額の履歴（rakuten_billing_history.txt）と、年間分析の支払額への反映を追加。
#   2026-10-11 v1.5 区分「生活費」→「光熱費」の改名、年間分析（year_summary）、月ごとのコメントを追加。
#   2026-10-11 v1.4 分析に出す科目の初期値（食費・Amazon・ドラッグストア・日用品・生活費）と、使った日数（use_days）を追加。
#   2026-10-11 v1.3 イオンのコピーで支払回数と利用者が別の項目（「1回」「家族2」）になる形を追加。
#   2026-10-11 v1.2 イオンの明細ページのコピー（aeon_web_copy.txt）を追加。
#   2026-10-11 v1.1 ページのコピーが1件1行（タブ区切り・空白区切り）、金額が「円」の形でも読めることを追加。
#   2026-10-11 v1.0 実際にコピーされた形（店名の下に空行）のテストと、外れる明細（dropped）のテストを追加。
#   2026-10-11 v0.9 楽天e-NAVIの明細ページのコピー（enavi_web_copy.txt。取込タブの「コピペ」）を追加。
#   2026-10-11 v0.8 区分 Amazon・医療費・並び順と、イオンの「ご利用明細」CSV（meisai202609.csv）を追加。
#   2026-10-11 v0.7 楽天e-NAVIの明細CSV（enavi202609.csv）の取込を追加。
#   2026-10-11 v0.6 締め日ごとの集計（billing）と食費1回分（food_per_meal）を追加。
#   2026-10-11 v0.5 区分「ドラッグストア」「保険」の追加と、カレンダーの色分け（1万円超・2万円超）を追加。
#   2026-10-11 v0.4 カレンダー用の利用日ごとの集計（daily_usage）と、明細の月合計（month_used）を追加。
#   2026-10-11 v0.3 支払の予定（次回支払・カレンダー）と、先月・昨年との比較を追加。
#   2026-10-11 v0.2 Shift_JIS の円記号（\\）の金額読み取りと、Shift_JIS のR1を読んで同じ結果になることを追加。
# =============================================
"""実行方法（C:\\card_management で）:  python -m unittest discover -s tests -v"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import card_logic as L   # noqa: E402
import csv_loader        # noqa: E402

TODAY = "2026-10-10"
R1 = csv_loader.read_text(os.path.join(HERE, "R1.csv"))
ION = csv_loader.read_text(os.path.join(HERE, "ion.csv"))


def old_budget(d):
    """これまでのテストの基準値は、2026-10-17 の予算表より前の目標（全体 30万円・食費 17万円 など）で作っている。"""
    s = d.settings
    s["default_target"] = 300000
    s["cat_ratio"], s["cat_note"] = {}, {}
    s["cat_default"] = {"食費": 170000, "日用品": 40000, "嗜好品": 10000, "光熱費": 10000}
    s["budget_groups"] = []                     # 共同枠も、予算表より前の状態（なし）で確かめる
    s["analysis_cats"], s["analysis_split"] = ["食費", "Amazon", "コスメ", "ドラッグストア", "日用品", "嗜好品"], []
    d.custom_rules = [{"id": "T01", "match": "ダイエー", "cat": "食費", "ui": True, "added": ""}]   # 前の仕分け（ダイエーはすべて食費）
    return d


def legacy():
    """食費を分ける前（2026-11-29 より前）のデータ。これまでのテストはこの状態で作っている。"""
    d = L.CardData()
    d.settings["added_categories"] = ["food_split_v1"]
    return d.ensure()


def fresh():
    d = old_budget(legacy())
    for card, name, text in (("rakuten", "R1.csv", R1), ("aeon", "ion.csv", ION)):
        p = L.plan_import(d, card, name, text)
        assert p["ok"], p
        L.commit_import(d, p, at="2026-10-10 00:00")
    return d


def total(d, card=None):
    return sum(t["amount"] for t in d.txns if card is None or t["card"] == card)


class TestLoader(unittest.TestCase):
    def test_counts(self):
        r, e = csv_loader.read_rakuten(R1)
        a, e2 = csv_loader.read_aeon(ION)
        self.assertEqual((len(r), len(e)), (121, 0))
        self.assertEqual((len(a), len(e2)), (7, 0))
        self.assertEqual(a[0]["user"], "本人")
        self.assertEqual(a[0]["pay"], "1回")

    def test_amount(self):
        self.assertEqual(csv_loader.amount('"¥1,993"'), 1993)
        self.assertEqual(csv_loader.amount('"12,271円"'), 12271)
        self.assertEqual(csv_loader.amount("▲500"), -500)
        self.assertEqual(csv_loader.amount("\\1,993"), 1993)        # Shift_JIS の円記号
        self.assertIsNone(csv_loader.amount("abc"))


    def test_sjis_file(self):
        """Shift_JIS で保存された楽天ファイル（円記号が \\ になる）でも同じ121件・合計になる。"""
        import tempfile
        raw = R1.replace("¥", "\\").encode("cp932")         # Windows の Shift_JIS では円記号は 0x5C
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as f:
            f.write(raw)
        r, e = csv_loader.read_rakuten(csv_loader.read_text(f.name))
        os.unlink(f.name)
        self.assertEqual((len(r), len(e), sum(x["amount"] for x in r)), (121, 0, 332872))


class TestNormalize(unittest.TestCase):
    def test_shop(self):
        self.assertEqual(L.norm_shop("JCB国内利用 JCB ダイエ- エスエム"), "ダイエー エスエム")
        self.assertEqual(L.norm_shop("ららぽーと甲子園 6029101210343 16248"), "ららぽーと甲子園")
        self.assertEqual(L.norm_shop("ヤマダストア－ニシノミヤテン"), "ヤマダストア-ニシノミヤテン")
        self.assertEqual(L.norm_shop("ＣＬＵＢ ＧＮＵ"), "CLUB GNU")

    def test_detect(self):
        self.assertEqual(L.detect_format(R1), "rakuten")
        self.assertEqual(L.detect_format(ION), "aeon")
        d = legacy()
        self.assertFalse(L.plan_import(d, "aeon", "R1.csv", R1)["ok"])   # 枠の取り違え


class TestTotals(unittest.TestCase):
    def setUp(self):
        self.d = fresh()

    def test_total(self):
        self.assertEqual((len(self.d.txns), total(self.d)), (128, 371446))
        self.assertEqual(total(self.d, "rakuten"), 332872)
        self.assertEqual(total(self.d, "aeon"), 38574)

    def test_categories(self):
        got = {g["cat"]: (g["n"], g["sum"]) for g in L.by_category(self.d, self.d.txns)}
        expect = {"食費": (64, 194100), "日用品": (14, 18110), "Amazon": (19, 26968), "交通費": (8, 30500), "衣料": (1, 27770),
                  "交際費": (2, 19464), "サブスク": (5, 12516), "事業経費": (1, 11484), "嗜好品": (5, 11120),
                  "車両費": (2, 7130), "通信費": (2, 5373), "光熱費": (3, 5171), "医療費": (2, 1740)}
        self.assertEqual(got, expect)
        self.assertNotIn(L.UNCAT, got)

    def test_last_date(self):
        self.assertEqual(L.last_date(self.d, "rakuten"), "2026-10-08")
        self.assertEqual(L.last_date(self.d, "aeon"), "2026-10-06")


class TestTargets(unittest.TestCase):
    def setUp(self):
        self.d = fresh()

    def test_september(self):
        m = L.month_summary(self.d, "2026-09", TODAY)
        self.assertEqual((m["actual"], m["target"]), (300869, 300000))

    def test_october_month(self):
        m = L.month_summary(self.d, "2026-10", TODAY)
        self.assertEqual((m["actual"], m["carry"], m["target"]), (64880, 0, 300000))     # 9月の超過は持ち越さない
        self.assertEqual(L.js_round(m["pct"]), 22)
        self.assertEqual(m["cur"]["no"], 2)

    def test_october_week2_food(self):
        w = L.week_block(self.d, "2026-10", TODAY, ["食費"], L.default_week(self.d, "2026-10", TODAY))
        self.assertEqual(w["no"], 2)
        self.assertEqual((w["base"], w["carry"], w["target"]), (38387, 15209, 53596))   # 週の繰越は同じ月の中だけ
        self.assertEqual((w["actual"], w["remain"]), (16132, 37464))

    def test_october_food_month(self):
        b = L.month_block(self.d, "2026-10", TODAY, ["食費"])
        self.assertEqual((b["carry"], b["target"], b["actual"]), (0, 170000, 22858))

    def test_carry_off(self):
        self.d.settings["carry_month"] = False
        self.assertEqual(L.month_summary(self.d, "2026-10", TODAY)["target"], 300000)


class TestImportReplace(unittest.TestCase):
    def setUp(self):
        self.d = fresh()

    def test_reimport_same(self):
        p = L.plan_import(self.d, "rakuten", "R1.csv", R1)
        self.assertEqual((len(p["add"]), len(p["remove"]), len(p["dup"])), (121, 121, 0))
        L.commit_import(self.d, p)
        self.assertEqual((len(self.d.txns), total(self.d)), (128, 371446))

    def test_carry_memo_and_manual(self):
        cre = next(t for t in self.d.txns if t["shop"] == "クリーマ")
        amz = next(t for t in self.d.txns if t["shop"].startswith("アマゾン") and t["amount"] == 3980)
        self.d.memos[cre["id"]] = "ワンピース"
        L.set_manual(self.d, amz["id"], "衣料")
        changed = R1.replace('"¥27,770"', '"¥27,000"')       # 確定後に金額が変わった想定
        p = L.plan_import(self.d, "rakuten", "R1_v2.csv", changed)
        self.assertEqual((p["carried"], len(p["lost"])), (1, 1))
        L.commit_import(self.d, p)
        self.assertEqual(list(self.d.manual.values()), ["衣料"])   # 手動修正は引き継ぐ
        self.assertEqual(self.d.memos, {})                          # 金額が変わったメモは消える
        self.assertEqual(total(self.d), 371446 - 770)

    def test_dup_in_file_and_restore(self):
        block = "\n2026/10/09\nJCB国内利用 JCB テスト\n¥500\n"
        p = L.plan_import(self.d, "rakuten", "dup.csv", block + block)
        self.assertEqual((len(p["add"]), len(p["dup"])), (1, 1))
        L.commit_import(self.d, p)
        self.assertTrue(L.restore_dup(self.d, self.d.dups[0]["id"]))
        p2 = L.plan_import(self.d, "rakuten", "dup.csv", block + block)   # 復元後は2件とも残る
        self.assertEqual((len(p2["add"]), len(p2["dup"])), (2, 0))


class TestRules(unittest.TestCase):
    def setUp(self):
        self.d = fresh()

    def test_add_rule(self):
        res = L.add_rule(self.d, "ジーユー", "衣料")
        self.assertEqual((res["rule"]["id"], res["hits"]), ("R38", 2))
        again = L.add_rule(self.d, "ジーユー", "日用品")          # 同じ店はルールを増やさない
        self.assertEqual((again["rule"]["id"], sum(1 for r in self.d.custom_rules if r["match"] == "ジーユー")), ("R38", 1))

    def test_manual_has_priority(self):
        t = next(t for t in self.d.txns if t["shop"] == "ダイエー")
        L.set_manual(self.d, t["id"], "交際費")
        self.assertEqual(L.classify(self.d, t)["cat"], "交際費")
        L.clear_manual(self.d, t["id"])
        self.assertEqual(L.classify(self.d, t)["cat"], "食費")

    def test_rename(self):
        self.assertTrue(L.rename_category(self.d, "日用品", "日用"))
        got = {g["cat"]: g["sum"] for g in L.by_category(self.d, self.d.txns)}
        self.assertEqual(got["日用"], 18110)
        self.assertIn("日用", L.analysis_cats(self.d))


class TestPayments(unittest.TestCase):
    def setUp(self):
        self.d = fresh()

    def test_pay_date_weekend(self):
        self.assertEqual(L.pay_date("rakuten", "2026-09"), "2026-09-28")   # 9/27は日曜 → 9/28
        self.assertEqual(L.pay_date("rakuten", "2026-10"), "2026-10-27")
        self.assertEqual(L.pay_date("aeon", "2026-11"), "2026-11-02")

    def test_next_payment(self):
        n = L.next_payment(self.d, "2026-10-11")
        self.assertEqual((n["date"], n["total"]), ("2026-10-27", 275006))     # 楽天の9月分
        self.assertEqual(n["each"]["aeon"], {"date": "2026-11-02", "amount": 38574})

    def test_calendar_month(self):
        m = L.payment_month(self.d, "2026-11")
        self.assertEqual(m["days"]["2026-11-02"]["total"], 38574)
        self.assertEqual(m["days"]["2026-11-27"]["total"], 52169)            # 楽天の10月分（10/8まで）
        self.assertEqual(m["total"], 38574 + 52169)


class TestDaily(unittest.TestCase):
    def setUp(self):
        self.d = fresh()

    def test_daily_usage(self):
        u = L.daily_usage(self.d, "2026-10")
        self.assertEqual(sum(e["total"] for e in u.values()), 64880)       # 明細タブの10月合計と一致
        self.assertEqual(sum(e["n"] for e in u.values()), 17)
        self.assertEqual(u["2026-10-06"]["by_card"], {"aeon": 12271, "rakuten": 1993})

    def test_month_used(self):
        m = L.month_used(self.d, "2026-10")
        self.assertEqual((m["sum"], m["n"], m["by_card"]), (64880, 17, {"rakuten": 52169, "rakuten_visa": 0, "aeon": 12711}))


class TestCategoriesAdded(unittest.TestCase):
    def test_new_data(self):
        cats = legacy().settings["categories"]
        self.assertEqual(cats, ["食費", "ドラッグストア", "コスメ", "Amazon", "嗜好品", "電化製品家具費", "日用品", "光熱費", "事業経費", "交通費",
                                "車両費", "医療費", "通信費", "保険", "サブスク", "衣料", "交際費"])

    def test_old_data_once(self):
        d = L.CardData()
        d.settings = {"categories": ["食費", "日用品", "交通費", "医療", "衣料"], "cat_default": {"医療": 5000},
                      "added_categories": ["food_split_v1", "budget_v2", "budget_v3"]}                                  # 追加前の保存データ（予算表は対象外）
        d.manual = {"t1": "医療"}
        d.ensure()
        self.assertEqual(d.settings["categories"], ["食費", "ドラッグストア", "コスメ", "Amazon", "電化製品家具費", "日用品", "交通費", "医療費", "保険", "衣料"])
        self.assertEqual((d.manual, d.settings["cat_default"]), ({"t1": "医療費"}, {"医療費": 5000}))   # 改名も反映
        L.rename_category(d, "保険", "生命保険")
        d.ensure()                                                                  # 名前を変えても勝手に戻らない
        self.assertNotIn("保険", d.settings["categories"])

    def test_day_level(self):
        self.assertEqual([L.day_level(x) for x in (9740, 10000, 10001, 20000, 27770)],
                         ["normal", "normal", "mid", "mid", "high"])


class TestBilling(unittest.TestCase):
    def setUp(self):
        self.d = fresh()

    def test_cycles(self):
        self.assertEqual(L.cycle("aeon", "2026-10-11"), {"start": "2026-10-11", "end": "2026-11-10", "pay_date": "2026-12-02"})
        self.assertEqual(L.cycle("aeon", "2026-10-10"), {"start": "2026-09-11", "end": "2026-10-10", "pay_date": "2026-11-02"})
        self.assertEqual(L.cycle("rakuten", "2026-10-11", -1)["pay_date"], "2026-10-27")

    def test_billing_today(self):
        b = L.billing(self.d, "2026-10-11")
        r, a = b["cards"]["rakuten"], b["cards"]["aeon"]
        self.assertEqual((r["cur"]["amount"], r["prev"]["amount"]), (52169, 275006))
        self.assertEqual((a["cur"]["amount"], a["prev"]["amount"]), (0, 38574))
        self.assertEqual(b["next_total"], 275006 + 38574)

    def test_billing_after_rakuten_payday(self):
        b = L.billing(self.d, "2026-10-28")              # 楽天の9月分は支払済み → 10月分（締め前）が次回
        self.assertEqual((b["cards"]["rakuten"]["next"]["amount"], b["cards"]["rakuten"]["next"]["closed"]), (52169, False))

    def test_food_per_meal(self):
        f = L.food_per_meal(self.d, "2026-10-11")
        self.assertEqual((f["from"], f["total"], f["value"]), ("2026-08-13", 194100, 1078))
        self.assertEqual((f["per_day_2"], f["per_day_1"], f["per_meal_1"]), (3235, 1618, 539))     # 194,100÷60、÷2、÷3
        self.assertEqual(f["per_30"], 97050)                                                      # 30日で＝合計の半分
        L.set_cal_memo(self.d, "2026-10", "  旅行\nで外食  ")
        self.assertEqual(self.d.settings["cal_memos"]["2026-10"], "旅行 で外食")                 # 1行にそろえる
        L.set_cal_memo(self.d, "2026-10", "")
        self.assertNotIn("2026-10", self.d.settings["cal_memos"])


class TestEnavi(unittest.TestCase):
    """楽天e-NAVIの明細CSV（列見出し付き）。R1.csv の121件＋本人分9件＋10/7の1件＋分割3件＋キャンセル1件。"""
    def setUp(self):
        self.d = fresh()
        self.text = csv_loader.read_text(os.path.join(HERE, "enavi202609.csv"))

    def test_read(self):
        self.assertEqual(L.detect_format(self.text), "rakuten")
        r, e, n = csv_loader.read_card("rakuten", self.text)
        self.assertEqual((len(r), len(e), n["installments"], len(n["cancel"])), (135, 0, 3, 1))
        inst = sorted((x["date"], x["amount"], x["pay"], x.get("first_pay")) for x in r if x["pay"].startswith("分割"))
        self.assertEqual(inst, [("2025-08-16", 74099, "分割15回払い", "2025-09"), ("2025-08-19", 39215, "分割18回払い", "2025-09"),
                                ("2026-05-26", 13235, "分割5回払い", "2026-07")])

    def test_import_over_r1(self):
        cre = next(t for t in self.d.txns if t["shop"] == "クリーマ")
        self.d.memos[cre["id"]] = "ワンピース"
        p = L.plan_import(self.d, "rakuten", "enavi202609.csv", self.text)
        self.assertEqual((p["from"], p["to"], len(p["add"]), len(p["remove"]), p["carried"]), ("2026-08-31", "2026-10-08", 135, 121, 1))
        L.commit_import(self.d, p)
        self.assertEqual(list(self.d.memos.values()), ["ワンピース"])            # メモは引き継ぐ
        p2 = L.plan_import(self.d, "rakuten", "enavi202609.csv", self.text)    # 読み直しても件数は増えない
        self.assertEqual((len(p2["add"]), len(p2["remove"])), (135, 135))

    def test_installment_and_billing(self):
        L.commit_import(self.d, L.plan_import(self.d, "rakuten", "enavi202609.csv", self.text))
        parts = sorted(t["amount"] for t in L.ledger(self.d) if t.get("split") and t["date"] == "2026-10-27")
        self.assertEqual(parts, [2178, 2647, 4939])                              # 明細の「10月支払金額」と一致
        b = L.billing(self.d, "2026-10-11")["cards"]["rakuten"]
        self.assertEqual(b["prev"]["installment"], 9764)
        self.assertEqual((b["prev"]["amount"], b["prev"].get("exact")), (361016, True))   # CSVの10月請求額と一致
        self.assertEqual(L.payments(self.d)["2026-10-27"]["by_card"]["rakuten"], 361016)
        y = {r["ym"]: r for r in L.year_summary(self.d, "2026", "2026-10-11")["months"]}
        self.assertEqual(y["2026-10"]["pay_by_card"]["rakuten"], 361016)          # 年間分析の引き落とし額も同じ
        mp = L.month_pay(self.d, "2026-10")
        self.assertEqual((mp["by_card"]["rakuten"], mp["src"]["rakuten"]), (361016, "csv"))   # 月間分析の表示も同じ
        self.assertEqual(L.month_pay(self.d, "2026-11")["src"]["rakuten"], "calc")        # 支払月が未定の月は目安

    def test_rules_for_new_rows(self):
        L.commit_import(self.d, L.plan_import(self.d, "rakuten", "enavi202609.csv", self.text))
        cat = lambda s: next(L.classify(self.d, t)["cat"] for t in self.d.txns if t["shop"].startswith(s))
        self.assertEqual([cat("エネクス"), cat("オリツクス"), cat("チューリッヒ"), cat("オプテージ")], ["光熱費", "保険", "保険", "通信費"])


class TestCategoryOrder(unittest.TestCase):
    def test_list_order(self):
        d = fresh()
        a, b = L.month_range("2026-09")
        cats = [g["cat"] for g in L.group_by_category(d, [t for t in d.txns if a <= t["date"] <= b])]
        order = d.settings["categories"]
        self.assertEqual(cats, sorted(cats, key=order.index))          # 金額順ではなく区分の並び順
        self.assertEqual(cats[:3], ["食費", "Amazon", "嗜好品"])


class TestAeonCsv(unittest.TestCase):
    """イオンの「ご利用明細」CSV（Shift_JIS、7/12〜8/10の7件、9/2払い）。"""
    def setUp(self):
        self.d = fresh()
        self.text = csv_loader.read_text(os.path.join(HERE, "meisai202609.csv"))

    def test_read(self):
        self.assertEqual(L.detect_format(self.text), "aeon")
        r, e, n = csv_loader.read_card("aeon", self.text)
        self.assertEqual((len(r), len(e), sum(x["amount"] for x in r)), (7, 0, 11845))
        self.assertEqual(n["statement"], {"total": 36845, "pay_date": "2026-09-02"})
        self.assertEqual((r[0]["date"], r[0]["user"], r[0]["pay"]), ("2026-07-12", "本人", "1回"))
        self.assertFalse(L.plan_import(self.d, "rakuten", "meisai202609.csv", self.text)["ok"])   # 枠の取り違え

    def test_import(self):
        p = L.plan_import(self.d, "aeon", "meisai202609.csv", self.text)
        self.assertEqual((p["from"], p["to"], len(p["add"]), len(p["remove"])), ("2026-07-12", "2026-08-10", 7, 0))
        L.commit_import(self.d, p)
        aeon = [t for t in self.d.txns if t["card"] == "aeon"]
        self.assertEqual((len(aeon), sum(t["amount"] for t in aeon)), (14, 38574 + 11845))   # ion.csv の7件は残る
        self.assertEqual(L.payments(self.d)["2026-09-02"]["by_card"]["aeon"], 11845)        # 9/2払いの分
        cats = {L.norm_shop(t["shop_raw"]): L.classify(self.d, t)["cat"] for t in aeon}
        self.assertEqual((cats["ANTHROPIC* C"], cats["CLUB GNU"]), ("サブスク", "嗜好品"))


class TestEnaviWebCopy(unittest.TestCase):
    """e-NAVIの明細ページを Ctrl+A → Ctrl+C した文字（メニューなどの文字も混ざる）。"""
    def setUp(self):
        self.d = fresh()
        with open(os.path.join(HERE, "enavi_web_copy.txt"), encoding="utf-8") as f:
            self.text = f.read()

    def test_read(self):
        r, e, n = csv_loader.read_enavi_web(self.text)
        one = [x for x in r if not x["pay"].startswith("分割")]
        self.assertEqual((len(one), len(e), sum(x["amount"] for x in one)), (115, 0, 352047 - 795 * 2))   # 読んだ時点では金額調整あり＝マイナス
        self.assertEqual((n["installments"], n["statement"]["pay_ym"]), (3, "2026-10"))
        self.assertEqual([(a["date"], a["amount"]) for a in n["adjusted"]], [("2026-09-05", -795)])   # 金額調整あり（符号は取込で確かめる）
        inst = sorted((x["date"], x["amount"], x["first_pay"]) for x in r if x["pay"].startswith("分割"))
        self.assertEqual(inst, [("2025-08-16", 67241, "2025-09"), ("2025-08-19", 34939, "2025-09"), ("2026-05-26", 12800, "2026-07")])

    def test_import_over_r1(self):
        p = L.plan_import(self.d, "rakuten", "clip", self.text, reader=csv_loader.read_enavi_web)
        self.assertEqual((p["from"], p["to"], len(p["add"]), len(p["remove"])), ("2026-08-31", "2026-09-30", 118, 106))
        L.commit_import(self.d, p)
        oct_ = [t for t in self.d.txns if t["card"] == "rakuten" and t["date"] >= "2026-10-01"]
        self.assertEqual(sum(t["amount"] for t in oct_), 52169)        # 期間外（10月）の明細は残る

    def test_no_change_after_csv(self):
        """CSVで取り込んだあとにコピペしても、分割払い（支払総額）と返金の明細はそのまま残り、何も変わらない。"""
        L.commit_import(self.d, L.plan_import(self.d, "rakuten", "enavi202609.csv",
                                              csv_loader.read_text(os.path.join(HERE, "enavi202609.csv"))))
        snap = lambda: sorted((t["date"], t["shop"], t["amount"]) for t in self.d.txns if t["card"] == "rakuten")
        before = snap()
        L.commit_import(self.d, L.plan_import(self.d, "rakuten", "clip", self.text, reader=csv_loader.read_enavi_web))
        self.assertEqual(snap(), before)
        self.assertEqual(L.payments(self.d)["2026-10-27"]["by_card"]["rakuten"], 361016)   # 支払月も引き継ぐ

    def test_real_copy_layout(self):
        """実際のコピー（店名の下に空行が入る）でも読める。一部だけのコピーは、外れる明細として確定前に分かる。"""
        with open(os.path.join(HERE, "enavi_web_copy_oct.txt"), encoding="utf-8") as f:
            text = f.read()
        r, e, n = csv_loader.read_enavi_web(text)
        self.assertEqual([(x["date"], L.norm_shop(x["shop_raw"]), x["amount"], x["user"]) for x in r][:2],
                         [("2026-10-08", "阪神・にしのみや", 786, "家族"), ("2026-10-07", "ウエルシアニシノミヤキタナツギ", 730, "家族")])
        self.assertEqual((len(r), len(e)), (6, 0))
        p = L.plan_import(self.d, "rakuten", "clip", text, reader=csv_loader.read_enavi_web)
        self.assertEqual((p["from"], p["to"], len(p["add"]), len(p["remove"]), len(p["dropped"])), ("2026-10-03", "2026-10-08", 6, 11, 6))
        self.assertTrue(all(x["date"] == "2026-10-03" for x in p["dropped"]))   # コピーに無い10/3の6件

    def test_other_copy_layouts(self):
        """ブラウザによって、1件が1行（タブ区切り・空白区切り）にまとまってコピーされる形でも同じ結果になる。"""
        with open(os.path.join(HERE, "enavi_web_copy_oct.txt"), encoding="utf-8") as f:
            base = f.read()
        blocks = [[x for x in b.strip().split("\n") if x.strip()] for b in base.split("\n\n\n\n") if b.strip()]
        want = [(x["date"], x["shop_raw"], x["amount"]) for x in csv_loader.read_enavi_web(base)[0]]
        for v in ("\n".join("\t".join(b) for b in blocks),                       # タブ区切り
                  "\r\n".join(" ".join(b) for b in blocks),                     # 空白区切り
                  base.replace("¥ ", "").replace("\n支払金額", "円\n支払金額")):   # 「786円」の形
            got = [(x["date"], x["shop_raw"], x["amount"]) for x in csv_loader.read_enavi_web(v)[0]]
            self.assertEqual(got, want)
        # 分割払いの行も1行にまとまる形で読める
        full = [[x for x in b.strip().split("\n") if x.strip()] for b in self.text.split("\r\n\r\n\r\n\r\n") if b.strip()]
        r = csv_loader.read_enavi_web("\n".join("\t".join(b) for b in full))[0]
        self.assertEqual(sum(1 for x in r if x["pay"].startswith("分割")), 3)

    def test_full_copy_drops_nothing(self):
        p = L.plan_import(self.d, "rakuten", "clip", self.text, reader=csv_loader.read_enavi_web)
        self.assertEqual(len(p["dropped"]), 0)                               # 全体をコピーすれば外れる明細は無い

    def test_adjust_sign_by_pay_total(self):
        d = legacy()
        L.commit_import(d, L.plan_import(d, "rakuten", "enavi202609.csv", csv_loader.read_text(os.path.join(HERE, "enavi202609.csv"))))
        p = L.plan_import(d, "rakuten", "clip", self.text, reader=csv_loader.read_enavi_web)
        self.assertEqual(p["adjust_sign"], 1)                                 # このページは ¥795 をプラスで数えるとお支払い金額 ¥361,016 に合う
        L.commit_import(d, p)
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-10")["total"], 361016)

    def test_not_statement(self):
        p = L.plan_import(self.d, "rakuten", "clip", "メニュー\nお知らせ\n2026/10/11 更新", reader=csv_loader.read_enavi_web)
        self.assertFalse(p["ok"])


class TestAeonWebCopy(unittest.TestCase):
    """イオン（暮らしのマネーサイト）の明細ページのコピー。頭の「*」の有無、空行、メニューの文字が混ざる。"""
    def setUp(self):
        self.d = fresh()
        with open(os.path.join(HERE, "aeon_web_copy.txt"), encoding="utf-8") as f:
            self.text = f.read()

    def test_read(self):
        r, e, n = csv_loader.read_aeon_web(self.text)
        self.assertEqual((len(r), len(e), sum(x["amount"] for x in r)), (8, 0, 42574))
        self.assertEqual((r[0]["date"], r[0]["shop_raw"], r[0]["amount"], r[0]["user"], r[0]["pay"]),
                         ("2026-10-07", "ビ－ズクラブ", 4000, "家族2", "1回"))
        self.assertEqual(r[1]["shop_raw"], "ヤマダストア－ニシノミヤテン")          # 頭の「* 」は外す

    def test_import_over_ion(self):
        p = L.plan_import(self.d, "aeon", "clip", self.text, reader=csv_loader.read_aeon_web)
        self.assertEqual((p["from"], p["to"], len(p["add"]), len(p["remove"]), len(p["dropped"])), ("2026-09-12", "2026-10-07", 8, 7, 0))
        L.commit_import(self.d, p)
        aeon = [t for t in self.d.txns if t["card"] == "aeon"]
        self.assertEqual((len(aeon), sum(t["amount"] for t in aeon)), (8, 38574 + 4000))   # 10/7 ビーズクラブが増える

    def test_one_line_layouts(self):
        want = [(x["date"], x["amount"], x["user"]) for x in csv_loader.read_aeon_web(self.text)[0]]
        body = [l for l in self.text.splitlines() if l.strip()][3:-1]
        groups = [body[i:i + 4] for i in range(0, len(body), 4)]
        for sep in ("\t", " "):
            v = "\n".join(sep.join(g) for g in groups)
            self.assertEqual([(x["date"], x["amount"], x["user"]) for x in csv_loader.read_aeon_web(v)[0]], want)
        # 支払回数と利用者が別の項目（実際のコピーの形）：縦に5行／タブ区切り／空白区切り
        split = [g[:3] + [g[3][:2], g[3][2:]] for g in groups]                 # 「1回家族2」→「1回」「家族2」
        for v in ("\n".join("\n".join(g) for g in split), "\n".join("\t".join(g) for g in split),
                  "\n".join(" ".join(g) for g in split), " ".join(" ".join(g) for g in split)):
            got = [(x["date"], x["amount"], x["user"], x["pay"]) for x in csv_loader.read_aeon_web(v)[0]]
            self.assertEqual([g[:3] for g in got], want)
            self.assertTrue(all(g[3] == "1回" for g in got))


class TestAnalysisV2(unittest.TestCase):
    def test_default_and_migration(self):
        self.assertEqual(legacy().settings["analysis_cats"], ["食費", "Amazon", "ドラッグストア", "日用品", "嗜好品", "コスメ", "電化製品家具費"])
        d = L.CardData()
        d.settings = {"categories": list(L.CATEGORIES), "analysis_cats": ["食費", "日用品", "嗜好品", "生活費"],
                      "added_categories": ["food_split_v1", "analysis_v5", "analysis_v6"]}                   # 変更前の保存データ（v5・v6 の並びは対象外）
        d.ensure()
        self.assertEqual(d.settings["analysis_cats"], ["食費", "Amazon", "コスメ", "ドラッグストア", "日用品", "嗜好品"])
        d.settings["analysis_cats"] = ["食費"]                                      # あとで設定で変えたら戻さない
        d.ensure()
        self.assertEqual(d.settings["analysis_cats"], ["食費"])

    def test_use_days(self):
        d = fresh()
        a, b = L.month_range("2026-10")
        self.assertEqual(L.use_days(d, a, b, ["食費"]), 5)            # 10/2・10/3・10/5・10/6・10/8
        self.assertEqual(L.use_days(d, a, b, ["Amazon"]), 1)          # 10/3 に4件でも1日


class TestUtilityRename(unittest.TestCase):
    def test_old_data(self):
        d = L.CardData()
        d.settings = {"categories": ["食費", "日用品", "生活費", "医療費"], "cat_default": {"生活費": 10000},
                      "analysis_cats": ["食費", "生活費"], "added_categories": ["food_split_v1", "ドラッグストア", "保険", "Amazon", "order_v2", "analysis_v2", "analysis_v3", "analysis_v4", "analysis_v5", "rename_医療", "budget_v2", "budget_v3"]}
        d.manual = {"t9": "生活費"}
        d.ensure()
        s = d.settings
        self.assertEqual((s["categories"][2], s["cat_default"], s["analysis_cats"], d.manual),
                         ("光熱費", {"光熱費": 10000}, ["食費", "光熱費"], {"t9": "光熱費"}))
        L.rename_category(d, "光熱費", "水道光熱費")
        d.ensure()                                                     # あとで名前を変えても戻さない
        self.assertIn("水道光熱費", s["categories"])
        self.assertNotIn("光熱費", s["categories"])


class TestYearSummary(unittest.TestCase):
    def test_2026(self):
        d = fresh()
        y = L.year_summary(d, "2026", "2026-10-11")
        m = {r["ym"]: r for r in y["months"]}
        self.assertEqual([r["total"]["state"] for r in y["months"]][:8], ["none"] * 7 + ["ok"])
        self.assertEqual((m["2026-09"]["act"], m["2026-09"]["target"], m["2026-09"]["total"]["over"]), (300869, 300000, False))   # 100.3％は「100％」なので禁止エリアにしない
        self.assertEqual((m["2026-11"]["total"]["state"], m["2026-11"]["pay"]), ("future", 90743))   # 11月の引き落とし予定
        self.assertEqual(m["2026-10"]["pay"], 275006)
        self.assertEqual(m["2026-10"]["cats"]["Amazon"]["state"], "notgt")                           # 目標なし
        self.assertEqual(m["2026-09"]["cats"]["食費"]["over"], True)
        k = y["kpi"]
        self.assertEqual((k["act"], k["n_months"], k["kept"], k["n_closed"], k["best"]["ym"]), (371446, 3, 1, 2, "2026-09"))
        self.assertEqual(y["totals"]["total"]["act"], 371446)
        self.assertEqual(sum(m["2026-09"]["use_by_card"].values()), 300869)

    def test_over_and_avg(self):
        d = fresh()
        y = L.year_summary(d, "2026", "2026-10-11")
        m = {r["ym"]: r for r in y["months"]}
        self.assertEqual((m["2026-09"]["over_use"], m["2026-10"]["over_use"]), (869, 0))        # 9月は予算30万円を869円超過
        self.assertEqual((m["2026-09"]["cats"]["食費"]["over_amt"], m["2026-10"]["cats"]["食費"]["over_amt"]), (1242, 0))
        self.assertEqual(y["kpi"]["cat_avg"]["食費"], L.js_round(194100 / 3))

    def test_rolling_avg(self):
        d = fresh()
        r = L.rolling_avg(d, "2026-10-11", ["食費", "嗜好品"])
        self.assertEqual((r["from"], r["to"], r["n"]), ("2025-10", "2026-09", 2))        # 確定した9月まで。データは8・9月
        self.assertEqual(r["avg"]["食費"], L.js_round(171242 / 2))                       # 10月（未確定）は入れない
        y = L.year_summary(d, "2026", "2026-10-11")
        self.assertEqual(y["table_cats"], ["食費", "Amazon", "コスメ", "ドラッグストア", "嗜好品", "電化製品家具費", "日用品", "交際費", "光熱費", "交通費", "車両費", "衣料", "通信費", "保険"])
        self.assertIn("嗜好品", y["cats"])
        self.assertNotIn("光熱費", y["cats"])
        self.assertEqual((y["totals"]["total"]["month_target"], y["totals"]["cats"]["食費"]["month_target"],
                          y["totals"]["cats"]["Amazon"]["month_target"]), (300000, 170000, 0))   # 設定タブの月の目標額

    def test_month_note(self):
        d = fresh()
        L.set_month_note(d, "2026-09", "  旅行で外食が多かった  ")
        self.assertEqual(d.settings["month_notes"], {"2026-09": "旅行で外食が多かった"})
        L.set_month_note(d, "2026-09", "")
        self.assertEqual(d.settings["month_notes"], {})


class TestBillingHistory(unittest.TestCase):
    def test_read_and_year(self):
        with open(os.path.join(HERE, "rakuten_billing_history.txt"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(csv_loader.read_enavi_web(text)[0], [])            # 明細ではない
        h = csv_loader.read_billing_history(text)
        self.assertEqual((len(h), h[0], h[-1]), (8, {"ym": "2026-02", "amount": 213418}, {"ym": "2026-09", "amount": 425962}))
        d = fresh()
        self.assertEqual(L.plan_billing_history(d, "rakuten", h)[-1]["old"], None)
        L.set_billing_history(d, "rakuten", h)
        y = {r["ym"]: r for r in L.year_summary(d, "2026", "2026-10-11")["months"]}
        self.assertEqual((y["2026-09"]["pay_by_card"]["rakuten"], y["2026-09"]["pay_history"]), (425962, True))   # 請求額を優先
        self.assertEqual((y["2026-02"]["pay"], y["2026-10"]["pay"], y["2026-10"]["pay_history"]), (213418, 275006, False))


class TestStatementOrder(unittest.TestCase):
    """10月払い（enavi202609.csv）と11月払い（enavi202610_test.csv：9/30に使い11月に請求された明細を含む）。"""
    def setUp(self):
        self.oct = csv_loader.read_text(os.path.join(HERE, "enavi202609.csv"))
        self.nov = csv_loader.read_text(os.path.join(HERE, "enavi202610_test.csv"))

    def run_order(self, order):
        d = legacy()
        for o in order:
            L.commit_import(d, L.plan_import(d, "rakuten", o, self.oct if o == "oct" else self.nov))
        p = L.payments(d)
        return p["2026-10-27"]["by_card"]["rakuten"], p["2026-11-27"]["by_card"]["rakuten"], sum(1 for t in d.txns if t["card"] == "rakuten")

    def test_any_order_same_result(self):
        want = (361016, 1234 + 52899 + 2647 + 2178 + 4939, 136)
        for order in (("oct", "nov"), ("nov", "oct"), ("oct", "nov", "oct"), ("nov", "oct", "nov")):
            self.assertEqual(self.run_order(order), want, order)

    def test_installment_bill_kept(self):
        d = legacy()
        for o in ("oct", "nov"):
            L.commit_import(d, L.plan_import(d, "rakuten", o, self.oct if o == "oct" else self.nov))
        amz = next(t for t in d.txns if t["pay"] == "分割18回払い")
        self.assertEqual(amz["bill"], {"2026-10": 2178, "2026-11": 2178})              # 2か月分の請求額が残る


class TestBillPdf(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(HERE, name), "rb") as f:
            return csv_loader.read_bill_pdf(f.read())

    def test_read(self):
        self.assertEqual(self.read("rakuten_statement_202609.pdf"),
                         {"card": "rakuten", "ym": "2026-09", "amount": 425962, "pay_date": "2026-09-28"})
        self.assertEqual(self.read("rakuten_statement_202608.pdf"),
                         {"card": "rakuten", "ym": "2026-08", "amount": 340913, "pay_date": "2026-08-27"})

    def test_saved_and_shown(self):
        d = fresh()
        L.set_billing_history(d, "rakuten", [self.read("rakuten_statement_202609.pdf")], src="pdf")
        mp = L.month_pay(d, "2026-09")
        self.assertEqual((mp["by_card"]["rakuten"], mp["src"]["rakuten"]), (425962, "pdf"))

    def test_aeon(self):
        self.assertEqual(self.read("aeon_statement_202610.pdf"),
                         {"card": "aeon", "ym": "2026-10", "amount": 29003, "pay_date": "2026-10-02"})

    def test_total_both_cards(self):
        d = fresh()
        L.set_billing_history(d, "rakuten", [{"ym": "2026-10", "amount": 361869}], src="pdf")
        L.set_billing_history(d, "aeon", [self.read("aeon_statement_202610.pdf")], src="pdf")
        mp = L.month_pay(d, "2026-10")
        self.assertEqual((mp["total"], mp["src"]), (361869 + 29003, {"rakuten": "pdf", "rakuten_visa": "calc", "aeon": "pdf"}))   # VISAは明細なし

    def test_statements(self):
        d = fresh()
        L.commit_import(d, L.plan_import(d, "aeon", "meisai202609.csv", csv_loader.read_text(os.path.join(HERE, "meisai202609.csv"))))
        L.set_billing_history(d, "rakuten", [self.read("rakuten_statement_202609.pdf")], src="pdf")
        L.set_billing_history(d, "aeon", [self.read("aeon_statement_202610.pdf")], src="pdf")
        s = L.statements(d, "2026-10-11")
        r, a = s["cards"]["rakuten"], s["cards"]["aeon"]
        self.assertEqual((r["prev"]["amount"], r["next"]["amount"]), (425962, None))      # 楽天：先月 9月分、次回は未取込
        self.assertEqual((a["prev"]["amount"], a["next"]["amount"]), (29003, None))       # イオン：先月＝9月締め（10/2払い）、次回＝10月締め（未取込）
        self.assertEqual((a["prev"]["pay_date"], a["next"]["pay_date"]), ("2026-10-02", "2026-11-02"))
        self.assertEqual((s["today_used"], s["remain"]), (52169, 300000 - 52169))
        self.assertEqual((r["prev2"]["ym"], a["prev2"]["ym"], a["prev2"]["amount"]), ("2026-08", "2026-08", 36845))   # イオン8月締め（9/2払い）

    def test_bills_for_month(self):
        d = fresh()
        L.set_billing_history(d, "rakuten", [self.read("rakuten_statement_202609.pdf")], src="pdf")
        L.set_billing_history(d, "aeon", [self.read("aeon_statement_202610.pdf")], src="pdf")
        sep, octo = L.bills_for_month(d, "2026-09"), L.bills_for_month(d, "2026-10")
        self.assertEqual((sep["rakuten"]["amount"], sep["aeon"]["amount"], sep["aeon"]["pay_date"]), (425962, 29003, "2026-10-02"))  # 10/2払いのイオンは9月に
        self.assertEqual((octo["aeon"]["src"], octo["rakuten"]["src"]), ("calc", "calc"))                                        # 10月には出ない

    def test_verdict(self):
        self.assertEqual([L.bill_verdict(x, 300000) for x in (299999, 300000, 300001, None)], ["good", "good", "bad", None])
        self.assertIsNone(L.bill_verdict(100, 0))

    def test_not_statement(self):
        with self.assertRaises(ValueError):
            csv_loader.read_bill_pdf(b"%PDF-1.4 not a statement")


class TestScan(unittest.TestCase):
    """Claude API の返事（JSON）を、コピペと同じ形に直して取り込めること。API は呼ばず、返事の形だけで確かめる。"""
    def setUp(self):
        import scan_reader
        self.sr = scan_reader
        with open(os.path.join(HERE, "enavi_web_copy.txt"), encoding="utf-8") as f:
            recs = csv_loader.read_enavi_web(f.read())[0]
        self.rows = [{"date": r["date"].replace("-", "/"), "shop": r["shop_raw"], "user": r["user"], "pay": r["pay"],
                      "times": None, "amount": None if r["pay"].startswith("分割") else abs(r["amount"]) if r.get("adjust") else r["amount"],
                      "orig_amount": r["amount"] if r["pay"].startswith("分割") else None, "adjusted": bool(r.get("adjust"))} for r in recs]

    def test_reply_parse(self):
        reply = "```json\n" + json.dumps({"pay_title": "2026年10月27日お支払い分", "rows": self.rows[:2]}, ensure_ascii=False) + "\n```"
        got = self.sr.parse_reply(reply)
        self.assertEqual((got["pay_title"], len(got["rows"])), ("2026年10月27日お支払い分", 2))

    def test_same_as_copy(self):
        text = self.sr.rows_to_enavi_text(self.rows, "2026年10月27日お支払い分")
        r, e, n = csv_loader.read_enavi_web(text)
        one = [x for x in r if not x["pay"].startswith("分割")]
        self.assertEqual((len(one), len(e), sum(x["amount"] for x in one), n["installments"]), (115, 0, 352047 - 795 * 2, 3))   # 金額調整あり＝マイナスで読む

    def test_merge_overlap(self):
        a, b = self.rows[:60], self.rows[50:]                         # 2回に分けて撮り、10行が重なった
        m1, add1 = L.merge_scan_rows([], a)
        m2, add2 = L.merge_scan_rows(m1, b)
        self.assertEqual((add1, add2, len(m2)), (60, len(self.rows) - 60, len(self.rows)))

    def test_reply_variants(self):
        """日付・金額・利用者・支払方法の書き方が違っても、同じ明細として読める。"""
        rows = [{"date": "2026-10-13", "shop": "楽天モバイル通信料 709338", "user": "本人", "pay": "1回払い", "amount": 1235},
                {"date": "2026年10月12日", "shop": "楽天モバイル通信料 705884", "user": "家族カード", "pay": "1回", "amount": "¥1,408"},
                {"date": "2026.10.11", "shop": "povoご利用料金", "user": "家族", "pay": None, "amount": "286円"},
                {"date": "2026/05/26", "shop": "アイリスオーヤマ公式", "user": "家族", "pay": "分割5回払い(5回目)", "amount": None, "orig_amount": "¥12,800"},
                {"date": "", "shop": "日付の読めない行", "amount": 100}]
        r = csv_loader.read_enavi_web(self.sr.rows_to_enavi_text(rows))[0]
        self.assertEqual([(x["date"], x["amount"], x["user"]) for x in r],
                         [("2026-10-13", 1235, "本人"), ("2026-10-12", 1408, "家族"), ("2026-10-11", 286, "家族"), ("2026-05-26", 12800, "家族")])

    def test_reply_other_keys(self):
        """項目名が日本語・別名でも、配列だけの返事でも読める。"""
        for reply in ('{"rows":[{"利用日":"2026/10/13","利用店名":"楽天モバイル通信料","利用者":"本人","支払方法":"1回払い","利用金額":"¥ 1,235"}]}',
                      '[{"date":"2026/10/13","shop":"楽天モバイル通信料","user":"本人","pay":"1回払い","price":1235}]'):
            d = self.sr.parse_reply(reply)
            r = csv_loader.read_enavi_web(self.sr.rows_to_enavi_text(d["rows"]))[0]
            self.assertEqual([(x["date"], x["amount"]) for x in r], [("2026-10-13", 1235)])

    def test_page_copy_202611(self):
        """1件が1行（タブ区切り）で、分割払いだけ複数行になるページのコピー。ページの「明細中の利用金額合計 ¥85,848」と一致。"""
        with open(os.path.join(HERE, "enavi_web_copy_202611.txt"), encoding="utf-8") as f:
            r, e, n = csv_loader.read_enavi_web(f.read())
        one = [x for x in r if not x["pay"].startswith("分割")]
        self.assertEqual((len(one), sum(x["amount"] for x in one), n["installments"], len(e)), (32, 85848, 3, 0))

    def test_fix_shops(self):
        d = fresh()
        rows = [{"date": "2026/10/11", "shop": "dovoご利用料金", "amount": 286},          # 置き換え表で直す
                {"date": "2026/10/11", "shop": "Dovoご利用料金", "amount": 286},          # 大文字でも直す
                {"date": "2026/10/03", "shop": "JCB国内利用 JCB ダイエ- エスエ", "amount": 1686},   # 1文字抜け → 取り込み済みに合わせる
                {"date": "2026/10/10", "shop": "JCB国内利用 JCB ライフネツトスーパー", "amount": 7971}]   # 正しいものは変えない
        out, changed = L.fix_scan_shops(d, rows)
        self.assertEqual([r["shop"] for r in out][:2], ["povoご利用料金", "povoご利用料金"])
        self.assertEqual(L.norm_shop(out[2]["shop"]), "ダイエー エスエム")
        self.assertEqual(out[3]["shop"], rows[3]["shop"])
        self.assertEqual(len(changed), 3)

    def test_aeon_scan(self):
        """イオン：Claude の返事を、イオンのコピペと同じ形に直して読める（1回家族2・全角の店名も）。"""
        rows = [{"date": "2026/10/12", "shop": "ＡＮＴＨＲＯＰＩＣ＊　ＣＬＡＵＤＥ　ＳＵ", "user": "本人", "pay": "1回", "amount": 3542},
                {"date": "2026年10月11日", "shop": "ヤマダストア－ニシノミヤテン", "user": "本人", "pay": "1回", "amount": "8,604円"},
                {"date": "2026/10/07", "shop": "ビ－ズクラブ", "user": "家族2", "pay": "1回", "amount": 4000},
                {"date": "2026/10/06", "shop": "ヤマダストア－ニシノミヤテン", "user": "本人", "pay": None, "amount": 12271}]
        text = self.sr.rows_to_text("aeon", rows)
        r, e, n = csv_loader.read_aeon_web(text)
        self.assertEqual([(x["date"], x["amount"], x["user"], x["pay"]) for x in r],
                         [("2026-10-12", 3542, "本人", "1回"), ("2026-10-11", 8604, "本人", "1回"),
                          ("2026-10-07", 4000, "家族2", "1回"), ("2026-10-06", 12271, "本人", "1回")])
        d = fresh()
        p = L.plan_import(d, "aeon", "scan", text, reader=csv_loader.read_aeon_web)
        self.assertEqual((p["from"], p["to"], len(p["add"])), ("2026-10-06", "2026-10-12", 4))

    def test_edit_and_learn(self):
        d = fresh()
        rows = [{"date": "2026/10/04", "shop": "ク", "user": "家族", "pay": "1回払い", "amount": 27770}]
        L.commit_import(d, L.plan_import(d, "rakuten", "スキャン_e-NAVI画面", self.sr.rows_to_text("rakuten", rows), reader=csv_loader.read_enavi_web))
        t = next(x for x in d.txns if x["date"] == "2026-10-04" and x["card"] == "rakuten")
        self.assertEqual(t["shop"], "ク")
        t2, learned = L.edit_txn(d, t["id"], shop="JCB国内利用 JCB クリーマ")
        self.assertEqual((t2["shop"], L.classify(d, t2)["cat"], learned[0]), ("クリーマ", "衣料", "ク"))
        out, changed = L.fix_scan_shops(d, [{"date": "2026/11/04", "shop": "ク", "amount": 100},
                                             {"date": "2026/11/05", "shop": "ダイソ-", "amount": 100}])
        self.assertEqual([r["shop"] for r in out], ["JCB国内利用 JCB クリーマ", "ダイソ-"])    # 「ク」だけ直し、ほかは変えない
        with self.assertRaises(ValueError):
            L.edit_txn(d, t["id"], amount="abc")

    def test_import_via_scan(self):
        d = fresh()
        text = self.sr.rows_to_enavi_text(self.rows, "2026年10月27日お支払い分")
        p = L.plan_import(d, "rakuten", "scan", text, reader=csv_loader.read_enavi_web)
        self.assertEqual((p["from"], p["to"], len(p["add"]), len(p["dropped"])), ("2026-08-31", "2026-09-30", 118, 0))


class TestCosmeTitlePast(unittest.TestCase):
    def test_cosme_order(self):
        s = legacy().settings
        self.assertEqual(s["categories"][:4], ["食費", "ドラッグストア", "コスメ", "Amazon"])
        self.assertEqual(s["analysis_cats"][:4], ["食費", "Amazon", "ドラッグストア", "日用品"])
        d = L.CardData()
        d.settings = {"categories": ["食費", "ドラッグストア", "Amazon", "日用品"], "analysis_cats": ["食費", "Amazon", "ドラッグストア"],
                      "added_categories": ["food_split_v1", "ドラッグストア", "保険", "Amazon", "order_v2", "analysis_v2", "analysis_v3", "rename_医療", "rename_生活費", "analysis_v5", "analysis_v6"]}
        d.ensure()                                                     # 既存のデータにも1回だけ
        self.assertEqual((d.settings["categories"][:4], d.settings["analysis_cats"]),
                         (["食費", "ドラッグストア", "コスメ", "Amazon"], ["食費", "Amazon", "コスメ", "ドラッグストア"]))

    def test_title_and_comment(self):
        d = L.CardData()
        d.settings = {"categories": list(L.CATEGORIES), "month_notes": {"2026-09": "あ" * 30, "2026-08": "短い"}}
        d.ensure()                                                     # 20文字を超えていたら、全文をコメントへ
        self.assertEqual((d.settings["month_notes"]["2026-09"], d.settings["month_comments"]["2026-09"]), ("あ" * 20, "あ" * 30))
        self.assertEqual(d.settings["month_notes"]["2026-08"], "短い")
        L.set_month_note(d, "2026-10", "い" * 25)
        self.assertEqual(len(d.settings["month_notes"]["2026-10"]), 20)

    def test_past_compare(self):
        d = fresh()
        p = L.past_compare(d, "2026")
        self.assertEqual(p["years"], ["2026", "2025", "2024"])
        self.assertEqual(p["cat_order"], ["食費", "Amazon", "嗜好品", "日用品"])
        self.assertEqual((p["total"]["series"]["2026"][8], p["total"]["series"]["2025"][8]), (300869, None))
        self.assertEqual(p["total"]["target"][8], 300000)
        self.assertEqual(p["total"]["compare"]["2026"]["months"], [])          # 2025年の同じ月のデータは無い


class TestSearch(unittest.TestCase):
    def test_search(self):
        d = fresh()
        hits = L.search_txns(d, "ｱﾏｿﾞﾝ")                                # 半角カナでも探せる
        self.assertEqual(len(hits), 19)
        self.assertEqual(hits[0]["date"] >= hits[-1]["date"], True)        # 新しい順
        self.assertEqual(len(L.search_txns(d, "ヤマダストア", card="aeon")), 5)
        self.assertEqual(L.search_txns(d, "   "), [])

    def test_search_dashes_and_period(self):
        d = fresh()
        for i, (dt, s) in enumerate((("2026-10-06", "ヤマダストア―ニシノミヤテン"), ("2026-10-11", "ヤマダストア－ニシノミヤテン"),
                                     ("2026-10-13", "ヤマダストアーニシノミヤテン"))):
            d.txns.append({"id": "x%d" % i, "card": "aeon", "date": dt, "shop": L.norm_shop(s), "shop_raw": s, "amount": 1000})
        got = [t["date"] for t in L.search_txns(d, "ヤマダストア-ニシノミヤテン", card="aeon", d_from="2026-10-01", d_to="2026-10-31")]
        self.assertEqual(got, ["2026-10-13", "2026-10-11", "2026-10-06", "2026-10-06"])   # 横棒の文字が違っても見つかる（10/6は ion.csv の分も）
        sep = L.search_txns(d, "ヤマダストア", card="aeon", d_from="2026-09-01", d_to="2026-09-30")
        self.assertEqual(len(sep), 4)                                                 # 9月だけ（ion.csv の4件）


class TestFurnitureAndPlain(unittest.TestCase):
    def test_furniture_order(self):
        s = legacy().settings
        i = s["categories"].index("電化製品家具費")
        self.assertEqual(s["categories"][i - 1:i + 2], ["嗜好品", "電化製品家具費", "日用品"])
        self.assertEqual(s["analysis_split"], [])                                    # 独立したので内訳のブロックは無し
        self.assertIn("電化製品家具費", s["analysis_cats"])

    def test_month_plain(self):
        d = fresh()
        d.settings["default_target"] = 240000
        p = L.month_plain(d, "2026-10", "2026-10-11")
        self.assertEqual((p["target"], p["actual"], p["remain"]), (240000, 64880, 240000 - 64880))   # 繰越を入れない
        self.assertEqual(L.month_target(d, "2026-10")["target"], 240000)                            # 月が替われば繰越はリセット


class TestBudgetV2(unittest.TestCase):
    def test_budget_table(self):
        d = legacy()
        s, cd = d.settings, d.settings["cat_default"]
        self.assertEqual(s["default_target"], 230000)
        self.assertEqual((cd["食費"], cd["光熱費"], cd["交際費"], cd["医療費"], cd["衣料"], cd["通信費"], cd["コスメ"]),
                         (73600, 23000, 18400, 23000, 13800, 4600, 4600))
        g = {x["name"]: x for x in s["budget_groups"]}
        self.assertEqual(sorted(g), ["嗜好品費", "旅費交通費", "消耗品費"])
        self.assertEqual(g["消耗品費"]["members"], ["Amazon", "日用品", "ドラッグストア", "事業経費"])   # 保険・電化製品家具費は独立
        self.assertEqual((L.group_default(d, g["消耗品費"]), L.group_default(d, g["旅費交通費"]), L.group_default(d, g["嗜好品費"])),
                         (50600, 4600, 13800))
        for m in ("Amazon", "日用品", "交通費", "車両費", "嗜好品", "サブスク"):          # 保険は独立（目標なし）
            self.assertNotIn(m, cd)                                         # 共同枠の区分は自分の目標を持たない
        self.assertEqual((L.target_check(d)["ratio_sum"], L.target_check(d)["sum"]), (100, 230000))   # ちょうど100％

    def test_groups_in_analysis(self):
        d = legacy()
        for c, n in (("rakuten", "R1.csv"), ("aeon", "ion.csv")):
            L.commit_import(d, L.plan_import(d, c, n, csv_loader.read_text(os.path.join(HERE, n))))
        units = L.analysis_units(d)
        self.assertEqual([u["key"] for u in units], ["食費", "消耗品費", "嗜好品費", "コスメ", "電化製品家具費"])
        b = L.month_block(d, "2026-10", "2026-10-11", next(u for u in units if u["key"] == "消耗品費")["cats"])
        a, z = L.month_range("2026-10")
        used = L.actual(d, a, z, ["Amazon", "日用品", "ドラッグストア", "電化製品家具費", "事業経費"])
        self.assertEqual((b["target"], b["actual"]), (50600, used))        # 共同枠の目標を一緒に使う
        self.assertEqual(L.cat_base(d, "2026-10", "Amazon"), 0)
        y = L.year_summary(d, "2026", "2026-10-11")
        kinds = [(r["type"], r["key"]) for r in y["table_rows"]][:4]
        self.assertEqual(kinds, [("cat", "食費"), ("group", "消耗品費"), ("member", "ドラッグストア"), ("member", "Amazon")])   # 区分の並び順
        self.assertEqual(y["totals"]["cats"]["消耗品費"]["month_target"], 50600)
        p = L.past_compare(d, "2026", today="2026-10-11")
        self.assertEqual(p["cat_order"], ["食費", "消耗品費", "嗜好品費"])

    def test_rename_furniture(self):
        d = L.CardData()
        d.settings = {"categories": ["食費", "嗜好品", "家具電化製品購入費", "日用品"],
                      "added_categories": ["food_split_v1", "ドラッグストア", "保険", "Amazon", "コスメ", "家具電化製品購入費", "order_v2", "budget_v2"]}
        d.manual = {"t1": "家具電化製品購入費"}
        d.ensure()
        self.assertEqual([c for c in d.settings["categories"] if "家具" in c], ["電化製品家具費"])     # 二重にならない
        self.assertEqual(d.manual, {"t1": "電化製品家具費"})

    def test_furniture_independent_migration(self):
        d = L.CardData()
        d.settings = {"categories": list(L.CATEGORIES), "added_categories": ["food_split_v1", "groups_v1", "groups_v2", "budget_v2", "budget_v3"],
                      "budget_groups": [{"name": "消耗品費", "ratio": 22, "members": ["Amazon", "日用品", "ドラッグストア", "電化製品家具費", "事業経費"],
                                         "note": "特別枠・22%（Amazon・日用品・ドラッグストア・電化製品家具費・事業経費で共同）"}],
                      "analysis_split": ["電化製品家具費"]}
        d.ensure()                                                                       # 既存のデータにも1回だけ
        g = L.find_group(d, "消耗品費")
        self.assertEqual((g["members"], "電化製品家具費" in g["note"], d.settings["analysis_split"]),
                         (["Amazon", "日用品", "ドラッグストア", "事業経費"], False, []))
        self.assertIsNone(L.group_of(d, "電化製品家具費"))

    def test_order_perday_unit(self):
        d = legacy()
        o = L.display_order(d)
        i = o.index("ドラッグストア")
        self.assertEqual(o[i:i + 4], ["ドラッグストア", "Amazon", "日用品", "事業経費"])   # 共同枠は続けて
        self.assertIsNone(L.group_of(d, "保険"))
        x = L.per_day_left(87030, "2026-10", "2026-10-17")
        self.assertEqual((x["days"], x["per_day"]), (15, 5802))                         # 17日〜31日の15日（今日を含む）
        self.assertEqual(L.per_day_left(-100, "2026-10", "2026-10-31")["over"], True)
        self.assertIsNone(L.per_day_left(1000, "2026-09", "2026-10-17"))                 # 締まった月は出さない
        for c, n in (("rakuten", "R1.csv"), ("aeon", "ion.csv")):
            L.commit_import(d, L.plan_import(d, c, n, csv_loader.read_text(os.path.join(HERE, n))))
        a, z = L.month_range("2026-10")
        u = {x["cat"]: x for x in L.by_unit(d, [t for t in d.txns if a <= t["date"] <= z])}
        self.assertIn("消耗品費", u)
        self.assertNotIn("Amazon", u)

    def test_ratio_follows_total(self):
        d = legacy()
        ok, _ = L.update_settings(d, "2026-10", "targets", {"defaults": {"__all": "250000", "食費": "999"}, "ratios": {"食費": "30"}})
        self.assertTrue(ok)
        g = L.find_group(d, "消耗品費")
        self.assertEqual((d.settings["cat_default"]["食費"], L.group_default(d, g)), (75000, 55000))   # 比率が優先・共同枠も全体に合わせる
        L.update_settings(d, "2026-10", "targets", {"ratios": {"食費": "", "消耗品費": "25"}, "defaults": {"食費": "80000"}})
        self.assertEqual((d.settings["cat_default"]["食費"], L.group_default(d, g)), (80000, 62500))


class TestSearchAndDays(unittest.TestCase):
    def test_dash_variants_and_period(self):
        d = legacy()
        for i, (dt, s) in enumerate((("2026-10-06", "ヤマダストア―ニシノミヤテン"), ("2026-10-11", "ヤマダストア－ニシノミヤテン"),
                                      ("2026-10-13", "ヤマダストアーニシノミヤテン"), ("2026-09-30", "ヤマダストア-ニシノミヤテン"))):
            d.txns.append({"id": "t%d" % i, "card": "aeon", "date": dt, "shop": L.norm_shop(s), "shop_raw": s, "amount": 1000})
        self.assertEqual([t["date"] for t in L.search_txns(d, "ヤマダストア-ニシノミヤテン")],
                         ["2026-10-13", "2026-10-11", "2026-10-06", "2026-09-30"])     # 横棒の文字が違っても見つかる
        self.assertEqual(len(L.search_txns(d, "ヤマダ", d_from="2026-10-01", d_to="2026-10-31")), 3)   # 期間で絞る

    def test_short_shop_name(self):
        d = legacy()
        d.txns += [{"id": "a", "card": "aeon", "date": "2026-10-06", "shop": "ヤマダストアーニシノミヤ", "shop_raw": "ヤマダストアーニシノミヤ", "amount": 12271},
                   {"id": "b", "card": "rakuten", "date": "2026-10-07", "shop": "ダイエー", "shop_raw": "ダイエー", "amount": 500}]
        self.assertEqual([t["id"] for t in L.search_txns(d, "ヤマダストア-ニシノミヤテン")], ["a"])     # 「テン」が切れていても見つかる
        self.assertEqual(L.search_txns(d, "ダイエー エスエム"), [])                                       # 短すぎる店名は混ぜない

    def test_search_tags(self):
        d = legacy()
        self.assertEqual(d.settings["search_tags"], ["ヤマダストア-ニシノミヤテン"])
        L.update_settings(d, "2026-10", "search_tag_add", {"tag": "アマゾン"})
        L.update_settings(d, "2026-10", "search_tag_add", {"tag": "アマゾン"})                         # 同じタグは1つだけ
        L.update_settings(d, "2026-10", "search_tag_remove", {"tag": "ヤマダストア-ニシノミヤテン"})
        self.assertEqual(d.settings["search_tags"], ["アマゾン"])

    def test_days_left(self):
        self.assertEqual((L.days_left("2026-10-20"), L.days_left("2026-10-31"), L.days_left("2026-11-01")), (12, 1, 30))


class TestDaieiAndSplit(unittest.TestCase):
    def setUp(self):
        self.d = legacy()
        for c, n in (("rakuten", "R1.csv"), ("aeon", "ion.csv")):
            L.commit_import(self.d, L.plan_import(self.d, c, n, csv_loader.read_text(os.path.join(HERE, n))))

    def cat(self, shop):
        return L.classify(self.d, {"id": None, "shop": L.norm_shop(shop)})["cat"]

    def test_daiei(self):
        self.assertEqual([self.cat(s) for s in ("JCB国内利用 JCB ダイエ- エスエム", "ダイエー　080313", "JCB国内利用 JCB パレツトダイエ-グルメシテ")],
                         ["食費", "日用品", "食費"])

    def test_analysis_order_and_split(self):
        units = L.analysis_units(self.d)
        self.assertEqual([(u["key"], u.get("member_of")) for u in units],
                         [("食費", None), ("消耗品費", None), ("嗜好品費", None), ("コスメ", None), ("電化製品家具費", None)])
        g = next(u for u in units if u["key"] == "消耗品費")
        self.assertNotIn("電化製品家具費", g["cats"])                                       # 独立したので消耗品費には入らない
        b = L.unit_block(self.d, "2026-10", "2026-10-20", units[-1])
        self.assertEqual((b["target"], b.get("member_of")), (0, None))                       # 自分の目標（まだ無し）で見る


class TestFoodShops(unittest.TestCase):
    def test_food_shop_avg(self):
        d = fresh()
        f = L.food_shop_avg(d, "2026-10")
        a, b = L.month_range("2026-10")
        want = [t for t in d.txns if a <= t["date"] <= b and any(k in L._search_norm(t["shop"]) for k in
                ("ヤマダストア-ニシノミヤテン", "阪神・にしのみや", "ビツグビ-ンズ", "ライフシユクガワテン", "ダイエ-エスエム", "イカリ"))]
        self.assertEqual((f["n"], f["total"]), (len(want), sum(t["amount"] for t in want)))
        self.assertEqual(f["days"], len({t["date"] for t in want}))
        self.assertEqual(f["avg"], L.js_round(f["total"] / f["n"]))
        lf = [t for t in d.txns if "ライフネツト" in t["shop"] and a <= t["date"] <= b]
        self.assertTrue(all(t["id"] not in [x["id"] for x in want] for t in lf))       # ライフネットスーパーは入らない

    def test_food_days_avg(self):
        d = fresh()
        days = L.daily_usage(d, "2026-10")
        foods = [L.food_amount(d, e["items"]) for e in days.values()]
        foods = [v for v in foods if v > 0]
        f = L.food_days_avg(d, "2026-10")
        self.assertEqual((f["n"], f["total"], f["avg"]), (len(foods), sum(foods), L.js_round(sum(foods) / len(foods))))
        self.assertEqual(L.food_days_avg(d, "2026-12")["n"], 0)

    def test_food_amount(self):
        d = fresh()
        day = L.daily_usage(d, "2026-10")
        self.assertEqual(L.food_amount(d, day["2026-10-04"]["items"]), 0)               # 10/4 はクリーマ（衣料）だけ
        self.assertGreater(L.food_amount(d, day["2026-10-03"]["items"]), 0)              # 10/3 はダイエーなど


class TestAiAnalysis(unittest.TestCase):
    def test_facts(self):
        d = fresh()
        f = L.ai_facts(d, "2026-09", "2026-10-22")
        self.assertEqual((f["state"], f["total"]["actual"], f["total"]["target"], f["n_transactions"]), ("締まった月", 300869, 300000, 109))
        food = next(u for u in f["units"] if u["name"] == "食費")
        self.assertEqual((food["actual"], food["target"]), (171242, 170000))
        self.assertEqual(list(food["history_3m"]), ["2026-08", "2026-07", "2026-06"])
        self.assertEqual((f["habits"]["タクシー"]["n"], f["habits"]["タクシー"]["sum"]), (8, 30500))     # ゴーアプリ
        self.assertTrue(any(e["shop"] == "セブンーイレブン" for e in f["small_frequent"]))           # 少額の積み重ね
        self.assertTrue(any(r["shop"] == "NETFLIX.COM" for r in f["recurring"]))
        self.assertEqual(L.ai_facts(d, "2026-10", "2026-10-22")["state"], "途中の月")

    def test_parse_and_save(self):
        import ai_analyzer
        reply = "```json\n" + json.dumps({"summary": ["予算を869円こえました", "食費が中心", "タクシーが多め"], "trend": "食費が増えています。",
            "categories": [{"name": "食費", "verdict": "BAD", "comment": "少し超過", "points": "ウーバーイーツ2回"},
                           {"name": "嗜好品費", "verdict": "とても良い", "comment": "OK"}],
            "waste": [{"title": "タクシー", "detail": "ゴーアプリ8回", "amount": "¥30,500"}],
            "good": "日用品は予算内", "next_month": [{"action": "タクシーを週1回に", "effect": "約1万円"}]}, ensure_ascii=False) + "\n```"
        r = ai_analyzer.parse_report(reply)
        self.assertEqual(len(r["summary"]), 3)
        self.assertEqual([(c["name"], c["verdict"], c["points"]) for c in r["categories"]],
                         [("食費", "bad", ["ウーバーイーツ2回"]), ("嗜好品費", "warn", [])])     # 書き方の違いをそろえる
        self.assertEqual((r["waste"][0]["amount"], r["good"]), (30500, ["日用品は予算内"]))
        d = fresh()
        f = L.ai_facts(d, "2026-09", "2026-10-22")
        L.save_ai_report(d, "2026-09", r, f, at="2026-10-22 10:00", model="m")
        saved = d.settings["ai_reports"]["2026-09"]
        self.assertEqual((saved["at"], saved["report"]["trend"], saved["facts"]["total"]["actual"]), ("2026-10-22 10:00", "食費が増えています。", 300869))
        with self.assertRaises(ValueError):
            ai_analyzer.parse_report("すみません、分析できません")


class TestMonthLedger(unittest.TestCase):
    def test_matches_month_total(self):
        d = legacy()
        for c, n in (("rakuten", "R1.csv"), ("aeon", "ion.csv"), ("rakuten", "enavi202609.csv")):
            L.commit_import(d, L.plan_import(d, c, n, csv_loader.read_text(os.path.join(HERE, n))))
        rows = L.month_ledger(d, "2026-10")
        self.assertEqual(sum(t["amount"] for t in rows), L.month_plain(d, "2026-10", "2026-10-23")["actual"])   # 月間分析と一致
        splits = sorted((t["split"]["k"], t["split"]["n"], t["amount"]) for t in rows if t.get("split"))
        self.assertEqual(splits, [(5, 5, 2647), (15, 15, 4939), (15, 18, 2178)])        # 10月のご利用＝11/27払いの回
        self.assertTrue(all(t["pay_date"] == "2026-11-27" for t in rows if t.get("split")))   # 楽天の支払日


class TestStatementRows(unittest.TestCase):
    def test_matches_enavi_page(self):
        d = legacy()
        L.commit_import(d, L.plan_import(d, "rakuten", "enavi202609.csv", csv_loader.read_text(os.path.join(HERE, "enavi202609.csv"))))
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            L.commit_import(d, L.plan_import(d, "rakuten", "copy", f.read(), reader=csv_loader.read_enavi_web))
        S = L.statement_rows(d, "rakuten", "2026-11")
        self.assertEqual((len(S["one"]), S["one_sum"]), (57, 145627))                       # ページの1回払い 57件
        self.assertEqual([(x["k"], x["n"], x["part"]) for x in S["inst"]], [(5, 5, 2647), (15, 18, 2178), (15, 15, 4939)])
        self.assertEqual(S["total"], 155391)                                                   # 1回払い＋分割払いの今月分
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-10")["total"], 361016)            # 10/27払いの請求額と一致
        self.assertEqual(S["one"][-1]["date"], "2026-09-30")                                   # 9/30のオプテージも11月払いに入る
        self.assertEqual(L.open_pay_ym("rakuten", "2026-10-23"), "2026-11")
        self.assertEqual(L.open_pay_ym("aeon", "2026-10-23"), "2026-12")
        iris = next(x["txn"] for x in S["inst"] if x["n"] == 5)
        self.assertEqual((iris["amount"], iris.get("principal")), (13235, 12800))               # ページの「ご利用金額」


class TestStatementCheck(unittest.TestCase):
    def test_compare(self):
        d = legacy()
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            text = f.read()
        recs = csv_loader.read_enavi_web(text)[0]
        c = L.compare_statement(d, "rakuten", "2026-11", recs)                               # まだ何も取り込んでいない
        self.assertEqual((c["page_n"], c["page_sum"], len(c["missing"]), len(c["extra"])), (57, 145627, 57, 0))
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", text, reader=csv_loader.read_enavi_web))
        gone = next(t for t in d.txns if t["shop"].startswith("ローソン") and t["amount"] == 1683)
        d.txns.remove(gone)                                                                  # 1件だけ消えたとする
        d.txns.append(dict(gone, id="x1", date="2026-10-20", shop="ダミー", shop_raw="ダミー", amount=100))
        c = L.compare_statement(d, "rakuten", "2026-11", recs)
        self.assertEqual([(x["date"], x["amount"]) for x in c["missing"]], [("2026-10-21", 1683)])
        self.assertEqual([(x["date"], x["amount"]) for x in c["extra"]], [("2026-10-20", 100)])


class TestStatementCheck2(unittest.TestCase):
    def test_suspects_other_month_and_move(self):
        d = legacy()
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            text = f.read()
        recs = csv_loader.read_enavi_web(text)[0]
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", text, reader=csv_loader.read_enavi_web))
        for t in d.txns:                                                # お手元の状態をまねる
            if t["date"] == "2026-10-04":
                t["shop"] = t["shop_raw"] = "JCB国内利用 JCB クリーク"        # スキャンの読み違い
            if t["date"] == "2026-10-10":
                t["shop"] = t["shop_raw"] = "JCB国内利用 JCB ライフネットスーパー"   # 小さい「ッ」
            if t["date"] == "2026-09-30":
                t["first_pay"] = "2026-10"                              # 別の支払月に入っている
        c = L.compare_statement(d, "rakuten", "2026-11", recs)
        self.assertEqual([(x["date"], x["app_shop"]) for x in c["suspects"]], [("2026-10-04", "JCB国内利用 JCB クリーク")])
        self.assertEqual(sorted((x["date"], x.get("other_ym")) for x in c["missing"]), [("2026-09-30", "2026-10"), ("2026-09-30", "2026-10")])
        self.assertEqual(c["extra"], [])                                 # ライフネットスーパーは同じ明細とみなす
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", text, reader=csv_loader.read_enavi_web))   # もう一度コピペ
        c = L.compare_statement(d, "rakuten", "2026-11", recs)
        self.assertEqual((c["missing"], c["extra"], c["suspects"]), ([], [], []))               # 1件残らず一致
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-11")["one_sum"], 145627)


class TestStatementOrder(unittest.TestCase):
    def test_same_order_as_page(self):
        d = legacy()
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            text = f.read()
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", text, reader=csv_loader.read_enavi_web))
        page = [(r["date"], r["shop_raw"], r["amount"]) for r in csv_loader.read_enavi_web(text)[0] if L.pay_count(r) <= 1]
        app = [(t["date"], t["shop_raw"], t["amount"]) for t in L.statement_rows(d, "rakuten", "2026-11")["one"]]
        self.assertEqual(app, page)                                          # 同じ日の並びまでページと同じ
        self.assertEqual([x[1][:4] for x in app[:2]], ["ファミリ", "ローソン"])
        gone = L.delete_txn(d, next(t["id"] for t in d.txns if t["amount"] == 478))
        self.assertEqual(gone["amount"], 478)
        self.assertEqual(len(L.statement_rows(d, "rakuten", "2026-11")["one"]), 56)


class TestNoHeadingCopy(unittest.TestCase):
    def test_moves_without_heading(self):
        d = legacy()
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            text = f.read()
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", text, reader=csv_loader.read_enavi_web))
        for t in d.txns:
            if t["date"] == "2026-09-30":
                t["first_pay"] = "2026-10"                                   # 10月払いとして記録されていた
        nohead = "\n".join(text.split("\n")[2:])                            # 一覧の部分だけのコピー（見出しなし）
        p = L.plan_import(d, "rakuten", "copy", nohead, reader=csv_loader.read_enavi_web)
        self.assertEqual(p["statement"], {"pay_ym": "2026-11", "inferred": True})
        L.commit_import(d, p)
        one = L.statement_rows(d, "rakuten", "2026-11")["one"]
        self.assertEqual((len(one), sum(t["amount"] for t in one)), (57, 145627))
        self.assertEqual([t["date"] for t in one[-2:]], ["2026-09-30", "2026-09-30"])


class TestInstallmentShift(unittest.TestCase):
    def test_fix_first_pay_from_page(self):
        d = legacy()
        L.commit_import(d, L.plan_import(d, "rakuten", "enavi202609.csv", csv_loader.read_text(os.path.join(HERE, "enavi202609.csv"))))
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            text = f.read()
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", text, reader=csv_loader.read_enavi_web))
        iris = next(t for t in d.txns if L.pay_count(t) == 5)
        iris["first_pay"] = "2026-06"                                         # 1回目がずれていた（5回目が10月に入る）
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-11")["total"], 155391 - 2647)   # ¥2,647 足りない
        recs = csv_loader.read_enavi_web(text)[0]
        c = L.compare_statement(d, "rakuten", "2026-11", recs)
        self.assertEqual([(x["n"], x["k"], x["app_first"]) for x in c["inst_missing"]], [(5, 5, "2026-06")])   # 照合で見つかる
        p = L.plan_import(d, "rakuten", "copy", text, reader=csv_loader.read_enavi_web)
        self.assertEqual([(f["n"], f["old"], f["first_pay"]) for f in p["inst_fix"]], [(5, "2026-06", "2026-07")])
        L.commit_import(d, p)
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-11")["total"], 155391)          # ページと一致
        c = L.compare_statement(d, "rakuten", "2026-11", recs)
        self.assertEqual((c["inst_missing"], c["inst_shift"], c["missing"]), ([], [], []))


class TestInstallmentShiftNoHeading(unittest.TestCase):
    def test_fix_without_heading(self):
        d = legacy()
        L.commit_import(d, L.plan_import(d, "rakuten", "enavi202609.csv", csv_loader.read_text(os.path.join(HERE, "enavi202609.csv"))))
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            text = f.read()
        nohead = "\n".join(text.split("\n")[2:])                            # 見出しの無いコピー
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", nohead, reader=csv_loader.read_enavi_web))
        next(t for t in d.txns if L.pay_count(t) == 5)["first_pay"] = "2026-06"   # 1回目がずれている
        recs = csv_loader.read_enavi_web(nohead)[0]
        c = L.compare_statement(d, "rakuten", "2026-11", recs)
        self.assertEqual([(x["n"], x["k"]) for x in c["inst_missing"]], [(5, 5)])              # 「5回目」も分かる
        p = L.plan_import(d, "rakuten", "copy", nohead, reader=csv_loader.read_enavi_web)
        self.assertEqual([(f["old"], f["first_pay"]) for f in p["inst_fix"]], [("2026-06", "2026-07")])
        L.commit_import(d, p)
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-11")["total"], 155391)            # 合計に入る


class TestAeonCheck(unittest.TestCase):
    PAGE = """ＡＮＴＨＲＯＰＩＣ＊　ＣＬＡＵＤＥ　ＳＵ
2026年10月12日
3,542円
1回本人
ヤマダストア－ニシノミヤテン
2026年10月11日
8,604円
1回本人
ビ－ズクラブ
2026年10月7日
4,000円
1回家族2
ヤマダストア－ニシノミヤテン
2026年10月6日
12,271円
1回本人
ＣＬＵＢ　ＧＮＵ
2026年10月2日
440円
1回本人
ヤマダストア－ニシノミヤテン
2026年9月30日
7,784円
1回本人
"""

    def test_period_compare_and_no_month_from_page(self):
        d = legacy()
        L.commit_import(d, L.plan_import(d, "aeon", "copy", self.PAGE, reader=csv_loader.read_aeon_web))
        months = sorted((t["date"], L.first_pay_ym(t)) for t in d.txns)
        self.assertEqual(months[-1], ("2026-10-12", "2026-12"))             # 10/11以降は12月払い（10日締め）
        self.assertEqual(months[0], ("2026-09-30", "2026-11"))              # 9/30〜10/10は11月払い
        recs = csv_loader.read_aeon_web(self.PAGE)[0]
        c = L.compare_statement(d, "aeon", "2026-12", recs)                  # 表示中の支払月が12月でも
        self.assertEqual((c["by_period"], c["missing"], c["extra"]), (True, [], []))   # ページの期間で突き合わせて一致


class TestTruncatedNames(unittest.TestCase):
    PAGE = """ビ－ズクラブ
2026年10月7日
4,000円
1回家族２
ヤマダストア－ニシノミヤ
2026年10月6日
12,271円
1回本人
ＣＬＵＢ　ＧＮＵ
2026年10月2日
440円
1回本人
ヤマダストア－ニシノミヤ
2026年9月30日
7,784円
1回本人
ヤマダストア－ニシノミヤ
2026年9月28日
7,095円
1回本人
ヤマダストア－ニシノミヤ
2026年9月20日
3,691円
1回本人
ヤマダストア－ニシノミヤ
2026年9月18日
3,837円
1回本人
ＡＮＴＨＲＯＰＩＣ＊　Ｃ
2026年9月12日
3,456円
1回本人
"""

    def test_aeon_truncated(self):
        d = legacy()
        L.commit_import(d, L.plan_import(d, "aeon", "ion.csv", csv_loader.read_text(os.path.join(HERE, "ion.csv"))))
        n_before = len(d.txns)
        recs = csv_loader.read_aeon_web(self.PAGE)[0]
        c = L.compare_statement(d, "aeon", "2026-11", recs)
        self.assertEqual([x["shop"] for x in c["missing"]], ["ビ－ズクラブ"])                # 本当に足りないのは1件だけ
        self.assertEqual(c["best_ym"], "2026-11")                                           # このページは11月2日払い
        self.assertEqual(c["extra"], [])
        L.commit_import(d, L.plan_import(d, "aeon", "copy", self.PAGE, reader=csv_loader.read_aeon_web))
        self.assertEqual(len(d.txns), n_before + 1)                                         # 二重にならない
        self.assertTrue(any(t["shop_raw"] == "ヤマダストア－ニシノミヤテン" for t in d.txns))   # 長い店名を残す
        S = L.statement_rows(d, "aeon", "2026-11")
        self.assertEqual((len(S["one"]), S["total"]), (8, 42574))
        c = L.compare_statement(d, "aeon", "2026-11", recs)
        self.assertEqual((c["missing"], c["extra"], c["suspects"]), ([], [], []))


class TestAnalysisOrderV6(unittest.TestCase):
    def test_reorder_once(self):
        d = legacy()
        d.settings["analysis_cats"] = ["食費", "Amazon", "ドラッグストア", "日用品", "事業経費", "嗜好品", "サブスク", "コスメ", "電化製品家具費",
                                       "保険", "通信費", "衣料", "交際費", "医療費", "光熱費", "交通費", "車両費"]
        d.settings["added_categories"].remove("analysis_v6")
        d.ensure()
        self.assertEqual([u["key"] for u in L.analysis_units(d)],
                         ["食費", "消耗品費", "嗜好品費", "コスメ", "電化製品家具費", "衣料", "通信費", "保険", "交際費", "医療費", "光熱費", "旅費交通費"])
        d.settings["analysis_cats"] = ["保険", "食費"]                  # そのあと設定タブで並べ替えたら、それが残る
        d.ensure()
        self.assertEqual(d.settings["analysis_cats"], ["保険", "食費"])


class TestDefaultStatement(unittest.TestCase):
    def test_after_month_change(self):
        d = legacy()
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            L.commit_import(d, L.plan_import(d, "rakuten", "copy", f.read(), reader=csv_loader.read_enavi_web))
        self.assertEqual(L.open_pay_ym("rakuten", "2026-11-01"), "2026-12")                # 11月になると、締め前は12月払い
        self.assertEqual(L.default_statement_ym(d, "rakuten", "2026-11-01"), "2026-11")    # でも、はじめは明細のある11月払い
        self.assertEqual(L.default_statement_ym(d, "rakuten", "2026-10-20"), "2026-11")
        self.assertEqual(L.default_statement_ym(legacy(), "aeon", "2026-11-01"), "2026-12")   # 何も無ければ締め前


class TestPrintMonth(unittest.TestCase):
    def test_print_data_and_page(self):
        import print_report
        d = legacy()
        for c, n in (("rakuten", "R1.csv"), ("aeon", "ion.csv")):
            L.commit_import(d, L.plan_import(d, c, n, csv_loader.read_text(os.path.join(HERE, n))))
        L.set_month_note(d, "2026-10", "旅行の月")
        L.set_month_comment(d, "2026-10", "外食が多かった。")
        first = next(t for t in d.txns if t["date"].startswith("2026-10"))
        L.set_flag(d, first["id"], True)
        D = L.print_month_data(d, "2026-10", "2026-10-31")
        self.assertEqual((D["from"], D["to"], D["title"], D["comment"]), ("2026-10-01", "2026-10-31", "旅行の月", "外食が多かった。"))
        self.assertEqual(D["total"]["actual"], L.month_plain(d, "2026-10", "2026-10-31")["actual"])   # 月間分析と同じ数字
        self.assertEqual([u["name"] for u in D["units"]], [u["key"] for u in L.analysis_units(d)])
        self.assertEqual(len(D["flagged"]), 1)
        cloth = next(c for c in D["cats"] if c["cat"] == "衣料")
        self.assertEqual(cloth["over"], 13970)
        html = print_report.month_html(D)
        for s in ("クレジット月間分析表", "2026年10月31日 印刷", "2026年10月（10/1〜10/31）", "総括", "旅行の月", "▲13,970"):
            self.assertIn(s, html)


class TestLagAndNew(unittest.TestCase):
    def test_lag(self):
        self.assertEqual(L.DATA_LAG_DAYS, 6)
        self.assertEqual([L.lag_day("2026-11", x) for x in ("2026-11-01", "2026-11-06", "2026-11-07", "2026-11-20")], [0, 0, 1, 14])
        self.assertEqual((L.lag_day("2026-10", "2026-11-03"), L.lag_day("2026-12", "2026-11-03")), (31, 0))
        self.assertEqual([L.per_day_left(30000, "2026-11", x)["days"] for x in ("2026-11-02", "2026-11-15", "2026-11-30")], [29, 16, 1])   # ヘッダーの残り日数と同じ
        d = legacy()
        self.assertEqual(L.month_plain(d, "2026-11", "2026-11-03")["ideal_pct"], 0)

    def test_new_and_keep_first_import(self):
        d = legacy()
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            text = f.read()
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", text, reader=csv_loader.read_enavi_web), at="2026-10-25 09:00")
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", text, reader=csv_loader.read_enavi_web), at="2026-11-03 09:00")   # 同じページを取り込み直す
        self.assertTrue(all(t["imported_at"] == "2026-10-25 09:00" for t in d.txns if L.pay_count(t) <= 1))   # 最初の日時のまま
        self.assertEqual(d.settings["new_batches"], ["2026-10-25 09:00", "2026-11-03 09:00"])          # 今回と前回
        page2 = text.replace("2026/10/21\nファミリーマート", "2026/10/30\nセブン－イレブン\n家族\n1回払い\n¥ 500\n支払金額を変更する\n\n\n\n2026/10/21\nファミリーマート", 1)
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", page2, reader=csv_loader.read_enavi_web), at="2026-11-03 09:30")
        news = [t for t in d.txns if L.is_new(d, t)]
        self.assertEqual([(t["date"], t["amount"]) for t in news], [("2026-10-30", 500)])       # 前回（取り込み直しで増えなし）＋今回の1件
        L.commit_import(d, L.plan_import(d, "aeon", "ion.csv", csv_loader.read_text(os.path.join(HERE, "ion.csv"))), at="2026-11-04 08:00")
        self.assertEqual(len([t for t in d.txns if L.is_new(d, t) and t["card"] == "rakuten"]), 1)   # セブンは「前回」なのでまだ NEW
        L.commit_import(d, L.plan_import(d, "aeon", "ion.csv", csv_loader.read_text(os.path.join(HERE, "ion.csv"))), at="2026-11-05 08:00")
        self.assertEqual([t for t in d.txns if L.is_new(d, t) and t["card"] == "rakuten"], [])    # 2回前になったので消える

    def test_old_rows_not_new(self):
        d = legacy()
        d.txns.append({"id": "x", "card": "rakuten", "date": "2026-10-02", "shop": "ダイエー", "amount": 100, "imported_at": "2026-11-02 10:00"})
        self.assertFalse(L.is_new(d, d.txns[0]))                                                   # この版より前の取り込みは NEW にしない


class TestPayTotalCheck(unittest.TestCase):
    PAGE = ("2026年12月28日お支払い分\nお支払い予定金額\n¥ 2,630\n\n"
            "2026/11/05\nJCB国内利用　JCB ユニクロ\n家族\n1回払い\n¥ 6,050金額調整あり\n支払金額を変更する\n\n"
            "2026/11/02\nローソン\n家族\n1回払い\n¥ 540\n支払金額を変更する\n\n"
            "2026/11/01\nJCB国内利用　JCB ユニクロ\n家族\n1回払い\n¥ 6,050\n支払金額を変更する\n\n"
            "2026/11/01\nダイエー\n家族\n1回払い\n¥ 2,090\n支払金額を変更する\n")

    def test_refund_and_total(self):
        recs, errors, notes = csv_loader.read_enavi_web(self.PAGE)
        self.assertEqual(errors, [])
        self.assertEqual(sorted(r["amount"] for r in recs), [-6050, 540, 2090, 6050])            # 金額調整あり＝マイナス
        self.assertEqual(notes["statement"]["pay_total"], 2630)
        d = legacy()
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", self.PAGE, reader=csv_loader.read_enavi_web))
        c = L.compare_statement(d, "rakuten", "2026-12", recs, pay_total=2630)
        self.assertEqual((c["app_total"], c["diff"], c["page_refund"]), (2630, 0, -6050))        # 同額
        c = L.compare_statement(d, "rakuten", "2026-12", recs, pay_total=2950)
        self.assertEqual(c["diff"], -320)                                                         # −320円
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", self.PAGE, reader=csv_loader.read_enavi_web))
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-12")["total"], 2630)                # 取り込み直しても同じ


class TestPayTotalUnconfirmed(unittest.TestCase):
    def test_pick_this_months_total_and_fix_refund(self):
        top = ("2026年11月27日お支払い分\nお支払い金額\n¥ 219,771\n2026年12月28日お支払い分\nお支払い予定金額\n未確定\n2,630 円\n\n")
        page = top + TestPayTotalCheck.PAGE.split("\n\n", 1)[1]
        r, e, n = csv_loader.read_enavi_web(page)
        self.assertEqual(n["statement"], {"pay_ym": "2026-12", "pay_total": 2630, "pay_total_note": "未確定"})
        d = legacy()
        plus = page.replace("¥ 6,050金額調整あり", "¥ 6,050")                       # 前の版でプラスとして入っていた
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", plus.replace("未確定\n2,630 円", ""), reader=csv_loader.read_enavi_web))
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-12")["total"], 14730)
        p = L.plan_import(d, "rakuten", "copy", page, reader=csv_loader.read_enavi_web)
        self.assertEqual(p["adjust_sign"], -1)                                         # 未確定の予定金額に合うのはマイナス
        L.commit_import(d, p)
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-12")["total"], 2630)
        c = L.compare_statement(d, "rakuten", "2026-12", r, pay_total=2630)
        self.assertEqual(c["diff"], 0)


class TestCash(unittest.TestCase):
    def test_cash_in_and_out(self):
        d = legacy()
        a = L.add_cash(d, "2026-11-10", "八百屋", "食費", "1,200", include=True, memo="野菜")
        b = L.add_cash(d, "2026-11-11", "おさいせん", "交際費", 500, include=False)
        self.assertEqual(L.actual(d, *L.month_range("2026-11")), 1200)                  # 加えないものは分析に入らない
        self.assertEqual(L.classify(d, next(t for t in d.txns if t["id"] == a))["cat"], "食費")
        self.assertEqual(L.payments(d), {})                                              # 支払の予定には入らない
        c = L.cash_list(d, "2026-11")
        self.assertEqual((c["n"], c["sum"], c["in_sum"], c["out_sum"]), (2, 1700, 1200, 500))
        self.assertEqual([r["id"] for r in c["rows"]], [b, a])                           # 新しい順
        L.update_cash(d, b, include=True)                                                # 加えるに切り替え
        self.assertEqual(L.actual(d, *L.month_range("2026-11")), 1700)
        L.update_cash(d, a, include=False, amount=1300)
        self.assertEqual((L.actual(d, *L.month_range("2026-11")), L.cash_row(d, a)["memo"], L.cash_row(d, a)["cat"]), (500, "野菜", "食費"))
        L.delete_cash(d, a)
        self.assertEqual(L.cash_list(d, "2026-11")["n"], 1)
        with self.assertRaises(ValueError):
            L.add_cash(d, "2026-11-12", "", "食費", 100)

    def test_import_keeps_cash(self):
        d = legacy()
        L.add_cash(d, "2026-10-15", "八百屋", "食費", 800)
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            L.commit_import(d, L.plan_import(d, "rakuten", "copy", f.read(), reader=csv_loader.read_enavi_web))
        self.assertEqual(len([t for t in d.txns if t["card"] == "cash"]), 1)              # カードの取込で現金は消えない


class TestRakutenVisa(unittest.TestCase):
    def test_visa_separate_from_jcb(self):
        d = legacy()
        with open(os.path.join(HERE, "enavi_web_copy_202611_full.txt"), encoding="utf-8") as f:
            jcb = f.read()
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", jcb, reader=csv_loader.read_enavi_web))
        n_jcb = len([t for t in d.txns if t["card"] == "rakuten"])
        visa = "2026年11月27日お支払い分\n\n2026/10/20\nVISA国内利用　スーパーテスト\n本人\n1回払い\n¥ 3,000\n支払金額を変更する\n\n\n\n2026/10/05\nVISA国内利用　カフェテスト\n本人\n1回払い\n¥ 800\n支払金額を変更する\n"
        p = L.plan_import(d, "rakuten_visa", "copy", visa, reader=csv_loader.read_enavi_web)
        self.assertEqual((p["ok"], len(p["add"]), len(p.get("dropped", []))), (True, 2, 0))     # JCBの明細は外れない
        L.commit_import(d, p)
        self.assertEqual(len([t for t in d.txns if t["card"] == "rakuten"]), n_jcb)
        S = L.statement_rows(d, "rakuten_visa", "2026-11")
        self.assertEqual((len(S["one"]), S["total"]), (2, 3800))
        self.assertEqual(L.statement_rows(d, "rakuten", "2026-11")["one_sum"], 145627)        # JCBはそのまま
        self.assertEqual(L.first_pay_ym({"card": "rakuten_visa", "date": "2026-11-03"}), "2026-12")   # 末日締め・翌月払い
        self.assertEqual(L.pay_date("rakuten_visa", "2026-12"), "2026-12-28")
        self.assertEqual(L.CARDS, {"rakuten": "楽天JCB", "rakuten_visa": "楽天VISA", "aeon": "イオン"})

    def test_visa_csv_accepted(self):
        d = legacy()
        p = L.plan_import(d, "rakuten_visa", "enavi202609.csv", csv_loader.read_text(os.path.join(HERE, "enavi202609.csv")))
        self.assertTrue(p["ok"])                                                            # e-NAVIのCSVをVISAの枠に入れられる
        p = L.plan_import(d, "rakuten_visa", "ion.csv", csv_loader.read_text(os.path.join(HERE, "ion.csv")))
        self.assertFalse(p["ok"])                                                           # イオンのCSVは入れられない


class TestInstallmentUsageMonth(unittest.TestCase):
    def test_parts_in_usage_month(self):
        d = legacy()
        L.commit_import(d, L.plan_import(d, "rakuten", "enavi202609.csv", csv_loader.read_text(os.path.join(HERE, "enavi202609.csv"))))
        oct_ = [(t["split"]["n"], t["split"]["k"]) for t in L.month_ledger(d, "2026-10") if t.get("split")]
        nov = [(t["split"]["n"], t["split"]["k"], t["pay_date"]) for t in L.month_ledger(d, "2026-11") if t.get("split")]
        self.assertEqual(sorted(oct_), [(5, 5), (15, 15), (18, 15)])                       # 11/27払いの回は10月
        self.assertEqual(nov, [(18, 16, "2026-12-28")])                                     # 11月は18回払いの16回目だけ（12/27は日曜→28日）
        S = L.statement_rows(d, "rakuten", "2026-11")                                       # 取込タブは支払月のまま
        self.assertEqual(sorted((x["n"], x["k"]) for x in S["inst"]), [(5, 5), (15, 15), (18, 15)])


class TestPayMonthNotBeforeRule(unittest.TestCase):
    def test_page_with_after_close_rows(self):
        d = legacy()
        page = "2026年11月27日お支払い分\n\n2026/11/02\nJCB国内利用　JCB ブ-ランジエリ-・フリアント\n家族\n1回払い\n¥ 757\n支払金額を変更する\n\n\n\n2026/10/23\nJCB国内利用　JCB ブ-ランジエリ-・フリアント\n家族\n1回払い\n¥ 380\n支払金額を変更する\n"
        L.commit_import(d, L.plan_import(d, "rakuten", "copy", page, reader=csv_loader.read_enavi_web))
        fp = {t["date"]: L.first_pay_ym(t) for t in d.txns}
        self.assertEqual((fp["2026-10-23"], fp["2026-11-02"]), ("2026-11", "2026-12"))      # 11月のご利用は12月払い

    def test_fix_existing(self):
        d = legacy()
        d.txns.append({"id": "a", "card": "rakuten", "date": "2026-11-01", "shop": "x", "amount": 1310, "pay": "1回払い", "first_pay": "2026-11"})
        d.txns.append({"id": "b", "card": "rakuten", "date": "2026-09-30", "shop": "y", "amount": 2737, "pay": "1回払い", "first_pay": "2026-11"})   # 遅れて入る分はそのまま
        d.settings["added_categories"].remove("fp_fix_v1")
        d.ensure()
        self.assertEqual([t["first_pay"] for t in d.txns], ["2026-12", "2026-11"])


class TestPrintAi(unittest.TestCase):
    def test_ai_page(self):
        import print_report, ai_analyzer
        d = legacy()
        for c, n in (("rakuten", "R1.csv"), ("aeon", "ion.csv")):
            L.commit_import(d, L.plan_import(d, c, n, csv_loader.read_text(os.path.join(HERE, n))))
        facts = L.ai_facts(d, "2026-09", "2026-11-01")
        rep = ai_analyzer.parse_report(json.dumps({"summary": ["まとめ1"], "trend": "流れ", "categories": [{"name": "食費", "verdict": "bad", "comment": "超過"}],
                                                   "waste": [{"title": "タクシー", "detail": "8回", "amount": 30500}], "good": ["よい"],
                                                   "next_month": [{"action": "減らす", "effect": "約1万円"}]}, ensure_ascii=False))
        L.save_ai_report(d, "2026-09", rep, facts, at="2026-11-01 10:15")
        html = print_report.ai_html("2026-09", d.settings["ai_reports"]["2026-09"], "2026-11-01", "旅行の月", "外食が多い")
        for s in ("クレジットAI分析表", "2026年9月（9/1〜9/30）", "AI分析 2026-11-01 10:15", "▲ 使いすぎ", "¥30,500", "旅行の月", "総括"):
            self.assertIn(s, html)


class TestFlag(unittest.TestCase):
    def test_set_flag(self):
        d = legacy()
        self.assertEqual(d.settings["flags"], [])
        self.assertTrue(L.set_flag(d, "t1", True))
        L.set_flag(d, "t1", True)                                              # 二重には付かない
        self.assertEqual(d.settings["flags"], ["t1"])
        self.assertFalse(L.set_flag(d, "t1", False))
        self.assertEqual(d.settings["flags"], [])


class TestUnitTargets(unittest.TestCase):
    def test_order_and_over(self):
        d = legacy()
        for c, n in (("rakuten", "R1.csv"), ("aeon", "ion.csv")):
            L.commit_import(d, L.plan_import(d, c, n, csv_loader.read_text(os.path.join(HERE, n))))
        rows = L.by_unit_targets(d, L.month_ledger(d, "2026-10"), "2026-10")
        keys = [r["cat"] for r in rows]
        self.assertEqual(keys[:4], ["食費", "消耗品費", "コスメ", "嗜好品費"])                 # 設定タブの区分の順
        cloth = next(r for r in rows if r["cat"] == "衣料")
        self.assertEqual((cloth["sum"], cloth["target"], cloth["over"]), (27770, 13800, 13970))   # 目標を超えた額
        food = rows[0]
        self.assertEqual((food["target"], food["over"]), (73600, 0))


class TestCompare(unittest.TestCase):
    def setUp(self):
        self.d = fresh()

    def test_month(self):
        self.assertEqual(L.month_compare(self.d, "2026-10", ["食費"]), {"prev": 171242, "last_year": None})

    def test_week(self):
        c = L.week_compare(self.d, "2026-10", ["食費"], 2)
        sep2 = L.weeks(self.d, "2026-09", 0, None)[1]
        self.assertEqual(c["prev"], L.actual(self.d, sep2["start"], sep2["end"], ["食費"]))
        self.assertIsNone(c["last_year"])


class TestInstallment(unittest.TestCase):
    def test_aeon_three_times(self):
        d = legacy()
        d.txns.append({"id": "x", "card": "aeon", "date": "2026-09-15", "shop": "TEST",
                       "amount": 30001, "pay": "3回", "user": "本人"})
        got = [(t["pay_date"], t["amount"]) for t in L.ledger(d)]                   # 支払日
        self.assertEqual(got, [("2026-11-02", 10001), ("2026-12-02", 10000), ("2027-01-04", 10000)])   # 1/2は土曜なので月曜
        self.assertEqual([t["date"] for t in L.ledger(d)], ["2026-10-02", "2026-11-02", "2026-12-02"])   # 数える月は支払月の1か月前

    def test_aeon_before_closing(self):
        d = legacy()
        d.txns.append({"id": "y", "card": "aeon", "date": "2026-09-10", "shop": "TEST",
                       "amount": 2000, "pay": "2回", "user": "本人"})
        self.assertEqual([t["pay_date"] for t in L.ledger(d)], ["2026-10-02", "2026-11-02"])


class TestBar(unittest.TestCase):
    def test_colors(self):
        self.assertEqual(L.band_color(20), "#4F5BD5")
        self.assertEqual(L.band_color(120), L.FORBID_COLOR)
        self.assertEqual([L.band_color(x) for x in (100, 100.4, 100.6, 149.4, 149.6, 210)], ["#8B5A2B", "#8B5A2B", "forbid", "forbid", "forbid2", "forbid2"])
        self.assertEqual([L.bar_model(x)["over_level"] for x in (90, 120, 150)], [0, 1, 2])
        m = L.bar_model(115)
        self.assertEqual((len(m["segs"]), m["over"], m["beyond"]), (7, 115, False))


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestInAnalysis(unittest.TestCase):
    """分析に加えるか（カードの明細・現金）"""

    def _data(self):
        d = L.CardData()
        d.txns = [{"id": "t1", "card": "rakuten", "date": "2026-10-05", "shop": "A", "shop_raw": "A", "amount": 1000, "pay": "1回払い"},
                  {"id": "t2", "card": "rakuten", "date": "2026-10-06", "shop": "B", "shop_raw": "B", "amount": 2000, "pay": "1回払い"}]
        return d

    def test_card_toggle(self):
        d = self._data()
        self.assertTrue(L.in_analysis(d, "t2"))
        self.assertFalse(L.set_in_analysis(d, "t2", False))
        self.assertEqual(L.actual(L.analysis_data(d), "2026-10-01", "2026-10-31"), 1000)
        self.assertEqual(L.actual(L.analysis_data(d, True), "2026-10-01", "2026-10-31"), 3000)
        self.assertEqual(len(d.txns), 2)                                    # もとのデータは変えない
        self.assertEqual(L.excluded_count(d, "2026-10"), {"n": 1, "sum": 2000})
        self.assertTrue(L.set_in_analysis(d, "t2", True))
        self.assertIs(L.analysis_data(d), d)

    def test_cash(self):
        d = self._data()
        cid = L.add_cash(d, "2026-10-18", "デンキ", "光熱費", 5000, include=False)
        self.assertFalse(L.in_analysis(d, cid))
        self.assertEqual(L.actual(L.analysis_data(d), "2026-10-01", "2026-10-31"), 3000)
        a = L.analysis_data(d, True)
        self.assertEqual(L.actual(a, "2026-10-01", "2026-10-31"), 8000)
        self.assertEqual(L.classify(a, next(t for t in a.txns if t["id"] == cid))["cat"], "光熱費")
        self.assertTrue(L.set_in_analysis(d, cid, True))
        self.assertEqual(L.actual(L.analysis_data(d), "2026-10-01", "2026-10-31"), 8000)

    def test_delete_clears(self):
        d = self._data()
        L.set_in_analysis(d, "t1", False)
        L.delete_txn(d, "t1")
        self.assertEqual(d.settings["no_analysis"], [])


class TestFoodSplit(unittest.TestCase):
    """食費 → 食品購入費＋外食（合算枠「食費」）"""

    def _d(self):
        d = legacy()
        d.settings["cat_ratio"]["食費"] = 37                                  # 今の設定（食費 37％）
        L.recalc_ratio_targets(d)
        d.settings["cat_targets"] = {"2026-10": {"食費": 90000}}
        d.manual = {"m1": "食費"}
        d.custom_rules = [{"id": "U01", "match": "ヤオコー", "cat": "食費", "ui": True, "added": ""}]
        for c, n in (("rakuten", "R1.csv"), ("aeon", "ion.csv")):
            L.commit_import(d, L.plan_import(d, c, n, csv_loader.read_text(os.path.join(HERE, n))), at="2026-10-10 00:00")
        return d

    def test_split(self):
        d = self._d()
        before = {u["key"]: L.actual(d, *L.month_range("2026-10"), cats=u["cats"]) for u in L.analysis_units(d)}
        L.split_food(d)
        s = d.settings
        self.assertEqual(s["categories"][:2], ["食品購入費", "外食"])
        self.assertEqual((s["cat_ratio"]["食品購入費"], s["cat_ratio"]["外食"]), (32, 5))
        self.assertEqual((s["cat_default"]["食品購入費"], s["cat_default"]["外食"]), (73600, 11500))
        g = L.find_group(d, "食費")
        self.assertTrue(g["sum"])
        self.assertEqual((L.group_default(d, g), L.group_ratio(d, g)), (85100, 37))
        self.assertEqual(L.cat_base(d, "2026-11", "食費"), 85100)
        self.assertEqual(L.cat_base(d, "2026-10", "食費"), 90000)              # 月ごとに入れた目標は食費に残る
        self.assertEqual((L.cat_base(d, "2026-11", "食品購入費"), L.cat_base(d, "2026-11", "外食")), (73600, 11500))
        self.assertEqual((d.manual["m1"], d.custom_rules[0]["cat"]), ("食品購入費", "食品購入費"))
        self.assertEqual(L.classify(d, {"id": None, "shop": L.norm_shop("ライフ シユクガワテン")})["cat"], "食品購入費")
        after = {u["key"]: L.actual(d, *L.month_range("2026-10"), cats=u["cats"]) for u in L.analysis_units(d)}
        self.assertEqual(after["食費"], before["食費"])                       # 分析は今までどおり食費で合算
        self.assertEqual(L.target_check(d)["ratio_sum"], L.target_check(legacy())["ratio_sum"] + 5)   # 37−32 の分
        y = L.year_summary(d, "2026", "2026-10-11")
        self.assertEqual([(r["type"], r["key"]) for r in y["table_rows"]][:3],
                         [("group", "食費"), ("member", "食品購入費"), ("member", "外食")])
        self.assertIn("食費", L.past_compare(d, "2026", today="2026-10-11")["cat_order"])
        self.assertFalse(L.split_food(d))                                   # 2回目は何もしない

    def test_eating_out_rule_and_ratio(self):
        d = self._d()
        L.split_food(d)
        t = next(x for x in d.txns if L.classify(d, x)["cat"] == "食品購入費")
        a = L.food_amount(d, [t])
        L.set_manual(d, t["id"], "外食") if hasattr(L, "set_manual") else d.manual.__setitem__(t["id"], "外食")
        self.assertEqual(L.classify(d, t)["cat"], "外食")
        self.assertEqual(L.food_amount(d, [t]), a)                          # カレンダーの食費は外食も入れる
        ok, _ = L.update_settings(d, "2026-11", "targets", {"ratios": {"食品購入費": "30", "外食": "7", "食費": "99"}})
        self.assertTrue(ok)
        g = L.find_group(d, "食費")
        self.assertEqual((L.group_ratio(d, g), L.group_default(d, g)), (37, 85100))   # 合算枠は区分の合計（食費の99は使わない）

    def test_new_data(self):
        s = L.CardData().ensure().settings
        self.assertEqual(s["categories"][:2], ["食品購入費", "外食"])
        self.assertEqual(L.find_group(L.CardData().ensure(), "食費")["members"], ["食品購入費", "外食"])
