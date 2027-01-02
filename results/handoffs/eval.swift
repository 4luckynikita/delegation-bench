import Foundation
import JavaScriptCore
let context = JSContext()!
let source = String(data: FileHandle.standardInput.readDataToEndOfFile(), encoding: .utf8)!
let result = context.evaluateScript(source)
guard context.exception == nil, let value = result?.toString() else { exit(1) }
print(value)
