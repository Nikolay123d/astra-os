"""Local Russian GigaAM v3 E2E CTC worker, CPython 3.14 x64, Windows CPU.

The installer verifies all four pins and merges both wheels into folder/lib.
Only the caller sends audio, as length-prefixed 16 kHz mono PCM16LE.
"""
from functools import lru_cache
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
    return engine, np, handle


def decode(folder: Path, pcm: bytes) -> str:
    """An empty frame loads the recognizer. All audio stays in memory."""
    if len(pcm) > MAX_FRAME or len(pcm) % 2:
        raise ValueError("Invalid PCM frame")
    engine, np, _handle = _load(Path(folder).resolve())
    if not pcm:
        return ""
    stream = engine.create_stream()
    stream.accept_waveform(16000, np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768)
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

