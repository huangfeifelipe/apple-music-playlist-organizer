// SPDX-License-Identifier: GPL-3.0-only
import SwiftUI
import WidgetKit
import AppIntents
import AppKit

struct PlayerAction: AppIntent {
    static var title: LocalizedStringResource = "控制 Flow"
    @Parameter(title:"操作") var action: String
    @Parameter(title:"曲目") var track: String
    init() {}
    init(_ command:String,_ id:String) {action=command;track=id}
    func perform() async throws -> some IntentResult {
        guard let command = Storage.command(action, track),
              let folder=Storage.directory else {return .result()}
        let url=folder.appendingPathComponent("command-"+UUID().uuidString)
        try JSONEncoder().encode(command).write(to:url,options:.atomic)
        let app = Bundle.main.bundleURL.deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
        if let hostID = Bundle(url:app)?.bundleIdentifier,
           NSRunningApplication.runningApplications(withBundleIdentifier:hostID).isEmpty {
            let config=NSWorkspace.OpenConfiguration()
            config.activates=false
            _ = try await NSWorkspace.shared.openApplication(at:app,configuration:config)
        }
        DistributedNotificationCenter.default().postNotificationName(.init("local.flow.widget.wake"),object:nil,userInfo:nil,deliverImmediately:true)
        return .result()
    }
}
struct Entry: TimelineEntry {let date=Date();let state:Snapshot}
struct Provider:TimelineProvider {
    func placeholder(in context:Context)->Entry {Entry(state:Snapshot(title:"Flow",artist:"正在播放"))}
    func getSnapshot(in context:Context,completion:@escaping(Entry)->Void){completion(Entry(state:Storage.read()))}
    func getTimeline(in context:Context,completion:@escaping(Timeline<Entry>)->Void){
        completion(Timeline(entries:[Entry(state:Storage.read())],policy:.after(Date().addingTimeInterval(900))))
    }
}
struct Player: View {
    @Environment(\.widgetFamily) var size
    let s:Snapshot
    var cover:some View {
        Group {
            if let bytes=s.artwork,let img=NSImage(data:bytes) {
                Image(nsImage:img).resizable().scaledToFill()
            } else {
                ZStack {LinearGradient(colors:[.indigo,.cyan.opacity(0.35)],startPoint:.topLeading,endPoint:.bottomTrailing)
                    Image(systemName:"waveform").font(.largeTitle).foregroundStyle(.white)}
            }
        }
    }
    func key(_ cmd:String,_ icon:String,_ label:String,main:Bool=false)->some View {
        Button(intent:PlayerAction(cmd,s.id)) {
            Image(systemName:icon).font(.system(size:main ? 16 : 14,weight:.semibold))
              .foregroundStyle(main ? Color.black : Color.white)
              .frame(width:main ? 36:28,height:main ? 36:28)
              .background(main ? Color.white : Color.white.opacity(0.12),in:Circle())
        }.buttonStyle(.plain).accessibilityLabel(label)
    }
    var play:some View {key("toggle",s.playing ? "pause.fill":"play.fill",s.playing ? "暂停":"播放",main:true)}
    var labels:some View {
        VStack(alignment:.leading,spacing:3){
            Text(s.title).font(.headline)
            Text(s.artist).font(.caption).opacity(0.8)
        }.lineLimit(1).frame(maxWidth:.infinity,alignment:.leading)
    }
    var body:some View {
        VStack(spacing:12){
            if size == .systemSmall {
                Spacer()
                HStack(alignment:.center,spacing:6){labels;if !s.id.isEmpty {play}}
            }else{
                HStack(spacing:12){
                    cover.frame(width:92,height:92).clipShape(RoundedRectangle(cornerRadius:13))
                    VStack(alignment:.leading,spacing:0){
                        labels
                        if !s.id.isEmpty {
                            Spacer(minLength:4)
                            HStack(spacing:10){
                                key("previous","backward.fill","上一首")
                                play
                                key("next","forward.fill","下一首")
                                Spacer(minLength:0)
                                if let liked=s.liked {key(liked ? "unlike":"like",liked ? "heart.fill":"heart",liked ? "取消喜爱":"收藏")}
                            }
                        }
                    }.frame(height:92)
                }
                if size == .systemLarge {
                    Divider().overlay(.white.opacity(0.18))
                    HStack {Text("我的歌单").font(.headline);Spacer();Image(systemName:"square.grid.2x2")}.opacity(0.85)
                    GeometryReader { area in
                    let rowHeight = max(30, (area.size.height - 16) / 3)
                    LazyVGrid(columns:[GridItem(.flexible(),spacing:8),GridItem(.flexible(),spacing:8)],spacing:8){
                        ForEach(s.shelves.prefix(6)){row in
                            if let url=URL(string:"flowfusion://list/"+row.id) {
                                Link(destination:url){
                                    HStack(spacing:6) {Image(systemName:"music.note.list").frame(width:16);Text(row.name).lineLimit(1).minimumScaleFactor(0.8);Spacer(minLength:0); Image(systemName:"chevron.right").font(.caption2).opacity(0.55)}
                                    .font(.callout.weight(.medium)).padding(.horizontal,10).frame(maxWidth:.infinity).frame(height:rowHeight).background(.white.opacity(0.11),in:RoundedRectangle(cornerRadius:11))
                                }.buttonStyle(.plain)
                            }
                        }
                    }
                    }
                }
            }
        }.frame(maxWidth:.infinity,maxHeight:.infinity).foregroundStyle(.white).padding(14).widgetURL(URL(string:"flowfusion://player"))
        .containerBackground(for:.widget) {
            ZStack {
                Color(red:0.08,green:0.10,blue:0.16)
                GeometryReader { g in
                    cover.frame(width:g.size.width,height:g.size.height).clipped()
                        .blur(radius:size == .systemSmall ? 0:25).opacity(size == .systemSmall ? 1:0.32)
                }
                LinearGradient(colors:[.clear,.black.opacity(0.8)],startPoint:.top,endPoint:.bottom)
            }
        }
    }
}
@main struct FlowWidgets:Widget {
    var body:some WidgetConfiguration {
        StaticConfiguration(kind:Storage.kind,provider:Provider()){entry in Player(s:entry.state)}
            .configurationDisplayName("Flow · 随身听").description("控制音乐，打开常用歌单。")
            .supportedFamilies([.systemSmall,.systemMedium,.systemLarge]).contentMarginsDisabled()
    }
}
