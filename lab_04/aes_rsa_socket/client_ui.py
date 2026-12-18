import socket
import sys

from Crypto.Cipher import AES, PKCS1_OAEP
from Crypto.PublicKey import RSA
from Crypto.Util.Padding import pad, unpad
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton,
    QSpinBox, QTextEdit, QVBoxLayout, QWidget,
)


def encrypt_message(key, message):
    cipher = AES.new(key, AES.MODE_CBC)
    ciphertext = cipher.encrypt(pad(message.encode(), AES.block_size))
    return cipher.iv + ciphertext


def decrypt_message(key, encrypted_message):
    iv = encrypted_message[:AES.block_size]
    ciphertext = encrypted_message[AES.block_size:]
    cipher = AES.new(key, AES.MODE_CBC, iv)
    decrypted_message = unpad(cipher.decrypt(ciphertext), AES.block_size)
    return decrypted_message.decode()


class ClientWorker(QThread):
    connected = pyqtSignal()
    message_received = pyqtSignal(str)
    error = pyqtSignal(str)
    disconnected = pyqtSignal()

    def __init__(self, host, port):
        super().__init__()
        self.host = host
        self.port = port
        self.client_socket = None
        self.aes_key = None

    def run(self):
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((self.host, self.port))

            client_key = RSA.generate(2048)

            # Nhan public key cua server (client chua dung, giu dung giao thuc cua bai thuc hanh)
            self.client_socket.recv(2048)

            # Gui public key cua client cho server
            self.client_socket.send(client_key.publickey().export_key(format='PEM'))

            # Nhan AES key da duoc ma hoa RSA va giai ma bang private key cua client
            encrypted_aes_key = self.client_socket.recv(2048)
            cipher_rsa = PKCS1_OAEP.new(client_key)
            self.aes_key = cipher_rsa.decrypt(encrypted_aes_key)

            self.connected.emit()

            while True:
                data = self.client_socket.recv(1024)
                if not data:
                    break
                self.message_received.emit(decrypt_message(self.aes_key, data))
        except OSError as e:
            if self.client_socket is not None and self.client_socket.fileno() != -1:
                self.error.emit(str(e))
        except Exception as e:
            self.error.emit(str(e))
        finally:
            self.disconnected.emit()

    def send_message(self, message):
        self.client_socket.send(encrypt_message(self.aes_key, message))

    def close_connection(self):
        if self.client_socket is not None and self.aes_key is not None:
            try:
                self.send_message("exit")
            except OSError:
                pass
        if self.client_socket is not None:
            try:
                self.client_socket.close()
            except OSError:
                pass


class ChatWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AES + RSA Socket Client")
        self.resize(520, 480)
        self.worker = None

        self.txt_host = QLineEdit("localhost")
        self.spin_port = QSpinBox()
        self.spin_port.setRange(1, 65535)
        self.spin_port.setValue(12345)
        self.btn_connect = QPushButton("Connect")
        self.btn_disconnect = QPushButton("Disconnect")
        self.btn_disconnect.setEnabled(False)

        top = QHBoxLayout()
        top.addWidget(QLabel("Host:"))
        top.addWidget(self.txt_host)
        top.addWidget(QLabel("Port:"))
        top.addWidget(self.spin_port)
        top.addWidget(self.btn_connect)
        top.addWidget(self.btn_disconnect)

        self.txt_chat = QTextEdit()
        self.txt_chat.setReadOnly(True)

        self.txt_message = QLineEdit()
        self.txt_message.setPlaceholderText("Enter message")
        self.btn_send = QPushButton("Send")
        self.txt_message.setEnabled(False)
        self.btn_send.setEnabled(False)

        bottom = QHBoxLayout()
        bottom.addWidget(self.txt_message)
        bottom.addWidget(self.btn_send)

        layout = QVBoxLayout()
        layout.addLayout(top)
        layout.addWidget(self.txt_chat)
        layout.addLayout(bottom)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.btn_connect.clicked.connect(self.connect_to_server)
        self.btn_disconnect.clicked.connect(self.disconnect_from_server)
        self.btn_send.clicked.connect(self.send_message)
        self.txt_message.returnPressed.connect(self.send_message)

    def log(self, text):
        self.txt_chat.append(text)

    def set_connected_state(self, is_connected):
        self.btn_connect.setEnabled(not is_connected)
        self.btn_disconnect.setEnabled(is_connected)
        self.txt_host.setEnabled(not is_connected)
        self.spin_port.setEnabled(not is_connected)
        self.txt_message.setEnabled(is_connected)
        self.btn_send.setEnabled(is_connected)

    def connect_to_server(self):
        self.btn_connect.setEnabled(False)
        self.log("Connecting...")
        self.worker = ClientWorker(self.txt_host.text().strip(), self.spin_port.value())
        self.worker.connected.connect(self.on_connected)
        self.worker.message_received.connect(lambda m: self.log(f"Received: {m}"))
        self.worker.error.connect(lambda e: self.log(f"Error: {e}"))
        self.worker.disconnected.connect(self.on_disconnected)
        self.worker.start()

    def on_connected(self):
        self.log("Connected. AES key received.")
        self.set_connected_state(True)
        self.txt_message.setFocus()

    def on_disconnected(self):
        self.log("Disconnected.")
        self.set_connected_state(False)

    def send_message(self):
        message = self.txt_message.text()
        if not message or self.worker is None:
            return
        try:
            self.worker.send_message(message)
        except OSError as e:
            self.log(f"Error: {e}")
            return
        self.log(f"Me: {message}")
        self.txt_message.clear()
        if message == "exit":
            self.disconnect_from_server()

    def disconnect_from_server(self):
        if self.worker is not None:
            self.worker.close_connection()

    def closeEvent(self, event):
        self.disconnect_from_server()
        if self.worker is not None:
            self.worker.wait(2000)
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ChatWindow()
    window.show()
    sys.exit(app.exec_())
