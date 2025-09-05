import librosa
import numpy as np
import os
from scipy.spatial.distance import cdist
from librosa.sequence import dtw

SAMPLE_RATE = 22050
SEGMENT_DURATION = 0.1
SAMPLE_FOLDER = "samples"

def extract_mfcc(y, sr):
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13).T
    chroma = librosa.feature.chroma_stft(y=y, sr=sr).T
    spectral_contrast = librosa.feature.spectral_contrast(y=y, sr=sr).T

    # az összes jellemző összeillesztése idő mentén (frames, features)
    min_len = min(len(mfcc), len(chroma), len(spectral_contrast))
    combined = np.hstack([
        mfcc[:min_len],
        chroma[:min_len],
        spectral_contrast[:min_len]
    ])
    return combined

def load_samples(sample_root_folder):
    samples = {}
    for drum_type in os.listdir(sample_root_folder):
        drum_folder = os.path.join(sample_root_folder, drum_type)
        if os.path.isdir(drum_folder):
            mfcc_list = []
            for filename in os.listdir(drum_folder):
                if filename.endswith((".wav", ".mp3")):
                    filepath = os.path.join(drum_folder, filename)
                    y, sr = librosa.load(filepath, sr=SAMPLE_RATE)
                    y = librosa.util.normalize(y)
                    mfcc = extract_mfcc(y, sr)
                    mfcc_list.append(mfcc)
            samples[drum_type] = mfcc_list
    return samples

def match_segment_to_samples(segment_mfcc, samples):
    # best_label = None
    # best_score = float('inf')
    # for label, mfcc_list in samples.items():
    #     for sample_mfcc in mfcc_list:
    #         min_len = min(len(segment_mfcc), len(sample_mfcc))
    #         dist = cdist(segment_mfcc[:min_len], sample_mfcc[:min_len], metric='euclidean')
    #         score = np.mean(dist)
    #         if score < best_score:
    #             best_score = score
    #             best_label = label
    # return best_label, best_score

    best_label = None
    best_score = float('inf')

    for label, mfcc_list in samples.items():
        for sample_mfcc in mfcc_list:
            # igazítsuk a két mátrixot hosszuk szerint
            min_len = min(len(segment_mfcc), len(sample_mfcc))
            seg = segment_mfcc[:min_len]
            ref = sample_mfcc[:min_len]

            # DTW számítás
            cost, wp = dtw(seg.T, ref.T, metric='euclidean')
            score = cost[-1, -1] / wp.shape[0]  # normalizált DTW költség

            if score < best_score:
                best_score = score
                best_label = label

    return best_label, best_score

def analyze_long_file(audio_path, samples_folder):
    y, sr = librosa.load(audio_path, sr=SAMPLE_RATE)
    onset_frames = librosa.onset.onset_detect(y=y, sr=sr)
    onset_times = librosa.frames_to_time(onset_frames, sr=sr)
    
    samples = load_samples(samples_folder)
    results = []

    for onset_time in onset_times:
        offset = 0.01  # 30 ms előtolás
        start_time = max(0, onset_time - offset)
        start_sample = int(start_time * sr)
        end_sample = start_sample + int(SEGMENT_DURATION * sr)

        y_segment = y[start_sample:end_sample]
        if len(y_segment) < int(SEGMENT_DURATION * sr * 0.9):
            continue  # ha túl rövid, kihagyjuk

        mfcc = extract_mfcc(y_segment, sr)
        label, score = match_segment_to_samples(mfcc, samples)
        results.append((onset_time, label, score))

    return results

if __name__ == "__main__":
    results = analyze_long_file("sounds/drums4tums.mp3", "samples")

    for time, label, score in results:
        print(f"{time:.2f}s: {label} (score: {score:.2f})")