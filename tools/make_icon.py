"""
Generates pulse.ico (app/shortcut icon) and pulse.png (128 px logo for the startup screen):
a crescent moon in PULSE's palette on a dark rounded tile.
No dependencies (pure Python + zlib).  Usage:  python tools/make_icon.py [preview.png]
"""
import os
import struct
import sys
import zlib

TILE = (0x12, 0x15, 0x1C)
EDGE = (0x26, 0x2C, 0x3A)
CYAN = (0x22, 0xD3, 0xEE)
VIOLET = (0xA7, 0x8B, 0xFA)
MAGENTA = (0xFF, 0x4D, 0x8D)
AMBER = (0xFF, 0xB0, 0x20)
SIZES = (16, 24, 32, 48, 64, 128, 256)


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def moon_colour(u, v):
    """Diagonal gradient across the crescent: cyan (top-left) -> violet -> magenta (bottom-right)."""
    t = min(max((u * 0.45 + v * 0.55 - 0.22) / 0.62, 0.0), 1.0)
    return lerp(CYAN, VIOLET, t * 2) if t < 0.5 else lerp(VIOLET, MAGENTA, (t - 0.5) * 2)


def in_rrect(u, v, inset=0.0, r=0.22):
    lo, hi = inset, 1 - inset
    if not (lo <= u <= hi and lo <= v <= hi):
        return False
    cx = min(max(u, lo + r), hi - r)
    cy = min(max(v, lo + r), hi - r)
    return (u - cx) ** 2 + (v - cy) ** 2 <= r * r


def sample(u, v, n):
    """Colour at a point in unit coordinates, or None (transparent)."""
    if not in_rrect(u, v):
        return None
    col = TILE if in_rrect(u, v, inset=0.035 if n >= 48 else 0.0, r=0.19) else EDGE
    # crescent = big disc minus an offset disc (opening to the upper right)
    in_moon = (u - 0.47) ** 2 + (v - 0.53) ** 2 <= 0.315 ** 2
    in_cut = (u - 0.60) ** 2 + (v - 0.41) ** 2 <= 0.265 ** 2
    if in_moon and not in_cut:
        col = moon_colour(u, v)
    if n >= 32:  # small amber star inside the crescent's opening
        su, sv = u - 0.715, v - 0.30
        if abs(su) * abs(sv) < 0.00035 and abs(su) + abs(sv) < 0.085 or su * su + sv * sv < 0.018 ** 2:
            col = AMBER
    return col


def render(n, ss=4):
    """RGBA rows, supersampled ss x ss for smooth edges."""
    rows = []
    for y in range(n):
        row = bytearray()
        for x in range(n):
            r = g = b = a = 0.0
            for sy in range(ss):
                for sx in range(ss):
                    c = sample((x + (sx + 0.5) / ss) / n, (y + (sy + 0.5) / ss) / n, n)
                    if c:
                        r += c[0]; g += c[1]; b += c[2]; a += 1
            if a:
                row += bytes((round(r / a), round(g / a), round(b / a), round(255 * a / (ss * ss))))
            else:
                row += b"\0\0\0\0"
        rows.append(bytes(row))
    return rows


def png(rows, n):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\0" + r for r in rows)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def dib(rows, n):
    """Classic 32-bit BMP icon entry (most compatible for small sizes)."""
    hdr = struct.pack("<IiiHHIIiiII", 40, n, n * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    pixels = b"".join(bytes(b for i in range(0, len(r), 4) for b in (r[i + 2], r[i + 1], r[i], r[i + 3]))
                      for r in reversed(rows))
    mask = b"\0" * (((n + 31) // 32) * 4 * n)  # alpha channel does the masking
    return hdr + pixels + mask


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(os.path.dirname(here), "pulse.ico")
    images = []
    for n in SIZES:
        rows = render(n)
        images.append((n, png(rows, n) if n >= 128 else dib(rows, n)))
        if n == 128:  # startup-screen logo
            with open(os.path.join(os.path.dirname(here), "pulse.png"), "wb") as f:
                f.write(png(rows, n))
        if n == 256 and len(sys.argv) > 1:
            with open(sys.argv[1], "wb") as f:
                f.write(png(rows, n))
    data = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    for n, img in images:
        data += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(img), offset)
        offset += len(img)
    data += b"".join(img for _, img in images)
    with open(out, "wb") as f:
        f.write(data)
    print(f"wrote {out} ({len(data):,} bytes, sizes {', '.join(map(str, SIZES))})")


if __name__ == "__main__":
    main()
