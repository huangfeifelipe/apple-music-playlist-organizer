# 私人挖掘 · Discovery

## 1. 每日素材

每天 00:15 日推和 00:45 探新共用同一批候选。只取抖音、QQ 音乐、网易云音乐，各 30 首。每家热歌榜默认 12 首，允许 9 至 15 首。抖音余量取飙升榜，另两家余量平分给新歌和飙升榜。记录榜期、来源和排名，平台内去重顺延，平台间合并录音并保留各来源。缺额如实报告。QQ 音乐无需登录。

榜单采集、曲库匹配和写回由本机助手执行。脚本仅处理本地文件。每个账号使用仓库外的独立私有目录，准备 [日推格式](DAILY.md) 的 XML、候选和历史。为探新仅使用私人挖掘自己的历史 discovery.json，首次没有记录时用 []。

    python3 /path/to/scripts/listening.py
    python3 /path/to/scripts/insights.py policy > policy.json
    python3 /path/to/scripts/explore.py zh.xml other.xml pool.json discovery.json --memory memory.json --policy policy.json

## 2. 听歌记忆

按长期收听、最近 30 天的播放、曲风和可用标签建立画像。每天刷新，只有实际观察到的听歌日期才计数。近 7 天有至少 3 天听同一歌手时，助手可询问是否建 20 首歌单，确认后才建。问后记录 asked，30 天内不重复询问。日推可从 old 中挑曾播放至少 3 次、至少 90 天未听的旧歌，最近两天无回听时最多加一首，计入口味配额。探新排除本单历史录音，同一歌手最多一首。

## 3. 加分

可选的 signals.json 是按时间排列的本地事件数组。使用 UTC 日期和稳定的 event_id 去重。例如

    [{"date":"2026-01-01","kind":"search","artist":"Example","event_id":"demo-1"}]

本人收藏 like +50、主动搜索 search +20、确认完整播放 complete +30，计入对应歌手。可以累积超过 100 分。7 天后影响减半，满 30 天不再计分。自动操作标 automatic=true。只记录可核实的行为，播放次数不能证明完整播放。无需提交原始搜索词或分享对象。

## 4. 扣分与屏蔽

歌曲事件需有 artist 和 title。主动取消收藏 unlike 扣 40，自动归类不扣。skip 的 played_seconds 小于 10 扣 30，达到 duration_seconds 一半且未播完扣 10，二者不叠加。无时长不猜分，保留 14 天跳过冷却。确知紧接上次跳过同一艺人时才标 consecutive=true，每连续三次扣艺人 50 分。dislike 扣该曲 100 并屏蔽，省略 title 表示屏蔽歌手，直到相同范围的 undo。

## 在本机启用

可向本机助手发出以下请求

> 每天 00:45 按 EXPLORE.md 更新私密「私人挖掘」，使用当天日推素材并补查缺失来源。确认版本和可播放性，最多 20 首。先加后核实，仅移除上次任务写入的旧曲。保留手动添加的歌，没有可靠候选时保留原单。回读后保存私有历史，报告缺额。不要上传听歌数据。
