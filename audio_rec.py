import pyaudio
import wave
import os
import soundfile as sf
import librosa
import threading
import tempfile

from PyQt5.QtCore import QTimer
from PyQt5 import QtWidgets
from PyQt5.QtWidgets import  QMessageBox

from my_statistics import My_Statistics
from utils import Utils


class AudioRecorder:
    def __init__(self, main_window, file_name="", sound_folder = os.path.join(os.getcwd(), "sounds")):
        self.main_window = main_window
        self.filename = file_name
        self.soundfolder = sound_folder

        self.directory = self.soundfolder
        self.filename = os.path.join(self.directory, file_name)

        Utils.create_directory(self.soundfolder)

        audio_files = [f for f in os.listdir(self.soundfolder) if f.lower().endswith(('.mp3', '.wav'))]

        # Ha vannak ilyen fájlok
        if audio_files:
            self.main_window.has_data = True
        else:
            self.main_window.has_data = False

        self.p = pyaudio.PyAudio()
        
        self.recording = False
        self.playing = False
        self.play_stream = None
        self.fs = 44100  # Mintavételezési frekvencia
        self.audio_data = []
        self.timer = QTimer()
        self.timer.timeout.connect(self.stop_recording)




    def update_status(self, is_recording):
        if is_recording:
            self.main_window.status_lbl.setText("Felvétel folyamatban...")
            self.main_window.status_lbl.setStyleSheet("background-color: green; color: white; padding: 5px;")
        else:
            self.main_window.status_lbl.setText("Nincs felvétel")
            self.main_window.status_lbl.setStyleSheet("background-color: red; color: white; padding: 5px;")


    def toggle_recording(self):
        """Felvétel ki-,be kapcsolása"""
        if not self.recording:
            self.recording = True
            
            self.audio_data = []
            self.main_window.record_btn.setText("Leállítás")
            self.main_window.checkBox.setEnabled(False)

            manual_mode = self.main_window.checkBox.isChecked()

            if not manual_mode and self.main_window.man_mp_input.text():
                self.update_status(self.recording)

            # Manuális felvétel
            if manual_mode:
                self.update_status(self.recording)
                self.stream = self.p.open(format=pyaudio.paInt16,
                                        channels=1,
                                        rate=self.fs,
                                        input=True,
                                        frames_per_buffer=1024,
                                        stream_callback=self.audio_callback)
                self.stream.start_stream()

            # Időzített felvétel
            else:
                duration_text = self.main_window.man_mp_input.text().strip()
                if duration_text.isdigit():
                    seconds = int(duration_text)
                else:
                    seconds, ok = QtWidgets.QInputDialog.getInt(self.main_window, "Időzített felvétel",
                                                                "Hány másodpercig rögzítsen?", 5, 1, 60)
                    if not ok:
                        self.recording = False
                        self.update_status(self.recording)
                        self.main_window.record_btn.setText("Felvétel")
                        self.main_window.checkBox.setEnabled(True)
                        return
                    else:
                        self.update_status(self.recording)

                self.stream = self.p.open(format=pyaudio.paInt16,
                                        channels=1,
                                        rate=self.fs,
                                        input=True,
                                        frames_per_buffer=1024,
                                        stream_callback=self.audio_callback)
                self.stream.start_stream()
                self.timer.start(seconds * 1000)  # Időzítő beállítása milliszekundumban

        else:
            self.stop_recording()



    def audio_callback(self, in_data, frame_count, time_info, status_flags):
        """Stack overflow azt mondta kell, úgyhogy itt van. Amúgy nem megy e-nélkül..."""
        self.audio_data.append(in_data)
        return (None, pyaudio.paContinue)


    def stop_recording(self):
        if self.recording:
            self.recording = False
            self.update_status(self.recording)
            self.stream.stop_stream()
            self.stream.close()
            self.main_window.record_btn.setText("Felvétel")
            self.main_window.checkBox.setEnabled(True)
            self.timer.stop()
            
            self.save_audio()
            QMessageBox.information(self.main_window, "Siker", "Felvétel mentve.")

            self.show_temporary_message("Siker", "Felvétel mentve.")


            self.main_window.has_data = True  # Jelezzük, hogy van adat
            self.main_window.update_file_list(self.soundfolder)

    def show_temporary_message(self, message, duration=3000):
        self.info_lbl.setText(message)
        self.info_lbl.show()
        QTimer.singleShot(duration, self.info_lbl.hide)

    def save_audio(self):
        filename = self.main_window.filename_text.text()

        if not filename:
            # Alapértelmezett file név.
            filename = "recording.wav"
            directory = os.path.dirname(self.filename)
            self.filename = os.path.join(directory, filename)
        else:
            filename += ".wav"
            directory = os.path.dirname(self.filename)
            self.filename = os.path.join(directory, filename)

        try:
            with wave.open(self.filename, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.fs)
                wf.writeframes(b''.join(self.audio_data))
        except Exception as e:
            QMessageBox.warning(self.main_window, "Hiba", f"Hiba történt a hangfájl feldolgozásakor: {str(e)}")

        self.main_window.filename_text.clear()
        self.main_window.man_mp_input.clear()
        self.main_window.update_file_list(self.soundfolder)


    def delete_recording(self):
        filename = self.filename

        if self.playing:
            QMessageBox.warning(self.main_window, "Hiba", "A fájl nem törölhető, amíg a lejátszás folyamatban van.")
            return
        
        if os.path.exists(self.filename):
            os.remove(filename)
            QMessageBox.information(self.main_window, "Törölve", "A felvétel törölve.")
        else:
            QMessageBox.warning(self.main_window, "Hiba", "Nincs mentett felvétel.")

        self.main_window.update_file_list(self.soundfolder)


    def process_audio(self):
        """Megadja hány másodperc a kiválasztott felvétel"""
        filename = self.filename
    
        try:
            if os.path.exists(filename):
                y, sr = librosa.load(filename, sr=None)
                duration = len(y) / sr
                
                self.main_window.result_lbl.setText(f"Hangfájl hossza: {duration:.2f} mp")
                self.main_window.has_data = True
                self.statistics = My_Statistics(self.main_window, self.filename)
                self.statistics.update_statistics()
        except FileNotFoundError as e:
            QMessageBox.warning(self.main_window, "Hiba", f"{filename} !!!Hiba történt a hangfájl feldolgozásakor: {str(e)}")
        except Exception as e:
            QMessageBox.warning(self.main_window, "Hiba" , f"Ismeretlen hiba történt: {str(e)}")


    def toggle_manual_input(self, state):
        """A lineEdit mező megjelenítésének kezelése a CheckBox állapota alapján"""
        self.main_window.man_mp_input.setVisible(state == 0)  # Csak akkor látszik, ha nincs kipipálva