# -*- coding: utf-8 -*-
# =============================================
# tests/test_card_logic.py
# 更新日: 2026-10-10
# 変更履歴:
#   2026-10-10 v0.1 新規作成。仕様書 v0.3「12. テストの基準値」を R1.csv・ion.csv で確かめる。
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


def fresh():
    d = L.CardData().ensure()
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
        d = L.CardData().ensure()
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
                  "車両費": (2, 7130), "通信費": (2, 5373), "生活費": (3, 5171), "医療費": (2, 1740)}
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
        self.assertEqual((m["actual"], m["carry"], m["target"]), (64880, -869, 299131))
        self.assertEqual(L.js_round(m["pct"]), 22)
        self.assertEqual(m["cur"]["no"], 2)

    def test_october_week2_food(self):
        w = L.week_block(self.d, "2026-10", TODAY, ["食費"], L.default_week(self.d, "2026-10", TODAY))
        self.assertEqual(w["no"], 2)
        self.assertEqual((w["base"], w["carry"], w["target"]), (38107, 15049, 53156))
        self.assertEqual((w["actual"], w["remain"]), (16132, 37024))

    def test_october_food_month(self):
        b = L.month_block(self.d, "2026-10", TODAY, ["食費"])
        self.assertEqual((b["carry"], b["target"], b["actual"]), (-1242, 168758, 22858))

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
        self.assertEqual((again["rule"]["id"], len(self.d.custom_rules)), ("R38", 1))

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
        self.assertEqual((m["sum"], m["n"], m["by_card"]), (64880, 17, {"rakuten": 52169, "aeon": 12711}))


class TestCategoriesAdded(unittest.TestCase):
    def test_new_data(self):
        cats = L.CardData().ensure().settings["categories"]
        self.assertEqual(cats, ["食費", "ドラッグストア", "Amazon", "嗜好品", "日用品", "生活費", "事業経費", "交通費",
                                "車両費", "医療費", "通信費", "保険", "サブスク", "衣料", "交際費"])

    def test_old_data_once(self):
        d = L.CardData()
        d.settings = {"categories": ["食費", "日用品", "交通費", "医療", "衣料"], "cat_default": {"医療": 5000}}   # 追加前の保存データ
        d.manual = {"t1": "医療"}
        d.ensure()
        self.assertEqual(d.settings["categories"], ["食費", "ドラッグストア", "Amazon", "日用品", "交通費", "医療費", "保険", "衣料"])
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
        self.assertEqual(b["prev"]["amount"], 343613 - 795 + 9764)                # 9月の利用 − 返金 ＋ 分割の今月分

    def test_rules_for_new_rows(self):
        L.commit_import(self.d, L.plan_import(self.d, "rakuten", "enavi202609.csv", self.text))
        cat = lambda s: next(L.classify(self.d, t)["cat"] for t in self.d.txns if t["shop"].startswith(s))
        self.assertEqual([cat("エネクス"), cat("オリツクス"), cat("チューリッヒ"), cat("オプテージ")], ["生活費", "保険", "保険", "通信費"])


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
        self.assertEqual((len(one), len(e), sum(x["amount"] for x in one)), (115, 0, 352047))
        self.assertEqual((n["installments"], n["statement"]["pay_ym"]), (3, "2026-10"))
        self.assertEqual([(a["date"], a["amount"]) for a in n["adjusted"]], [("2026-09-05", 795)])   # 金額調整あり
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
        self.assertEqual(L.CardData().ensure().settings["analysis_cats"], ["食費", "Amazon", "ドラッグストア", "日用品", "生活費"])
        d = L.CardData()
        d.settings = {"categories": list(L.CATEGORIES), "analysis_cats": ["食費", "日用品", "嗜好品", "生活費"]}   # 変更前の保存データ
        d.ensure()
        self.assertEqual(d.settings["analysis_cats"], ["食費", "Amazon", "ドラッグストア", "日用品", "生活費"])
        d.settings["analysis_cats"] = ["食費"]                                      # あとで設定で変えたら戻さない
        d.ensure()
        self.assertEqual(d.settings["analysis_cats"], ["食費"])

    def test_use_days(self):
        d = fresh()
        a, b = L.month_range("2026-10")
        self.assertEqual(L.use_days(d, a, b, ["食費"]), 5)            # 10/2・10/3・10/5・10/6・10/8
        self.assertEqual(L.use_days(d, a, b, ["Amazon"]), 1)          # 10/3 に4件でも1日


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
        d = L.CardData().ensure()
        d.txns.append({"id": "x", "card": "aeon", "date": "2026-09-15", "shop": "TEST",
                       "amount": 30001, "pay": "3回", "user": "本人"})
        got = [(t["date"], t["amount"]) for t in L.ledger(d)]
        self.assertEqual(got, [("2026-11-02", 10001), ("2026-12-02", 10000), ("2027-01-02", 10000)])

    def test_aeon_before_closing(self):
        d = L.CardData().ensure()
        d.txns.append({"id": "y", "card": "aeon", "date": "2026-09-10", "shop": "TEST",
                       "amount": 2000, "pay": "2回", "user": "本人"})
        self.assertEqual([t["date"] for t in L.ledger(d)], ["2026-10-02", "2026-11-02"])


class TestBar(unittest.TestCase):
    def test_colors(self):
        self.assertEqual(L.band_color(20), "#4F5BD5")
        self.assertEqual(L.band_color(120), L.FORBID_COLOR)
        m = L.bar_model(115)
        self.assertEqual((len(m["segs"]), m["over"], m["beyond"]), (7, 115, False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
