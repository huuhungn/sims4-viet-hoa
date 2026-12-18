#!/bin/sh
# Build dist/DungPhongViet.exe (Python 3.14 env from `uv sync --python 3.14`).
cd "$(dirname "$0")" && uv run --no-sync pyinstaller --noconfirm --clean --onefile --windowed --name DungPhongViet \
  --paths src --distpath dist --workpath scratch/pyi --specpath scratch src/DungPhongViet.py
