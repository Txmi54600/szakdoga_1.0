import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import librosa
import numpy as np

class WaveformPlot(FigureCanvas):
    def __init__(self, wav_path, parent=None):
        self.fig, self.ax = plt.subplots(figsize=(6, 2), dpi=100)
        super(WaveformPlot, self).__init__(self.fig)
        self.setParent(parent)
        self.plot_waveform(wav_path)

    def plot_waveform(self, wav_path):
        self.ax.clear()

        y, sr = librosa.load(wav_path, sr=None)
        duration = len(y) / sr
        time = np.linspace(0, duration, len(y))

        self.ax.plot(time, y, color='black', linewidth=0.8)
        self.ax.set_xlabel('Idő [másodperc]')
        self.ax.set_ylabel('Amplitúdó')
        self.ax.set_title('Hangsáv hullámforma')

        self.ax.set_xlim(0, duration)
        self.ax.grid(True, linestyle='--', alpha=0.4)

        self.fig.tight_layout()
        self.draw()
