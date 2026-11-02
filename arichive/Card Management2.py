# -*- coding: utf-8 -*-
"""
Card Management.py
======================================
更新日: 2026-10-11
楽天カード・イオンカード 使用管理ツール
起動: python "Card Management.py"   （ファイル名に空白があるため引用符で囲む）

必要パッケージ:
  pip install PyQt6 PyQt6-WebEngine psycopg2-binary

データ: PostgreSQL のDB「card_management」（接続設定は card_db_config.py）

■ 変更履歴
○ 2026-10-11 v0.2 Windows のダークモードでも画面を明るいシルバー系で表示するよう、アプリの配色をライトに固定。
  画面（JS）で起きたエラーやメッセージを、この黒い画面に「[画面]」として出すようにした（原因を追いやすくするため）。
○ 2026-10-11 v0.1 新規作成。monitor14.py と同じ作り（QMainWindow ＋ QWebEngineView ＋ QWebChannel）。
  画面は card_ui.html（プレビュー v1.0 の8タブ・配色・レイアウト）。JS からの依頼は
  Bridge.api() → card_view.CardApp が受け、計算・判定はすべて card_logic.py が行う。
  自動更新は monitor14 と同じく JS 側の setInterval(30秒) に一本化（Python 側の QTimer は使わない）。
"""
import os
import sys

from PyQt6.QtCore import QObject, Qt, QUrl, pyqtSlot
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)

import card_view   # noqa: E402

APP_TITLE = "Card Management"


class Bridge(QObject):
    """JS から呼ばれる窓口。中身は card_view.CardApp にそのまま渡す（ここでは何も判定しない）。"""

    def __init__(self, app):
        super().__init__()
        self.app = app

    @pyqtSlot(str, result=str)
    def api(self, request_json):
        return self.app.api(request_json)


class Page(QWebEnginePage):
    """画面（JS）のメッセージやエラーを黒い画面に出す。"""

    def javaScriptConsoleMessage(self, level, message, line, source):
        print("[画面] %s (行 %s)" % (message, line))


class MainWindow(QMainWindow):
    def __init__(self, app):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1280, 900)
        self.view = QWebEngineView()
        self.view.setPage(Page(self.view))
        self.bridge = Bridge(app)
        self.channel = QWebChannel()
        self.channel.registerObject("bridge", self.bridge)
        self.view.page().setWebChannel(self.channel)
        with open(os.path.join(HERE, "card_ui.html"), encoding="utf-8") as f:
            html = f.read()
        self.view.setHtml(html, QUrl("qrc:/"))
        self.setCentralWidget(self.view)


def main():
    print("[%s] 起動します ..." % APP_TITLE)
    qapp = QApplication(sys.argv)
    try:        # Windows のダークモードでもライト表示にする（Qt 6.8 以降）
        qapp.styleHints().setColorScheme(Qt.ColorScheme.Light)
    except Exception:
        pass
    try:
        app = card_view.CardApp()
    except Exception as e:
        QMessageBox.critical(None, APP_TITLE,
                             "DB「card_management」につながりませんでした。\n\n%s\n\n"
                             "・PostgreSQL のサービスが「実行中」か（services.msc）\n"
                             "・card_db_config.py のパスワードが正しいか\n"
                             "・初回は python setup_db.py を実行したか\n"
                             "を確かめてください。" % e)
        return 1
    print("[%s] DB読込: 明細 %d件" % (APP_TITLE, len(app.data.txns)))
    win = MainWindow(app)
    win.show()
    return qapp.exec()


if __name__ == "__main__":
    sys.exit(main())
