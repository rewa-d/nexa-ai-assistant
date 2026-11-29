import threading
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000
CHANNELS = 1


class AudioRecorder:
    def __init__(self, max_duration: float = 120):
        self.max_duration = max_duration
        self.frames = []
        self.stream = None
        self.recording = False
        self.paused = False
        self.sample_count = 0
        self.lock = threading.Lock()

    def callback(self, indata, frames, time_info, status):
        with self.lock:
            if not self.recording or self.paused:
                return
            remaining = int(self.max_duration * SAMPLE_RATE) - self.sample_count
            if remaining <= 0:
                self.recording = False
                raise sd.CallbackStop
            chunk = indata[:remaining].copy()
            self.frames.append(chunk)
            self.sample_count += len(chunk)
            if self.sample_count >= int(self.max_duration * SAMPLE_RATE):
                self.recording = False
                raise sd.CallbackStop

    def start(self):
        if self.stream is not None:
            raise RuntimeError("A recording session already exists.")
        self.frames = []
        self.sample_count = 0
        self.paused = False
        self.recording = True
        try:
            self.stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=CHANNELS,
                dtype="float32",
                callback=self.callback
            )
            self.stream.start()
        except Exception:
            self.cancel()
            raise

    def pause(self):
        with self.lock:
            if self.recording:
                self.paused = True

    def resume(self):
        with self.lock:
            if self.recording:
                self.paused = False

    def stop(self) -> np.ndarray:
        with self.lock:
            self.recording = False
            self.paused = False
        if self.stream is not None:
            try:
                self.stream.stop()
            finally:
                self.stream.close()
                self.stream = None
        with self.lock:
            if not self.frames:
                return np.array([], dtype=np.float32)
            audio = np.concatenate(self.frames).flatten()
            self.frames = []
            return audio

    def cancel(self):
        self.stop()
        with self.lock:
            self.frames = []
            self.sample_count = 0

    def get_duration(self) -> float:
        with self.lock:
            return self.sample_count / SAMPLE_RATE


def save_audio(audio: np.ndarray, file_path: str) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm_audio = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as audio_file:
        audio_file.setnchannels(CHANNELS)
        audio_file.setsampwidth(2)
        audio_file.setframerate(SAMPLE_RATE)
        audio_file.writeframes(pcm_audio.tobytes())
    return path