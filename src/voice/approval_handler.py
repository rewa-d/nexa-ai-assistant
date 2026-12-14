from collections.abc import Callable

from src.voice.voice_activity import listen_until_silence
from src.voice.speech_to_text import transcribe_audio
from src.voice.voice_permissions import interpret_confirmation


class ApprovalHandler:
    def __init__(self, controller):
        self.controller = controller

    def request(
        self,
        description: str,
        request,
        on_status: Callable,
        on_transcript: Callable,
    ) -> bool:
        controller = self.controller

        class CombinedStopEvent:
            def is_set(self):
                return (
                    controller.stop_event.is_set()
                    or request.event.is_set()
                )

        stop_event = CombinedStopEvent()

        def speak(message: str):
            if stop_event.is_set():
                return

            if controller.voice_enabled:
                controller.speaker.speak(message)

                while controller.speaker.is_speaking():
                    if stop_event.is_set():
                        controller.speaker.stop()
                        break

                    request.event.wait(0.1)

        try:
            for attempt in range(2):
                if stop_event.is_set():
                    break

                on_status("Speaking...")

                if attempt == 0:
                    speak(
                        f"{description} "
                        "Please say Yes, allow, or Cancel."
                    )
                else:
                    speak(
                        "I did not understand your confirmation. "
                        "Please say Yes, allow, or Cancel."
                    )

                if stop_event.is_set():
                    break

                on_status("Listening for approval...")

                audio = listen_until_silence(
                    threshold=0.008,
                    silence_duration=1.2,
                    max_duration=12,
                    start_timeout=8,
                    stop_event=stop_event,
                )

                if stop_event.is_set():
                    break

                if audio.size == 0:
                    request.resolve(False)
                    break

                on_status("Transcribing...")

                transcript = transcribe_audio(audio)

                if stop_event.is_set():
                    break

                if transcript:
                    on_transcript(transcript)

                decision = interpret_confirmation(transcript)

                if decision is not None:
                    request.resolve(decision)
                    break

            return (
                request.approved
                and not controller.stop_event.is_set()
            )

        finally:
            request.resolve(False)
            controller.speaker.stop()
            on_status("Thinking...")