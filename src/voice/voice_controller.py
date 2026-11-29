from collections.abc import Callable

import numpy as np

from src.llm import generate_response
from src.voice.audio_capture import AudioRecorder
from src.voice.speech_to_text import transcribe_audio
from src.voice.text_to_speech import SpeechEngine
from src.voice.voice_activity import listen_until_silence


class VoiceController:
    def __init__(self):
        self.recorder = AudioRecorder()
        self.speaker = SpeechEngine()
        self.voice_enabled = True
        self.last_transcript = ""
        self.last_response = ""

    def start_recording(self):
        self.speaker.stop()
        self.recorder.start()

    def pause_recording(self):
        self.recorder.pause()

    def resume_recording(self):
        self.recorder.resume()

    def stop_recording(self) -> np.ndarray:
        return self.recorder.stop()

    def cancel_recording(self):
        self.recorder.cancel()

    def transcribe(self, audio: np.ndarray) -> str:
        self.last_transcript = transcribe_audio(audio)
        return self.last_transcript

    def process_command(
        self,
        command: str,
        on_tool_call: Callable | None = None,
        request_approval: Callable | None = None
    ) -> str:
        command = command.strip()
        if not command:
            return "No speech detected."

        self.last_transcript = command

        response = generate_response(
            command,
            on_tool_call=on_tool_call,
            request_approval=request_approval
        )
        self.last_response = response

        if self.voice_enabled:
            self.speaker.speak(response)

        return response

    def process_audio(
        self,
        audio: np.ndarray,
        on_tool_call: Callable | None = None,
        request_approval: Callable | None = None
    ) -> str:
        command = self.transcribe(audio)
        return self.process_command(
            command,
            on_tool_call=on_tool_call,
            request_approval=request_approval
        )

    def automatic_listen(self) -> np.ndarray:
        self.speaker.stop()
        return listen_until_silence()

    def stop_speaking(self):
        self.speaker.stop()

    def set_voice_enabled(self, enabled: bool):
        self.voice_enabled = enabled
        if not enabled:
            self.speaker.stop()

    def repeat_response(self):
        if self.last_response and self.voice_enabled:
            self.speaker.speak(self.last_response)