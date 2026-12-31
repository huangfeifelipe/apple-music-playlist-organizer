# Flow · 随身听｜macOS 桌面小组件

基于 build 42 的 WidgetKit 扩展源码，支持小、中、大三种尺寸。小号控制播放，中号增加切歌和收藏，大号还显示最多六个歌单。此目录沿用源项目的 [GPL-3.0 许可](LICENSE)。

**需要兼容的 macOS 宿主，不能单独安装。** 本目录不提供播放器、签名工程或媒体。仓库原有的 `flow/` 未验证兼容此协议。

## 接入

1. 在 macOS 14+ 宿主工程添加 Widget Extension，移除模板入口，将 `Shared.swift` 和 `Player.swift` 加入扩展目标。宿主也引用 `Shared.swift`。两个目标启用同一 App Group，并将各自 Info.plist 的 `FlowGroup` 设为该组名。
2. 宿主把 `Snapshot` 编码为 JSON，原子写入共享容器的 `playing.json`，更新后调用 `WidgetCenter.shared.reloadTimelines(ofKind: Storage.kind)`。缺少快照时显示占位内容。请勿提交运行数据。
3. 宿主启动时及收到分布式通知 `local.flow.widget.wake` 时读取 `command-<UUID>`。内容是 JSON 数组 `[操作, 曲目ID]`。仅接受 `Storage.command` 允许的操作，核对当前曲目、丢弃超过 15 秒的命令，消费后删除文件。宿主负责实际播放控制。
4. 宿主注册 `flowfusion` URL scheme，处理 `flowfusion://player` 和 `flowfusion://list/<id>`，仅打开已知歌单。

本次提取将宿主标识改为从包含扩展的应用读取，并拆出命令校验和快照读取供测试。没有包含真实封面或歌单。

在 Apple Silicon Mac 上进入本目录执行 `sh tests/check.sh`，检查扩展类型和模拟数据协议。签名、桌面添加及联动需另用宿主验证。
