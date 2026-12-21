from __future__ import annotations
import os, shutil, logging
from pathlib import Path

def resource_path(relative: str) -> str:
    return str(Path(__file__).resolve().parents[1] / relative)

def find_binary(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    if name == "ffmpeg":
        try:
            import imageio_ffmpeg
            return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            pass
    raise FileNotFoundError(
        f"{name} не найден. Установите FFmpeg или добавьте его в PATH."
    )

def setup_logging(verbose: bool = False) -> None:
    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO,
                        format="%(asctime)s | %(levelname)s | %(message)s")
