// SPDX-License-Identifier: GPL-3.0-only
import Foundation

let file = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
defer { try? FileManager.default.removeItem(at: file) }
precondition(Storage.read(from: nil) == Snapshot())
precondition(Storage.read(from: file) == Snapshot())
try Data("invalid".utf8).write(to: file)
precondition(Storage.read(from: file) == Snapshot())
let demo = Snapshot(id: "test", title: "Demo", artist: "Example", playing: true,
                    liked: false, shelves: [Shelf(id: "1", name: "Sample")])
try JSONEncoder().encode(demo).write(to: file, options: .atomic)
precondition(Storage.read(from: file) == demo)
for action in ["previous", "toggle", "next", "like", "unlike"] {
    precondition(Storage.command(action, "test") == [action, "test"])
    precondition(Storage.command(action, "") == nil)
}
precondition(Storage.command("unknown", "test") == nil)
print("PASS widget snapshot and command contract")
