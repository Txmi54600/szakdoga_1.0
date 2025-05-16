import sys
import os

from PyQt5.QtWidgets import QApplication, QMainWindow, QStackedWidget, QMessageBox, QFileDialog
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtCore import QUrl

from szakdoga2 import Ui_MainWindow
from login import LoginWindow
from register import RegisterWindow
from database import create_table
from session import Session
from audio_play import AudioPlayer

import threading
import sounddevice as sd
from scipy.io.wavfile import write, read
import numpy as np
import re

from audio_rec import AudioRecorder
from my_statistics import My_Statistics


class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self, stacked_widget, session):
        super().__init__()
        self.setupUi(self)

        self.info_lbl.hide()

        self.stacked_widget = stacked_widget
        self.session = session
        #Alapértelemezett beállítások Itt!
        self.default_folder = os.path.join(os.getcwd(), "sounds")
        audio_files = [f for f in os.listdir(self.default_folder) if f.endswith(('.wav', '.mp3'))]
        if audio_files:
            self.filename = audio_files[0]
        else:
            self.filename = None

        #Optimalizálás test
        #create_table()

        self.login_window = LoginWindow(self, session)
        self.audio_recorder = AudioRecorder(self)
        self.audio_player = AudioPlayer(self)
        self.statistics = My_Statistics(self)
        self.has_data = False


        #1. oldal main-en. Hangfelvétel, lejátszó, stb...
        self.record_btn.clicked.connect(self.audio_recorder.toggle_recording)
        self.delete_btn.clicked.connect(self.audio_recorder.delete_recording)
        self.checkBox.stateChanged.connect(self.audio_recorder.toggle_manual_input)

        # Új: Audio lejátszó (QMediaPlayer)
        self.player = QMediaPlayer()
        self.play_btn.clicked.connect(self.audio_player.toggle_playback)
        self.position_slider.sliderMoved.connect(self.audio_player.seek_position)
        self.audio_player.player.positionChanged.connect(self.audio_player.update_slider)
        self.audio_player.player.durationChanged.connect(self.audio_player.set_slider_range)
        self.audio_player.player.mediaStatusChanged.connect(self.audio_player.handle_media_status)

        #file listák
        self.update_file_list(self.default_folder)
        if self.filename:
            self.file_selected(self.filename)
        self.file_selector.currentTextChanged.connect(self.file_selected)
        self.refresh_btn.clicked.connect(self.update_file_list)
        self.select_folder_btn.clicked.connect(self.select_folder)

        #2. oldal main-en. Elemzés.
        self.stat_btn.clicked.connect(self.audio_recorder.process_audio)

        #3. oldal main-en. Diagrammok.
        self.freq_checkbox.stateChanged.connect(self.statistics.update_statistics)
        self.dyn_checkbox.stateChanged.connect(self.statistics.update_statistics)
        self.timing_checkbox.stateChanged.connect(self.statistics.update_statistics)

        #login
        self.login_btn.clicked.connect(self.handle_logout_button)
        self.update_login_button()


        #4. oldal main-en. Hang minták.
        self.sample_rate = 44100
        self.duration = 3
        self.drum_types = ["snare", "kick", "hihat", "tom tom (12')", "tom tom(13')", "crash"]
        self.base_path = "samples"  # Alap mappa, itt lesznek a dob mappák

        self.drum_sound_combo.addItems(self.drum_types)
        self.three_sec_recorder_btn.clicked.connect(self.start_recording_thread)
        self.update_sample_list()
        self.drum_sound_combo.currentTextChanged.connect(self.update_sample_list)
        self.sample_list.itemClicked.connect(self.play_selected_sample)
        self.delete_sample_btn.clicked.connect(self.delete_selected_sample)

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
        self.audio_recorder.soundfolder = folder_path
        self.update_file_list(folder_path)

    
    def update_file_list(self, folder_path):
        """Frissíti a ComboBox tartalmát az aktuális mappa hangfájljaival"""
        if folder_path:
            audio_files = [f for f in os.listdir(folder_path) if f.endswith(('.wav', '.mp3'))]

            self.play_btn.setEnabled(True)
            self.file_selector.clear()
            if audio_files:
                # Ha találunk fájlokat, hozzáadjuk őket egyesével
                self.file_selector.addItems(audio_files)
                full_path = os.path.join(folder_path, audio_files[0])
                self.filename = full_path
                self.statistics.filename = full_path
            else:
                # Ha nincs fájl, egy üzenetet adunk hozzá
                self.file_selector.addItem("Nincs hangfájl a mappában")
                self.play_btn.setEnabled(False)
        else:
            folder_path = self.audio_recorder.soundfolder # A különbség, alapértelmezett mappát nézzük.
            audio_files = [f for f in os.listdir(folder_path) if f.endswith(('.wav', '.mp3'))]

            self.play_btn.setEnabled(True)
            self.file_selector.clear()
            if audio_files:
                self.file_selector.addItems(audio_files)
                full_path = os.path.join(folder_path, audio_files[0])
                self.filename = full_path
                self.statistics.filename = full_path
            else:
                self.file_selector.addItem("Nincs hangfájl a mappában")
                self.play_btn.setEnabled(False)


    def file_selected(self, filename):
        folder_path = self.audio_recorder.soundfolder

        if filename == "Nincs hangfájl a mappában":
            print("Nincs mit kiválasztani, mivel nincs fájl a mappában.")
            self.filename = None
            self.statistics.filename = None
            self.audio_recorder.filename = None
            self.play_btn.setEnabled(False)
            self.delete_btn.setEnabled(False)
            return  # Kilépünk a metódusból, semmi más nem történik

        if filename:
            file_path = os.path.join(folder_path, filename)
            self.filename = file_path
            self.statistics.filename = file_path
            self.audio_recorder.filename = file_path
            self.statistics.show_waveform(file_path)
            self.play_btn.setEnabled(True)
            self.delete_btn.setEnabled(True)
            print(f"Kiválasztott fájl: {file_path}")

            url = QUrl.fromLocalFile(file_path)
            self.audio_player.player.setMedia(QMediaContent(url))
        else:
            self.filename = None
            self.play_btn.setEnabled(False)



    def go_to_login(self):
        self.stacked_widget.setCurrentIndex(1)

    def handle_logout_button(self):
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
            #print(f"Session bejelentkezve: {self.session.is_logged_in()}")
        else:
            self.login_btn.setText("Bejelentkezés/Regisztráció")
            #print(f"Session kijelentkezve: {self.session.is_logged_in()}")

    #Hang minták(tab_4) tab
    def start_recording_thread(self):
        thread = threading.Thread(target=self.record_and_save)
        thread.start()
    
    def record_and_save(self):
        drum_type = self.drum_sound_combo.currentText()
        folder_path = os.path.join(self.base_path, drum_type)
        os.makedirs(folder_path, exist_ok=True)

        # Fájlok kilistázása, amelyek az adott drum_type nevű prefixszel kezdődnek
        existing_files = [f for f in os.listdir(folder_path) if re.match(rf"{re.escape(drum_type)}(_[0-9]+)?\.wav$", f)]

        # Meghatározzuk az új fájl sorszámát
        numbers = [int(re.search(r"_(\d+)", f).group(1)) for f in existing_files if re.search(r"_(\d+)", f)]
        next_number = max(numbers) + 1 if numbers else 1

        # Új fájlnév
        target_file = os.path.join(folder_path, f"{drum_type}_{next_number}.wav")

        try:
            self.three_sec_recorder_btn.setEnabled(False)
            self.three_sec_recorder_btn.setText("⏺️ Rögzítés folyamatban...")

            # Felvétel
            recording = sd.rec(int(self.duration * self.sample_rate), samplerate=self.sample_rate, channels=1, dtype='int16')
            sd.wait()  # Várjuk meg a végét

            # Mentés
            write(target_file, self.sample_rate, recording)

        except Exception as e:
            QMessageBox.warning("Hiba", str(e))
        finally:
            self.three_sec_recorder_btn.setEnabled(True)
            self.three_sec_recorder_btn.setText("➡️ Rögzítés (3 mp) és mentés")
            self.update_sample_list()


    def update_sample_list(self):
        drum_type = self.drum_sound_combo.currentText()
        folder_path = os.path.join(self.base_path, drum_type)
        self.sample_list.clear()

        if os.path.exists(folder_path):
            for file in sorted(os.listdir(folder_path)):
                if file.endswith(".wav"):
                    self.sample_list.addItem(file)
        else:
            self.sample_list.addItem("Nincs mappa ehhez a hanghoz.")

    def play_selected_sample(self, item):
        drum_type = self.drum_sound_combo.currentText()
        file_path = os.path.join(self.base_path, drum_type, item.text())

        if not os.path.exists(file_path):
            QMessageBox.warning(self, "Hiba", f"A fájl nem található: {file_path}")
            return

        try:
            fs, data = read(file_path)
            if data.ndim > 1:
                data = data[:, 0]
            sd.play(data, fs)
        except Exception as e:
            QMessageBox.critical(self, "Lejátszási hiba", str(e))

    def delete_selected_sample(self):
        selected_item = self.sample_list.currentItem()
        if not selected_item:
            QMessageBox.information(self, "Nincs kiválasztás", "Nincs kijelölt sample a törléshez.")
            return

        file_name = selected_item.text()
        drum_type = self.drum_sound_combo.currentText()
        file_path = os.path.join(self.base_path, drum_type, file_name)

        # Megerősítés
        reply = QMessageBox.question(
            self, "Törlés megerősítése",
            f"Biztosan törlöd ezt a fájlt?\n\n{file_name}",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                os.remove(file_path)
                self.update_sample_list()
            except Exception as e:
                QMessageBox.critical(self, "Hiba", f"Nem sikerült törölni a fájlt:\n{str(e)}")

    def show_feedback(self, accuracy, timing_offset, pattern_name):
        if accuracy >= 90:
            msg = f"Nagyon jó! A {pattern_name} alap {accuracy}% pontossággal ment."
        elif accuracy >= 75:
            msg = f"Jó kezdet! A {pattern_name} alap {accuracy}% pontosságú volt. Próbálj egyenletesebben játszani."
        else:
            msg = f"Fejlesztendő. A {pattern_name} alap csak {accuracy}% pontosságú volt."

        if abs(timing_offset) > 100:
            detail = f"Az ütések átlagosan {timing_offset:.0f} ms-al tértek el a kívánt tempótól."
        else:
            detail = "Az időzítésed stabil volt."

        self.lbl_feedback.setText(msg + "\n" + detail)
        self.progress_accuracy.setValue(int(accuracy))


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
