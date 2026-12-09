// Measures the mouse report rate on macOS by timing system mouse-move events.
// Browser-based testers on macOS are capped near the display refresh rate; this is not.
// Build: swiftc -O tools/rate.swift -o rate    Run: ./rate [seconds]
import CoreGraphics
import Foundation

let seconds = CommandLine.arguments.count > 1 ? Double(CommandLine.arguments[1]) ?? 10 : 10
var stamps: [UInt64] = []

let mask = (1 << CGEventType.mouseMoved.rawValue) | (1 << CGEventType.leftMouseDragged.rawValue)
guard let tap = CGEvent.tapCreate(
    tap: .cghidEventTap, place: .headInsertEventTap, options: .listenOnly,
    eventsOfInterest: CGEventMask(mask),
    callback: { _, _, event, _ in
        stamps.append(event.timestamp)
        return Unmanaged.passUnretained(event)
    }, userInfo: nil)
else {
    print("Could not create event tap. Grant your terminal Input Monitoring access in System Settings.")
    exit(1)
}

CFRunLoopAddSource(CFRunLoopGetCurrent(), CFMachPortCreateRunLoopSource(nil, tap, 0), .commonModes)
CGEvent.tapEnable(tap: tap, enable: true)
print("Move the mouse continuously for \(Int(seconds)) seconds...")
CFRunLoopRunInMode(.defaultMode, seconds, false)

guard stamps.count > 20 else {
    print("Too few events (\(stamps.count)). Keep the mouse moving during the measurement.")
    exit(1)
}

var timebase = mach_timebase_info_data_t()
mach_timebase_info(&timebase)
let toMs = Double(timebase.numer) / Double(timebase.denom) / 1e6
let gaps = zip(stamps, stamps.dropFirst())
    .map { Double($1 &- $0) * toMs }
    .filter { $0 > 0 && $0 < 50 }
    .sorted()
let median = gaps[gaps.count / 2]
print(String(format: "%d events, median interval %.2f ms, about %.0f Hz", stamps.count, median, 1000 / median))
