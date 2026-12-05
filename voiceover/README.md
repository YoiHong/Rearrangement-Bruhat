# 配音与字幕管线（MiniMax TTS）

`voiceover/` 是本视频的配音管线：把旁白拆成逐章请求、调用 MiniMax 国内版语音接口、把返回的音频与句级字幕对齐成 SRT 和段落时间线，最后做离线校验。

## 文件一览

| 文件 | 用途 |
|---|---|
| `minimax_tts.py` | 接口客户端：请求构造、缓存、指纹与试听 |
| `prepare_timing.py` | 由音频与接口字幕导出 SRT 及段落时间线 |
| `prepare_production.py` | 生成送录包（逐章请求、清单与报价） |
| `assemble_review.py`、`finish_*.py`、`polish_review.py`、`score_music.py` | 合片、补录、混音与成片回归校验 |
| `test_*.py` | 离线测试，不读密钥、不联网、不扣费 |
| `subtitles/ch07.zh-Hans.srt` | 第 07 节手工校对字幕（唯一随仓库分发的字幕文件） |

## 离线测试

```bash
python3 -m unittest discover -s voiceover -v
```

只需 Python 标准库。这是改动配音或时间线代码后最应该先跑的一关。

## 密钥（只在需要重新合成时）

1. 在 MiniMax 控制台取得国内版 API key
2. 仓库根目录运行 `python3 voiceover/minimax_tts.py configure`，按提示粘贴（输入不回显）
3. 密钥只写入 `voiceover/.env.local`，权限 600，已被 `.gitignore` 的根规则与子目录规则双重排除

也支持 `MINIMAX_API_KEY` 环境变量。**不要把 key 贴进聊天、脚本或提交记录**；也不要用 `git add -f` 强行加入被忽略的文件。

## 离线复现

```bash
python3 voiceover/prepare_timing.py voiceover/output/sample_v05/a8a3ceed51028bab
python3 voiceover/prepare_production.py --out voiceover/output/production-recheck
```

前者只处理本地已缓存的文件，需要本机有 `ffprobe`；后者要求目标目录尚不存在，已有产物不会被覆盖。

## 设计与约束

- **缓存优先**：相同文本与参数命中缓存，不重复计费；脚本不自动重试
- **逐章缓存**：请求失败或字幕下载中断时先检查已有产物，不自动重发
- **不是逐词对齐**：时间线来自接口返回的句级字幕加实测音频时长，句内切点按实际停顿手工选点
- **音频不进仓库**：音频缓存、字幕中间产物与成片 MP4 均被 `.gitignore` 排除

## 关于费用

真实合成按 MiniMax 国内同步接口的计费字符数扣费（`speech-2.8-hd`，本片按 3.50 元/万计费字符的报价）。仓库不含任何密钥、账单或音频缓存，因此 clone 之后无法触发付费调用；上面所有"离线"命令都不会联网。
