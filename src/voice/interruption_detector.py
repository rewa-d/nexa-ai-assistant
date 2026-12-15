import re
import threading
from src.voice.speech_to_text import transcribe_audio
from src.voice.voice_activity import listen_until_silence

INTERRUPT_COMMANDS = {
    "stop",
    "stop speaking",
    "stop talking",
    "be quiet",
    "nexa stop",
    "nexa stop speaking",
    "nexa stop talking",
    "please stop",
    "please stop speaking",
    "that's enough"
}

END_COMMANDS = {
    "stop listening",
    "stop conversation",
    "end conversation",
    "end voice conversation",
    "stop voice conversation",
    "nexa stop listening",
    "goodbye nexa"
}

def interpret_interruption(text: str) -> str | None:
    normalized = text.lower().strip()
    normalized = normalized.replace("’", "'")
    normalized = re.sub(r"[^\w\s']", " ", normalized)
    normalized = " ".join(normalized.split())

    if normalized in END_COMMANDS:
        return "end"

    if normalized in INTERRUPT_COMMANDS:
        return "interrupt"

    return None

class InterruptionDetector:
    def __init__(self, speaker, stop_event: threading.Event):
        self.speaker = speaker
        self.stop_event = stop_event

    def listen(self) -> str | None:
        detector = self

        class PlaybackStopEvent:
            def is_set(self):
                return (
                    detector.stop_event.is_set()
                    or not detector.speaker.is_speaking()
                )

        playback_event = PlaybackStopEvent()

        while not playback_event.is_set():
            audio = listen_until_silence(
                threshold=0.015,
                silence_duration=0.6,
                max_duration=4,
                start_timeout=2,
                stop_event=playback_event
            )

            if playback_event.is_set():
                return None

            if audio.size == 0:
                continue

            transcript = transcribe_audio(
                audio,
                context="approval"
            )

            if playback_event.is_set():
                return None

            action = interpret_interruption(transcript)

            if action is not None:
                self.speaker.stop()
                return action

        return None