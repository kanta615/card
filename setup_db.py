# -*- coding: utf-8 -*-
# =============================================
# setup_db.py
# 更新日: 2026-10-10
# 変更履歴:
#   2026-10-10 v0.1 新規作成。DB「card_management」とテーブルを作る初回用のスクリプト。
# =============================================
"""使い方（D:\\card_management で）
  python setup_db.py           … DB とテーブルを作り、各テーブルの件数を表示する（何度実行しても安全）
  python setup_db.py --sample  … さらに tests の R1.csv・ion.csv を取り込む（置き換え方式なので2回目以降も件数は増えない）
"""
import os
import sys

import card_logic
import csv_loader
import storage

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    print("[1/3] DB card_management を確認しています ...")
    made = storage.create_database()
    print("      新しく作りました。" if made else "      すでにあります。")
    print("[2/3] テーブルを確認しています ...")
    storage.ensure_tables()
    if "--sample" in sys.argv:
        print("[3/3] R1.csv・ion.csv を取り込んでいます ...")
        data = storage.load()
        for card, name in (("rakuten", "R1.csv"), ("aeon", "ion.csv")):
            text = csv_loader.read_text(os.path.join(HERE, "tests", name))
            plan = card_logic.plan_import(data, card, name, text)
            if not plan["ok"]:
                print("      %s: %s" % (name, plan["message"]))
                continue
            card_logic.commit_import(data, plan)
            print("      %s: 登録 %d件（置き換えで外した %d件）" % (name, len(plan["add"]), len(plan["remove"])))
        storage.save(data)
        print("      合計 %d件・¥{:,}".format(sum(t["amount"] for t in data.txns)) % len(data.txns))
    else:
        print("[3/3] 取込は行いません（--sample を付けると R1.csv・ion.csv を取り込みます）")
    print("")
    for t, n in storage.counts().items():
        print("  %-16s %6d 件" % (t, n))
    print("\n完了しました。")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("\nエラー: %s" % e)
        print("card_db_config.py の host・port・user・password が FX側の db_config.py と同じか確かめてください。")
        sys.exit(1)
