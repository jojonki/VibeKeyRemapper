import IOKit.hid
import Foundation
let a = IOHIDCheckAccess(kIOHIDRequestTypeListenEvent)
print("ListenEvent access:", a == kIOHIDAccessTypeGranted ? "granted" : a == kIOHIDAccessTypeDenied ? "denied" : "unknown")
let m = IOHIDManagerCreate(kCFAllocatorDefault, 0)
IOHIDManagerSetDeviceMatching(m, [kIOHIDVendorIDKey: 0xFFF1] as CFDictionary)
print(String(format: "open=0x%x", UInt32(bitPattern: IOHIDManagerOpen(m, 0))))
