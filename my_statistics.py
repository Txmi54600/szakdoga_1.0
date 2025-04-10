import matplotlib.pyplot as plt

import librosa
import numpy as np
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

class My_Statistics:
    def __init__(self, main_window, filename = ""):
        self.main_window = main_window

        self.filename = filename

    # Stat gombhoz van.
    def update_statistics(self):
        """Főként a diagrammokért felelős, jelenleg a process_audio hívja meg az audio_rec.py-ban."""
        self.clear_layout(self.main_window.stats_layout)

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
            #  MÉG NEM KÉSZ ÁLLAPOT     #  TESZT
            if self.main_window.freq_checkbox.isChecked():
                self.plot_drum_type_frequency(frequency_data)
            if self.main_window.dyn_checkbox.isChecked():
                self.plot_dynamics(dynamics_data)
            if self.main_window.timing_checkbox.isChecked():
                self.plot_timing(timing_data)
            
            self.show_waveform(audio_path)

    def classify_drum_hits(self, y, sr, onset_frames):
        """Egyszerű dobhang felismerés frekvencia alapján, optimalizált"""
        drum_types = []

        # Egyszer fut le a piptrack
        pitches, magnitudes = librosa.piptrack(y=y, sr=sr)

        for onset in onset_frames:
            frame = onset  # Ez index a frames-ekben
            pitch_slice = pitches[:, frame]
            mag_slice = magnitudes[:, frame]

            if mag_slice.any():
                index = mag_slice.argmax()
                dominant_pitch = pitch_slice[index]
            else:
                dominant_pitch = 0

            if dominant_pitch < 100:
                drum_types.append("Bass Drum")
            elif 100 <= dominant_pitch < 200:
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


    def show_waveform(self, audio_path):
        """Felvétel tabon lévő hangsáv megfelelő létrehozása és megjelenítése"""
        self.clear_layout(self.main_window.waveform_layout)

        fig, ax = plt.subplots(figsize=(6, 2), dpi=100)

        y, sr = librosa.load(audio_path, sr=None)
        duration = len(y) / sr
        time = np.linspace(0, duration, len(y))

        ax.plot(time, y, color='blue', linewidth=0.8)
        ax.set_xlabel('Idő [másodperc]')
        ax.set_ylabel('Amplitúdó')
        ax.set_title('Hangsáv hullámforma')
        ax.set_xlim(0, duration)
        ax.grid(True, linestyle='--', alpha=0.4)

        fig.tight_layout()
        canvas = FigureCanvas(fig)
        self.main_window.waveform_layout.addWidget(canvas)
        canvas.draw()

        plt.close(fig)
        

    def clear_layout(self, layout):
        """Layout-ot tisztít, töröl belőle minden widget-et."""
        plt.close('all')
        for i in reversed(range(layout.count())): 
            widget = layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()
