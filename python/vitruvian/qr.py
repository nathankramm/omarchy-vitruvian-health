"""A QR code for Copy for Liftosaur's link (round 76), from ISO/IEC 18004: byte mode, error correction level L, the
smallest version of 1 to 40 that holds the text, and the mask the standard's four penalty rules score lowest. The
standard library only: no package draws it."""

# per version 1–40 at level L: the error-correction codewords of each block and the number of blocks (ISO/IEC 18004,
# table 9)
EC_PER_BLOCK = (
    7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28,
    28, 28, 30, 30, 26, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30,
)  # fmt: skip
BLOCKS = (
    1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8,
    8, 9, 9, 10, 12, 12, 12, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 24, 25,
)  # fmt: skip
MAX_VERSION = 40
# level L's two bits in the format information, and the format's own mask (ISO/IEC 18004, 7.9)
LEVEL_L = 0b01
FORMAT_MASK = 0b101010000010010
FORMAT_POLY = 0b10100110111
VERSION_POLY = 0b1111100100101
MODE_BYTE = 0b0100
PAD = (0xEC, 0x11)
QUIET = 4
# the 1:1:3:1:1 finder shape with four light modules on one side, rule 3's pattern either way round
FINDER_LIKE = ((1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0), (0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1))


def size(version):
    return 17 + 4 * version


def raw_codewords(version):
    """The codewords a version holds once its patterns, format and version information are placed."""
    modules = (16 * version + 128) * version + 64
    if version >= 2:
        n = version // 7 + 2
        modules -= (25 * n - 10) * n - 55
        if version >= 7:
            modules -= 36
    return modules // 8


def data_codewords(version):
    return raw_codewords(version) - EC_PER_BLOCK[version - 1] * BLOCKS[version - 1]


def capacity(version):
    """The bytes byte mode holds at level L: what's left after the mode and the count."""
    count_bits = 8 if version < 10 else 16
    return (data_codewords(version) * 8 - 4 - count_bits) // 8


def version_for(data):
    """The smallest version that holds `data`, or None when version 40 can't."""
    return next((v for v in range(1, MAX_VERSION + 1) if len(data) <= capacity(v)), None)


def alignment_positions(version):
    if version == 1:
        return []
    n = version // 7 + 2
    step = 26 if version == 32 else (version * 4 + 4 + n * 2 - 3) // (n * 2 - 2) * 2
    last = size(version) - 7
    return [6] + [last - step * i for i in range(n - 2, -1, -1)]


# ---- Reed–Solomon over GF(256), x^8 + x^4 + x^3 + x^2 + 1 ----------------------------------------------------------

EXP = [0] * 512
LOG = [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = _x
    LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def _mul(a, b):
    return 0 if a == 0 or b == 0 else EXP[LOG[a] + LOG[b]]


def generator(degree):
    """The generator polynomial (x - a^0)(x - a^1)…, highest power first, its leading 1 left out."""
    poly = [1]
    for i in range(degree):
        poly = [a ^ _mul(b, EXP[i]) for a, b in zip(poly + [0], [0] + poly, strict=True)]
    return poly[1:]


def ec_codewords(data, degree):
    """The remainder of data · x^degree by the generator: the block's error-correction codewords."""
    gen = generator(degree)
    rem = [0] * degree
    for byte in data:
        factor = byte ^ rem[0]
        rem = rem[1:] + [0]
        for i, g in enumerate(gen):
            rem[i] ^= _mul(g, factor)
    return rem


# ---- the codewords -------------------------------------------------------------------------------------------------


def data_bits(data, version):
    """Mode, count, the bytes, the terminator, then pad codewords to the version's data capacity."""
    bits = [(MODE_BYTE >> i) & 1 for i in range(3, -1, -1)]
    count_bits = 8 if version < 10 else 16
    bits += [(len(data) >> i) & 1 for i in range(count_bits - 1, -1, -1)]
    for byte in data:
        bits += [(byte >> i) & 1 for i in range(7, -1, -1)]
    capacity_bits = data_codewords(version) * 8
    bits += [0] * min(4, capacity_bits - len(bits))
    bits += [0] * (-len(bits) % 8)
    words = [int("".join(map(str, bits[i : i + 8])), 2) for i in range(0, len(bits), 8)]
    words += [PAD[i % 2] for i in range(data_codewords(version) - len(words))]
    return words


def interleaved(words, version):
    """The data split into blocks (short ones first), each with its error correction, read column by column."""
    n = BLOCKS[version - 1]
    ec = EC_PER_BLOCK[version - 1]
    short = data_codewords(version) // n
    longs = data_codewords(version) % n
    blocks, at = [], 0
    for b in range(n):
        length = short + (1 if b >= n - longs else 0)
        blocks.append(words[at : at + length])
        at += length
    ecs = [ec_codewords(block, ec) for block in blocks]
    out = [block[i] for i in range(short + 1) for block in blocks if i < len(block)]
    return out + [e[i] for i in range(ec) for e in ecs]


# ---- the symbol ----------------------------------------------------------------------------------------------------


def _function_patterns(version):
    """(dark, reserved): the finders, separators, timing, alignment, the dark module, and the format and version
    areas held for later."""
    n = size(version)
    dark = [[False] * n for _ in range(n)]
    reserved = [[False] * n for _ in range(n)]

    def put(r, c, on):
        dark[r][c] = on
        reserved[r][c] = True

    for i in range(n):
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < n and 0 <= c < n:
                    ring = max(abs(dr - 3), abs(dc - 3))
                    put(r, c, ring != 2 and ring != 4)
    positions = alignment_positions(version)
    for r in positions:
        for c in positions:
            if (r, c) in ((6, 6), (6, n - 7), (n - 7, 6)):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    put(r + dr, c + dc, max(abs(dr), abs(dc)) != 1)
    for i in range(9):
        reserved[8][i] = reserved[i][8] = True
    for i in range(8):
        reserved[8][n - 1 - i] = reserved[n - 1 - i][8] = True
    put(n - 8, 8, True)
    if version >= 7:
        for i in range(18):
            reserved[n - 11 + i % 3][i // 3] = reserved[i // 3][n - 11 + i % 3] = True
    return dark, reserved


def _place(dark, reserved, codewords):
    """The codewords' bits, two columns at a time from the bottom right, up then down, around the timing column."""
    n = len(dark)
    bits = [(w >> i) & 1 for w in codewords for i in range(7, -1, -1)]
    at = 0
    right = n - 1
    while right >= 1:
        if right == 6:
            right = 5
        upward = ((right + 1) & 2) == 0
        for k in range(n):
            r = n - 1 - k if upward else k
            for c in (right, right - 1):
                if not reserved[r][c]:
                    dark[r][c] = at < len(bits) and bits[at] == 1
                    at += 1
        right -= 2


MASKS = (
    lambda r, c: (r + c) % 2 == 0,
    lambda r, c: r % 2 == 0,
    lambda r, c: c % 3 == 0,
    lambda r, c: (r + c) % 3 == 0,
    lambda r, c: (r // 2 + c // 3) % 2 == 0,
    lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
    lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0,
    lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0,
)


def _masked(dark, reserved, mask):
    test = MASKS[mask]
    n = len(dark)
    return [[dark[r][c] ^ (not reserved[r][c] and test(r, c)) for c in range(n)] for r in range(n)]


def bch(value, poly, bits):
    """value · x^(degree of poly), its remainder by poly appended: the format's or the version's check bits."""
    degree = poly.bit_length() - 1
    rem = value << degree
    for shift in range(bits - 1, degree - 1, -1):
        if rem & (1 << shift):
            rem ^= poly << (shift - degree)
    return (value << degree) | rem


def format_bits(mask):
    return bch(LEVEL_L << 3 | mask, FORMAT_POLY, 15) ^ FORMAT_MASK


def version_bits(version):
    return bch(version, VERSION_POLY, 18)


def _put_format(grid, mask):
    n = len(grid)
    bits = format_bits(mask)
    for i in range(15):
        on = (bits >> i) & 1 == 1
        # around the top-left finder
        if i < 6:
            grid[i][8] = on
        elif i < 8:
            grid[i + 1][8] = on
        else:
            grid[8][14 - i + (1 if i == 8 else 0)] = on
        # beside the other two
        if i < 8:
            grid[8][n - 1 - i] = on
        else:
            grid[n - 15 + i][8] = on


def _put_version(grid, version):
    if version < 7:
        return
    n = len(grid)
    bits = version_bits(version)
    for i in range(18):
        on = (bits >> i) & 1 == 1
        grid[n - 11 + i % 3][i // 3] = on
        grid[i // 3][n - 11 + i % 3] = on


# ---- the penalty -------------------------------------------------------------------------------------------------


def _runs_score(line):
    score, run, last = 0, 0, None
    for on in line:
        run = run + 1 if on == last else 1
        last = on
        if run == 5:
            score += 3
        elif run > 5:
            score += 1
    return score


def _finder_like(line):
    bits = [1 if on else 0 for on in line]
    return sum(1 for i in range(len(bits) - 10) if tuple(bits[i : i + 11]) in FINDER_LIKE)


def penalty(grid):
    """The four rules: runs of five or more, 2×2 blocks of one color, finder-like shapes, and dark share away from
    half."""
    n = len(grid)
    columns = [[grid[r][c] for r in range(n)] for c in range(n)]
    score = sum(_runs_score(line) for line in grid) + sum(_runs_score(line) for line in columns)
    score += 3 * sum(
        1
        for r in range(n - 1)
        for c in range(n - 1)
        if grid[r][c] == grid[r][c + 1] == grid[r + 1][c] == grid[r + 1][c + 1]
    )
    score += 40 * (sum(_finder_like(line) for line in grid) + sum(_finder_like(line) for line in columns))
    dark = sum(sum(line) for line in grid)
    score += 10 * (abs(dark * 20 - n * n * 10) // (n * n))
    return score


def encode(data, mask=None):
    """The symbol's rows, dark True, with no quiet zone; None when version 40 can't hold `data`."""
    version = version_for(data)
    if version is None:
        return None
    dark, reserved = _function_patterns(version)
    _place(dark, reserved, interleaved(data_bits(data, version), version))
    best = None
    for m in range(len(MASKS)) if mask is None else (mask,):
        grid = _masked(dark, reserved, m)
        _put_format(grid, m)
        _put_version(grid, version)
        score = penalty(grid)
        if best is None or score < best[0]:
            best = (score, grid)
    return best[1]


def runs(grid):
    """Each row's dark runs as [x, y, width], with the quiet zone's offset: what the window paints."""
    out = []
    for y, line in enumerate(grid):
        x = 0
        while x < len(line):
            if not line[x]:
                x += 1
                continue
            start = x
            while x < len(line) and line[x]:
                x += 1
            out.append([start + QUIET, y + QUIET, x - start])
    return out
