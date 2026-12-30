# 场景歌单与每年回顾

脚本在本地做选择与统计。由已获授权的助手收集素材、核对播放列表、运行脚本并写回。每个账号在仓库外使用独立私有目录。切换账号或存在同名歌单时先停止。不要提交数据库、画像、定时任务实例和用户链接。

## 使用时间

| 名称 | 本机时间 | 选曲 |
| --- | --- | --- |
| 每日推荐 | 每天 00:15 | 14 首口味，6 首热门 |
| 私人挖掘 | 每天 00:45 | 最多 20 首，使用本单历史 |
| 本周热歌 | 周一 00:01 | 当周热门 20 首 |
| 晚八点 · 伤感 R&B | 每天 20:00 | 中文伤感 R&B 12 首，参考抖音晚间歌单 |
| 自习室 · 白噪音 | 周一至周五 08:00 | 4 段长时无人声纯白噪音，周末保留 |
| 力量训练 | 训练首日 07:00，每隔四天 | 抖音健身音乐 20 首，练三休一 |
| 一路有歌 | 周一 07:30 | 约 180 分钟，平日保留 |
| 年报 | 12 月 31 日 22:00 | 本地 Markdown，不公开 |

复用现有歌单的固定链接，改名不换单。旧名每周热门、耳朵探新、中文、外语、中文R&B 分别迁移至本周热歌、私人挖掘、中文收藏、外语收藏、中文 R&B。所有曲目仅在目标单内去重，核验编号、ISRC、艺人与歌名。不同歌单允许重复。先添加核实，再仅从本单移除确认属于上期自动添加的旧曲，保留手动添加。中断先回读，材料不足则保留原单。

## 选曲流程

日推和周推用 sung 标记实际演唱语言 zh、en 或 other，中文和英文各优先 9 首，余下按需补。外语分类不能视为英文。候选不够时按可用曲目补足并报告。学习同一艺人的不同曲风需要有实际曲风标签；缺失不猜。近期曲风反馈可修正旧偏好，连续跳过后的主动搜索再收藏能恢复该艺人的连跳扣分，不解除明确屏蔽。

在私人目录运行。以下命令用脚本文件名简写，实际请使用脚本完整路径。pool.json 沿用 DAILY.md 格式，另需 playable、isrc、durationInMillis、platforms 数组和 strategy。场景标记只能据实填写。

- stations.py night pool.json --memory memory.json 需要 night_fit。study 需要 white_noise 与 no_voice，不做音乐画像学习。weekly 需要 trend_rank。gym 需要 workout_fit。训练日每天先运行 stations.py gym --anchor YYYY-MM-DD，填首次训练日期，due 为 false 直接结束。
- drive.py current.json pool.json history.json 使用本单当前快照、候选、历史。候选需 drive_fit，phases 可指定 out_start、out_cruise、out_arrive、back_start、back_cruise、back_arrive。各程分别 20、50、20 分钟。优先低曝光。仅有可靠单曲记录才填 progress 为 complete 或 skipped；未播完、状态未知、手动添加 manual 均保留。只在 ready 为真且有新增时替换。资料库播放次数不能证明在车上听完。
- 标签见 MUSIC_TAGS.md。执行功能需分别建立以上定时任务，脚本自身不会唤醒设备。

## 反馈与年度报告

每天用新的 XML 运行 insights.py snapshot，按资料库编号比较快照，第一次只建基线。反馈见 EXPLORE.md，额外记录 isrc 和本地 date，可带 playlist 和 recommendation_day 确定归属。只采集本人可验证的行为，不监控其他人。

每次实际回读后运行 insights.py log daily --picks additions.json --verified verified_codes.json。前者为新增歌曲数组，后者为独立核实的 ISRC 数组。其他任务使用 weekly、explore、night、study、gym、drive。归因窗口 14 天，多个匹配时不猜。跨平台记录分别展示，不汇总相加。无反馈不计入收藏率分母。

按 EXPLORE.md 生成 policy.json 后使用 --policy。最近 28 天内每个来源或策略至少 10 条有反馈的推荐才小幅调分。陌生歌手预留默认 4 席，达到样本门槛后按收藏率调至 2、4 或 6 席，其他位置也可选陌生歌手。单一曲风优先最多 6 首，不足再补。每日有候选时选相似艺人、相似曲风各一首，交替先后顺序；试验只供观察，不作因果推断。明确屏蔽始终有效。

年末运行 insights.py report YYYY。报告只包含可核实的当年增量和来源，不把首次累计值当成年播放次数。年报生成后由助手按证据补充亮点和不足。当前无网页后台或云端服务。
