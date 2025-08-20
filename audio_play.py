from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtCore import QUrl
import os


class AudioPlayer:
    def __init__(self, main_window, filename="", sound_folder = os.path.join(os.getcwd(), "sounds")):
        self.player = QMediaPlayer()
        self.player.setNotifyInterval(100)

        self.main_window = main_window
        self.filename = filename
        self.sound_folder = sound_folder


    def toggle_playback(self):
        if self.player.state() == QMediaPlayer.PlayingState:
            self.player.pause()
            if self.main_window.play_btn:
                self.main_window.play_btn.setText("Lejátszás")
        else:
            self.player.play()
            if self.main_window.play_btn:
                self.main_window.play_btn.setText("Szünet")

    def set_slider_range(self, duration):
        if self.main_window.position_slider:
            self.main_window.position_slider.setRange(0, duration)

    def update_slider(self, position):
        if self.main_window.position_slider:
            self.main_window.position_slider.setValue(position)
        self.update_time_label(position)

    def seek_position(self, position):
        self.player.setPosition(position)

    def update_time_label(self, ms):
        if self.main_window.time_lbl:
            seconds = ms // 1000
            mins = seconds // 60
            secs = seconds % 60
            self.main_window.time_lbl.setText(f"{mins:02}:{secs:02}")

    def handle_media_status(self, status):
        if status == QMediaPlayer.EndOfMedia:
            if self.main_window.play_btn:
                self.main_window.play_btn.setText("Lejátszás")
            self.player.setPosition(0)
            