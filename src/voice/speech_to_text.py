import mlx_whisper
import numpy as np

MODEL_NAME = "mlx-community/whisper-small-mlx"


def transcribe_audio(audio: np.ndarray, language: str = "en") -> str:
    if audio is None or audio.size == 0:
        return ""

    audio = np.asarray(audio, dtype=np.float32).flatten()

    if not np.all(np.isfinite(audio)):
        raise ValueError("Audio contains invalid samples.")

    if np.max(np.abs(audio)) < 0.001:
        return ""

    result = mlx_whisper.transcribe(
        audio,
        path_or_hf_repo=MODEL_NAME,
        language=language,
        temperature=0.0,
        condition_on_previous_text=False,
        initial_prompt="NEXA, Neural Executive Assistant."
    )
    return result.get("text", "").strip()


def transcribe_file(file_path: str, language: str = "en") -> str:
    result = mlx_whisper.transcribe(
        file_path,
        path_or_hf_repo=MODEL_NAME,
        language=language,
        temperature=0.0,
        condition_on_previous_text=False,
        initial_prompt="NEXA, Neural Executive Assistant."
    )
    return result.get("text", "").strip()