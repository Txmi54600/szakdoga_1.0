import matplotlib.pyplot as plt
import librosa
import numpy as np
import os
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

class My_Statistics:
    def __init__(self, main_window, filename = "recording.wav"):
        self.main_window = main_window

        self.sound_directory = "sounds"

        self.filename = self.main_window.filename_text.text()
        if not self.filename:
            # Alapértelmezett
            self.filename = filename
        else:
            self.filename += ".wav"
        
        self.filename = os.path.join(self.sound_directory, filename)

    def update_statistics(self):
        # Tisztítás
        plt.close('all')
        for i in reversed(range(self.main_window.stats_layout.count())): 
            widget = self.main_window.stats_layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        if self.main_window.has_data:
            #  Betöltjük a hangfájlt
            audio_path = self.filename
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
                self.plot_timing(timing_data)

    def classify_drum_hits(self, y, sr, onset_frames):
        """ Egyszerű dobhang felismerés frekvencia alapján """
        drum_types = []
        for onset in onset_frames:
            onset_sample = librosa.time_to_samples(onset, sr=sr)
            pitch, _ = librosa.piptrack(y=y, sr=sr)

            # Egyszerű frekvencia-elemzés azonosításhoz
            if pitch.mean() < 100:
                drum_types.append("Bass Drum")
            elif 100 <= pitch.mean() < 200:
                drum_types.append("Snare")
            else:
                drum_types.append("Cymbals")


        return drum_types

    def plot_drum_type_frequency(self, data):
        fig, ax = plt.subplots()
        ax.bar(data.keys(), data.values(), color='skyblue')
        ax.set_xlabel('Drum Type')
        ax.set_ylabel('Frequency')
        ax.set_title('Drum Sound Frequency')

        canvas = FigureCanvas(fig)
        self.main_window.stats_layout.addWidget(canvas)
        canvas.draw()

        plt.close(fig)

    def plot_dynamics(self, data):
        fig, ax = plt.subplots()
        ax.plot(data, marker='o', color='orange')
        ax.set_xlabel('Strike Index')
        ax.set_ylabel('Amplitude')
        ax.set_title('Strike Dynamics')

        canvas = FigureCanvas(fig)
        self.main_window.stats_layout.addWidget(canvas)
        canvas.draw()

        plt.close(fig)

    def plot_timing(self, data):
        fig, ax = plt.subplots()
        ax.bar(range(len(data)), data, color='green')
        ax.set_xlabel('Strike Index')
        ax.set_ylabel('Time Interval (s)')
        ax.set_title('Strike Timing')

        canvas = FigureCanvas(fig)
        self.main_window.stats_layout.addWidget(canvas)
        canvas.draw()

        plt.close(fig)
