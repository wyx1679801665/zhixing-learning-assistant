"""User-local browser service manager; no embedded web engine."""
import json
import os
import secrets
import socket
import sys
import webbrowser
from pathlib import Path
from PySide6.QtCore import QLockFile, QProcess, QProcessEnvironment, QStandardPaths, QTimer
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PySide6.QtCore import QUrl
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QStyle, QMessageBox


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('ZhixingAI' if (Path(__file__).resolve().parents[1]/'scripts/ZhixingAI.marker').exists() else 'Zhixing')
    app.setOrganizationName('Zhixing')
    app.setQuitOnLastWindowClosed(False)
    root = Path(__file__).resolve().parents[1]
    data = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    data.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0,str(root/'scripts'))
    state = data / 'browser-service.json'
    lock = QLockFile(str(data / 'desktop.lock'))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        try:
            address = json.loads(state.read_text())['address']
            from urllib.parse import urlsplit
            parsed = urlsplit(address)
            if parsed.scheme != 'http' or parsed.hostname != '127.0.0.1':
                raise ValueError()
            webbrowser.open(address)
        except Exception:
            QMessageBox.information(None, '知行', '服务正在启动，或另一个知行实例已运行。请稍后重试。')
        return 0
    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.warning(None, '知行', '系统托盘不可用，无法安全管理服务。')
        return 1
    lan = '--lan' in sys.argv
    if lan and QMessageBox.question(None,'知行局域网模式',
            '将通过所有网卡提供 HTTP 服务，仅适用于受信任的专用网络。确认已限制防火墙且不在公网开放？',
            QMessageBox.Yes | QMessageBox.No,QMessageBox.No) != QMessageBox.Yes:
        lan = False
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    if lan:
        with socket.socket() as available:
            try:available.bind(('0.0.0.0',8001))
            except OSError:
                QMessageBox.warning(None,'无法开启局域网','端口 8001 已被占用，请关闭旧服务或改用单机启动。')
                return 1
        port=8001
    address = f'http://127.0.0.1:{port}/'
    token = secrets.token_urlsafe(32)
    if lan:
        from ipaddress import ip_address
        urls = [f'http://{ip}:{port}/' for ip in socket.gethostbyname_ex(socket.gethostname())[2]
                if ip_address(ip).is_private and not ip_address(ip).is_loopback]
        if not urls:
            QMessageBox.information(None,'未连接专用网络','请检查 Wi-Fi 或网线，也可以用单机方式启动。')
            return 1
    process = QProcess(app)
    env = QProcessEnvironment.systemEnvironment()
    env.insert('ZHIXING_DATA', str(data / 'data'))
    env.insert('ZHIXING_MODEL_DIR', str(data/'models'))
    env.insert('ZHIXING_DESKTOP_SETUP_TOKEN', token)
    env.insert('PYTHONUTF8', '1')
    process.setProcessEnvironment(env)
    process.setWorkingDirectory(str(root))
    process.setStandardOutputFile(str(data / 'service.log'))
    process.setStandardErrorFile(str(data / 'service-error.log'))
    tray = QSystemTrayIcon(app.style().standardIcon(QStyle.SP_ComputerIcon), app)
    tray.setToolTip('知行：正在启动')
    menu = QMenu()
    open_action = QAction('打开知行', menu)
    open_action.setEnabled(False)
    open_action.triggered.connect(lambda: webbrowser.open(address + 'desktop-setup#' + token))
    menu.addAction(open_action)
    if lan:
        from lan_panel import show as show_lan
        menu.addAction('局域网网址与二维码').triggered.connect(lambda:show_lan(urls))
    menu.addAction('系统维护与备份').triggered.connect(lambda:webbrowser.open(address+'#deployment'))
    menu.addAction('AI 服务配置').triggered.connect(lambda:webbrowser.open(address+'#settings'))
    logs = menu.addAction('打开日志目录')
    logs.triggered.connect(lambda: os.startfile(str(data)))
    stop = menu.addAction('停止服务并退出')
    def confirm_stop():
        if QMessageBox.question(None, '停止知行', '请先保存答案和学习记录。确认停止服务？',
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            app.quit()
    stop.triggered.connect(confirm_stop)
    tray.setContextMenu(menu)
    tray.show()
    manager = QNetworkAccessManager(app)
    timer = QTimer(app)
    attempts = 0
    pending = False
    def failed():
        timer.stop()
        tray.setToolTip('知行：启动失败，请查看日志')
        tray.showMessage('知行启动失败', '请从托盘菜单打开日志目录。')
    def check():
        nonlocal attempts, pending
        if pending:
            return
        attempts += 1
        if attempts > 120 or process.state() == QProcess.NotRunning:
            failed()
            return
        pending = True
        request = QNetworkRequest(QUrl(address + 'api/v1/health'))
        request.setTransferTimeout(2000)
        reply = manager.get(request)
        def finished():
            nonlocal pending
            pending = False
            if reply.attribute(QNetworkRequest.HttpStatusCodeAttribute) == 200:
                timer.stop()
                state.write_text(json.dumps({'address': address}), encoding='utf-8')
                open_action.setEnabled(True)
                tray.setToolTip('知行：运行中')
                webbrowser.open(address + 'desktop-setup#' + token)
            reply.deleteLater()
        reply.finished.connect(finished)
    def cleanup():
        timer.stop()
        process.terminate()
        if not process.waitForFinished(5000):
            process.kill()
            process.waitForFinished(3000)
        state.unlink(missing_ok=True)
        tray.hide()
        lock.unlock()
    app.aboutToQuit.connect(cleanup)
    process.errorOccurred.connect(lambda error: failed())
    process.start(sys.executable, [str(root / 'scripts/run.py'), '--port', str(port)] + (['--lan'] if lan else []))
    timer.timeout.connect(check)
    timer.start(500)
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
