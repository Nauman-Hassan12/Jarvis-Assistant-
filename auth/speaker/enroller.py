"""
Speaker Enroller
================
CLI tool that records the authorized user's voice 3 times, averages the
embeddings, and saves the result to auth/speaker/embeddings/authorized_user.npy.

Run once per machine:
    python -m auth.speaker.enroller

The result is a 256-dim numpy array used by SpeakerVerifier at runtime.
"""

import numpy as np
import pyaudio
import time
from pathlib import Path
import structlog

logger = structlog.get_logger(__name__)

SAMPLE_RATE = 16000
CHANNELS = 1
FORMAT = pyaudio.paFloat32
CHUNK_SIZE = 1024
RECORD_DURATION_SEC = 3.0
NUM_SAMPLES = 3
ENROLLMENT_SENTENCE = (
    "Hey Jarvis, I am the authorized user and I am enrolling my voice now."
)
OUTPUT_PATH = Path("auth/speaker/embeddings/authorized_user.npy")


def record_audio(duration_sec: float) -> bytes:
    """Record fixed-duration audio from the default microphone."""
    audio = pyaudio.PyAudio()
    stream = audio.open(
        format=FORMAT, channels=CHANNELS,
        rate=SAMPLE_RATE, input=True,
        frames_per_buffer=CHUNK_SIZE,
    )
    num_chunks = int(duration_sec * SAMPLE_RATE / CHUNK_SIZE)
    frames = [stream.read(CHUNK_SIZE, exception_on_overflow=False)
              for _ in range(num_chunks)]
    stream.stop_stream()
    stream.close()
    audio.terminate()
    return b"".join(frames)


def main() -> None:
    from resemblyzer import VoiceEncoder, preprocess_wav

    print("\n" + "=" * 60)
    print("  JARVIS Voice Enrollment")
    print("=" * 60)
    print(f"\nYou will be recorded {NUM_SAMPLES} times.")
    print("Please say the following sentence clearly each time:\n")
    print(f'  "{ENROLLMENT_SENTENCE}"\n')
    print("Press ENTER when ready...")
    input()

    encoder = VoiceEncoder()
    embeddings = []

    for i in range(NUM_SAMPLES):
        print(f"\nRecording {i + 1} of {NUM_SAMPLES}...")
        for countdown in [3, 2, 1]:
            print(f"  {countdown}...")
            time.sleep(1)
        print("  🎙 Recording now — speak clearly!")
        audio_bytes = record_audio(RECORD_DURATION_SEC)
        print("  ✓ Done.")

        audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
        wav = preprocess_wav(audio_array, source_sr=SAMPLE_RATE)
        embedding = encoder.embed_utterance(wav)
        embeddings.append(embedding)

        if i < NUM_SAMPLES - 1:
            print("  Pausing 2 seconds before next recording...")
            time.sleep(2)

    # Average all embeddings for robustness
    final_embedding = np.mean(embeddings, axis=0)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    np.save(str(OUTPUT_PATH), final_embedding)

    print("\n" + "=" * 60)
    print("  Enrollment complete!")
    print(f"  Saved to: {OUTPUT_PATH}")
    print("  You can now run: python main.py")
    print("=" * 60 + "\n")
    logger.info("enrollment_complete", path=str(OUTPUT_PATH))


if __name__ == "__main__":
    main()
