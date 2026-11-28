import struct
KEY = struct.unpack('<4I', bytes.fromhex('cabaa5ca6d8a2abcba9e5acaca8bb89b'))
D = 0x9E3779B9; M = 0xFFFFFFFF
def enc_block(b):
    v0, v1 = struct.unpack('<2I', b); s = 0; k = KEY
    for _ in range(32):
        s = (s + D) & M
        v0 = (v0 + ((((v1 << 4) + k[0]) & M) ^ ((v1 + s) & M) ^ (((v1 >> 5) + k[1]) & M))) & M
        v1 = (v1 + ((((v0 << 4) + k[2]) & M) ^ ((v0 + s) & M) ^ (((v0 >> 5) + k[3]) & M))) & M
    return struct.pack('<2I', v0, v1)
def dec_block(b):
    v0, v1 = struct.unpack('<2I', b); s = (D * 32) & M; k = KEY
    for _ in range(32):
        v1 = (v1 - ((((v0 << 4) + k[2]) & M) ^ ((v0 + s) & M) ^ (((v0 >> 5) + k[3]) & M))) & M
        v0 = (v0 - ((((v1 << 4) + k[0]) & M) ^ ((v1 + s) & M) ^ (((v1 >> 5) + k[1]) & M))) & M
        s = (s - D) & M
    return struct.pack('<2I', v0, v1)
def decrypt(data): return b''.join(dec_block(data[i:i+8]) for i in range(0, len(data) - len(data) % 8, 8))
def encrypt(data): return b''.join(enc_block(data[i:i+8]) for i in range(0, len(data) - len(data) % 8, 8))
if __name__ == '__main__':
    import re, sys
    seen = set()
    for line in open(sys.argv[1]):
        if 'page 0xFFFC' in line:
            hx = line.split(': ', 1)[1].split()
            raw = bytes(int(x, 16) for x in hx[1:])  # drop report id 0x55
            p = decrypt(raw).hex(' ')
            if p not in seen: seen.add(p); print(p)
