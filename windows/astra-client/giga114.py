"""Local Russian GigaAM v3 E2E CTC worker, CPython 3.14 x64, Windows CPU.

The installer verifies all four pins and merges both wheels into folder/lib.
Only the caller sends audio, as length-prefixed 16 kHz mono PCM16LE.
"""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import sys

BASE = ("https://huggingface.co/csukuangfj/sherpa-onnx-nemo-ctc-punct-giga-am-v3-russian-2025-12-16"
        "/resolve/4fb5407ff028a69fec516cdf4c10fac9ddea7c16/")
ASSETS = {
    "model.int8.onnx": (BASE + "model.int8.onnx",
        "d5fea8df94263c285e54b21e5774b707c707192d3bdbeffd7b1eb07fb6743b35", 224893661),
    "tokens.txt": (BASE + "tokens.txt",
        "142de7570b3de5b3035ce111a89c228e80e6085273731d944093ddf24fa539cd", 2007),
    "sherpa_onnx.whl": (
        "https://files.pythonhosted.org/packages/f1/4c/fe3f65b1b81153c3d986c2216cb30830baa1a1ba23546282e54937b5f57b/sherpa_onnx-2.0.4-cp314-cp314-win_amd64.whl",
        "750c9ebaddfb3de27e27dd78385d8a0dea9f8c333f4678e8aa05f959150983f5", 2920803),
    "sherpa_onnx_core.whl": (
        "https://files.pythonhosted.org/packages/17/1c/c257f40d17c228c627961f7d65fbb2aa4397c7393cb6779b99eeb32f9947/sherpa_onnx_core-2.0.4-py3-none-win_amd64.whl",
        "c4ae7a06bedc35b52f1278c2dbddd5d33758ae0573a11357bcf87577c8502574", 18346926),
}
MAX_FRAME = 45 * 16000 * 2
VAD_SHA256 = "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31"


def _speech_detector(sh):
    """Run Silero inside the existing local Sherpa worker, never in the UI."""
    root = Path(__file__).resolve().parent
    for base in (root, Path(sys.executable).resolve().parent.parent, root.parent):
        model = base / "silero_vad.onnx"
        if model.is_file() and not model.is_symlink() and model.stat().st_size == 2204103:
            if hashlib.sha256(model.read_bytes()).hexdigest() == VAD_SHA256:
                break
    else:
        raise RuntimeError("Missing or damaged Silero VAD")
    cfg = sh.VadModelConfig()
    cfg.silero_vad.model = str(model)
    cfg.silero_vad.threshold = .4
    cfg.silero_vad.min_speech_duration = .14
    cfg.silero_vad.min_silence_duration = .30
    cfg.silero_vad.max_speech_duration = 17.
    cfg.num_threads = 1
    return sh.VoiceActivityDetector(cfg, buffer_size_in_seconds=46)


@lru_cache(maxsize=1)
def _load(folder: Path):
    lib = folder / "lib"
    dll_dir = lib / "sherpa_onnx" / "lib"
    os.environ.update(OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="2")
    for base in (Path(__file__).resolve().parent, Path(sys.executable).resolve().parent.parent):
        if (base / "speech" / "numpy").is_dir():
            sys.path.insert(0, str(base / "speech"))
            break
    sys.path.insert(0, str(lib))
    handle = os.add_dll_directory(str(dll_dir)) if os.name == "nt" else None
    import numpy as np
    import sherpa_onnx as sh

    if Path(sh.__file__).resolve().parent != lib / "sherpa_onnx":
        raise RuntimeError("Unexpected sherpa-onnx package")
    engine = sh.OfflineRecognizer.from_nemo_ctc(
        model=str(folder / "model.int8.onnx"), tokens=str(folder / "tokens.txt"),
        num_threads=2, sample_rate=16000, feature_dim=64, provider="cpu")
    return engine, np, handle, _speech_detector(sh)


def decode(folder: Path, pcm: bytes) -> str:
    """An empty frame loads the recognizer. All audio stays in memory."""
    if len(pcm) > MAX_FRAME or len(pcm) % 2:
        raise ValueError("Invalid PCM frame")
    engine, np, _handle, vad = _load(Path(folder).resolve())
    if not pcm:
        return ""
    samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
    peak = float(np.abs(samples).max())
    if peak < .0012:
        return ""
    if peak < .1:
        samples *= min(12., .1 / peak)
    # VAD is a gate, not a crop. Preserve initial consonants, pauses and tails.
    vad.reset()
    try:
        for i in range(0, len(samples), 512):
            vad.accept_waveform(samples[i:i+512])
            if not vad.empty():
                break
        vad.flush()
        if vad.empty():
            return ""
    finally:
        vad.reset()
    stream = engine.create_stream()
    stream.accept_waveform(16000, samples)
    engine.decode_stream(stream)
    return stream.result.text.strip()


def serve(folder: Path) -> int:
    source, target = sys.stdin.buffer, sys.stdout.buffer
    _load(folder.resolve())
    while header := source.read(4):
        size = int.from_bytes(header, "little")
        if len(header) != 4 or size > MAX_FRAME or size % 2:
            return 2
        pcm = source.read(size)
        if len(pcm) != size:
            return 2
        result = decode(folder, pcm)
        target.write(json.dumps(result, ensure_ascii=False).encode("utf-8") + b"\n")
        target.flush()
        del pcm, result
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--serve":
        raise SystemExit(2)
    try:
        raise SystemExit(serve(Path(sys.argv[2])))
    except Exception:
        raise SystemExit(1) from None

