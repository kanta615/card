# -*- coding: utf-8 -*-
# =============================================
# tests/test_storage.py
# 更新日: 2026-10-11
# 変更履歴:
#   2026-10-11 v0.2 明細ごとの請求額（bill）と支払月（first_pay）の保存・読出しを追加。
#   2026-10-10 v0.1 新規作成。保存→読出しで中身が変わらないことを確かめる。
#                   本番の card_management には触れず、テスト専用DB「card_management_test」を使う。
# =============================================
"""DBにつなげない場合（card_db_config.py が未設定など）は、このテストは自動で「skipped」になる。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import card_logic as L   # noqa: E402
import csv_loader        # noqa: E402

try:
    import storage
    from card_db_config import CARD_DB_CONFIG
    TEST_CFG = dict(CARD_DB_CONFIG, dbname="card_management_test")
    if os.environ.get("CARD_TEST_PASSWORD"):
        TEST_CFG["password"] = os.environ["CARD_TEST_PASSWORD"]
    storage.create_database(TEST_CFG)
    storage.ensure_tables(TEST_CFG)
    DB_OK, WHY = True, ""
except Exception as e:      # psycopg2 が無い・パスワード未設定・PostgreSQL停止など
    DB_OK, WHY = False, "DBにつなげないため省略: %s" % e

TODAY = "2026-10-10"


def sample():
    d = L.CardData().ensure()
    for card, name in (("rakuten", "R1.csv"), ("aeon", "ion.csv")):
        p = L.plan_import(d, card, name, csv_loader.read_text(os.path.join(HERE, name)))
        L.commit_import(d, p, at="2026-10-10 00:00")
    return d


@unittest.skipUnless(DB_OK, WHY)
class TestStorage(unittest.TestCase):
    def test_roundtrip(self):
        d = sample()
        cre = next(t for t in d.txns if t["shop"] == "クリーマ")
        d.memos[cre["id"]] = "ワンピース"
        amz = next(t for t in d.txns if t["shop"].startswith("アマゾン"))
        L.set_manual(d, amz["id"], "衣料")
        L.add_rule(d, "ジーユー", "衣料")
        d.settings["cat_default"]["食費"] = 160000
        storage.save(d, TEST_CFG)

        e = storage.load(TEST_CFG)
        self.assertEqual((len(e.txns), sum(t["amount"] for t in e.txns)), (128, 371446))
        self.assertEqual(e.memos, {cre["id"]: "ワンピース"})
        self.assertEqual(e.manual, {amz["id"]: "衣料"})
        self.assertEqual([r["id"] for r in e.custom_rules], ["R38"])
        self.assertEqual(e.settings["cat_default"]["食費"], 160000)
        self.assertEqual(e.seq, d.seq)
        self.assertEqual(len(e.log), 2)
        # 読み出したデータでも、ロジックの結果がまったく同じになること
        self.assertEqual(L.by_category(e, e.txns), L.by_category(d, d.txns))
        self.assertEqual(L.month_summary(e, "2026-10", TODAY)["actual"], 64880)

    def test_bill_roundtrip(self):
        d = sample()
        L.commit_import(d, L.plan_import(d, "rakuten", "enavi202609.csv", csv_loader.read_text(os.path.join(HERE, "enavi202609.csv"))))
        storage.save(d, TEST_CFG)
        e = storage.load(TEST_CFG)
        self.assertEqual(L.payments(e)["2026-10-27"]["by_card"]["rakuten"], 361016)
        self.assertEqual(L.month_pay(e, "2026-10")["src"]["rakuten"], "csv")

    def test_save_memo(self):
        d = sample()
        storage.save(d, TEST_CFG)
        tid = d.txns[0]["id"]
        storage.save_memo(tid, "テスト", TEST_CFG)
        self.assertEqual(storage.load(TEST_CFG).memos, {tid: "テスト"})
        storage.save_memo(tid, "", TEST_CFG)
        self.assertEqual(storage.load(TEST_CFG).memos, {})

    def test_reimport_after_load(self):
        d = sample()
        storage.save(d, TEST_CFG)
        e = storage.load(TEST_CFG)
        p = L.plan_import(e, "rakuten", "R1.csv", csv_loader.read_text(os.path.join(HERE, "R1.csv")))
        L.commit_import(e, p)
        storage.save(e, TEST_CFG)
        f = storage.load(TEST_CFG)
        self.assertEqual((len(f.txns), sum(t["amount"] for t in f.txns)), (128, 371446))
        self.assertEqual(len({t["id"] for t in f.txns}), 128)     # IDが重ならない


if __name__ == "__main__":
    unittest.main(verbosity=2)
