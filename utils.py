from PyQt5.QtWidgets import QLineEdit
import os


class Utils:
    def toggle_password_visibility(checkbox, password_input):
        """Beállítja a jelszó láthatóságát a CheckBox állapota alapján. Login-, Register.py-ba használjuk"""
        if checkbox.isChecked():
            password_input.setEchoMode(QLineEdit.Normal)
        else:
            password_input.setEchoMode(QLineEdit.Password)

    def create_directory(directory="sound"):
        """Ellenőrizzük, hogy létezik-e a sound mappa, ha nem, létrehozzuk"""
        if not os.path.exists(directory):
            os.makedirs(directory)
