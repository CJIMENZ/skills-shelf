import Foundation
let p = CommandLine.arguments[1]
do { try FileManager.default.evictUbiquitousItem(at: URL(fileURLWithPath: p)); print("evicted", p) }
catch { print("error", error.localizedDescription); exit(1) }
