"""Inspect Ribbon's exported PNGs with Keshin2D partsgen/tools/parts_audit.py."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("parts_audit", type=Path)
parser.add_argument("built", type=Path, help="Studio built directory, including sprites")
parser.add_argument("body", type=Path, help="Output of build-body-poses.py")
parser.add_argument("output", type=Path)
args = parser.parse_args()
files = [
    args.body / "body-core.png",
    *sorted((args.body / "overlays").glob("*.png")),
    *sorted((args.built / "sprites").glob("*.png")),
    *sorted(args.built.glob("eye*.png")),
]
with TemporaryDirectory() as scratch:
    directory = Path(scratch)
    parts = directory / "parts"
    parts.mkdir()
    layers = []
    for index, path in enumerate(files):
        shutil.copyfile(path, parts / path.name)
        layers.append({"id": index, "name": path.stem, "path": path.name, "src": path.name})
    (directory / "model.json").write_text(json.dumps({"layers": layers}))
    subprocess.run([sys.executable, str(args.parts_audit.resolve()), scratch, str(args.output.resolve())], check=True)
