"""Read the approved V05 assets offline; never import the synthesis client."""

import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "voiceover/output/sample_v05/a8a3ceed51028bab"
AUDIO = CACHE / "audio.mp3"
AUDIO_SHA256 = "e8cc6449de5a82037cf9f9cbfc4d8a9fa5f359024d8df5d05888a5377f033fff"
SEGMENTS = ("choose_weights", "both_one", "count_southeast", "example",
            "inclusion_exclusion", "identity")
FPS = 15
W = (3, 1, 2, 4)
WIRES = ("#007F82", "#D54B3D", "#9167B0", "#B98000")


def timeline():
    if not AUDIO.is_file() or not (CACHE / "timeline.json").is_file():
        raise FileNotFoundError("请先恢复已认可的本地 V05 缓存；不会重新合成。")
    if hashlib.sha256(AUDIO.read_bytes()).hexdigest() != AUDIO_SHA256:
        raise ValueError("音频与已认可的 V05 文件不一致。")
    data = json.loads((CACHE / "timeline.json").read_text(encoding="utf-8"))
    segments = data["segments"]
    if (data["time_unit"] != "seconds" or data["audio"] != AUDIO.name
            or data["duration_seconds"] != 60.264
            or tuple(s["id"] for s in segments) != SEGMENTS):
        raise ValueError("时间线与 V05 审核音频不匹配。")
    return data
