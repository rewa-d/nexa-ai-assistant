import threading
from collections import deque

import numpy as np
import sounddevice as sd

from src.voice.audio_capture import SAMPLE_RATE, CHANNELS


def calculate_rms(audio: np.ndarray) -> float:
    if audio.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(audio))))


def listen_until_silence(
    threshold: float = 0.008,
    silence_duration: float = 2.5,
    max_duration: float = 60,
    start_timeout: float = 10,
    stop_event: threading.Event | None = None
) -> np.ndarray:
    block_duration = 0.1
    block_size = int(SAMPLE_RATE * block_duration)
    pre_roll = deque(maxlen=5)
    frames = []
    speech_started = False
    silent_blocks = 0
    elapsed_blocks = 0

    if stop_event is not None and stop_event.is_set():
        return np.array([], dtype=np.float32)

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="float32",
        blocksize=block_size
    ) as stream:
        while elapsed_blocks * block_duration < max_duration:
            if stop_event is not None and stop_event.is_set():
                return np.array([], dtype=np.float32)

            audio, overflowed = stream.read(block_size)
            elapsed_blocks += 1
            level = calculate_rms(audio)

            if not speech_started:
                pre_roll.append(audio.copy())

                if level >= threshold:
                    speech_started = True
                    frames.extend(pre_roll)
                    silent_blocks = 0
                elif elapsed_blocks * block_duration >= start_timeout:
                    break

                continue

            frames.append(audio.copy())

            if level >= threshold:
                silent_blocks = 0
            else:
                silent_blocks += 1

            if silent_blocks * block_duration >= silence_duration:
                break

    if stop_event is not None and stop_event.is_set():
        return np.array([], dtype=np.float32)

    if not speech_started or not frames:
        return np.array([], dtype=np.float32)

    return np.concatenate(frames).flatten()