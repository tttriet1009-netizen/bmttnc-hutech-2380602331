import os
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import dh
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication, QGroupBox, QLabel, QMainWindow, QMessageBox, QPushButton,
    QTextEdit, QVBoxLayout, QWidget,
)

PEM_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server_public_key.pem")


def generate_dh_parameters():
    parameters = dh.generate_parameters(generator=2, key_size=2048)
    return parameters


def generate_server_key_pair(parameters):
    private_key = parameters.generate_private_key()
    public_key = private_key.public_key()
    return private_key, public_key


def generate_client_key_pair(parameters):
    private_key = parameters.generate_private_key()
    public_key = private_key.public_key()
    return private_key, public_key


def derive_shared_secret(private_key, server_public_key):
    shared_key = private_key.exchange(server_public_key)
    return shared_key


class ServerWorker(QThread):
    done = pyqtSignal(str)
    error = pyqtSignal(str)

    def run(self):
        try:
            parameters = generate_dh_parameters()
            private_key, public_key = generate_server_key_pair(parameters)
            pem = public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
            with open(PEM_PATH, "wb") as f:
                f.write(pem)
            self.done.emit(pem.decode())
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Diffie-Hellman Key Exchange")
        self.resize(640, 640)
        self.worker = None

        # Server
        self.btn_server = QPushButton("Generate server key pair (server_public_key.pem)")
        self.lbl_status = QLabel("")
        self.txt_server_key = QTextEdit()
        self.txt_server_key.setReadOnly(True)
        server_box = QGroupBox("Server")
        server_layout = QVBoxLayout()
        server_layout.addWidget(self.btn_server)
        server_layout.addWidget(self.lbl_status)
        server_layout.addWidget(self.txt_server_key)
        server_box.setLayout(server_layout)

        # Client
        self.btn_client = QPushButton("Load server public key and compute shared secret")
        self.txt_client_key = QTextEdit()
        self.txt_client_key.setReadOnly(True)
        self.txt_client_key.setPlaceholderText("Client public key")
        self.txt_secret = QTextEdit()
        self.txt_secret.setReadOnly(True)
        self.txt_secret.setPlaceholderText("Shared secret (hex)")
        client_box = QGroupBox("Client")
        client_layout = QVBoxLayout()
        client_layout.addWidget(self.btn_client)
        client_layout.addWidget(QLabel("Client public key:"))
        client_layout.addWidget(self.txt_client_key)
        client_layout.addWidget(QLabel("Shared secret:"))
        client_layout.addWidget(self.txt_secret)
        client_box.setLayout(client_layout)

        layout = QVBoxLayout()
        layout.addWidget(server_box)
        layout.addWidget(client_box)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.btn_server.clicked.connect(self.run_server)
        self.btn_client.clicked.connect(self.run_client)

    def run_server(self):
        self.btn_server.setEnabled(False)
        self.lbl_status.setText("Generating DH parameters (2048-bit), this may take a while...")
        self.worker = ServerWorker()
        self.worker.done.connect(self.on_server_done)
        self.worker.error.connect(self.on_server_error)
        self.worker.start()

    def on_server_done(self, pem):
        self.txt_server_key.setPlainText(pem)
        self.lbl_status.setText("Saved to server_public_key.pem")
        self.btn_server.setEnabled(True)

    def on_server_error(self, message):
        self.lbl_status.setText("")
        self.btn_server.setEnabled(True)
        QMessageBox.critical(self, "Error", message)

    def run_client(self):
        try:
            with open(PEM_PATH, "rb") as f:
                server_public_key = serialization.load_pem_public_key(f.read())
        except FileNotFoundError:
            QMessageBox.warning(self, "Error", "server_public_key.pem not found. Run the server step first.")
            return
        except ValueError as e:
            QMessageBox.critical(self, "Error", f"Invalid server_public_key.pem: {e}")
            return

        parameters = server_public_key.parameters()
        private_key, public_key = generate_client_key_pair(parameters)
        shared_secret = derive_shared_secret(private_key, server_public_key)

        self.txt_server_key.setPlainText(
            server_public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            ).decode()
        )
        self.txt_client_key.setPlainText(
            public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            ).decode()
        )
        self.txt_secret.setPlainText(shared_secret.hex())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
