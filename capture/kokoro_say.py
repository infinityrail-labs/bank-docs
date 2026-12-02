"""Helper run inside the Kokoro virtualenv. Reads 'voice<TAB>out.wav<TAB>text' lines on stdin, writes the wav, answers 'ok'.

Kept apart from narrate.py so the recorder does not need onnxruntime installed.
"""
import os
import sys

import soundfile as sf
from kokoro_onnx import EspeakConfig, Kokoro

d = os.environ["KOKORO_DIR"]
# Use the system espeak-ng: the copy bundled with the pip package has a build-machine path baked in and fails.
cfg = EspeakConfig(lib_path=os.environ.get("ESPEAK_LIB", "/usr/lib/x86_64-linux-gnu/libespeak-ng.so.1"),
                   data_path=os.environ.get("ESPEAK_DATA", "/usr/lib/x86_64-linux-gnu/espeak-ng-data"))
k = Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"), espeak_config=cfg)
print("ready", flush=True)
for line in sys.stdin:
    voice, out, text = line.rstrip("\n").split("\t", 2)
    audio, sr = k.create(text, voice=voice, speed=float(os.environ.get("KOKORO_SPEED", "1.0")), lang="en-us")
    sf.write(out, audio, sr)
    print("ok", flush=True)
