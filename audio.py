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

from statistics_1 import My_Statistics
from utils import Utils


class AudioHandler:
    def __init__(self, main_window, file_name="", sound_folder = os.path.join(os.getcwd(), "sounds")):
        self.main_window = main_window
        self.filename = file_name
        self.soundfolder = sound_folder

        self.directory = self.soundfolder
        self.filename = os.path.join(self.directory, file_name)

        utils = Utils()
        Utils.create_directory(self.soundfolder)


        audio_files = [f for f in os.listdir(self.soundfolder) if f.lower().endswith(('.mp3', '.wav'))]

        # Ha vannak ilyen fájlok
        if audio_files:
            print("Talált hangfájlokat:", audio_files)
            self.main_window.has_data = True
        else:
            print("Nincs .mp3 vagy .wav fájl a mappában.")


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

            self.main_window.has_data = True  # Jelezzük, hogy van adat
            self.main_window.update_file_list(self.soundfolder)


    def save_audio(self):
        """Elmenti a felvett hang anyagot"""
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



        
        with wave.open(self.filename, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.fs)
            wf.writeframes(b''.join(self.audio_data))

        self.main_window.filename_text.clear()
        self.main_window.man_mp_input.clear()
        self.main_window.update_file_list(self.soundfolder)


    def toggle_audio_play(self):
        """Elindítja vagy leállítja a lejátszást"""
        if self.playing:
            self.stop_audio()
        else:
            self.playing = True
            self.main_window.play_btn.setText("Stop")
            self.audio_thread = threading.Thread(target=self.play_audio, daemon=True)  # Új szál
            self.audio_thread.start()


    def play_audio(self):
        """Lejátssza a rögzített hangot (külön szálon)"""
        filename = self.filename
        print(filename)
        print("filepath: " + self.filename)


        if os.path.exists(self.filename):
            if filename.endswith('.mp3'):
                wav_buffer, sr = self.convert_mp3_to_wav(filename)
                filename = wav_buffer if wav_buffer else filename

            try:
                with wave.open(filename, "rb") as wf:
                    audio_interface = self.p
                    self.stream = audio_interface.open(format=audio_interface.get_format_from_width(wf.getsampwidth()),
                                                    channels=wf.getnchannels(),
                                                    rate=wf.getframerate(),
                                                    output=True)

                    data = wf.readframes(1024)
                    while data and self.playing:
                        if not self.playing:
                            break
                        self.stream.write(data)
                        data = wf.readframes(1024)

                    self.stop_audio()

                if wav_buffer and os.path.exists(wav_buffer):
                    os.remove(wav_buffer)  # Leállítási művelet szálon kívül

            except Exception as e:
                QMessageBox.warning(self.main_window, "Hiba", f"Hiba történt a lejátszás során: {str(e)}")
        else:
            QMessageBox.warning(self.main_window, "Hiba", "Nincs elérhető hangfájl!")


    def stop_audio(self):
        """Leállítja a lejátszást"""
        if self.playing:
            self.playing = False
            if self.stream:
                self.stream.stop_stream()
                self.stream.close()
                self.stream = None

            self.main_window.play_btn.setText("Lejátszás")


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

        print("process_audio file neve: " + filename)

        wav_buffer = None
    
        try:
            if os.path.exists(filename):
                if filename.endswith('.mp3'):                   
                    wav_buffer, sr = self.convert_mp3_to_wav(filename)
                    print("wav buffer: " + wav_buffer)
                    filename = wav_buffer


                with wave.open(self.filename, "rb") as wf:
                    frames = wf.getnframes()
                    rate = wf.getframerate()
                    duration = frames / float(rate)  # Hangfájl hossza másodpercben
                
                self.main_window.result_lbl.setText(f"Hangfájl hossza: {duration:.2f} mp")
                self.main_window.has_data = True
                self.statistics = My_Statistics(self.main_window, self.filename)
                self.statistics.update_statistics()
        except wave.Error as e:
            QMessageBox.warning(self.main_window, "Hiba", f"Hiba történt a hangfájl feldolgozásakor: {str(e)}")
        except FileNotFoundError as e:
            QMessageBox.warning(self.main_window, "Hiba", f"{filename} !!!Hiba történt a hangfájl feldolgozásakor: {str(e)}")
        except Exception as e:
            QMessageBox.warning(self.main_window, "Hiba" , f"Ismeretlen hiba történt: {str(e)}")
        finally:
            if wav_buffer and os.path.exists(wav_buffer):
                os.remove(wav_buffer)


    def toggle_manual_input(self, state):
        """A lineEdit mező megjelenítésének kezelése a CheckBox állapota alapján"""
        self.main_window.man_mp_input.setVisible(state == 0)  # Csak akkor látszik, ha nincs kipipálva

    def convert_mp3_to_wav(self, mp3_filename):
        try:
            y, sr = librosa.load(mp3_filename, sr=None)

            wav_filename = mp3_filename.replace(".mp3", ".wav")
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_wav:
                wav_filename = tmp_wav.name

                # WAV fájl mentése
                sf.write(wav_filename, y, sr)
                print(f"Ideiglenes WAV: {wav_filename}")


            return wav_filename, None

        except Exception as e:
            # Ha hiba történik, visszaadjuk az eredeti MP3 fájl nevét
            print(f"Hiba történt: {str(e)}")
            return None, None # Ha hiba történik, visszaadjuk az eredeti fájlt