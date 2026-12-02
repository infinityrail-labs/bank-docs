"""Spoken narration for the demo videos, made offline. Two voices are supported; Kokoro sounds more natural.

Every caption the video shows is also spoken. The voice never leaves this computer.

Kokoro (preferred, Apache-2.0 model, https://github.com/thewh1teagle/kokoro-onnx). Setup (once):
    sudo apt install espeak-ng            # the pip copy of espeak is broken, so the system one is used
    python3 -m venv ~/kokoro-env && ~/kokoro-env/bin/pip install kokoro-onnx soundfile
    mkdir -p ~/kokoro && cd ~/kokoro
    curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx   # 325 MB
    curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin    # 28 MB
Then record with:
    KOKORO_PY=~/kokoro-env/bin/python KOKORO_DIR=~/kokoro KOKORO_VOICE=af_heart python3 capture/videos.py

Piper (fallback). Setup (once):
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
KOKORO_PY = os.environ.get("KOKORO_PY")
KOKORO_DIR = os.environ.get("KOKORO_DIR")
KOKORO_VOICE = os.environ.get("KOKORO_VOICE", "af_heart")
_kokoro = None
_dir = Path(tempfile.mkdtemp(prefix="narration-"))


def enabled():
    return bool(KOKORO_PY and KOKORO_DIR) or bool(PIPER_PY and PIPER_VOICE)


def _kokoro_proc():
    """One long-running helper, so the 325 MB model is loaded once, not for every sentence."""
    global _kokoro
    if _kokoro is None:
        _kokoro = subprocess.Popen([KOKORO_PY, str(Path(__file__).with_name("kokoro_say.py"))], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, text=True, env={**os.environ, "KOKORO_DIR": KOKORO_DIR})
        assert _kokoro.stdout.readline().strip() == "ready"
    return _kokoro


def spoken(text):
    """Captions use symbols a voice would read badly; say them in words."""
    return (text.replace("Ctrl+K", "control K").replace("MPIN", "M pin").replace("UPI", "U P I")
            .replace("IMPS", "I M P S").replace("NEFT", "N E F T").replace("RTGS", "R T G S")
            .replace("@fail", "at fail").replace("@pending", "at pending").replace("@timeout", "at timeout")
            .replace("2FA", "two factor"))


def speak(text):
    """Turn a caption into a .wav file. Returns (path, seconds)."""
    wav = _dir / (hashlib.sha1(text.encode()).hexdigest()[:16] + ".wav")
    if not wav.exists() and KOKORO_PY and KOKORO_DIR:
        p = _kokoro_proc()
        p.stdin.write(f"{KOKORO_VOICE}\t{wav}\t{spoken(text)}\n")
        p.stdin.flush()
        assert p.stdout.readline().strip() == "ok"
    elif not wav.exists():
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
