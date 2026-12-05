// Apple PDFKit adapter (macOS only). See bench/PROTOCOL.md.
// Build: swiftc -O -o bin/pdfkit pdfkit.swift
import CoreGraphics
import Foundation
import PDFKit

struct Outcome {
    var pages: Int
    var text: String?
}

enum AdapterError: Error, CustomStringConvertible {
    case open(String), write(String), render
    var description: String {
        switch self {
        case .open(let p): return "could not open \(p)"
        case .write(let p): return "could not write \(p)"
        case .render: return "could not create bitmap context"
        }
    }
}

func open(_ path: String) throws -> PDFDocument {
    guard let doc = PDFDocument(url: URL(fileURLWithPath: path)) else { throw AdapterError.open(path) }
    if doc.isLocked && !doc.unlock(withPassword: "") { throw AdapterError.open(path) }
    return doc
}

func count(_ inputs: [String], _ output: String) throws -> Outcome {
    Outcome(pages: try open(inputs[0]).pageCount)
}

func extract(_ inputs: [String], _ output: String) throws -> Outcome {
    let doc = try open(inputs[0])
    var parts: [String] = []
    parts.reserveCapacity(doc.pageCount)
    for i in 0..<doc.pageCount {
        parts.append(doc.page(at: i)?.string ?? "")
    }
    return Outcome(pages: doc.pageCount, text: parts.joined(separator: "\u{0C}"))
}

func render(_ inputs: [String], _ output: String) throws -> Outcome {
    let doc = try open(inputs[0])
    let n = min(10, doc.pageCount)
    let scale: CGFloat = 150.0 / 72.0
    let cs = CGColorSpaceCreateDeviceRGB()
    for i in 0..<n {
        guard let page = doc.page(at: i) else { continue }
        let box = page.bounds(for: .mediaBox)
        let w = Int((box.width * scale).rounded(.up)), h = Int((box.height * scale).rounded(.up))
        guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: cs,
                                  bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { throw AdapterError.render }
        ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
        ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
        ctx.scaleBy(x: scale, y: scale)
        page.draw(with: .mediaBox, to: ctx)
        guard ctx.makeImage() != nil else { throw AdapterError.render }
    }
    return Outcome(pages: n)
}

func merge(_ inputs: [String], _ output: String) throws -> Outcome {
    let out = PDFDocument()
    for path in inputs {
        let src = try open(path)
        for i in 0..<src.pageCount {
            if let page = src.page(at: i) { out.insert(page, at: out.pageCount) }
        }
    }
    guard out.write(to: URL(fileURLWithPath: output)) else { throw AdapterError.write(output) }
    return Outcome(pages: out.pageCount)
}

func jsonString(_ s: String) -> String {
    let data = try! JSONSerialization.data(withJSONObject: [s], options: [])
    let arr = String(data: data, encoding: .utf8)!
    return String(arr.dropFirst().dropLast())
}

let tasks: [String: ([String], String) throws -> Outcome] = [
    "count": count, "extract": extract, "render": render, "merge": merge,
]
let version = ProcessInfo.processInfo.operatingSystemVersionString
let args = Array(CommandLine.arguments.dropFirst())
let (task, budget, output, inputs) = (args[0], Double(args[1])!, args[2], Array(args[3...]))
guard let fn = tasks[task] else {
    print("{\"error\":\"unsupported task \(task)\"}")
    exit(3)
}
let clock = ContinuousClock()
func ms(_ d: Duration) -> Double { Double(d.components.seconds) * 1000 + Double(d.components.attoseconds) / 1e15 }
do {
    var start = clock.now
    var result = try autoreleasepool { try fn(inputs, output) }
    let first = ms(clock.now - start)
    var times: [Double] = []
    var sum = 0.0
    let minIter = first * 3 > budget ? 1 : 3
    while times.count < 20 && (times.count < minIter || sum < budget) {
        start = clock.now
        result = try autoreleasepool { try fn(inputs, output) }
        let t = ms(clock.now - start)
        times.append(t)
        sum += t
    }
    if task == "extract", let t = result.text {
        try t.write(toFile: output, atomically: false, encoding: .utf8)
    }
    let chars = result.text.map { String($0.unicodeScalars.count) } ?? "null"
    print("{\"first_ms\":\(first),\"times_ms\":[\(times.map { String($0) }.joined(separator: ","))],\"pages\":\(result.pages),\"chars\":\(chars),\"version\":\(jsonString(version))}")
} catch {
    let msg = String(describing: error).prefix(500)
    FileHandle.standardError.write("\(msg)\n".data(using: .utf8)!)
    print("{\"error\":\(jsonString(String(msg))),\"version\":\(jsonString(version))}")
    exit(1)
}
