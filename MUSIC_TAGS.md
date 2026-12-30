# 音乐标签 · Step 05

从分类 XML 和候选曲库元数据读取曲风 genre、发行年代 decade、节拍 bpm 和语言分组 language。发行年代对应当前发行版本，语言分组仅代表歌单分类。候选保留 genreNames、releaseDate、durationInMillis 和 isrc。

可在仓库外的个人数据目录放 annotations.json。以 pid: 加 XML 的 Persistent ID 标识历史曲目，以 isrc: 加实际录音编号标识候选。同一录音的两种编号需分别核实，现场版与录音室版不混用。示意如下。

    {"isrc:EXAMPLE":{"mood":{"value":"松弛","method":"manual","source":"本人标注","confidence":1}}}

其他字段包括音色 timbre、场景 scene、乐器 instruments、人声组合 vocals、高潮起点 climax_seconds。文本可为数组。BPM 为正数，高潮起点为小于总时长的秒数。人工标注用 manual，估计用 estimate 并附来源和大于 0 且不超过 1 的可信度。可信度是标注输入，未做统计校准。估计高潮须附 full_track=true，不用片段外推。人声组合仅用已知资料或用户标注，不推断个人性别。

运行 listening.py 后向日推与探新传 --memory memory.json。曲风沿用原有评分，其余各维度最多加 1 分，缺项不扣分。BPM 每 10 拍一组，高潮每 30 秒一组。未内置音频读取、识别或下载功能。

## 可选公开录音查询

使用 python3 /path/to/scripts/brainz.py ISRC 毫秒时长 查询单曲。程序向 MusicBrainz 发送公开 ISRC，向 AcousticBrainz 发送录音编号，不传用户文件。两次运行间至少间隔一秒。只接受唯一匹配且两次时长误差均不超过两秒的结果。输出经核对后合并至 annotations.json，保留已有人工标注。BPM 的 0.7 是程序暂定值，情绪仅接受模型输出至少 0.8 的正标签。没有结果时保留空值。未自动批量查询资料库。
