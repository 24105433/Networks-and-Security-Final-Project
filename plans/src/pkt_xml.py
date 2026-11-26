"""Pure-Python Cisco Packet Tracer (.pkt / .pka) XML decoder and encoder.

Implements Twofish-128 + EAX (RFC / Bellare-Rogaway-Wagner) + PT's stage-1/stage-2
XOR obfuscation and zlib compression, matching pka2xml / PT 7.x-9.x format.
"""
import struct
import sys
import zlib

# ============================================================ Twofish-128
# Reference: Schneier et al., "Twofish: A 128-Bit Block Cipher" (1998)

_Q0 = [
    [0x8, 0x1, 0x7, 0xD, 0x6, 0xF, 0x3, 0x2, 0x0, 0xB, 0x5, 0x9, 0xE, 0xC, 0xA, 0x4],
    [0xE, 0xC, 0xB, 0x8, 0x1, 0x2, 0x3, 0x5, 0xF, 0x4, 0xA, 0x6, 0x7, 0x0, 0x9, 0xD],
    [0xB, 0xA, 0x5, 0xE, 0x6, 0xD, 0x9, 0x0, 0xC, 0x8, 0xF, 0x3, 0x2, 0x4, 0x7, 0x1],
    [0xD, 0x7, 0xF, 0x4, 0x1, 0x2, 0x6, 0xE, 0x9, 0xB, 0x3, 0x0, 0x8, 0x5, 0xC, 0xA],
]
_Q1 = [
    [0x2, 0x8, 0xB, 0xD, 0xF, 0x7, 0x6, 0xE, 0x3, 0x1, 0x9, 0x4, 0x0, 0xA, 0xC, 0x5],
    [0x1, 0xE, 0x2, 0xB, 0x4, 0xC, 0x3, 0x7, 0x6, 0xD, 0xA, 0x5, 0xF, 0x9, 0x0, 0x8],
    [0x4, 0xC, 0x7, 0x5, 0x1, 0x6, 0x9, 0xA, 0x0, 0xE, 0xD, 0x8, 0x2, 0xB, 0x3, 0xF],
    [0xB, 0x9, 0x5, 0x1, 0xC, 0x3, 0xD, 0xE, 0x6, 0x4, 0x7, 0xF, 0x2, 0x0, 0x8, 0xA],
]


def _make_q(t):
    out = [0] * 256
    for x in range(256):
        a0, b0 = x >> 4, x & 0xF
        a1 = a0 ^ b0
        b1 = a0 ^ ((b0 >> 1) | ((b0 & 1) << 3)) ^ ((8 * a0) & 0xF)
        a2, b2 = t[0][a1], t[1][b1]
        a3 = a2 ^ b2
        b3 = a2 ^ ((b2 >> 1) | ((b2 & 1) << 3)) ^ ((8 * a2) & 0xF)
        a4, b4 = t[2][a3], t[3][b3]
        out[x] = (b4 << 4) | a4
    return out


Q0 = _make_q(_Q0)
Q1 = _make_q(_Q1)


def _gf_mul(a, b, poly):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a <<= 1
        if a & 0x100:
            a ^= poly
        b >>= 1
    return r


# MDS matrix in GF(2^8) with primitive polynomial 0x169
_MDS_M = [
    [0x01, 0xEF, 0x5B, 0x5B],
    [0x5B, 0xEF, 0xEF, 0x01],
    [0xEF, 0x5B, 0x01, 0xEF],
    [0xEF, 0x01, 0xEF, 0x5B],
]
# RS matrix in GF(2^8) with primitive polynomial 0x14D
_RS_M = [
    [0x01, 0xA4, 0x55, 0x87, 0x5A, 0x58, 0xDB, 0x9E],
    [0xA4, 0x56, 0x82, 0xF3, 0x1E, 0xC6, 0x68, 0xE5],
    [0x02, 0xA1, 0xFC, 0xC1, 0x47, 0xAE, 0x3D, 0x19],
    [0xA4, 0x55, 0x87, 0x5A, 0x58, 0xDB, 0x9E, 0x03],
]

MDS_COL = [
    [
        (_gf_mul(_MDS_M[0][j], x, 0x169))
        | (_gf_mul(_MDS_M[1][j], x, 0x169) << 8)
        | (_gf_mul(_MDS_M[2][j], x, 0x169) << 16)
        | (_gf_mul(_MDS_M[3][j], x, 0x169) << 24)
        for x in range(256)
    ]
    for j in range(4)
]


def _rol32(x, n):
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def _ror32(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


class Twofish128:
    """Twofish with 128-bit key (N=128, k=2)."""

    def __init__(self, key: bytes):
        assert len(key) == 16
        me = [struct.unpack_from("<I", key, 0)[0], struct.unpack_from("<I", key, 8)[0]]
        mo = [struct.unpack_from("<I", key, 4)[0], struct.unpack_from("<I", key, 12)[0]]

        # S-box keys via RS matrix
        s_vec = []
        for i in range(2):
            chunk = key[8 * i : 8 * i + 8]
            s_bytes = [0] * 4
            for r in range(4):
                acc = 0
                for c in range(8):
                    acc ^= _gf_mul(_RS_M[r][c], chunk[c], 0x14D)
                s_bytes[r] = acc
            s_vec.append(struct.unpack("<I", bytes(s_bytes))[0])
        # S is reversed: S[0] = s_{k-1}, S[1] = s_0
        s0, s1 = s_vec[1], s_vec[0]

        def h_func(x, L):
            b0 = x & 0xFF
            b1 = (x >> 8) & 0xFF
            b2 = (x >> 16) & 0xFF
            b3 = (x >> 24) & 0xFF
            l1 = L[1]
            l0 = L[0]
            y0 = Q1[Q0[Q0[b0] ^ (l1 & 0xFF)] ^ (l0 & 0xFF)]
            y1 = Q0[Q0[Q1[b1] ^ ((l1 >> 8) & 0xFF)] ^ ((l0 >> 8) & 0xFF)]
            y2 = Q1[Q1[Q0[b2] ^ ((l1 >> 16) & 0xFF)] ^ ((l0 >> 16) & 0xFF)]
            y3 = Q0[Q1[Q1[b3] ^ ((l1 >> 24) & 0xFF)] ^ ((l0 >> 24) & 0xFF)]
            return MDS_COL[0][y0] ^ MDS_COL[1][y1] ^ MDS_COL[2][y2] ^ MDS_COL[3][y3]

        # Precompute 4 key-dependent S-box tables (256 entries each) for fast g()
        s1_0, s1_1, s1_2, s1_3 = s1 & 0xFF, (s1 >> 8) & 0xFF, (s1 >> 16) & 0xFF, (s1 >> 24) & 0xFF
        s0_0, s0_1, s0_2, s0_3 = s0 & 0xFF, (s0 >> 8) & 0xFF, (s0 >> 16) & 0xFF, (s0 >> 24) & 0xFF
        self.sb0 = [MDS_COL[0][Q1[Q0[Q0[x] ^ s1_0] ^ s0_0]] for x in range(256)]
        self.sb1 = [MDS_COL[1][Q0[Q0[Q1[x] ^ s1_1] ^ s0_1]] for x in range(256)]
        self.sb2 = [MDS_COL[2][Q1[Q1[Q0[x] ^ s1_2] ^ s0_2]] for x in range(256)]
        self.sb3 = [MDS_COL[3][Q0[Q1[Q1[x] ^ s1_3] ^ s0_3]] for x in range(256)]

        # 40 round subkeys
        rho = 0x01010101
        self.K = [0] * 40
        for i in range(20):
            a = h_func((2 * i) * rho, me)
            b = _rol32(h_func((2 * i + 1) * rho, mo), 8)
            self.K[2 * i] = (a + b) & 0xFFFFFFFF
            self.K[2 * i + 1] = _rol32((a + 2 * b) & 0xFFFFFFFF, 9)

    def encrypt_block(self, block: bytes) -> bytes:
        K = self.K
        sb0, sb1, sb2, sb3 = self.sb0, self.sb1, self.sb2, self.sb3
        r0, r1, r2, r3 = struct.unpack("<4I", block)
        r0 ^= K[0]
        r1 ^= K[1]
        r2 ^= K[2]
        r3 ^= K[3]
        for r in range(16):
            t0 = sb0[r0 & 0xFF] ^ sb1[(r0 >> 8) & 0xFF] ^ sb2[(r0 >> 16) & 0xFF] ^ sb3[(r0 >> 24) & 0xFF]
            r1_rot = ((r1 << 8) | (r1 >> 24)) & 0xFFFFFFFF
            t1 = sb0[r1_rot & 0xFF] ^ sb1[(r1_rot >> 8) & 0xFF] ^ sb2[(r1_rot >> 16) & 0xFF] ^ sb3[(r1_rot >> 24) & 0xFF]
            f0 = (t0 + t1 + K[2 * r + 8]) & 0xFFFFFFFF
            f1 = (t0 + 2 * t1 + K[2 * r + 9]) & 0xFFFFFFFF
            r2_new = _ror32(r2 ^ f0, 1)
            r3_new = _rol32(r3, 1) ^ f1
            r2, r3 = r0, r1
            r0, r1 = r2_new, r3_new
        # Undo last swap + output whitening
        c0 = r2 ^ K[4]
        c1 = r3 ^ K[5]
        c2 = r0 ^ K[6]
        c3 = r1 ^ K[7]
        return struct.pack("<4I", c0, c1, c2, c3)


# ============================================================ EAX (OMAC + CTR)

def _xor16(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


def _dbl128(blk: bytes) -> bytes:
    v = int.from_bytes(blk, "big")
    msb = (v >> 127) & 1
    v = ((v << 1) & ((1 << 128) - 1)) ^ (0x87 if msb else 0)
    return v.to_bytes(16, "big")


class EAX:
    def __init__(self, cipher: Twofish128):
        self.cipher = cipher
        L = cipher.encrypt_block(b"\x00" * 16)
        self.B = _dbl128(L)
        self.P = _dbl128(self.B)

    def _omac(self, tag_byte: int, data: bytes) -> bytes:
        msg = b"\x00" * 15 + bytes([tag_byte]) + data
        enc = self.cipher.encrypt_block
        n = len(msg)
        rem = n % 16
        if n > 0 and rem == 0:
            last_start = n - 16
            last_blk = _xor16(msg[last_start:], self.B)
        else:
            last_start = n - rem
            pad = msg[last_start:] + b"\x80" + b"\x00" * (15 - rem)
            last_blk = _xor16(pad, self.P)
        cbc = b"\x00" * 16
        for off in range(0, last_start, 16):
            cbc = enc(_xor16(cbc, msg[off : off + 16]))
        return enc(_xor16(cbc, last_blk))

    def _ctr(self, nonce_mac: bytes, data: bytes) -> bytes:
        enc = self.cipher.encrypt_block
        ctr = int.from_bytes(nonce_mac, "big")
        mask128 = (1 << 128) - 1
        out = bytearray(len(data))
        mv = memoryview(data)
        for off in range(0, len(data), 16):
            ks = enc(ctr.to_bytes(16, "big"))
            ctr = (ctr + 1) & mask128
            chunk = mv[off : off + 16]
            for i in range(len(chunk)):
                out[off + i] = chunk[i] ^ ks[i]
        return bytes(out)

    def decrypt(self, nonce: bytes, ciphertext: bytes, tag: bytes, aad: bytes = b"") -> bytes:
        n_mac = self._omac(0, nonce)
        h_mac = self._omac(1, aad)
        c_mac = self._omac(2, ciphertext)
        expected = _xor16(_xor16(n_mac, h_mac), c_mac)
        if expected != tag:
            raise ValueError(f"EAX tag mismatch: got {tag.hex()}, expected {expected.hex()}")
        return self._ctr(n_mac, ciphertext)

    def encrypt(self, nonce: bytes, plaintext: bytes, aad: bytes = b"") -> tuple[bytes, bytes]:
        n_mac = self._omac(0, nonce)
        h_mac = self._omac(1, aad)
        ct = self._ctr(n_mac, plaintext)
        c_mac = self._omac(2, ct)
        tag = _xor16(_xor16(n_mac, h_mac), c_mac)
        return ct, tag


# ============================================================ PT .pkt codec

PT_KEY = bytes([137] * 16)
PT_IV = bytes([16] * 16)
_EAX = EAX(Twofish128(PT_KEY))


def decode_pkt(data: bytes) -> bytes:
    """Decode PT 7.x-9.x .pkt bytes -> raw XML bytes."""
    n = len(data)
    # Stage 1: reverse + XOR with (n - i * n) & 0xFF
    s1 = bytes(data[n - 1 - i] ^ ((n - i * n) & 0xFF) for i in range(n))
    ct, tag = s1[:-16], s1[-16:]
    pt = _EAX.decrypt(PT_IV, ct, tag)
    m = len(pt)
    # Stage 2: XOR with (m - i) & 0xFF
    s2 = bytes(pt[i] ^ ((m - i) & 0xFF) for i in range(m))
    uncomp_len = struct.unpack(">I", s2[:4])[0]
    xml = zlib.decompress(s2[4:])
    if len(xml) != uncomp_len:
        raise ValueError(f"Uncompressed length mismatch: header={uncomp_len}, actual={len(xml)}")
    return xml


def encode_pkt(xml: bytes) -> bytes:
    """Encode raw XML bytes -> PT 7.x-9.x .pkt bytes."""
    comp = zlib.compress(xml)
    s2 = struct.pack(">I", len(xml)) + comp
    m = len(s2)
    pt = bytes(s2[i] ^ ((m - i) & 0xFF) for i in range(m))
    ct, tag = _EAX.encrypt(PT_IV, pt)
    s1 = ct + tag
    n = len(s1)
    out = bytearray(n)
    for i in range(n):
        out[n - 1 - i] = s1[i] ^ ((n - i * n) & 0xFF)
    return bytes(out)


if __name__ == "__main__":
    # Verify Twofish test vector (all-zero key & plaintext -> 9F589F5CF6122C32B6BFEC2F2AE8C35A)
    tf0 = Twofish128(b"\x00" * 16)
    tv = tf0.encrypt_block(b"\x00" * 16).hex().upper()
    assert tv == "9F589F5CF6122C32B6BFEC2F2AE8C35A", f"Twofish KAT failed: {tv}"
    print("Twofish-128 KAT PASS:", tv)
    for path in sys.argv[1:]:
        raw = open(path, "rb").read()
        xml = decode_pkt(raw)
        print(f"{path}: decoded {len(raw)} -> {len(xml)} XML bytes; head={xml[:120]!r}")
