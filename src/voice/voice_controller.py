import re
import threading
from collections.abc import Callable

import numpy as np

from src.llm import generate_response
from src.voice.audio_capture import AudioRecorder
from src.voice.speech_to_text import transcribe_audio
from src.voice.text_to_speech import SpeechEngine
from src.voice.voice_activity import listen_until_silence
from src.voice.interruption_detector import InterruptionDetector


class VoiceController:

    def __init__(self):
        self.recorder = AudioRecorder()
        self.speaker = SpeechEngine()
        self.voice_enabled = True
        self.last_transcript = ""
        self.last_response = ""
        self.stop_event = threading.Event()
        self.session_active = False

        self.interruption_detector = InterruptionDetector(
            self.speaker,
            self.stop_event
        )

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

        if self.voice_enabled and not self.stop_event.is_set():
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

        return listen_until_silence(
            stop_event=self.stop_event
        )

    def stop_speaking(self):
        self.speaker.stop()

    def set_voice_enabled(self, enabled: bool):
        self.voice_enabled = enabled

        if not enabled:
            self.speaker.stop()

    def repeat_response(self):
        if self.last_response and self.voice_enabled:
            self.speaker.speak(self.last_response)

    def is_stop_command(self, command: str) -> bool:
        normalized = re.sub(
            r"[^\w\s]",
            "",
            command.lower()
        )

        normalized = " ".join(normalized.split())

        stop_commands = {
            "stop",
            "stop nexa",
            "nexa stop",
            "stop listening",
            "stop conversation",
            "stop voice conversation",
            "end conversation",
            "end voice conversation",
            "goodbye nexa",
            "nexa goodbye",
            "hey nexa stop",
            "hey nexa stop listening",
            "nexa stop listening",
            "thank you nexa goodbye"
        }

        return normalized in stop_commands

    def wait_for_speech(self):
        while self.speaker.is_speaking():
            if self.stop_event.wait(0.1):
                self.speaker.stop()
                break

    def speak_with_interruption(
        self,
        response: str
    ) -> str | None:
        if not self.voice_enabled or self.stop_event.is_set():
            return None

        self.speaker.speak(response)

        try:
            action = self.interruption_detector.listen()

        except Exception as error:
            print(f"[INTERRUPTION ERROR] {error}")
            self.wait_for_speech()
            return None

        if self.stop_event.is_set():
            self.speaker.stop()
            return None

        if action == "end":
            self.stop_conversation()

        elif action == "interrupt":
            self.speaker.stop()

        return action

    def stop_conversation(self):
        self.stop_event.set()
        self.speaker.stop()

    def run_conversation(
        self,
        on_status: Callable | None = None,
        on_transcript: Callable | None = None,
        on_response: Callable | None = None,
        on_tool_call: Callable | None = None,
        request_approval: Callable | None = None,
        review_email: Callable | None = None
    ):
        if self.session_active:
            raise RuntimeError(
                "A voice conversation is already active."
            )

        self.session_active = True

        def report_status(status: str):
            if on_status is not None:
                on_status(status)

        def guarded_approval(description: str) -> bool:
            if self.stop_event.is_set() or request_approval is None:
                return False

            approved = request_approval(description)

            return approved and not self.stop_event.is_set()

        def guarded_email_review(draft):
            if self.stop_event.is_set() or review_email is None:
                return None

            reviewed_draft = review_email(draft)

            if self.stop_event.is_set():
                return None

            return reviewed_draft

        try:
            while not self.stop_event.is_set():
                report_status("Listening...")

                audio = self.automatic_listen()

                if self.stop_event.is_set():
                    break

                if audio.size == 0:
                    continue

                report_status("Transcribing...")

                command = self.transcribe(audio)

                if self.stop_event.is_set():
                    break

                if not command.strip():
                    continue

                if on_transcript is not None:
                    on_transcript(command)

                if self.is_stop_command(command):
                    farewell = "Voice conversation ended."

                    if on_response is not None:
                        on_response(farewell)

                    report_status("Speaking...")

                    if self.voice_enabled:
                        self.speaker.speak(farewell)
                        self.wait_for_speech()

                    break

                report_status("Thinking...")

                response = generate_response(
                    command,
                    on_tool_call=on_tool_call,
                    request_approval=guarded_approval,
                    review_email=guarded_email_review
                )

                if self.stop_event.is_set():
                    break

                self.last_response = response

                if on_response is not None:
                    on_response(response)

                if self.voice_enabled:
                    report_status("Speaking...")

                    action = self.speak_with_interruption(
                        response
                    )

                    if action == "end":
                        if on_response is not None:
                            on_response(
                                "Voice conversation ended."
                            )

                        break

                    if action == "interrupt":
                        print("[VOICE] Speech interrupted by user.")

        finally:
            self.speaker.stop()
            self.session_active = False
            self.stop_event.set()
            report_status("Ready")