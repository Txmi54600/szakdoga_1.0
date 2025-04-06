import sqlite3
import os
import bcrypt

from PyQt5.QtWidgets import QWidget, QMessageBox
from loginform import Ui_loginWindow
from PyQt5.QtCore import Qt

from utils import Utils
from session import Session


class LoginWindow(QWidget, Ui_loginWindow):
    def __init__(self, stacked_widget, session):
        super().__init__()
        self.setupUi(self)
        self.stacked_widget = stacked_widget

        self.myutils = Utils()
        self.session = session

        self.setWindowFlags(Qt.FramelessWindowHint)

        # Átlátszó háttér
        self.setAttribute(Qt.WA_OpaquePaintEvent)

        self.login_btn.clicked.connect(self.login_user)
        self.toregister_btn.clicked.connect(self.go_to_register)

        self.show_pwd_cb.stateChanged.connect(
            lambda: Utils.toggle_password_visibility(self.show_pwd_cb, self.password_text)
        )

        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.db_path = os.path.join(base_dir, "users.db")

    def go_to_main(self):
        self.stacked_widget.setCurrentIndex(0)

    def go_to_register(self):
        self.stacked_widget.setCurrentIndex(2)
    
    def get_username(self):
        return self.username_text.text()
    
    def get_password(self):
        return self.password_text.text()

    def setUsername(self):
        # TO DO....
        # Lehetőség a felhasználónak a UserName változtatásra és jelszó változtatásra is kell!!
        pass


    def login_user(self):
        username = self.get_username()
        password = self.get_password()
        self.clear_fields()

        if not username or not password:
            QMessageBox.warning(self, "Hiányzó adatok", "Kérlek, tölts ki minden mezőt.")
            return

        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT password FROM users WHERE username = ?", (username,))
        result = c.fetchone()
        conn.close()

        if result:
            stored_hashed_password = result[0]
            if bcrypt.checkpw(password.encode('utf-8'), stored_hashed_password):
                QMessageBox.information(self, "Sikeres bejelentkezés", f"Üdv, {username}!")
                self.clear_fields()
                self.session.login(username)
                self.go_to_main()
                #main_window = self.stacked_widget.widget(0)
                self.stacked_widget.widget(0).update_login_button()
            else:
                QMessageBox.warning(self, "Hiba", "Hibás jelszó.")
        else:
            QMessageBox.warning(self, "Hiba", "A felhasználónév nem található.")



    def clear_fields(self):
        self.username_text.clear()
        self.password_text.clear()