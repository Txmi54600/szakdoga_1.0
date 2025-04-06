import sqlite3
import bcrypt
import os

from PyQt5.QtWidgets import QWidget, QMessageBox
from registerform import Ui_registerWindow
from PyQt5.QtCore import Qt
from utils import Utils


class RegisterWindow(QWidget, Ui_registerWindow):
    def __init__(self, stacked_widget):
        super().__init__()
        self.setupUi(self)
        self.stacked_widget = stacked_widget

        self.myutils = Utils()

        self.setWindowFlags(Qt.FramelessWindowHint)

        # Átlátszó háttér létrehozása
        self.setAttribute(Qt.WA_OpaquePaintEvent)

        self.register_btn.clicked.connect(self.register_user)
        self.tomain_btn.clicked.connect(self.go_to_main)
        self.tologin_btn.clicked.connect(self.go_to_login)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.db_path = os.path.join(base_dir, "users.db")

        self.show_pwd_cb.stateChanged.connect(
            lambda: Utils.toggle_password_visibility(self.show_pwd_cb, self.password_text)
        )

        self.show_pwda_cb.stateChanged.connect(
            lambda: Utils.toggle_password_visibility(self.show_pwda_cb, self.password_text_2)
        )



    def go_to_main(self):
        self.stacked_widget.setCurrentIndex(0)  # A main oldal indexe

    def go_to_login(self):
        self.stacked_widget.setCurrentIndex(1)  # A login oldal indexe

    def register_user(self):
        username = self.username_text.text()
        password = self.password_text.text()
        confirm_password = self.password_text_2.text()

        if not username or not password or not confirm_password:
            QMessageBox.warning(self, "Hiányzó adatok", "Kérlek, tölts ki minden mezőt.")
            return

        if password != confirm_password:
            QMessageBox.warning(self, "Hiba", "A jelszavak nem egyeznek.")
            return

        # Hash jelszó bcrypt-tel
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed_password))
            conn.commit()
            conn.close()

            QMessageBox.information(self, "Sikeres regisztráció", "A regisztráció sikeres!")
            self.clear_fields()
            self.go_to_login()

        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Hiba", "Ez a felhasználónév már létezik.")

    def clear_fields(self):
        self.username_text.clear()
        self.password_text.clear()
        self.password_text_2.clear()
