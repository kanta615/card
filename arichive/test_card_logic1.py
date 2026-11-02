# -*- coding: utf-8 -*-
# =============================================
# tests/test_card_logic.py
# 更新日: 2026-10-10
# 変更履歴:
#   2026-10-10 v0.1 新規作成。仕様書 v0.3「12. テストの基準値」を R1.csv・ion.csv で確かめる。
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
        expect = {"食費": (64, 194100), "日用品": (33, 45078), "交通費": (8, 30500), "衣料": (1, 27770),
                  "交際費": (2, 19464), "サブスク": (5, 12516), "事業経費": (1, 11484), "嗜好品": (5, 11120),
                  "車両費": (2, 7130), "通信費": (2, 5373), "生活費": (3, 5171), "医療": (2, 1740)}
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
        self.assertTrue(L.rename_category(self.d, "嗜好品", "嗜好"))
        got = {g["cat"]: g["sum"] for g in L.by_category(self.d, self.d.txns)}
        self.assertEqual(got["嗜好"], 11120)
        self.assertIn("嗜好", L.analysis_cats(self.d))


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
