import sys
import os

from PyQt5.QtWidgets import QApplication, QMainWindow, QStackedWidget, QMessageBox, QFileDialog, QVBoxLayout
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtCore import QUrl

from szakdoga2 import Ui_MainWindow
from login import LoginWindow
from register import RegisterWindow
from database import create_table
from session import Session

from audio import AudioHandler
from statistics_1 import My_Statistics
from waveplot import WaveformPlot


class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self, stacked_widget, session):
        super().__init__()
        self.setupUi(self)

        #Alapértelemezett beállítások Itt!
        self.stacked_widget = stacked_widget
        self.session = session
        self.default_folder = os.path.join(os.getcwd(), "sounds")


        audio_files = [f for f in os.listdir(self.default_folder) if f.endswith(('.wav', '.mp3'))]
        if audio_files:
            self.filename = audio_files[0]
        else:
            self.filename = None


        self.login_window = LoginWindow(self, session)

        create_table()

        self.audio_handler = AudioHandler(self)
        self.statistics = My_Statistics(self)
        self.has_data = False



        #1. oldal main-en. Hangfelvétel stb.
        self.record_btn.clicked.connect(self.audio_handler.toggle_recording)
        self.delete_btn.clicked.connect(self.audio_handler.delete_recording)
        self.play_btn.clicked.connect(self.toggle_playback)
        #self.play_btn.clicked.connect(self.audio_handler.toggle_audio_play)
        self.checkBox.stateChanged.connect(self.audio_handler.toggle_manual_input)

        # Új: Audio lejátszó (QMediaPlayer)
        self.player = QMediaPlayer()
        self.player.setNotifyInterval(100)

 
        self.position_slider.sliderMoved.connect(self.seek_position)
        self.player.positionChanged.connect(self.update_slider)
        self.player.durationChanged.connect(self.set_slider_range)
        self.player.mediaStatusChanged.connect(self.handle_media_status)

        #2. oldal main-en. Elemzés.
        self.stat_btn.clicked.connect(self.audio_handler.process_audio)

        

        #3. oldal main-en. Diagrammok.
        self.freq_checkbox.stateChanged.connect(self.statistics.update_statistics)
        self.dyn_checkbox.stateChanged.connect(self.statistics.update_statistics)
        self.timing_checkbox.stateChanged.connect(self.statistics.update_statistics)

        #login
        self.login_btn.clicked.connect(self.handle_login_button)
        self.update_login_button()

        #file listák
        self.update_file_list(self.default_folder)
        self.file_selected(self.filename)
        self.show_waveform(os.path.join(self.default_folder, self.filename))
        self.file_selector.currentTextChanged.connect(self.file_selected)
        self.file_selector.currentTextChanged.connect(lambda text: 
            self.show_waveform(os.path.join(self.audio_handler.soundfolder, text)) 
            if text and "Nincs hangfájl" not in text else None
        )

        self.refresh_btn.clicked.connect(self.update_file_list)

        self.select_folder_btn.clicked.connect(self.select_folder)

    def select_folder(self):
        #Mappa kiválasztása
        folder = QFileDialog.getExistingDirectory(self, "Mappa kiválasztása")
        
        if folder:
            QMessageBox.information(self, "Kiválasztott mappa", f"Kiválasztott mappa: {folder}")
            self.process_folder(folder)
            self.folder = folder
        else:
            QMessageBox.warning(self, "Hiba", "Nincs mappa kiválasztva. 'Sounds' alapértelmezett mappa kiválaszva.")
            self.process_folder(self.default_folder)# Alapértelmezett mappa, ha nincs kiválasztva mappa
            self.folder = self.default_folder
    
    def process_folder(self, folder_path):
        """A kiválasztott mappát feldolgozó metódus"""
        print(f"A kiválasztott mappa elérési útvonal: {folder_path}")
        self.folder_lbl.setText(folder_path)
        self.audio_handler.soundfolder = folder_path
        self.update_file_list(folder_path)


    
    def update_file_list(self, folder_path):
        """Frissíti a ComboBox tartalmát az aktuális mappa hangfájljaival"""
        if folder_path:
            self.play_btn.setEnabled(True)
            self.file_selector.clear()
            audio_files = [f for f in os.listdir(folder_path) if f.endswith(('.wav', '.mp3'))]
            self.filename = os.path.join(folder_path, audio_files[0])
            if audio_files:
                # Ha találunk fájlokat, hozzáadjuk őket egyesével
                self.file_selector.addItems(audio_files)
            else:
                # Ha nincs fájl, egy üzenetet adunk hozzá
                self.file_selector.addItem("Nincs hangfájl a mappában")
                self.play_btn.setEnabled(False)
        else:
            folder_path = self.audio_handler.soundfolder
            self.play_btn.setEnabled(True)
            self.file_selector.clear()
            audio_files = [f for f in os.listdir(folder_path) if f.endswith(('.wav', '.mp3'))]
            self.filename = os.path.join(folder_path, audio_files[0])
            if audio_files:
                # Ha találunk fájlokat, hozzáadjuk őket egyesével
                self.file_selector.addItems(audio_files)
            else:
                # Ha nincs fájl, egy üzenetet adunk hozzá
                self.file_selector.addItem("Nincs hangfájl a mappában")
                self.play_btn.setEnabled(False)


    def file_selected(self, file_name):
        #Kezeli a kiválasztott filet
        folder_path = self.audio_handler.soundfolder
        if file_name:
            file_path = os.path.join(folder_path, file_name)
            self.filename = file_path
            self.statistics = My_Statistics(self, self.filename)
            self.audio_handler.filename = file_path
            print(f"Kiválasztott fájl: {file_path}")  # Teszt

            url = QUrl.fromLocalFile(file_path)
            self.player.setMedia(QMediaContent(url))
        else:
            audio_files = [f for f in os.listdir(folder_path) if f.endswith(('.wav', '.mp3'))]
            self.filename = os.path.join(folder_path, audio_files[0])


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
        

    #újcucc

    def toggle_playback(self):
        if self.player.state() == QMediaPlayer.PlayingState:
            self.player.pause()
            self.play_btn.setText("Lejátszás")
        else:
            self.player.play()
            self.play_btn.setText("Szünet")

    def set_slider_range(self, duration):
        self.position_slider.setRange(0, duration)

    def update_slider(self, position):
        self.position_slider.setValue(position)
        self.update_time_label(position)

    def seek_position(self, position):
        self.player.setPosition(position)

    def update_time_label(self, ms):
        seconds = ms // 1000
        mins = seconds // 60
        secs = seconds % 60
        self.time_lbl.setText(f"{mins:02}:{secs:02}")

    def handle_media_status(self, status):
        if status == QMediaPlayer.EndOfMedia:
            self.play_btn.setText("Lejátszás")
            self.player.setPosition(0)

    
    def show_waveform(self, wav_path):
        if self.frame.layout() is None:
            layout = QVBoxLayout(self.frame)
            self.waveform = WaveformPlot(wav_path=wav_path)
            layout.addWidget(self.waveform)
            self.frame.setLayout(layout)
        else:
            if hasattr(self, "waveform"):
                self.frame.layout().removeWidget(self.waveform)
                self.waveform.deleteLater()
            self.waveform = WaveformPlot(wav_path=wav_path)
            self.frame.layout().addWidget(self.waveform)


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
