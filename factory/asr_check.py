"""Sanity check of narration with Whisper (sherpa-onnx): python3 -I asr_check.py <lang> <wav> "<expected text>" """
import sys, difflib
import numpy as np, soundfile as sf
import sherpa_onnx
M = "/home/claude/models/whisper/sherpa-onnx-whisper-small/small-"
lang, wav, expected = sys.argv[1], sys.argv[2], sys.argv[3]
rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M + "encoder.int8.onnx", decoder=M + "decoder.int8.onnx",
                                                 tokens=M + "tokens.txt", language=lang, task="transcribe", num_threads=2)
x, sr = sf.read(wav, dtype="float32")
if x.ndim > 1:
    x = x.mean(axis=1)
if sr != 16000:
    n = int(len(x) * 16000 / sr)
    x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
st = rec.create_stream()
try:
    st.set_option("max_tokens_per_second", "20")
except Exception as e:
    print("opt", e)
st.accept_waveform(16000, x)
rec.decode_stream(st)
got = st.result.text.strip()
ratio = difflib.SequenceMatcher(None, got.replace(" ", ""), expected.replace(" ", "")).ratio()
print("EXPECTED:", expected)
print("HEARD   :", got)
print("similarity: %.2f" % ratio)
