# -*- coding: utf-8 -*-
"""
Card Management.py
======================================
更新日: 2026-10-15
楽天カード・イオンカード 使用管理ツール
起動: python "Card Management.py"   （ファイル名に空白があるため引用符で囲む）

必要パッケージ:
  pip install PyQt6 PyQt6-WebEngine psycopg2-binary

データ: PostgreSQL のDB「card_management」（接続設定は card_db_config.py）

■ 変更履歴
○ 2026-10-15 v0.5 自動起動（setup_autostart.bat）向けに、起動時に PostgreSQL の準備を最大60秒待つようにした。
  設定は config.env から読む（エラー表示の案内も config.env に変更）。
○ 2026-10-15 v0.4 取込タブの「スキャン」のため、画面を撮る capture_screens() を追加。アプリの窓を一瞬しまって
  後ろのブラウザを含む画面全体を撮り、文字が小さくならないよう中央の幅1500px・高さ1400pxごとに切り分けて渡す。
○ 2026-10-11 v0.3 取込タブの「コピペ」のため、クリップボードの文字を card_view に渡すようにした。
○ 2026-10-11 v0.2 Windows のダークモードでも画面を明るいシルバー系で表示するよう、アプリの配色をライトに固定。
  画面（JS）で起きたエラーやメッセージを、この黒い画面に「[画面]」として出すようにした（原因を追いやすくするため）。
○ 2026-10-11 v0.1 新規作成。monitor14.py と同じ作り（QMainWindow ＋ QWebEngineView ＋ QWebChannel）。
  画面は card_ui.html（プレビュー v1.0 の8タブ・配色・レイアウト）。JS からの依頼は
  Bridge.api() → card_view.CardApp が受け、計算・判定はすべて card_logic.py が行う。
  自動更新は monitor14 と同じく JS 側の setInterval(30秒) に一本化（Python 側の QTimer は使わない）。
"""
import os
import sys
import time

from PyQt6.QtCore import QBuffer, QIODevice, QObject, Qt, QUrl, pyqtSlot
from PyQt6.QtGui import QGuiApplication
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


TILE_W, TILE_H, OVERLAP, MAX_TILES = 1500, 1400, 150, 8
DB_WAIT_TRIES, DB_WAIT_SEC = 12, 5                # DBの準備を 5秒×12回＝最大60秒 待つ


def _png(img):
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def _tiles(img):
    """画面の画像を、中央の幅 TILE_W・高さ TILE_H ごと（少し重ねて）に切り分ける。
       Claude API は大きな画像を縮めてから読むので、そのまま送ると小さな文字が読みにくくなるため。"""
    w, h = img.width(), img.height()
    x0, cw = (0, w) if w <= TILE_W else ((w - TILE_W) // 2, TILE_W)
    out, y = [], 0
    while True:
        ch = min(TILE_H, h - y)
        out.append(_png(img.copy(x0, y, cw, ch)))
        if y + ch >= h:
            break
        y += TILE_H - OVERLAP
    return out


def capture_screens(win):
    """アプリの窓を一瞬しまい、すべての画面を撮って、切り分けた PNG のリストを返す。"""
    was_max = win.isMaximized()
    win.showMinimized()
    end = time.time() + 0.9                       # 窓が消えて、後ろのブラウザが描き直されるのを待つ
    while time.time() < end:
        QApplication.processEvents()
        time.sleep(0.03)
    shots = []
    try:
        for scr in QGuiApplication.screens():
            shots.extend(_tiles(scr.grabWindow(0).toImage()))
    finally:
        win.showMaximized() if was_max else win.showNormal()
        win.raise_()
        win.activateWindow()
    return shots[:MAX_TILES]


def main():
    print("[%s] 起動します ..." % APP_TITLE)
    qapp = QApplication(sys.argv)
    try:        # Windows のダークモードでもライト表示にする（Qt 6.8 以降）
        qapp.styleHints().setColorScheme(Qt.ColorScheme.Light)
    except Exception:
        pass
    app, err = None, None
    for i in range(DB_WAIT_TRIES):                 # パソコン起動直後は PostgreSQL が準備中のことがあるので待つ
        try:
            app = card_view.CardApp()
            break
        except Exception as e:
            err = e
            msg = str(e)
            if "password" in msg or "does not exist" in msg or "card_db_config" in msg:
                break                                 # パスワード違い・DB未作成は待っても直らないので、すぐ知らせる
            print("[%s] DBにまだつながりません（%d/%d）: %s" % (APP_TITLE, i + 1, DB_WAIT_TRIES, msg.strip()))
            time.sleep(DB_WAIT_SEC)
    if app is None:
        e = err
        QMessageBox.critical(None, APP_TITLE,
                             "DB「card_management」につながりませんでした。\n\n%s\n\n"
                             "・PostgreSQL のサービスが「実行中」か（services.msc）\n"
                             "・config.env の DB_PASSWORD が正しいか\n"
                             "・初回は python setup_db.py を実行したか\n"
                             "を確かめてください。" % e)
        return 1
    print("[%s] DB読込: 明細 %d件" % (APP_TITLE, len(app.data.txns)))
    app.clipboard = lambda: QApplication.clipboard().text()      # 「コピペ」ボタンで読むクリップボード
    win = MainWindow(app)
    app.capture = lambda: capture_screens(win)                   # 「スキャン」ボタンで画面を撮る
    win.show()
    return qapp.exec()


if __name__ == "__main__":
    sys.exit(main())
