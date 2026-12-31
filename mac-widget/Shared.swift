// SPDX-License-Identifier: GPL-3.0-only
import Foundation
struct Shelf: Codable, Equatable, Identifiable {
    let id: String
    let name: String
}
struct Snapshot: Codable, Equatable {
    var id = "", title = "Flow", artist = "打开播放器", playing = false
    var liked: Bool?
    var artwork: Data?
    var shelves = [Shelf]()
}
enum Storage {
    static let kind = "FlowPlayer"
    static var directory: URL? {
        guard let group = Bundle.main.object(forInfoDictionaryKey:"FlowGroup") as? String,
              !group.hasPrefix(".") else { return nil }
        return FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: group)
    }
    static var file: URL? { directory?.appendingPathComponent("playing.json") }
    static func command(_ action: String, _ track: String) -> [String]? {
        guard !track.isEmpty, ["previous","toggle","next","like","unlike"].contains(action) else {return nil}
        return [action, track]
    }
    static func read(from source: URL? = file) -> Snapshot {
        guard let url = source, let data = try? Data(contentsOf:url),
              let state = try? JSONDecoder().decode(Snapshot.self,from:data) else {return Snapshot()}
        return state
    }
}
