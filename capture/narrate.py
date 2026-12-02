"""Spoken narration for the demo videos, made offline with Piper (https://github.com/OHF-Voice/piper1-gpl).

Every caption the video shows is also spoken. The voice never leaves this computer.

Setup (once):
    python3 -m venv ~/piper-env && ~/piper-env/bin/pip install piper-tts
    mkdir -p ~/piper-voices && cd ~/piper-voices && ~/piper-env/bin/python -m piper.download_voices en_US-ljspeech-medium
Then record with:
    PIPER_PY=~/piper-env/bin/python PIPER_VOICE=~/piper-voices/en_US-ljspeech-medium.onnx python3 capture/videos.py

The voice is "LJ Speech", a public-domain recording. If you swap in another voice, read its licence first.
Without PIPER_PY and PIPER_VOICE the videos are made silent, exactly as before.
"""
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

PIPER_PY = os.environ.get("PIPER_PY")
PIPER_VOICE = os.environ.get("PIPER_VOICE")
_dir = Path(tempfile.mkdtemp(prefix="narration-"))


def enabled():
    return bool(PIPER_PY and PIPER_VOICE)


def spoken(text):
    """Captions use symbols a voice would read badly; say them in words."""
    return (text.replace("Ctrl+K", "control K").replace("MPIN", "M pin").replace("UPI", "U P I")
            .replace("IMPS", "I M P S").replace("NEFT", "N E F T").replace("RTGS", "R T G S")
            .replace("@fail", "at fail").replace("@pending", "at pending").replace("@timeout", "at timeout")
            .replace("2FA", "two factor"))


def speak(text):
    """Turn a caption into a .wav file. Returns (path, seconds)."""
    wav = _dir / (hashlib.sha1(text.encode()).hexdigest()[:16] + ".wav")
    if not wav.exists():
        subprocess.run([PIPER_PY, "-m", "piper", "-m", PIPER_VOICE, "-f", str(wav), "--", spoken(text)],
                       check=True, capture_output=True)
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                                   check=True, capture_output=True, text=True).stdout)
    return wav, seconds


def mix_into(video, events, first_frame_time):
    """Lay each spoken caption onto the silent video at the moment its caption appeared. events: [(time, wav)]."""
    if not events:
        return
    out = Path(video).with_suffix(".narrated.mp4")
    inputs, filters, labels = ["-i", str(video)], [], []
    for i, (when, wav) in enumerate(events, start=1):
        inputs += ["-i", str(wav)]
        delay = max(int((when - first_frame_time) * 1000), 0)
        filters.append(f"[{i}:a]adelay={delay}|{delay}[a{i}]")
        labels.append(f"[a{i}]")
    filters.append("".join(labels) + f"amix=inputs={len(events)}:normalize=0:dropout_transition=0,volume=1.5,alimiter=limit=0.9:level=0[voice]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[voice]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
    out.replace(video)
