"""Extract a Whisper-friendly audio track with ffmpeg."""
import subprocess
from pathlib import Path


def has_audio_stream(video_path: Path) -> bool:
    """True if the file has at least one audio stream (silent screen recordings don't)."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
         "stream=index", "-of", "csv=p=0", str(video_path)],
        check=True, capture_output=True, text=True,
    ).stdout
    return bool(out.strip())


def extract_audio(video_path: Path, work_dir: Path) -> Path:
    out_path = work_dir / "audio.wav"
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vn",                 # drop the video stream
        "-ar", "16000",        # 16 kHz sample rate (optimal for Whisper)
        "-ac", "1",            # mono
        "-c:a", "pcm_s16le",   # uncompressed 16-bit PCM
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    return out_path
