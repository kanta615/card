# -*- coding: utf-8 -*-
"""
Card Management.py
======================================
更新日: 2026-11-22
楽天カード・イオンカード 使用管理ツール
起動: python "Card Management.py"   （ファイル名に空白があるため引用符で囲む）

必要パッケージ:
  pip install PyQt6 PyQt6-WebEngine psycopg2-binary

データ: PostgreSQL のDB「card_management」（接続設定は card_db_config.py）

■ 変更履歴
○ 2026-11-22 v1.5 2つ目を起動しようとしたら、起動せずに今の窓を前に出す（2つの窓がそれぞれ古いデータを持ち、片方の変更が
  もう片方に出ない・あとから保存した方で消える、を防ぐ）。
○ 2026-11-20 v1.4 アプリを起動したら、裏側でDBのバックアップを動かす（db_backup.run_on_startup：今日まだなら2分待ってから。1日1回）。
○ 2026-11-04 v1.3 起動したときの横幅を 1200 に。
○ 2026-11-04 v1.2 起動したときの横幅を 1100 → 1140 に（左右の灰色の余白を、今の2倍くらいに）。
○ 2026-11-03 v1.1 起動したときの窓の大きさ：横幅 1100・高さ 900（Windows の表示の拡大を入れる前の大きさ）を基本にし、画面が小さいときは
  画面の80％（高さは90％）まで。config.env の WINDOW_WIDTH・WINDOW_HEIGHT で数値で固定できる。画面の中央に出す。
○ 2026-11-01 v1.0 起動したときの窓の横幅を10％短くした（1280 → 1152px。高さはそのまま）。
○ 2026-10-31 v0.9 PDF の余白を Qt の側で付ける（上下11mm・左右12mm）。ページ側の @page の余白が使われず、紙の端まで広がっていたため。
○ 2026-10-31 v0.8 印刷タブの「PDF作成」のため、HTML を A4縦の PDF にする make_pdf() を追加（Qt の printToPdf。できたら開く）。
○ 2026-10-15 v0.7 スキャンの画像の切り方を変更。中央の幅1500pxだけを切り出すと、横に広い画面やブラウザが中央に
  無いときに「利用者・支払方法・利用金額」の列が切れていたため、横は切らずに、左右の何も無い余白だけを自動で削る。
○ 2026-10-15 v0.6 パスワード違いのとき、日本語のエラー（パスワード認証に失敗）でもすぐ知らせるようにした（60秒待たない）。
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

from PyQt6.QtCore import QBuffer, QIODevice, QMarginsF, QObject, Qt, QUrl, pyqtSlot
from PyQt6.QtGui import QColor, QGuiApplication, QPageLayout, QPageSize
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


DEFAULT_WIN_W, DEFAULT_WIN_H = 1200, 900     # 起動したときの大きさ（明細の表は幅1080。左右に灰色の余白が出る）


def window_size():
    """起動したときの窓の大きさ。config.env に WINDOW_WIDTH・WINDOW_HEIGHT があればそれ。無ければ 1100×900 を、画面の80％・90％までに抑える。"""
    try:
        from card_db_config import read_config_env
        e = read_config_env()
    except Exception:
        e = {}
    scr = QGuiApplication.primaryScreen().availableGeometry()
    try:
        w = int(e.get("WINDOW_WIDTH") or 0) or min(DEFAULT_WIN_W, int(scr.width() * 0.8))
        h = int(e.get("WINDOW_HEIGHT") or 0) or min(DEFAULT_WIN_H, int(scr.height() * 0.9))
    except ValueError:
        w, h = min(DEFAULT_WIN_W, int(scr.width() * 0.8)), min(DEFAULT_WIN_H, int(scr.height() * 0.9))
    return max(600, min(w, scr.width())), max(400, min(h, scr.height()))


class MainWindow(QMainWindow):
    def _center(self):
        """窓を画面の中央に出す。"""
        scr = QGuiApplication.primaryScreen().availableGeometry()
        g = self.frameGeometry()
        g.moveCenter(scr.center())
        self.move(g.topLeft())

    def __init__(self, app):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(*window_size())            # 起動したときの大きさ（config.env の WINDOW_WIDTH・WINDOW_HEIGHT で固定できる）
        self._center()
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


TILE_H, OVERLAP, MAX_TILES = 1100, 150, 8
DB_WAIT_TRIES, DB_WAIT_SEC = 12, 5                # DBの準備を 5秒×12回＝最大60秒 待つ


def _png(img):
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def _content_box(img, skip_top=110):
    """左右の「何も無い余白」（同じ色が縦に続く列）を見つけ、明細などが写っている横の範囲を返す。
       上の skip_top px（ブラウザのタブやアドレス欄）は判定に使わない。"""
    w, h = img.width(), img.height()
    if w < 400 or h < skip_top + 100:
        return 0, w
    ys = range(skip_top, h, 12)

    def busy(x):
        vals = [QColor(img.pixel(x, y)).lightness() for y in ys]
        return max(vals) - min(vals) > 18
    step = 4
    left = next((x for x in range(0, w, step) if busy(x)), 0)
    right = next((x for x in range(w - 1, 0, -step) if busy(x)), w - 1)
    left, right = max(0, left - 24), min(w, right + 24)          # 少し余裕を残す
    return (left, right - left) if right - left > 300 else (0, w)


def _tiles(img):
    """画面の画像を、左右の余白を削ったうえで、高さ TILE_H ごと（少し重ねて）に切り分ける。
       横は切らない（金額などの列を切り落とさないため）。"""
    h = img.height()
    x0, cw = _content_box(img)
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


_pdf_pages = []                                    # 作成中の PDF のページ（作り終わるまで消えないように持っておく）


def make_pdf(html, path):
    """HTML を A4縦の PDF にして保存し、できたら開く（余白はここで付ける）。すぐに戻る。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    page = QWebEnginePage()
    _pdf_pages.append(page)
    layout = QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                         QMarginsF(12, 11, 12, 11), QPageLayout.Unit.Millimeter)       # 左・上・右・下の余白

    def loaded(ok):
        if ok:
            page.printToPdf(path, layout)
        else:
            print("[PDF] ページを作れませんでした")
            _pdf_pages.remove(page)

    def finished(p, ok):
        print("[PDF] %s %s" % ("作成しました" if ok else "作成に失敗しました", p))
        if ok:
            try:
                os.startfile(p)                            # 既定のアプリ（PDFビューア）で開く
            except Exception as e:
                print("[PDF] 開けませんでした: %s" % e)
        if page in _pdf_pages:
            _pdf_pages.remove(page)
    page.loadFinished.connect(loaded)
    page.pdfPrintingFinished.connect(finished)
    page.setHtml(html, QUrl.fromLocalFile(os.path.dirname(os.path.abspath(__file__)) + os.sep))
    return True


def start_backup():
    """アプリの起動をきっかけに、DBのバックアップを裏側で動かす（画面は止めない）。"""
    import threading

    def work():
        try:
            import db_backup
            db_backup.run_on_startup()
        except Exception as e:
            print("[バックアップ] 起動時のバックアップでエラー: %s" % e)
    threading.Thread(target=work, daemon=True).start()


SINGLE_KEY = "CardManagement_single_instance"


def already_running():
    """すでに Card Management が動いていれば、その窓を前に出すよう頼んで True を返す。"""
    from PyQt6.QtNetwork import QLocalSocket
    s = QLocalSocket()
    s.connectToServer(SINGLE_KEY)
    if s.waitForConnected(500):
        s.write(b"show")
        s.flush()
        s.waitForBytesWritten(500)
        s.disconnectFromServer()
        return True
    return False


def listen_single(win):
    """2つ目の起動から「前に出して」を受け取る。"""
    from PyQt6.QtNetwork import QLocalServer
    QLocalServer.removeServer(SINGLE_KEY)                 # 前に落ちたときの残りを片付ける
    srv = QLocalServer(win)

    def on_new():
        c = srv.nextPendingConnection()
        if c:
            c.readAll()
            c.close()
        win.setWindowState((win.windowState() & ~Qt.WindowState.WindowMinimized) | Qt.WindowState.WindowActive)
        win.show()
        win.raise_()
        win.activateWindow()
    srv.newConnection.connect(on_new)
    srv.listen(SINGLE_KEY)
    return srv


def main():
    print("[%s] 起動します ..." % APP_TITLE)
    qapp = QApplication(sys.argv)
    if already_running():                                  # 2つ目は起動しない（今の窓を前に出す）
        print("[%s] すでに起動しています。今の窓を前に出しました。" % APP_TITLE)
        return 0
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
            if any(w in msg for w in ("password", "パスワード", "認証", "does not exist", "存在しません", "card_db_config")):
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
    app.pdf = make_pdf                                           # 印刷タブの「PDF作成」
    win._single = listen_single(win)                             # 2つ目の起動を受け付けない
    start_backup()                                               # 起動したら、裏側でバックアップ（今日まだなら）
    win.show()
    return qapp.exec()


if __name__ == "__main__":
    sys.exit(main())
