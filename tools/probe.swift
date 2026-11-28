import Foundation
import IOKit.hid

let mgr = IOHIDManagerCreate(kCFAllocatorDefault, IOOptionBits(kIOHIDOptionsTypeNone))
IOHIDManagerSetDeviceMatching(mgr, [kIOHIDVendorIDKey: 0xFFF1, kIOHIDProductIDKey: 0x00DD] as CFDictionary)
IOHIDManagerOpen(mgr, IOOptionBits(kIOHIDOptionsTypeNone))
let devs = IOHIDManagerCopyDevices(mgr) as? Set<IOHIDDevice> ?? []
var bufs: [UnsafeMutablePointer<UInt8>] = []
for d in devs {
    func p(_ k: String) -> Any? { IOHIDDeviceGetProperty(d, k as CFString) }
    let page = p(kIOHIDPrimaryUsagePageKey) as? Int ?? 0, usage = p(kIOHIDPrimaryUsageKey) as? Int ?? 0
    print(String(format: "== iface page=0x%X usage=0x%X maxIn=%@ maxOut=%@ maxFeat=%@", page, usage,
        "\(p(kIOHIDMaxInputReportSizeKey) ?? "-")", "\(p(kIOHIDMaxOutputReportSizeKey) ?? "-")", "\(p(kIOHIDMaxFeatureReportSizeKey) ?? "-")"))
    if let desc = p(kIOHIDReportDescriptorKey) as? Data {
        print("descriptor:", desc.map { String(format: "%02x", $0) }.joined(separator: " "))
    }
    let size = 256
    let buf = UnsafeMutablePointer<UInt8>.allocate(capacity: size); bufs.append(buf)
    let ctx = UnsafeMutableRawPointer(bitPattern: page)
    IOHIDDeviceRegisterInputReportCallback(d, buf, size, { ctx, _, _, _, rid, rep, len in
        let page = Int(bitPattern: ctx)
        let bytes = (0..<len).map { String(format: "%02x", rep[$0]) }.joined(separator: " ")
        print(String(format: "[page 0x%X] id=%d len=%d: ", page, rid, len) + bytes); fflush(stdout)
    }, ctx)
}
IOHIDManagerScheduleWithRunLoop(mgr, CFRunLoopGetCurrent(), CFRunLoopMode.defaultMode.rawValue)
print("listening..."); fflush(stdout)
let secs = Double(CommandLine.arguments.dropFirst().first ?? "0") ?? 0
if secs > 0 { CFRunLoopRunInMode(.defaultMode, secs, false) } else { CFRunLoopRun() }
