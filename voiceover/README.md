# MiniMax 国内版配音试听

当前选择：`male-qn-daxuesheng` 音色，`speech-2.8-hd` 模型，语速 1.0。

## 全文配音（当前）

[全文配音审核 MP4](output/voiced-review-v1/全文配音审核.mp4) · [连续旁白 WAV](output/voiced-review-v1/全文旁白.wav) · [按实录细排的 SRT](output/voiced-review-v1/zh-Hans.srt) · [逐章起点、音源指纹、用量及验收记录](output/voiced-review-v1/录音验收.json)。

作者授权上限 1.50 元。第 01–06、08、10、11 节各合成一次，原始字幕均已下载，无重试。按接口返回用量，三批分别为 1,078、1,112、1,788 个计费字符；合计 3,978，按送录时单价折合 1.3923 元，以账户账单为准。第 07、09 节只读复用，不计入此次用量。

音轨不变速，三个思考点使用实录间隔；仅在章节交接与片尾补足读图时间。第 07 节沿用本段已校字幕，第 09 节保持原画面速度和字幕相对时码。其余章节沿用实录句级边界，长句内部参考字数和波形谷值换行；不是逐词对齐。字幕为可选轨，若播放器没有显示可手动开启。此版供审核，不是发布母版。

仅离线重建（用新的输出目录，不调用 MiniMax、不覆盖已有文件）：

```bash
.venv/bin/python voiceover/assemble_review.py --out voiceover/output/voiced-recheck
.venv/bin/python -m unittest discover -s 配音 -v
```

## 送录包（录音前快照）

[十一节连读稿](output/recording-v1/全片录音稿.md) · [录音清单与分批估价](output/recording-v1/录音清单.json) · [暂定字幕](output/recording-v1/zh-Hans.srt) · [字幕审片](output/recording-v1/subtitle-review.mp4)。第 07、09 节已核对音频指纹及原时间线，仅复用；录音包没有这两节的请求。字幕审片沿用粗剪原音轨，尚未接入第 07 节，更不是全片配音版。

第 07 节首次介绍保留现有读音和屏幕拼写；第 10、11 节承接画面直接说“这张图”，不再重复音译。三个思考停顿保留在送录文本中。其余文句和已审粗剪不改。

送录前按国内同步接口 3.50 元/万字符估算：01–03 共 1,078 字符（0.3773 元），04–06 共 1,112 字符（0.3892 元），08、10、11 共 1,788 字符（0.6258 元）。原清单保留作送录内容的快照，不能作为再次合成的授权。

从仓库根目录离线复验（使用尚不存在的输出目录；要求本机有已审 MP4、两段原声及其时间线）：

```bash
python3 voiceover/prepare_production.py --recording --out voiceover/output/recording-recheck
python3 voiceover/minimax_tts.py preview --sample voiceover/output/recording-v1/requests/ch01.json
python3 -m unittest discover -s 配音 -v
```

## 第 07 节试听

[原始 MP3](output/narration_ch07/2194325202bce8eb/audio.mp3) · [对应本段录音的 22 条显示字幕](subtitles/ch07.zh-Hans.srt) · [原声时间线](output/narration_ch07/2194325202bce8eb/timeline.json)。第 07 节获准合成一次，已完成，未重试；接口返回 615 个计费字符，按下列报价折合约 0.22 元。32 kHz 单声道、实长 70.920 秒，缓存指纹 `2194325202bce8eb`。作者认可整体效果及 **0:27–0:30** 的“哈塞图”；**0:09–0:11** 的“布吕阿序”听感稍别扭，替代读法未定。保留原录音，不自动重录。

显示字幕保留英文拼写，沿用已审断句，以本段开头为零点；8 条接口字幕的边界与空白沿用实录时码，句内切点依据实际停顿选取，并非逐词对齐。仅复验音频（不调用接口）：`ffprobe -v error -show_entries format=duration:stream=codec_name,sample_rate,channels -of compact voiceover/output/narration_ch07/2194325202bce8eb/audio.mp3`。

## 旧版字幕与试听准备（历史记录）

[字幕审片 MP4](output/production-v2/subtitle-review.mp4) · [简体中文字幕](output/production-v2/zh-Hans.srt) · [逐章录音清单和报价](output/production-v2/录音清单.json)。这是配音前细排：183 条单行字幕，每行最多 22 个全角字宽，内容逐字对应 v2。比较过新旧视频和 AAC 的逐包指纹与时码，画面和声音未重编码。字幕为默认开启的可选轨。

第 09 节用已经锁定的 60.264 秒音轨和原 7 条句级时码；在长句内参考原声停顿换字幕，不将分句时间当逐词标注。其余十节采用粗剪边界，长句内是暂定读时，拿到真声后再调整字幕和画面。三个思考点“你会怎么分”“你猜哪边更省”“留下的是什么”已在录音稿里安排停顿，剪辑时不要再叠加。

`requests/chXX.json` 的 `text` 是送合成的口播；`display_text` 是对应的核准旁白。排列逐位读，例如“一、三、二”；金额和百分数按数字读；数学式、分镜提示、片尾文献不送读。字幕保留 **Bruhat / Hasse**。“哈塞图”已确认；现有第 10、11 节请求仍沿用试听时的“布吕阿”，录制前先确认这两处口播。此包有 10 份请求，没有第 09 节的请求。

2026-11-28 查核 [MiniMax 国内按量定价（语音）](https://platform.minimaxi.com/docs/guides/pricing-paygo)：同步 `speech-2.8-hd` 为 **3.50 元/万计费字符**。按实际请求文本估数：汉字计二，其余字符计一，含换行、标点和停顿标记；用旧 V05 请求复算为 479，与其返回用量一致。**建议首批只发第 07 节一次**：615 计费字符，约 0.22 元。十节各录一次合计 4,592 计费字符，约 1.61 元，已包含首批；均不含返工，以实际账单为准。此为报价，不是付费调用授权。

在根目录执行以下命令，全部离线。第一个命令要求目标目录尚不存在；已有交付不会覆盖。不得循环调用合成；确认范围后逐章缓存，失败或字幕下载中断先检查已有产物，不自动重复合成。

```bash
python3 voiceover/prepare_production.py --out voiceover/output/production-recheck
python3 voiceover/minimax_tts.py preview --sample voiceover/output/production-v2/requests/ch07.json
python3 -m unittest discover -s 配音 -v
```

先用 V05 的零一数组与矩形计数做短试听。`sample_v05.json` 中有口播、停顿和画面动作；它不修改正式旁白。已有音频被[Manim 样片](../animations/README.md)只读复用；渲染时无需再运行本配音客户端。

## 第一次：仅在自己的终端配置密钥

不要把 key 发到聊天、旁白或截图中。运行：

```bash
python3 "./voiceover/minimax_tts.py" configure
```

按提示粘贴自己的国内版 API key，回车。输入不会显示；密钥仅保存在本目录 `.env.local`，权限为 600，不调用 API。请确认是在自己的本机终端输入，不是在聊天窗口输入。

也支持已有的 `MINIMAX_API_KEY` 环境变量。配置文件只作为数据读取，不会被当作 shell 脚本执行。密钥仍是本机明文文件，请勿分享或同步；本目录与项目根目录的 `.gitignore` 均已排除它。提交或推送前仍应检查暂存区，不要使用 `git add -f` 强行加入密钥或输出缓存。

## 检查与生成

本地预检，不读密钥、不联网、不扣费：

```bash
python3 "./voiceover/minimax_tts.py" preview
```

实际生成短试听，会消耗账户额度：

```bash
python3 "./voiceover/minimax_tts.py" preview --run
```

输出位置：本目录 `output/sample_v05/<请求指纹>/`。

- `audio.mp3`：试听音频。
- `subtitles.raw.json`：接口返回字幕的原始内容，如提供且下载成功。
- `request.json`：不含密钥的请求参数与口播。
- `storyboard.json`：口播段落及画面动作。
- `manifest.json`：生成信息、接口音频信息与字幕下载状态。
- `request_attempt.json`：调用记录，用于防止失败后无意重复付费。

相同参数和文本会命中缓存，不会重新合成。修改文本、模型或语速会产生新请求，重新计费。脚本不自动重试；若请求中断或报错，请先看控制台是否已扣费以及本地是否已有音频，确认后才使用 `--run --retry` 再次提交。

当前请求先使用 `subtitle_enable`，不依赖未经实测的词级字幕字段。字幕下载失败也不会重新请求配音。

## 首次在线测试与时间线

2026-11-27 已成功调用国内接口，采用 `speech-2.8-hd`、`male-qn-daxuesheng`、语速 1.0。输出指纹为 `a8a3ceed51028bab`，实际 MP3 时长 60.264 秒，32 kHz、单声道。接口返回 `usage_characters=479`；确切费用以控制台账单为准，没有为重复试听再次合成。

本次返回 7 条句级字幕，文本可完整对应到 6 个画面段落。其中容斥说明被接口拆成两条字幕。`time_begin`、`time_end` 的毫秒尺度已与 API 音频时长及 ffprobe 实测核对；此结论针对本次返回，导出程序仍会检查时长一致性。

导出可用于剪辑的 SRT 和以秒为单位的段落时间线：

```bash
python3 "./voiceover/prepare_timing.py" \
  "./voiceover/output/sample_v05/a8a3ceed51028bab"
```

这只处理已缓存的本地文件，不读取 key、不联网、不扣费。需要本机已有 `ffprobe`。

- `subtitles.srt`：7 条句级字幕，长句尚未拆成适合最终画面的短行。
- `timeline.json`：6 个段落的起止时间、实际停顿与画面动作说明。

本目录导出的是句级字幕与段落级对齐，未定位每个词。V05 样片的句内动作另行选点；原音频已包含停顿，不重复叠加。

## 离线测试

```bash
cd "./配音"
python3 -m unittest -v test_minimax_tts.py test_prepare_timing.py
```

只需 Python 标准库；无需安装 SDK 或把密钥传给其他服务。

接口配置依据：MiniMax 官方同步语音生成 HTTP 文档，国内端点为 `https://api.minimaxi.com/v1/t2a_v2`。模型、计费和可用权限以实际控制台为准。尚未完成真实 API 调用前，不把离线测试通过视为在线接入成功。
