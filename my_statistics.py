import matplotlib.pyplot as plt

import librosa
import numpy as np
import os

import test_recognition2


from collections import Counter
from collections import defaultdict

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from sklearn.metrics.pairwise import cosine_similarity

from matplotlib.figure import Figure

class My_Statistics:
    def __init__(self, main_window, filename = ""):
        self.main_window = main_window

        self.filename = filename
        self.waveform_color = '#1e1e2f'    # hullámforma színe
        self.background_color = '#ffcc00'  # diagram háttere
        self.text_color = 'white'
    
    def load_sample_features(self, sample_dir="samples"):
        sample_features = {}
        for drum_type in os.listdir(sample_dir):
            drum_path = os.path.join(sample_dir, drum_type)
            if os.path.isdir(drum_path):
                mfccs = []
                for file in os.listdir(drum_path):
                    if file.endswith(".wav"):
                        y, sr = librosa.load(os.path.join(drum_path, file), sr=None)
                        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
                        mfcc_mean = np.mean(mfcc, axis=1)
                        mfccs.append(mfcc_mean)
                if mfccs:
                    sample_features[drum_type] = np.mean(mfccs, axis=0)
        return sample_features



    # Stat gombhoz van.
    def update_statistics(self):
        """Főként a diagrammokért felelős, jelenleg a process_audio hívja meg az audio_rec.py-ban."""
        self.clear_layout(self.main_window.stats_layout)

        if self.main_window.has_data:
            #  Betöltjük a hangfájlt
            audio_path = self.filename
            #results = test_2.detect_and_classify_beats(audio_path)
            results = test_recognition2.analyze_long_file(audio_path, "samples")

            self.main_window.info_text.clear()

            for timestamp, label, confidence in results:
                self.main_window.info_text.append(f"{timestamp:.2f} s: {label}")

            #  Diagramok megjelenítése
            #  MÉG NEM KÉSZ ÁLLAPOT     #  TESZT
            if self.main_window.freq_checkbox.isChecked():
                self.plot_drum_types(results)
            if self.main_window.dyn_checkbox.isChecked():
                self.plot_dynamics(results)
            if self.main_window.timing_checkbox.isChecked():
                self.plot_timing(results)
            
            self.show_waveform(audio_path)


    def plot_drum_types(self, data):
        times = [t for t, _,_ in data]
        labels = [l for _, l,_ in data]

        unique_labels = sorted(set(labels))
        label_to_y = {label: i for i, label in enumerate(unique_labels)}
        y_vals = [label_to_y[label] for label in labels]

        fig, ax = plt.subplots(figsize=(8, 3))
        scatter = ax.scatter(times, y_vals, c=y_vals, cmap='tab10', s=60, marker='o')

        ax.set_yticks(range(len(unique_labels)))
        ax.set_yticklabels(unique_labels)
        ax.set_xlabel("Idő (s)" , color=self.text_color)
        ax.set_title("Dobütések időbeli eloszlása", color=self.text_color)
        ax.grid(True, linestyle="--", alpha=0.3)
        ax.tick_params(axis='x', colors=self.text_color)
        ax.tick_params(axis='y', colors=self.text_color)
        fig.patch.set_facecolor(self.waveform_color)
        fig.tight_layout()

        canvas = FigureCanvas(fig)
        self.main_window.stats_layout.addWidget(canvas)
        canvas.draw()

        plt.close(fig)

    def plot_dynamics(self, data):
        labels = [l for _, l, _ in data]
        count = Counter(labels)

        fig, ax = plt.subplots(figsize=(6, 3))
        ax.bar(count.keys(), count.values(), color='skyblue')
        ax.set_xlabel("Dob típus", color=self.text_color)
        ax.set_ylabel("Ütések száma", color=self.text_color)
        ax.set_title("Dobütések gyakorisága", color=self.text_color)
        ax.grid(axis='y', linestyle="--", alpha=0.4)
        ax.tick_params(axis='x', colors=self.text_color)
        ax.tick_params(axis='y', colors=self.text_color)
        fig.tight_layout()
        fig.patch.set_facecolor(self.waveform_color)
        canvas = FigureCanvas(fig)
        self.main_window.stats_layout.addWidget(canvas)
        canvas.draw()

        plt.close(fig)


    def plot_timing(self, data):
        confidences = defaultdict(list)
        for _, label, conf in data:
            confidences[label].append(conf)

        avg_conf = {k: sum(v)/len(v) for k, v in confidences.items()}

        fig, ax = plt.subplots(figsize=(6, 3))
        ax.bar(avg_conf.keys(), avg_conf.values(), color='lightgreen')
        ax.set_ylim(0, 1)
        ax.set_xlabel("Dob típus", color=self.text_color)
        ax.set_ylabel("Átlagos bizalom", color=self.text_color)
        ax.set_title("Átlagos modell bizalom dob típusonként", color=self.text_color)
        ax.grid(axis='y', linestyle="--", alpha=0.4)
        ax.tick_params(axis='x', colors=self.text_color)
        ax.tick_params(axis='y', colors=self.text_color)
        fig.patch.set_facecolor(self.waveform_color)
        fig.tight_layout()
        
        canvas = FigureCanvas(fig)
        self.main_window.stats_layout.addWidget(canvas)
        canvas.draw()

        plt.close(fig)

    def show_timing_plot(self, timestamps):
        fig = Figure(figsize=(4, 2))
        canvas = FigureCanvas(fig)
        ax = fig.add_subplot(111)
        ax.plot(timestamps, [1]*len(timestamps), 'ro')  # csak időbélyeg, y-tengely nem érdekes
        ax.set_title("Ütések időzítése")
        self.plotLayout.addWidget(canvas)  # QVBoxLayout pl. a grafikon helyére


    def show_waveform(self, audio_path):
        """Felvétel tabon lévő hangsáv megfelelő létrehozása és megjelenítése"""
        self.clear_layout(self.main_window.waveform_layout)

        fig, ax = plt.subplots(figsize=(6, 2), dpi=100)
        y, sr = librosa.load(audio_path, sr=None)
        duration = len(y) / sr
        time = np.linspace(0, duration, len(y))

        ax.set_xlabel('Idő [másodperc]', color=self.text_color)
        ax.set_ylabel('Amplitúdó', color=self.text_color)
        ax.set_title('Hangsáv hullámforma', color=self.text_color)
        ax.set_xlim(0, duration)
        ax.grid(True, linestyle='--', alpha=0.4, color=self.text_color)
        ax.set_facecolor(self.background_color)   # diagram háttere
        ax.plot(time, y, color=self.waveform_color, linewidth=0.8)  # hullámforma színe
        fig.patch.set_facecolor(self.waveform_color)
        ax.tick_params(axis='x', colors=self.text_color)
        ax.tick_params(axis='y', colors=self.text_color)

        ax.set_xlim(0, duration)     # teljes hossz
        ax.margins(x=0, y=0.05)      # x irányban 0 margó, y-ban egy kicsi maradjon
        plt.subplots_adjust(left=0.08, right=0.98, top=0.88, bottom=0.18)
        #fig.tight_layout()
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
