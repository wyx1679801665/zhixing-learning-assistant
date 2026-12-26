"""Tray-only controls. Generate LAN QR codes offline, without session credentials."""
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QComboBox,QApplication
from PySide6.QtGui import QImage,QPixmap
from PySide6.QtCore import Qt


def qr(address):
    import cv2
    pixels=cv2.QRCodeEncoder_create().encode(address)
    pixels=cv2.copyMakeBorder(pixels,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
    pixels=cv2.resize(pixels,None,fx=7,fy=7,interpolation=cv2.INTER_NEAREST)
    return QImage(pixels.data,pixels.shape[1],pixels.shape[0],pixels.strides[0],QImage.Format_Grayscale8).copy()


def show(urls):
    dialog=QDialog()
    dialog.setWindowTitle('知行 · 局域网访问')
    layout=QVBoxLayout(dialog)
    layout.addWidget(QLabel('同一专用网络下，用手机扫码或在浏览器打开。请勿转发到公网。'))
    choices=QComboBox()
    choices.addItems(urls)
    layout.addWidget(choices)
    image=QLabel()
    image.setAlignment(Qt.AlignCenter)
    layout.addWidget(image)
    def render():
        try:image.setPixmap(QPixmap.fromImage(qr(choices.currentText())))
        except Exception:image.setText('二维码生成失败，请复制网址。')
    choices.currentTextChanged.connect(render)
    render()
    copy=QPushButton('复制网址')
    def copy_address():
        QApplication.clipboard().setText(choices.currentText())
        copy.setText('已复制')
    copy.clicked.connect(copy_address)
    layout.addWidget(copy)
    dialog.exec()
