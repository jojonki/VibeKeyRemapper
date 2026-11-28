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

Pages: `02` = keyboard usage, `03` = modifier bitmask (E0..E7 -> 1<<n), `07` = mouse (0x100..0x106), `13` = special.
Up to 4 entries.

Factory mapping read from device:
- idx0 = key1 `02 3c` F3, idx1 = key2 `02 28` Enter, idx2 = key3 `02 2a` Backspace,
  idx3 = dial press `03 01 02 11` Ctrl+N, idx4 = dial right / idx5 = dial left: empty (falls back to wheel +1/-1).

## Notifications (unsolicited)
- `8b 10 <72|73> <01 down|00 up> <n>`: button event.
- `0b 7b ...`: status.
