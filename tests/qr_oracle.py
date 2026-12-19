"""A QR reader of the tests' own (round 76): it reads a symbol's rows back to its bytes from ISO/IEC 18004's tables and
rules, written apart from python/vitruvian/qr.py and importing nothing of it. It checks each block's error correction
by its syndromes, so it never builds the encoder's generator, and the patterns a reader finds a symbol by, and refuses
what the standard wouldn't read."""

# ISO/IEC 18004 table 1 and table 9: each version's total codewords, its data codewords at level L, and its blocks
TOTAL = (
    26, 44, 70, 100, 134, 172, 196, 242, 292, 346, 404, 466, 532, 581, 655, 733, 815, 901, 991, 1085,
    1156, 1258, 1364, 1474, 1588, 1706, 1828, 1921, 2051, 2185, 2323, 2465, 2611, 2761, 2876, 3034, 3196, 3362, 3532,
    3706,
)  # fmt: skip
DATA_L = (
    19, 34, 55, 80, 108, 136, 156, 194, 232, 274, 324, 370, 428, 461, 523, 589, 647, 721, 795, 861,
    932, 1006, 1094, 1174, 1276, 1370, 1468, 1531, 1631, 1735, 1843, 1955, 2071, 2191, 2306, 2434, 2566, 2702, 2812,
    2956,
)  # fmt: skip
BLOCKS_L = (
    1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8,
    8, 9, 9, 10, 12, 12, 12, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 24, 25,
)  # fmt: skip
# ISO/IEC 18004 annex E: the alignment patterns' row and column centers
ALIGN = {
    2: (6, 18), 3: (6, 22), 4: (6, 26), 5: (6, 30), 6: (6, 34), 7: (6, 22, 38), 8: (6, 24, 42), 9: (6, 26, 46),
    10: (6, 28, 50), 11: (6, 30, 54), 12: (6, 32, 58), 13: (6, 34, 62), 14: (6, 26, 46, 66), 15: (6, 26, 48, 70),
    16: (6, 26, 50, 74), 17: (6, 30, 54, 78), 18: (6, 30, 56, 82), 19: (6, 30, 58, 86), 20: (6, 34, 62, 90),
    21: (6, 28, 50, 72, 94), 22: (6, 26, 50, 74, 98), 23: (6, 30, 54, 78, 102), 24: (6, 28, 54, 80, 106),
    25: (6, 32, 58, 84, 110), 26: (6, 30, 58, 86, 114), 27: (6, 34, 62, 90, 118), 28: (6, 26, 50, 74, 98, 122),
    29: (6, 30, 54, 78, 102, 126), 30: (6, 26, 52, 78, 104, 130), 31: (6, 30, 56, 82, 108, 134),
    32: (6, 34, 60, 86, 112, 138), 33: (6, 30, 58, 86, 114, 142), 34: (6, 34, 62, 90, 118, 146),
    35: (6, 30, 54, 78, 102, 126, 150), 36: (6, 24, 50, 76, 102, 128, 154), 37: (6, 28, 54, 80, 106, 132, 158),
    38: (6, 32, 58, 84, 110, 136, 162), 39: (6, 26, 54, 82, 110, 138, 166), 40: (6, 30, 58, 86, 114, 142, 170),
}  # fmt: skip
# the format information of level L, by mask (ISO/IEC 18004 annex C, table C.1)
FORMAT_L = (
    0b111011111000100, 0b111001011110011, 0b111110110101010, 0b111100010011101,
    0b110011000101111, 0b110001100011000, 0b110110001000001, 0b110100101110110,
)  # fmt: skip


class Unreadable(Exception):
    pass


def _gf_tables():
    exp, log = [0] * 510, [0] * 256
    x = 1
    for i in range(255):
        exp[i], log[x] = x, i
        x = x << 1 ^ (0x11D if x & 0x80 else 0)
    for i in range(255, 510):
        exp[i] = exp[i - 255]
    return exp, log


EXP, LOG = _gf_tables()


def _syndromes_zero(block, ec):
    """Every syndrome S_i = block(a^i), i < ec, is zero: the block is a codeword of its Reed–Solomon code."""
    for i in range(ec):
        value = 0
        for byte in block:
            value = (EXP[LOG[value] + i] if value else 0) ^ byte
        if value:
            return False
    return True


def _is_function(version, r, c):
    n = 17 + 4 * version
    for fr, fc in ((0, 0), (0, n - 8), (n - 8, 0)):
        if fr <= r < fr + 8 and fc <= c < fc + 8:
            return True
    if r == 6 or c == 6:
        return True
    centers = ALIGN.get(version, ())
    corners = {(6, 6), (6, centers[-1] if centers else 0), (centers[-1] if centers else 0, 6)}
    for ar in centers:
        for ac in centers:
            if (ar, ac) not in corners and abs(r - ar) <= 2 and abs(c - ac) <= 2:
                return True
    if (r == 8 and (c <= 8 or c >= n - 8)) or (c == 8 and (r <= 8 or r >= n - 8)):
        return True
    return version >= 7 and ((r < 6 and c >= n - 11) or (c < 6 and r >= n - 11))


def patterns(grid):
    """What isn't where and what the standard puts it (section 6.3) among the finders, separators, timing patterns,
    alignment patterns and dark module a reader finds the symbol by, or "" when nothing."""
    n = len(grid)
    version = (n - 17) // 4
    for fr, fc in ((0, 0), (0, n - 7), (n - 7, 0)):
        for dr in range(7):
            for dc in range(7):
                if grid[fr + dr][fc + dc] != (max(abs(dr - 3), abs(dc - 3)) != 2):
                    return f"the finder at {fr},{fc}"
    light = [(7, i) for i in range(8)] + [(i, 7) for i in range(8)]
    light += [(7, n - 1 - i) for i in range(8)] + [(i, n - 8) for i in range(8)]
    light += [(n - 8, i) for i in range(8)] + [(n - 1 - i, 7) for i in range(8)]
    if any(grid[r][c] for r, c in light):
        return "a separator"
    for i in range(8, n - 8):
        if grid[6][i] != (i % 2 == 0) or grid[i][6] != (i % 2 == 0):
            return "a timing pattern"
    if not grid[n - 8][8]:
        return "no dark module"
    centers = ALIGN.get(version, ())
    for ar in centers:
        for ac in centers:
            if (ar, ac) in {(6, 6), (6, centers[-1]), (centers[-1], 6)}:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    if grid[ar + dr][ac + dc] != (max(abs(dr), abs(dc)) != 1):
                        return f"the alignment pattern at {ar},{ac}"
    return ""


def _format(grid):
    """The mask, from the format information beside the top-left finder, read as the standard lays it out."""
    cells = [(8, c) for c in (0, 1, 2, 3, 4, 5, 7, 8)] + [(r, 8) for r in (7, 5, 4, 3, 2, 1, 0)]
    value = 0
    for r, c in cells:
        value = value << 1 | (1 if grid[r][c] else 0)
    if value not in FORMAT_L:
        raise Unreadable(f"format information {value:015b} is no level-L code")
    return FORMAT_L.index(value)


def _mask(m, r, c):
    return (
        (r + c) % 2 == 0,
        r % 2 == 0,
        c % 3 == 0,
        (r + c) % 3 == 0,
        (r // 2 + c // 3) % 2 == 0,
        r * c % 2 + r * c % 3 == 0,
        (r * c % 2 + r * c % 3) % 2 == 0,
        ((r + c) % 2 + r * c % 3) % 2 == 0,
    )[m]


def _codewords(grid, version, mask):
    n = len(grid)
    bits = []
    col = n - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if upward else range(n)
        for r in rows:
            for c in (col, col - 1):
                if not _is_function(version, r, c):
                    bits.append(grid[r][c] ^ _mask(mask, r, c))
        upward = not upward
        col -= 2
    total = TOTAL[version - 1]
    return [int("".join("1" if b else "0" for b in bits[i * 8 : i * 8 + 8]), 2) for i in range(total)]


def read(grid):
    """The bytes a symbol's rows hold (dark True, no quiet zone), or Unreadable."""
    n = len(grid)
    if n < 21 or (n - 17) % 4 or any(len(row) != n for row in grid):
        raise Unreadable("not a square symbol of a QR version")
    version = (n - 17) // 4
    if patterns(grid):
        raise Unreadable(patterns(grid))
    words = _codewords(grid, version, _format(grid))
    blocks, data = BLOCKS_L[version - 1], DATA_L[version - 1]
    ec = (TOTAL[version - 1] - data) // blocks
    short, longs = data // blocks, data % blocks
    sizes = [short + (1 if b >= blocks - longs else 0) for b in range(blocks)]
    parts = [[] for _ in range(blocks)]
    at = 0
    for i in range(short + 1):
        for b in range(blocks):
            if i < sizes[b]:
                parts[b].append(words[at])
                at += 1
    for _ in range(ec):
        for b in range(blocks):
            parts[b].append(words[at])
            at += 1
    if not all(_syndromes_zero(p, ec) for p in parts):
        raise Unreadable("a block's error correction doesn't match its data")
    stream = "".join(f"{w:08b}" for p in parts for w in p[: len(p) - ec])
    if stream[:4] != "0100":
        raise Unreadable("not byte mode")
    count_bits = 8 if version < 10 else 16
    count = int(stream[4 : 4 + count_bits], 2)
    start = 4 + count_bits
    return bytes(int(stream[start + 8 * i : start + 8 * i + 8], 2) for i in range(count)), version, _format(grid)


def penalty(grid):
    """ISO/IEC 18004 section 7.8.3's score, counted again from the text: N1 = 3 for a run of five of one color and 1
    for each module past five, N2 = 3 for each 2x2 block of one color, N3 = 40 for each 1:1:3:1:1 finder-like shape
    with four light modules on one side, inside the symbol, and N4 = 10 for each full 5% the dark share is from 50%."""
    n = len(grid)
    rows = ["".join("1" if module else "0" for module in row) for row in grid]
    lines = rows + ["".join(row[c] for row in rows) for c in range(n)]
    score = 0
    for line in lines:
        start = 0
        while start < n:
            end = start
            while end < n and line[end] == line[start]:
                end += 1
            if end - start >= 5:
                score += 3 + (end - start - 5)
            start = end
    for r in range(n - 1):
        for c in range(n - 1):
            if len({rows[r][c], rows[r][c + 1], rows[r + 1][c], rows[r + 1][c + 1]}) == 1:
                score += 3
    for line in lines:
        for i in range(n - 10):
            if line[i : i + 11] in ("10111010000", "00001011101"):
                score += 40
    dark = sum(row.count("1") for row in rows)
    off = abs(100 * dark - 50 * n * n)
    return score + 10 * (off // (5 * n * n))
