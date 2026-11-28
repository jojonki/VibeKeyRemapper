// usage: vkraw <hex plaintext bytes...> [-- <hex>...]  (sends each, prints decrypted replies)
import Foundation
import IOKit.hid

let KEY: [UInt32] = [0xcaa5baca, 0xbc2a8a6d, 0xca5a9eba, 0x9bb88bca]
let DELTA: UInt32 = 0x9E3779B9
func teaEnc(_ b: inout [UInt8], _ o: Int) {
    var v0 = UInt32(b[o]) | UInt32(b[o+1])<<8 | UInt32(b[o+2])<<16 | UInt32(b[o+3])<<24
    var v1 = UInt32(b[o+4]) | UInt32(b[o+5])<<8 | UInt32(b[o+6])<<16 | UInt32(b[o+7])<<24
    var s: UInt32 = 0
    for _ in 0..<32 {
        s &+= DELTA
        v0 &+= ((v1 << 4) &+ KEY[0]) ^ (v1 &+ s) ^ ((v1 >> 5) &+ KEY[1])
        v1 &+= ((v0 << 4) &+ KEY[2]) ^ (v0 &+ s) ^ ((v0 >> 5) &+ KEY[3])
    }
    for i in 0..<4 { b[o+i] = UInt8((v0 >> (8*UInt32(i))) & 0xff); b[o+4+i] = UInt8((v1 >> (8*UInt32(i))) & 0xff) }
}
func teaDec(_ b: inout [UInt8], _ o: Int) {
    var v0 = UInt32(b[o]) | UInt32(b[o+1])<<8 | UInt32(b[o+2])<<16 | UInt32(b[o+3])<<24
    var v1 = UInt32(b[o+4]) | UInt32(b[o+5])<<8 | UInt32(b[o+6])<<16 | UInt32(b[o+7])<<24
    var s: UInt32 = DELTA &* 32
    for _ in 0..<32 {
        v1 &-= ((v0 << 4) &+ KEY[2]) ^ (v0 &+ s) ^ ((v0 >> 5) &+ KEY[3])
        v0 &-= ((v1 << 4) &+ KEY[0]) ^ (v1 &+ s) ^ ((v1 >> 5) &+ KEY[1])
        s &-= DELTA
    }
    for i in 0..<4 { b[o+i] = UInt8((v0 >> (8*UInt32(i))) & 0xff); b[o+4+i] = UInt8((v1 >> (8*UInt32(i))) & 0xff) }
}
func hex(_ a: ArraySlice<UInt8>) -> String { a.map { String(format: "%02x", $0) }.joined(separator: " ") }

let mgr = IOHIDManagerCreate(kCFAllocatorDefault, 0)
IOHIDManagerSetDeviceMatching(mgr, [kIOHIDVendorIDKey: 0xFFF1, kIOHIDProductIDKey: 0x00DD, kIOHIDPrimaryUsagePageKey: 0xFFFC] as CFDictionary)
IOHIDManagerOpen(mgr, 0)
guard let dev = (IOHIDManagerCopyDevices(mgr) as? Set<IOHIDDevice>)?.first else { print("device not found"); exit(1) }
let buf = UnsafeMutablePointer<UInt8>.allocate(capacity: 64)
IOHIDDeviceRegisterInputReportCallback(dev, buf, 64, { _, _, _, _, rid, rep, len in
    var b = Array(UnsafeBufferPointer(start: rep, count: len))
    let body = 1  // skip report id
    var o = body; while o + 8 <= len { teaDec(&b, o); o += 8 }
    print("<- " + hex(b[body..<min(len, body + 24)])); fflush(stdout)
}, nil)
IOHIDDeviceScheduleWithRunLoop(dev, CFRunLoopGetCurrent(), CFRunLoopMode.defaultMode.rawValue)

let msgs = CommandLine.arguments.dropFirst().split(separator: "--")
for m in msgs {
    var p = [UInt8](repeating: 0, count: 64)
    for (i, h) in m.enumerated() { p[i] = UInt8(h, radix: 16)! }
    var o = 0; while o < 64 { teaEnc(&p, o); o += 8 }
    var out: [UInt8] = [0x55] + p[0..<63]
    print("-> " + hex(m.map { UInt8($0, radix: 16)! }[...]))
    let r = IOHIDDeviceSetReport(dev, kIOHIDReportTypeOutput, 0x55, &out, out.count)
    if r != kIOReturnSuccess { print(String(format: "SetReport error 0x%x", UInt32(bitPattern: r))) }
    CFRunLoopRunInMode(.defaultMode, 0.6, false)
}
