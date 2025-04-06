import sys
import os

from PyQt5.QtWidgets import QApplication, QMainWindow, QStackedWidget, QMessageBox, QFileDialog, QPushButton

from szakdoga2 import Ui_MainWindow
from login import LoginWindow
from register import RegisterWindow
from database import create_table
from session import Session

from audio import AudioHandler
from statistics_1 import My_Statistics


class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self, stacked_widget, session):
        super().__init__()
        self.setupUi(self)

        self.stacked_widget = stacked_widget
        self.session = session
        self.login_window = LoginWindow(self, session)

        create_table()

        self.audio_handler = AudioHandler(self)
        self.statistics = My_Statistics(self)
        self.has_data = False

        #Layoutban lévő dolgok
        self.record_btn.clicked.connect(self.audio_handler.toggle_recording)
        self.delete_btn.clicked.connect(self.audio_handler.delete_recording)
        self.play_btn.clicked.connect(self.audio_handler.toggle_audio_play)
        self.stat_btn.clicked.connect(self.audio_handler.process_audio)
        self.checkBox.stateChanged.connect(self.audio_handler.toggle_manual_input)

        #Diagrammok
        self.freq_checkbox.stateChanged.connect(self.statistics.update_statistics)
        self.dyn_checkbox.stateChanged.connect(self.statistics.update_statistics)
        self.timing_checkbox.stateChanged.connect(self.statistics.update_statistics)

        #login
        self.login_btn.clicked.connect(self.handle_login_button)
        self.update_login_button()

        #file listák
        self.update_file_list()
        self.file_selector.currentTextChanged.connect(self.file_selected)
        self.refresh_btn.clicked.connect(self.update_file_list)

        self.select_folder_btn.clicked.connect(self.select_folder)

    def select_folder(self):
        """Mappa kiválasztása"""
        folder = QFileDialog.getExistingDirectory(self, "Mappa kiválasztása")
        
        if folder:
            QMessageBox.information(self, "Kiválasztott mappa", f"Kiválasztott mappa: {folder}")
            return folder
        else:
            QMessageBox.warning(self, "Hiba", "Nincs mappa kiválasztva. 'Sounds' alapértelmezett mappa kiválaszva.")
            return 'sounds' # Alapértelmezett mappa, ha nincs kiválasztva mappa
        
    
    def update_file_list(self):
        """Frissíti a ComboBox tartalmát az aktuális mappa hangfájljaival"""
        folder_path = self.select_folder() # Kiválasztott mappa
        audio_files = [f for f in os.listdir(folder_path) if f.endswith(('.wav' , '.mp3'))]
        
        self.file_selector.clear()
        self.file_selector.addItems(audio_files)

    def file_selected(self, file_name):
        """Kezeli a kiválasztott filet"""
        folder_path = self.selected_folder
        if file_name:
            file_path = os.path.join(folder_path, file_name)
            self.audio_handler.filename = file_path
            print(f"Kiválasztott fájl: {file_path}")  # Teszt


    def go_to_login(self):
        self.stacked_widget.setCurrentIndex(1)

    def handle_login_button(self):
        if self.session.is_logged_in():
            # Kilépés
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Question)
            msg.setWindowTitle("Kijelentkezés megerősítése")
            msg.setText("Biztosan ki szeretnél jelentkezni?")
            msg.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
            msg.setDefaultButton(QMessageBox.Cancel)

            result = msg.exec_()

            if result == QMessageBox.Ok:
                # Ha az OK gombra nyomott, kijelentkezés
                self.session.logout()
                self.update_login_button()

                confirmation = QMessageBox()
                confirmation.setIcon(QMessageBox.Information)
                confirmation.setWindowTitle("Kijelentkezés")
                confirmation.setText("Sikeresen kijelentkeztél.")
                confirmation.setStandardButtons(QMessageBox.Ok)
                confirmation.exec_()
        else:
            # Átváltunk a login oldalra
            self.go_to_login()


    def update_login_button(self):
        if self.session.is_logged_in():
            self.login_btn.setText("Kijelentkezés")
            print(f"Session bejelentkezve: {self.session.is_logged_in()}")
        else:
            self.login_btn.setText("Bejelentkezés/Regisztráció")
            print(f"Session kijelentkezve: {self.session.is_logged_in()}")
        



if __name__ == "__main__":
    app = QApplication(sys.argv)
    stacked_widget = QStackedWidget()

    session = Session()

    main_window = MainWindow(stacked_widget, session)
    login_window = LoginWindow(stacked_widget, session)
    register_window = RegisterWindow(stacked_widget)

    stacked_widget.addWidget(main_window)   # 0. oldal
    stacked_widget.addWidget(login_window)  # 1. oldal
    stacked_widget.addWidget(register_window)  # 2. oldal
    stacked_widget.setFixedSize(1000, 800)

    stacked_widget.setCurrentIndex(0)

    stacked_widget.show()
    sys.exit(app.exec_())
