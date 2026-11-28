# Ulanzi Vibe Key (AU05) protocol notes

Reverse-engineered from Ulanzi Studio 3.4.16 (`Ulanzi_Studio.dylib`, Kehwin SDK) and verified on hardware.

## Device
- 2.4GHz dongle: VID `0xFFF1`, PID `0x00DD`, product "AU05"
- Interface A (UsagePage 0x0C): standard input. Report 1 = consumer, 2 = mouse (knob = wheel byte 4: `01` / `ff`), 3 = keyboard (boot style).
- Interface B (UsagePage 0xFFFC): vendor channel, Report ID `0x55`, 63-byte in/out.

## Framing
- Plaintext message = 64 bytes.
- Encrypt with **TEA** (32 rounds, delta 0x9E3779B9, ECB over 8-byte blocks, little-endian words).
  Key bytes: `ca ba a5 ca 6d 8a 2a bc ba 9e 5a ca ca 8b b8 9b`
- Output report = `0x55` + first 63 bytes of ciphertext (the last byte is dropped; the device only uses the first 7 blocks).
- Replies come back the same way; decrypt bytes 1..56 (7 blocks).
- Reply header = request header with `0x80` set on byte 0 and `0x10` added to byte 3 (e.g. `01 06 50 01` -> `81 06 50 11`).

## Commands
| purpose | plaintext |
|---|---|
| get version | `01 04 04 01` |
| get button mapping | `01 06 50 01 <idx> 00*10 <type>` |
| set button mapping | `01 06 50 04 <idx> 01 <n> [<page\|sign<<7> <value>] * n ...` (byte 15 = type) |
| get standby time | `01 01 2c 01` -> reply `81 01 2c 11 <seconds:u32le>` (factory default: 300 = 5 min; 0 = off) |
| set standby time | `01 01 2c 02 <seconds:u32le>` -> reply `81 01 2c 12 <seconds:u32le>` |
| get sleep time | `01 01 42 01` -> reply `81 01 42 11 <seconds:u32le>` (factory default: 3600 = 1 hour; 0 = off) |
| set sleep time | `01 01 42 02 <seconds:u32le>` -> reply `81 01 42 12 <seconds:u32le>` |

Pages: `02` = keyboard usage, `03` = modifier bitmask (E0..E7 -> 1<<n), `07` = mouse, `13` = special (unverified).

Mouse (page 07, verified on hardware except 00): `00` left, `01` right, `02` middle, `03` back, `04` forward, `05` wheel up, `06` wheel down.
Up to 4 entries.

Factory mapping read from device:
- idx0 = key1 `02 3c` F3, idx1 = key2 `02 28` Enter, idx2 = key3 `02 2a` Backspace,
  idx3 = dial press `03 01 02 11` Ctrl+N, idx4 = dial right / idx5 = dial left: empty (falls back to wheel +1/-1).

## Indicator LED (verified on hardware 2026-11-28)
The LED is a single color (yellow). There is **no color/RGB command**, only brightness and mode.
Found in Ulanzi Studio `MessageHelper setDeviceIndicatorLight*` (Kehwin SDK); the app drives it from CLI-agent hook events
(`UlanziDeck::updateIndicatorLightByState(HookFiredEvent)`, state table in `LedIndicator::getConfigForState`).

| purpose | plaintext |
|---|---|
| get all params | `01 0b 88 01` |
| set (field selected by mask in byte 4) | `01 0b 88 04 <mask> ...` |

Set masks (fields not covered by the mask are ignored):
- `01` current mode: `01 0b 88 04 01 00 <mode>`
- `02` all-on brightness: `01 0b 88 04 02 00 00 <level>`
- per-slot fields, byte 5 = slot (0..3), value at byte `8 + 5*slot + k`:
  `04` work-mode type (k=0), `08` time (k=1), `10` breathe level (k=2), `20` breathe brightness (k=3), `40` always-on brightness (k=4)

Reply to get (`81 0b 88 11`): byte 6 = mode, byte 7 = all-on brightness, then 4 slots × 5 bytes from byte 8
(`type, time, breathe level, breathe brightness, always-on brightness`). Reply to set = `81 0b 88 14` echoing the request.

- Brightness range **0..21** (`0x15`); larger values are clamped to 21. Changing it is visible immediately.
- Factory values: mode `02`, brightness `07`, slots 0-2 `02 0a 02 07 07`, slot 3 `01 0a 02 07 07`.
- Meaning of mode numbers and slot types (which is solid / breathe) is **not yet confirmed**. Slots likely map to agent states.
- Dial Mini has a separate LED command family (`01 01 43 ..`, heartbeat `01 01 44 ..`); not used by Vibe Key.

## Notifications (unsolicited)
- `8b 10 <72|73> <01 down|00 up> <n>`: button event.
- `0b 7b ...`: status.
