import re
import threading
import mlx_whisper
import numpy as np
from src.voice.speech_to_text import MODEL_NAME
from src.voice.voice_activity import listen_until_silence

WAKE_PATTERN = re.compile(r"^hey[\s,]+nexa\b[\s,.:!?-]*", re.IGNORECASE)


def detect_wake_word(text: str) -> tuple[bool, str]:
    text = text.strip()
    match = WAKE_PATTERN.match(text)
    if not match:
        return False, ""
    return True, text[match.end():].strip()


class WakeWordDetector:
    def __init__(self):
        self.stop_event = threading.Event()
        self.active = False

    def transcribe(self, audio: np.ndarray) -> str:
        if audio is None or audio.size == 0:
            return ""
        audio = np.asarray(audio, dtype=np.float32).flatten()
        if not np.all(np.isfinite(audio)):
            return ""
        if audio.size < 8000:
            return ""
        rms = float(np.sqrt(np.mean(np.square(audio))))
        if rms < 0.005:
            return ""
        result = mlx_whisper.transcribe(
            audio,
            path_or_hf_repo=MODEL_NAME,
            language="en",
            temperature=0.0,
            condition_on_previous_text=False,
            initial_prompt=None,
            no_speech_threshold=0.5,
            logprob_threshold=-0.6,
            compression_ratio_threshold=2.0
        )
        segments = result.get("segments", [])
        accepted = []
        for segment in segments:
            text = segment.get("text", "").strip()
            if not text:
                continue
            if segment.get("no_speech_prob", 1.0) > 0.5:
                return ""
            if segment.get("avg_logprob", -1.0) < -0.6:
                return ""
            if segment.get("compression_ratio", 0.0) > 2.0:
                return ""
            accepted.append(text)
        return " ".join(accepted).strip()

    def listen(self, on_status=None, on_transcript=None):
        if self.active:
            raise RuntimeError("Wake-word detection is already active.")
        self.active = True
        try:
            if on_status:
                on_status("Waiting for Hey NEXA...")
            while not self.stop_event.is_set():
                audio = listen_until_silence(
                    threshold=0.012,
                    silence_duration=1.0,
                    max_duration=10,
                    start_timeout=5,
                    stop_event=self.stop_event
                )
                if self.stop_event.is_set():
                    break
                if audio.size == 0:
                    continue
                transcript = self.transcribe(audio)
                if self.stop_event.is_set():
                    break
                if not transcript:
                    continue
                if on_transcript:
                    on_transcript(transcript)
                detected, command = detect_wake_word(transcript)
                if detected:
                    return command
            return None
        finally:
            self.active = False

    def stop(self):
        self.stop_event.set()