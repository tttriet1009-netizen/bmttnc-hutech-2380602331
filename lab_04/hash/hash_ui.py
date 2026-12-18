import hashlib
import sys

from PyQt5.QtWidgets import (
    QApplication, QComboBox, QLabel, QMainWindow, QPushButton, QTextEdit,
    QVBoxLayout, QWidget,
)

from md5_hash import md5


def md5_custom(data):
    return md5(data)


def md5_library(data):
    return hashlib.md5(data).hexdigest()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def sha3(data):
    return hashlib.sha3_256(data).hexdigest()


def blake2(data):
    return hashlib.blake2b(data, digest_size=64).hexdigest()


ALGORITHMS = {
    "MD5 (no library)": md5_custom,
    "MD5 (hashlib)": md5_library,
    "SHA-256": sha256,
    "SHA-3 (256)": sha3,
    "BLAKE2b (64 bytes)": blake2,
}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hash Functions")
        self.resize(560, 360)

        self.cmb_algorithm = QComboBox()
        self.cmb_algorithm.addItems(ALGORITHMS.keys())
        self.txt_input = QTextEdit()
        self.txt_input.setPlaceholderText("Input text")
        self.btn_hash = QPushButton("Hash")
        self.txt_output = QTextEdit()
        self.txt_output.setReadOnly(True)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Algorithm:"))
        layout.addWidget(self.cmb_algorithm)
        layout.addWidget(QLabel("Input:"))
        layout.addWidget(self.txt_input)
        layout.addWidget(self.btn_hash)
        layout.addWidget(QLabel("Hash value:"))
        layout.addWidget(self.txt_output)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.btn_hash.clicked.connect(self.calculate_hash)

    def calculate_hash(self):
        data = self.txt_input.toPlainText().encode("utf-8")
        func = ALGORITHMS[self.cmb_algorithm.currentText()]
        self.txt_output.setPlainText(func(data))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
