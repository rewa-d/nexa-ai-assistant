import mlx_whisper
import numpy as np

MODEL_NAME = "mlx-community/whisper-medium-mlx"
SAMPLE_RATE = 16000

GENERAL_PROMPT = (
    "A conversation between a user and a personal AI assistant "
    "named NEXA, using natural English."
)


def prepare_audio(audio: np.ndarray) -> np.ndarray:
    if audio is None or audio.size == 0:
        return np.array([], dtype=np.float32)

    audio = np.asarray(audio, dtype=np.float32).flatten()

    if not np.all(np.isfinite(audio)):
        raise ValueError("Audio contains invalid samples.")

    audio = audio - np.mean(audio)
    peak = float(np.max(np.abs(audio)))

    if peak < 0.001:
        return np.array([], dtype=np.float32)

    if peak < 0.5:
        gain = min(0.5 / peak, 8.0)
        audio = audio * gain

    audio = np.clip(audio, -1.0, 1.0)

    padding = np.zeros(
        int(SAMPLE_RATE * 0.25),
        dtype=np.float32
    )

    return np.concatenate(
        (padding, audio, padding)
    ).astype(np.float32)


def extract_transcript(result: dict, context: str) -> str:
    segments = result.get("segments", [])
    accepted = []

    for segment in segments:
        text = segment.get("text", "").strip()
        confidence = segment.get("avg_logprob", -1.0)
        no_speech = segment.get("no_speech_prob", 0.0)

        if not text:
            continue

        if context == "approval":
            if confidence < -0.6 or no_speech > 0.6:
                return ""

        if no_speech > 0.6 and confidence < -1.0:
            return ""

        if confidence < -1.0:
            return ""

        accepted.append(text)

    return " ".join(accepted).strip()


def transcribe_audio(
    audio: np.ndarray,
    language: str = "en",
    context: str = "general"
) -> str:
    audio = prepare_audio(audio)

    if audio.size == 0:
        return ""

    result = mlx_whisper.transcribe(
        audio,
        path_or_hf_repo=MODEL_NAME,
        language=language,
        task="transcribe",
        temperature=(
            0.0 if context == "approval"
            else (0.0, 0.2, 0.4)
        ),
        condition_on_previous_text=False,
        initial_prompt=(
            None if context == "approval"
            else GENERAL_PROMPT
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
        task="transcribe",
        temperature=(0.0, 0.2, 0.4),
        condition_on_previous_text=False,
        initial_prompt=GENERAL_PROMPT,
        no_speech_threshold=0.6,
        logprob_threshold=-1.0,
        compression_ratio_threshold=2.4
    )

    return extract_transcript(result, "general")