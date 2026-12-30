<div align="center">

# 🎧 本周热歌 · Apple Music 歌单整理

**在海外，也想跟上国内大家最近在听的歌。**

抖音 × QQ 音乐 × 网易云音乐　→　Apple Music

[开始使用](#开始使用) · [提建议](https://github.com/huangfeifelipe/apple-music-playlist-organizer/issues/new) · [MIT 开源许可](LICENSE) · [English](#english)

</div>

## [Flow · Mac 播放器](flow/README.md)

在唱片架里逛歌单，点一首歌进入 DJ 模式。可选沉浸单句或分栏歌词。播放由 Mac 的「音乐」负责。Flow 优先使用本机时间轴，开启「联网匹配歌词」后，缺词时才会把歌名与歌手发给 LRCLIB。此选项默认关闭。

## 场景歌单与每日推荐

晚八点 · 伤感 R&B、自习室 · 白噪音、力量训练、一路有歌。按本地日历刷新，同一首歌可以出现在不同歌单中。旧版用户请先核对链接并在原单改名，同步修改已有定时任务。

[开启「每日推荐」](DAILY.md) · 每天 00:15，14 首按自己的听歌口味选，6 首来自热门榜单。本单 30 天内不重复推荐。日推独立启用，不改星标。

[私人挖掘 · Discovery](EXPLORE.md) · 每天 00:45 复用同一批三平台素材，结合相似歌手、曲风和个人积分，最多选 20 首。需在本机单独设定定时任务。

**v1.7.0** · [场景歌单、本地统计与年报](SCENES.md) · [十维标签](MUSIC_TAGS.md) · [每日素材、听歌记忆及正负积分](EXPLORE.md)。行为数据只保存在本机。未接入完整播放或搜索历史的自动采集。

## 为什么做这个

Apple Music 的日推总是猜不中我的口味。出国读书后，朋友发来一首歌，我切到 QQ 音乐或网易云，有时又因为海外 IP 和地区版权限制听不了。

我喜欢 Apple Music 的无损音质，也想知道这周国内在流行什么。于是我做了这个小工具，让 Codex 每周查一遍国内榜单，再去 Apple Music 找当地能听的版本。平时听到喜欢的歌，点一下星标，周一就能在分类歌单里找到它。

> **想留住一首歌？在 Apple Music 里点 ★「喜爱」。** GitHub 上的 Star 只收藏这个项目。安装并启用下方任务后，才会每周自动整理。

## 周一打开，会看到什么？

| 歌单 | 每周发生的变化 |
| --- | --- |
| 🎧 **本周热歌** | 换上 20 首热门歌曲，优先选近期上升、多个榜单都出现的原版。 |
| 🀄 **中文收藏** | 追加含中文演唱的喜爱歌曲，包括粤语和中外语混唱。 |
| 🌍 **外语收藏** | 追加其他语种的喜爱歌曲，纯伴奏也放在这里。 |

比如，周三你在「本周热歌」里听到一首中英混唱，点了 ★。下周一热门歌单换新后，这首歌仍会从「喜爱歌曲」归入「中文收藏」，以后可以一直在那儿听。

> [!IMPORTANT]
> **周更模板会检查全部「喜爱歌曲」**，包括你在其他歌单里点过星的歌。确认同一录音已在分类歌单后，才会撤销喜爱。无法核实的保留星标。想一直保留星标，请在启用前将周更提示词中的「撤销喜爱」改为「保留所有喜爱标记」。

## 榜单和音质

- **选歌**　查看抖音热门音乐，以及 QQ 音乐、网易云音乐的新歌、热歌和飙升榜。当前用的是国内抖音，未接入国际版 TikTok。查 QQ 音乐公开榜单无需登录。
- **听歌**　逐首匹配 Apple Music 曲库里的歌手和录音。地区版权会影响能找到的版本和数量。工具只整理歌单，不搬运音频，也不绕过地区限制。
- **音质**　Apple Music 支持 ALAC 无损，最高可达 24 位／192 kHz。实际播放取决于曲目、设置和设备。用 iPhone 播放超过 48 kHz 的音频需要外接数模转换器。[查看 Apple 官方设置指南](https://support.apple.com/zh-cn/guide/iphone/-iph14e213417/ios)

## 开始使用

需要能运行本地任务的 Codex、Apple Music 订阅，以及已登录且能编辑歌单的 Mac 音乐或网页版。

**1 · 安装**　在 Mac 终端运行以下命令，然后重新打开 Codex。

```sh
git clone https://github.com/huangfeifelipe/apple-music-playlist-organizer.git ~/.codex/skills/apple-music-playlist-organizer
```

**2 · 先试一次**　在 Apple Music 准备好「本周热歌」「中文收藏」「外语收藏」三个歌单，再把这句话发给 Codex。

> 使用 $apple-music-playlist-organizer 检查喜爱歌曲，列出建议加入「中文收藏」和「外语收藏」的曲目，不修改资料库。

**3 · 开启周更**　在 Codex 分别创建两个本地定时任务。复制下方模板的 `prompt` 内容，按设备当地时间设置每周重复。只安装歌单整理功能不会自动启用任务。

| 每周一 | 任务模板 | 执行内容 |
| --- | --- | --- |
| 00:00 | [清空上周曲目](automations/cleanup.toml) | 仅移除「本周热歌」里的上周曲目，保留歌单和资料库。 |
| 00:01 | [更新热门与归类](automations/weekly.toml) | 查榜、匹配、添加、核对，再整理喜爱歌曲并生成简报。 |

运行时需确保设备能执行任务、网络可用且音乐账号已登录。两项任务独立运行。如果清空后更新失败，「本周热歌」可能暂时为空。可以单独重跑第二项，先核对已有曲目再补齐。

## 想让它更好用？

欢迎[提建议或报告问题](https://github.com/huangfeifelipe/apple-music-playlist-organizer/issues/new)。比如，你希望加哪个榜单？哪首歌匹配到了翻唱版？附上歌名、歌手和 Apple Music 所在地区就很有帮助。公开留言前请遮住账号和私人歌单信息。

## 开源许可

本项目的代码和文档采用 [MIT 许可证](LICENSE)。欢迎使用、修改、分享和商用。复制或分发本软件或其实质部分时，请保留版权声明和许可声明。音乐、专辑封面和第三方平台内容的权利仍归各自权利人。使用时请自行登录和授权，不要把账号凭据或听歌记录提交到仓库。

## English

[Flow for macOS](flow/README.md) adds an album shelf and a DJ view with timed lyrics. Apple Music handles playback. Optional online lookup is off by default. When enabled, Flow sends the title and artist to LRCLIB only when local timing is unavailable in DJ mode.

<details>
<summary><strong>Weekly Picks for Apple Music · Why I built it and how to start</strong></summary>

Apple Music’s daily picks rarely hit the spot for me. Studying abroad, I sometimes couldn’t play songs friends shared from QQ Music or NetEase Cloud Music because of regional restrictions. I wanted to keep listening in lossless audio on Apple Music while following what’s trending back home in China.

Every Monday, two local Codex tasks refresh **本周热歌** with 20 tracks from Douyin (mainland China), QQ Music and NetEase Cloud Music. International TikTok charts are not included. The organizer matches recordings available in your Apple Music region. It never transfers audio between services.

**Tap ★ in Apple Music to save a song for sorting.** The weekly task checks all Favorite Songs. Tracks with Chinese vocals, including Cantonese and mixed-language songs, go to **中文收藏**. Other languages and instrumentals go to **外语收藏**. Once the same recording is verified in its destination, the task removes its Favorite flag. Unverified tracks stay favorited. To keep every star, change the weekly prompt before enabling it.

Run the install command above, restart Codex, sign in to Apple Music and prepare the three playlists. Schedule [cleanup](automations/cleanup.toml) for Mondays at 00:00 and [weekly refresh](automations/weekly.toml) at 00:01 local time in Codex. Keep the device available and signed in. If refresh fails after cleanup, rerun the second task. Starring this repository does not activate automation.

[Suggest a chart or report a mismatch](https://github.com/huangfeifelipe/apple-music-playlist-organizer/issues/new)

The code and documentation are available under the [MIT License](LICENSE). Keep the copyright and permission notices with copies or substantial portions of the software. Music, artwork and third-party content are outside this license. Use your own account and keep credentials and listening history private.

</details>
