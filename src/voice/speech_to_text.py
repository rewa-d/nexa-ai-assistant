import mlx_whisper
import numpy as np

MODEL_NAME = "mlx-community/whisper-medium-mlx"

GENERAL_PROMPT = (
    "NEXA, Neural Executive Assistant. "
    "macOS applications include Calculator, Notes, "
    "Safari, Finder, Calendar and TextEdit. "
    "Australian English."
)


def extract_transcript(result: dict, context: str) -> str:
    segments = result.get("segments", [])
    accepted = []

    for segment in segments:
        text = segment.get("text", "").strip()
        confidence = segment.get("avg_logprob", -1.0)
        no_speech = segment.get("no_speech_prob", 0.0)

        if not text:
            continue

        if no_speech > 0.6:
            continue

        if context == "approval" and confidence < -0.6:
            return ""

        if confidence < -1.0:
            continue

        accepted.append(text)

    return " ".join(accepted).strip()


def transcribe_audio(
    audio: np.ndarray,
    language: str = "en",
    context: str = "general"
) -> str:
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
        initial_prompt=(
            None if context == "approval" else GENERAL_PROMPT
        ),
        no_speech_threshold=0.6,
        logprob_threshold=-1.0,
        compression_ratio_threshold=2.4
    )

    return extract_transcript(result, context)


def transcribe_file(
    file_path: str,
    language: str = "en"
) -> str:
    result = mlx_whisper.transcribe(
        file_path,
        path_or_hf_repo=MODEL_NAME,
        language=language,
        temperature=0.0,
        condition_on_previous_text=False,
        initial_prompt=GENERAL_PROMPT,
        no_speech_threshold=0.6,
        logprob_threshold=-1.0,
        compression_ratio_threshold=2.4
    )

    return extract_transcript(result, "general")