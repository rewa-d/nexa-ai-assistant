import re
import subprocess
import threading


def prepare_speech(text: str) -> str:
    text = re.sub(r"```.*?```", "Code is available on screen.", text, flags=re.DOTALL)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"https?://\S+", "link", text)
    text = re.sub(r"[*#`_]", "", text)
    return text.strip()


class SpeechEngine:
    def __init__(self, voice: str = "Karen", rate: int = 190):
        self.voice = voice
        self.rate = rate
        self.process = None
        self.lock = threading.Lock()

    def speak(self, text: str):
        text = prepare_speech(text)
        if not text:
            return

        self.stop()

        with self.lock:
            self.process = subprocess.Popen(
                ["say", "-v", self.voice, "-r", str(self.rate), "-f", "-"],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                text=True
            )
            try:
                self.process.stdin.write(text)
                self.process.stdin.close()
            except BrokenPipeError:
                pass

    def stop(self):
        with self.lock:
            if self.process is not None:
                if self.process.poll() is None:
                    self.process.terminate()
                    try:
                        self.process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        self.process.kill()
                        self.process.wait()
                self.process = None

    def is_speaking(self) -> bool:
        with self.lock:
            return self.process is not None and self.process.poll() is None

    def set_voice(self, voice: str):
        self.voice = voice

    def set_rate(self, rate: int):
        if not 80 <= rate <= 300:
            raise ValueError("Speech rate must be between 80 and 300.")
        self.rate = rate

    @staticmethod
    def available_voices() -> str:
        result = subprocess.run(
            ["say", "-v", "?"],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout