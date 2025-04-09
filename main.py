import sys
import os
import matplotlib.pyplot as plt
import librosa
import numpy as np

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

        self.stacked_widget = stacked_widget
        self.session = session
        self.default_folder = os.path.join(os.getcwd(), "sounds")
        self.filename = ""


        self.login_window = LoginWindow(self, session)

        create_table()

        self.audio_handler = AudioHandler(self)
        self.statistics = My_Statistics(self)
        self.has_data = False


        #újcucc
        # Új: Audio lejátszó (QMediaPlayer)
        self.player = QMediaPlayer()
        self.player.setNotifyInterval(100)

        # Játékvezérlés csatlakoztatása
        self.play_btn.clicked.connect(self.toggle_playback)
        self.position_slider.sliderMoved.connect(self.seek_position)
        self.player.positionChanged.connect(self.update_slider)
        self.player.durationChanged.connect(self.set_slider_range)
        self.player.mediaStatusChanged.connect(self.handle_media_status)

        #

        #1. oldal main-en. Hangfelvétel stb.
        self.record_btn.clicked.connect(self.audio_handler.toggle_recording)
        self.delete_btn.clicked.connect(self.audio_handler.delete_recording)
        #self.play_btn.clicked.connect(self.audio_handler.toggle_audio_play)
        self.checkBox.stateChanged.connect(self.audio_handler.toggle_manual_input)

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
        self.file_selector.currentTextChanged.connect(self.file_selected)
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
            self.filename = file_name
            self.statistics = My_Statistics(self, self.filename)
            file_path = os.path.join(folder_path, file_name)
            self.audio_handler.filename = file_path
            print(f"Kiválasztott fájl: {file_path}")  # Teszt

            url = QUrl.fromLocalFile(file_path)
            self.player.setMedia(QMediaContent(url))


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
    # Ellenőrizzük, hogy már van-e layout
        if self.frame.layout() is None:
            layout = QVBoxLayout(self.frame)
            self.waveform = WaveformPlot(wav_path=wav_path)
            layout.addWidget(self.waveform)
        else:
            # Ha már van layout, csak frissítsük a hullámformát
            if hasattr(self, "waveform"):
                self.waveform.plot_waveform(wav_path)

    
    """def update_statistics(self, filename):

        if not filename:
            filename = self.filename

        # Tisztítás
        plt.close('all')
        for i in reversed(range(self.main_window.stats_layout.count())): 
            widget = self.main_window.stats_layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        if self.main_window.has_data:
            #  Betöltjük a hangfájlt
            audio_path = filename
            y, sr = librosa.load(audio_path, sr=None)

            #  Tranziens detektálás (ütések)
            onset_frames = librosa.onset.onset_detect(y=y, sr=sr, backtrack=True)
            onset_times = librosa.frames_to_time(onset_frames, sr=sr)

            #  Dobütések kategorizálása
            drum_hits = self.classify_drum_hits(y, sr, onset_frames)

            #  Statisztikai adatok előállítása
            frequency_data = {drum: drum_hits.count(drum) for drum in set(drum_hits)}
            dynamics_data = [np.abs(y[librosa.time_to_samples(time, sr=sr)]) for time in onset_times]
            timing_data = np.diff(onset_times).tolist()

            #  Diagramok megjelenítése
            if self.main_window.freq_checkbox.isChecked():
                self.plot_drum_type_frequency(frequency_data)
            if self.main_window.dyn_checkbox.isChecked():
                self.plot_dynamics(dynamics_data)
            if self.main_window.timing_checkbox.isChecked():
                self.plot_timing(timing_data)"""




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
