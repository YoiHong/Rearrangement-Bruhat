#!/usr/bin/env python3
"""Small, dependency-free MiniMax CN audition client. Dry run is the default."""

import argparse
import datetime
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import urllib.error
import urllib.parse
import urllib.request


ROOT = Path(__file__).resolve().parent
KEY_FILE = ROOT / ".env.local"
ENDPOINT = "https://api.minimaxi.com/v1/t2a_v2"
MAX_RESPONSE = 32 * 1024 * 1024


class AuditionError(Exception):
    pass


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def configure():
    """Prompt in the user's terminal; never echo or print the key."""
    if not sys.stdin.isatty():
        raise AuditionError("请在自己的交互式终端运行 configure；不接受聊天或管道输入密钥。")
    if KEY_FILE.exists():
        raise AuditionError(
            "本地密钥文件已存在，未覆盖。需要更换时请在本机编辑 .env.local。"
        )
    key = getpass.getpass("请输入 MiniMax 国内版 API key（输入不会显示）：").strip()
    if not key or any(char.isspace() for char in key):
        raise AuditionError("密钥为空或包含空白字符；未保存。")
    descriptor = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write("MINIMAX_API_KEY=" + key + "\n")
    print("密钥已保存至本机 .env.local，权限为仅本人可读写。未调用 API。")


def load_key():
    key = os.environ.get("MINIMAX_API_KEY", "").strip()
    if not key and KEY_FILE.exists():
        if stat.S_IMODE(KEY_FILE.stat().st_mode) & 0o077:
            raise AuditionError("密钥文件权限过宽。请执行 chmod 600 voiceover/.env.local。")
        # Parse data only. Never execute/source a local configuration file.
        for line in KEY_FILE.read_text(encoding="utf-8").splitlines():
            name, separator, value = line.partition("=")
            if separator and name.strip() == "MINIMAX_API_KEY":
                key = value.strip().strip("\"'")
                break
    if not key:
        raise AuditionError("未配置密钥。请先在自己的终端运行本脚本的 configure 命令。")
    if any(char.isspace() for char in key):
        raise AuditionError("密钥含空白字符；请在本机检查配置。")
    return key


def build_request(spec):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", spec["id"]):
        raise AuditionError("样片 id 只能包含字母、数字、下划线与连字符。")
    pieces = []
    for segment in spec["segments"]:
        text = segment["text"].strip()
        if not text:
            raise AuditionError("样片含空白段落。")
        pieces.append(text)
        pause = float(segment.get("pause_after", 0))
        if pause:
            if not 0.01 <= pause <= 99.99:
                raise AuditionError("停顿应在 0.01 至 99.99 秒之间。")
            pieces.append(f"<#{pause:g}#>")
    text = "\n".join(pieces)
    if len(text) > 1500:
        raise AuditionError("当前客户端只用于短试听，输入上限为 1500 字符。")
    return {
        "model": spec["model"],
        "text": text,
        "stream": False,
        "voice_setting": {
            "voice_id": spec["voice_id"],
            "speed": spec.get("speed", 1.0),
            "vol": spec.get("volume", 1.0),
            "pitch": spec.get("pitch", 0),
        },
        "audio_setting": {
            "sample_rate": 32000,
            "bitrate": 128000,
            "format": "mp3",
            "channel": 1,
        },
        "language_boost": spec.get("language_boost", "Chinese"),
        "subtitle_enable": True,
        "output_format": "hex",
    }


def fingerprint(payload):
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


def fetch(request):
    with urllib.request.urlopen(request, timeout=180) as response:
        data = response.read(MAX_RESPONSE + 1)
    if len(data) > MAX_RESPONSE:
        raise AuditionError("响应超出短试听的大小限制；已停止读取。")
    return data


def decode_audio(response):
    status = response.get("base_resp", {}).get("status_code")
    if status != 0:
        # Do not print provider response bodies: they can contain sensitive data.
        raise AuditionError(f"MiniMax 返回错误码 {status}；请检查余额、模型与音色权限。")
    audio_hex = response.get("data", {}).get("audio")
    if not isinstance(audio_hex, str) or not audio_hex:
        raise AuditionError("接口未返回音频；没有自动重试。")
    try:
        audio = bytes.fromhex(audio_hex)
    except ValueError:
        raise AuditionError("接口音频不是预期的十六进制格式。") from None
    if not audio:
        raise AuditionError("接口返回空音频。")
    return audio


def preview(args):
    spec = read_json(args.sample)
    payload = build_request(spec)
    digest = fingerprint(payload)
    print(f"国内接口：{ENDPOINT}")
    print(f"模型：{payload['model']}；音色：{spec['voice_id']}")
    print(f"口播段落：{len(spec['segments'])}；请求文本：{len(payload['text'])} 字符")
    print(f"请求指纹：{digest}")
    if not args.run:
        print("本地预检通过。未读取密钥、未联网、未扣费。")
        print("付费试听须显式添加 --run；生成结果会缓存。")
        return

    output = ROOT / "output" / spec["id"] / digest
    manifest_path = output / "manifest.json"
    audio_path = output / "audio.mp3"
    if manifest_path.exists() and audio_path.is_file():
        print(f"已命中缓存，未调用 API：{audio_path}")
        return
    key = load_key()
    attempt_path = output / "request_attempt.json"
    if attempt_path.exists() and not args.retry:
        raise AuditionError(
            "该请求已有调用记录但未完整完成。为避免重复扣费，未重试。"
            "请先检查此目录；确需再次付费请求时显式添加 --retry。"
        )
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "request.json", payload)
    write_json(output / "storyboard.json", spec)
    write_json(attempt_path, {
        "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "fingerprint": digest,
        "automatic_retry": False,
    })
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    response = json.loads(fetch(request).decode("utf-8"))
    audio_path.write_bytes(decode_audio(response))
    subtitle_url = response.get("data", {}).get("subtitle_file")
    subtitle_saved = False
    if subtitle_url and urllib.parse.urlsplit(subtitle_url).scheme == "https":
        try:
            # No API credentials are forwarded to the signed download URL.
            subtitle_data = json.loads(
                fetch(urllib.request.Request(subtitle_url)).decode("utf-8-sig")
            )
            write_json(output / "subtitles.raw.json", subtitle_data)
            subtitle_saved = True
        except (urllib.error.URLError, TimeoutError, ValueError, AuditionError):
            print("音频已生成，但字幕下载未完成。未重试语音合成。")
    manifest = {
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "fingerprint": digest,
        "model": spec["model"],
        "voice_id": spec["voice_id"],
        "audio": "audio.mp3",
        "subtitles_saved": subtitle_saved,
        "extra_info": response.get("extra_info", {}),
        "timing_note": "保留官方原始时间戳，未假定时间单位，尚未生成动画时间线。",
    }
    write_json(manifest_path, manifest)
    print(f"已生成：{audio_path}")
    print("原始字幕已保存。" if subtitle_saved else "本次未保存字幕，需要检查接口返回。")
    print("同一请求再次运行将读取缓存，不会再次调用 API。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("configure", help="在本机交互输入密钥，不调用 API")
    command = subparsers.add_parser("preview", help="默认本地预检，--run 才调用 API")
    command.add_argument("--sample", type=Path, default=ROOT / "sample_v05.json")
    command.add_argument("--run", action="store_true", help="实际调用并消耗账户额度")
    command.add_argument("--retry", action="store_true", help="明确允许再次发起未完成的请求")
    args = parser.parse_args()
    try:
        configure() if args.command == "configure" else preview(args)
    except urllib.error.HTTPError as error:
        print(f"HTTP {error.code}，未自动重试。请检查国内版密钥与接口权限。", file=sys.stderr)
        return 1
    except (urllib.error.URLError, TimeoutError):
        print("网络请求未完成，未自动重试；请求可能已计费，请先核查控制台。", file=sys.stderr)
        return 1
    except (AuditionError, ValueError, OSError, KeyError) as error:
        # Expected errors only; never dump request headers or local key content.
        if isinstance(error, AuditionError):
            message = str(error)
        else:
            message = f"本地配置或响应处理失败（{type(error).__name__}），请检查文件。"
        print(message, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
