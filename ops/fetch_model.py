"""Fetch checksum-verified MiniLM assets for offline inference."""

import hashlib
import sys
from pathlib import Path
from urllib.request import urlopen

REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
BASE = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REVISION}"
FILES = {"tokenizer.json": "tokenizer.json", "model.onnx": "onnx/model_quint8_avx2.onnx"}


def main():
    output = Path(sys.argv[1] if len(sys.argv) > 1 else "model")
    output.mkdir(parents=True, exist_ok=True)
    checksums = Path(__file__).with_name("model.sha256").read_text().splitlines()
    for entry in checksums:
        digest, name = entry.split()
        path = output / name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            continue
        with urlopen(f"{BASE}/{FILES[name]}", timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch for {name}")
        path.write_bytes(data)
        print(f"Verified {name}")


if __name__ == "__main__":
    main()
