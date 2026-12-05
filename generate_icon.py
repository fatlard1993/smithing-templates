#!/usr/bin/env python3
"""Generate Smithing Templates' mod menu icon. Four pictures, each showing
trims on what the mod trims besides armor; --variant picks one, and DEFAULT
is the one the mod ships.

1. Three item frames in a dark oak wall, front-on, each holding a trimmed
   item in a different material: a netherite sword in gold Ward, a diamond
   pickaxe in redstone Ward and a mace in amethyst Silence.
2. A player seen from behind, gliding on spread elytra in gold Silence,
   banking a little, on a clean sky over two flat clouds.
3. A weapon rack: a netherite sword in gold Ward, a diamond pickaxe in
   redstone Ward and a bow in amethyst Rib, hung upright side by side on a
   stone brick wall, large, without frames.
4. Three shields hung side by side on a dark oak wall: diamond Vex, gold
   Silence and redstone Bolt.

Each scene keeps one texel size. The only exception is the items inside the
frames of variant 1, which the game itself draws at half a wall texel; here
they are two thirds of one, so they still read.

The tools' inlays are the mod's own drawings from art/, laid on the vanilla
icon the way the game draws a trimmed tool; the shields' faces and the
elytra's wings take vanilla's own worn trim, as the mod lays it on them. The
art reader, worn-trim reader, palette shades and PNG reader and writer are
generate_trims.py's own, so the icon draws the trims the mod ships. Pure
stdlib (zlib + struct), no Pillow. Deterministic: re-running produces
identical bytes. Source pixels are read straight out of the vanilla
Minecraft jar.

Usage: python3 generate_icon.py [--variant 1|2|3|4] [--out path] [path/to/minecraft.jar]
"""

import math
import os
import sys

sys.dont_write_bytecode = True  # importing generate_trims leaves no __pycache__ behind
from generate_trims import (ASSETS, SHADES, SHIELD_HEIGHT, SHIELD_WIDTH, WINGS_LEFT, WINGS_TEXTURE,
                            WINGS_TOP, decode_png, jar_json, jar_read, path_of, read_art,
                            trim_permutations, worn, write_png)

SIZE = 128
OUT = os.path.join(ASSETS, "icon.png")
SKY = (0x7E, 0xA6, 0xF8, 255)
EDGE = (0x14, 0x12, 0x18, 255)
CLEAR = (0, 0, 0, 0)


# Sprites: rows of RGBA tuples.

def texture(path):
    return decode_png(jar_read("assets/minecraft/textures/" + path))


def scaled(sprite, k):
    return [[px for px in row for _ in range(k)] for row in sprite for _ in range(k)]


def put(canvas, sprite, left, top):
    for y, row in enumerate(sprite):
        for x, px in enumerate(row):
            if px[3] and 0 <= top + y < SIZE and 0 <= left + x < SIZE:
                canvas[top + y][left + x] = px


def outlined(sprite, edge=EDGE):
    """The sprite with a one pixel ring round it, one pixel bigger on every side."""
    h, w = len(sprite), len(sprite[0])

    def solid(x, y):
        return 0 <= x < w and 0 <= y < h and sprite[y][x][3]

    return [[sprite[y - 1][x - 1] if solid(x - 1, y - 1) else
             edge if any(solid(x - 1 + dx, y - 1 + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) else CLEAR
             for x in range(w + 2)] for y in range(h + 2)]


def shadow(canvas, sprite, left, top, d, f=0.55):
    """Darken the canvas where the sprite would fall, d pixels down and right:
    the shade a thing hung on a wall casts on it."""
    for y, row in enumerate(sprite):
        for x, px in enumerate(row):
            sx, sy = left + x + d, top + y + d
            if px[3] and 0 <= sy < SIZE and 0 <= sx < SIZE:
                canvas[sy][sx] = lit(canvas[sy][sx], f)


def lit(px, f):
    return (int(px[0] * f), int(px[1] * f), int(px[2] * f), px[3])


def wall(tex, k, f=1.0, dx=0, dy=0):
    """A canvas tiled with a block texture at k pixels a texel, shaded by f."""
    n = len(tex)
    return [[lit(tex[((y + dy) // k) % n][((x + dx) // k) % n], f) for x in range(SIZE)] for y in range(SIZE)]


def sky(canvas):
    return [[px if px[3] else SKY for px in row] for row in canvas]


# Trims.

_BASE = []


def base():
    """vanilla's trim_base palette, the shades the mod's art and the worn trims are drawn in."""
    if not _BASE:
        key, _ = trim_permutations()
        _BASE.extend(decode_png(jar_read("assets/minecraft/textures/palettes/%s.png" % path_of(key)))[0])
    return _BASE


def palette(material):
    return texture("palettes/trim/%s.png" % material)[0]


def tool(kind, item, pattern, material):
    """A tool's icon with the mod's inlay for the pattern laid on it in the material."""
    sprite = [list(row) for row in texture("item/%s.png" % item)]
    colours = palette(material)
    for y, line in enumerate(read_art(kind)[pattern]):
        for x, c in enumerate(line):
            if c != "." and sprite[y][x][3]:
                sprite[y][x] = colours[SHADES[c]]
    return sprite


def recoloured(rows, material):
    colours = palette(material)
    return [[None if px is None else colours[base().index(px)] for px in row] for row in rows]


def shield(pattern, material):
    """The shield's plate and rim, as the entity texture keeps its front face,
    with the pattern's worn trim across it the way the mod lays it there."""
    plate = texture("entity/shield/shield_base_nopattern.png")
    sprite = [row[:SHIELD_WIDTH + 2] for row in plate[:SHIELD_HEIGHT + 2]]
    for y, row in enumerate(recoloured(worn("minecraft:" + pattern, base()), material)):
        for x, px in enumerate(row):
            if px is not None:
                sprite[2 + y][1 + x] = px
    return sprite


def wing(pattern, material):
    """An elytra wing's broad face with the pattern's worn trim on it, the way the
    mod writes the wings' trim texture, cropped to the wing."""
    wings = [list(row) for row in decode_png(jar_read(WINGS_TEXTURE))]
    for y, row in enumerate(recoloured(worn("minecraft:" + pattern, base()), material)):
        for x, px in enumerate(row):
            tx, ty = WINGS_LEFT + x, WINGS_TOP + y
            if px is not None and wings[ty][tx][3]:
                wings[ty][tx] = px
    face = [row[WINGS_LEFT:WINGS_LEFT + 12] for row in wings[0:WINGS_TOP + 22]]
    while not any(px[3] for px in face[0]):
        face.pop(0)
    return face


# Vanilla models, front-on.

def item_frame():
    """An item frame as it hangs on a wall, seen square on: the north faces of
    vanilla's item frame model, its birch rim and leather back, in a sixteen by
    sixteen block face."""
    textures = {"wood": texture("block/birch_planks.png"), "back": texture("block/item_frame.png")}
    sprite = [[CLEAR] * 16 for _ in range(16)]
    for element in jar_json("assets/minecraft/models/block/template_item_frame.json")["elements"]:
        face = element["faces"].get("north")
        if not face:
            continue
        x0, y0 = 16 - element["to"][0], 16 - element["to"][1]
        x1, y1 = 16 - element["from"][0], 16 - element["from"][1]
        u0, v0, u1, v1 = face["uv"]
        tex = textures[face["texture"][1:]]
        for y in range(int(y0), int(y1)):
            for x in range(int(x0), int(x1)):
                u = int(u0 + (x - x0 + 0.5) * (u1 - u0) / (x1 - x0))
                v = int(v0 + (y - y0 + 0.5) * (v1 - v0) / (y1 - y0))
                sprite[y][x] = tex[v][u]
    return sprite


def player_back(skin):
    """A player seen from behind, arms at the sides, from the skin's back faces:
    sixteen texels wide, thirty-two tall."""
    s = texture("entity/player/wide/%s.png" % skin)
    sprite = [[CLEAR] * 16 for _ in range(32)]

    def face(u, v, w, h, x, y):
        for j in range(h):
            for i in range(w):
                sprite[y + j][x + i] = s[v + j][u + i]

    face(24, 8, 8, 8, 4, 0)      # head
    face(32, 20, 8, 12, 4, 8)    # body
    face(44, 52, 4, 12, 0, 8)    # left arm, on the left from behind
    face(52, 20, 4, 12, 12, 8)   # right arm
    face(28, 52, 4, 12, 4, 20)   # left leg
    face(12, 20, 4, 12, 8, 20)   # right leg
    return sprite


def turned(canvas, sprite, k, ox, oy, angle, pivot=(0, 0), mirror=False):
    """Draw the sprite at k pixels a texel, turned clockwise by angle radians
    about its texel point pivot, which lands on (ox, oy); mirror flips it left
    to right first. Each screen pixel is traced back to its texel, as the game
    draws a turned model part."""
    c, s = math.cos(angle), math.sin(angle)
    h, w = len(sprite), len(sprite[0])
    for sy in range(SIZE):
        for sx in range(SIZE):
            dx, dy = (sx + 0.5 - ox) / k, (sy + 0.5 - oy) / k
            u, v = c * dx + s * dy, -s * dx + c * dy
            if mirror:
                u = -u
            u, v = u + pivot[0], v + pivot[1]
            if 0 <= u < w and 0 <= v < h:
                p = sprite[int(v)][int(u)]
                if p[3]:
                    canvas[sy][sx] = p


def cloud(canvas, left, top, w, h, k):
    """A flat cloud as the game draws one, w by h texels: white, its underside a shade greyer."""
    for y in range(top, top + h * k):
        for x in range(left, left + w * k):
            if 0 <= y < SIZE and 0 <= x < SIZE:
                canvas[y][x] = (0xF4, 0xF6, 0xFA, 255) if y < top + (h - 1) * k else (0xD8, 0xDE, 0xEA, 255)


# The four pictures.

def frames():
    """Three item frames side by side in a dark oak wall."""
    k = 3
    canvas = wall(texture("block/dark_oak_planks.png"), k, 0.8, dx=6)
    # The frame's rim and back, twelve texels square inside the sixteen of a block face.
    rim = [row[2 * k:14 * k] for row in scaled(item_frame(), k)[2 * k:14 * k]]
    items = [tool("sword", "netherite_sword", "ward", "gold"),
             tool("pickaxe", "diamond_pickaxe", "ward", "redstone"),
             tool("mace", "mace", "silence", "amethyst")]
    top = (SIZE - len(rim)) // 2
    for i, item in enumerate(items):
        left = 4 + i * 42
        shadow(canvas, rim, left, top, 2)
        put(canvas, rim, left, top)
        sprite = outlined(scaled(item, 2))
        shadow(canvas, sprite, left + 1, top + 1, 1, 0.7)
        put(canvas, sprite, left + 1, top + 1)
    return canvas


def elytra():
    """A player from behind, gliding on spread elytra in gold Silence, banking
    a little, over a clean sky with two flat clouds far below."""
    k = 3
    bank = math.radians(-8)
    spread = math.radians(30)
    canvas = [[SKY] * SIZE for _ in range(SIZE)]
    cloud(canvas, -6, 104, 14, 3, k)
    cloud(canvas, 88, 112, 16, 3, k)
    figure = [[CLEAR] * SIZE for _ in range(SIZE)]
    # The shoulders' middle, between the wings' roots, at (64, 46).
    ox, oy = 64, 46
    turned(figure, player_back("steve"), k, ox, oy, bank, pivot=(8, 8))
    wings = [[CLEAR] * SIZE for _ in range(SIZE)]
    face = wing("silence", "gold")
    for mirror, side in ((False, 1), (True, -1)):
        # Each wing's root sits a third of a texel off the spine, a little under the shoulders.
        rx, ry = 1 / 3 * side, 0.4
        c, s = math.cos(bank), math.sin(bank)
        turned(wings, face, k, ox + k * (c * rx - s * ry), oy + k * (s * rx + c * ry),
               bank - side * spread, mirror=mirror)
    put(canvas, outlined(figure), -1, -1)
    put(canvas, outlined(wings), -1, -1)
    return canvas


def rack():
    """A sword, a pickaxe and a bow hung upright on a stone brick wall."""
    k = 4
    canvas = wall(texture("block/stone_bricks.png"), k, 0.8, dy=10)
    items = [(tool("sword", "netherite_sword", "ward", "gold"), 20),
             (tool("pickaxe", "diamond_pickaxe", "ward", "redstone"), 63),
             (tool("bow", "bow", "rib", "amethyst"), 107)]
    for item, x in items:
        layer = [[CLEAR] * SIZE for _ in range(SIZE)]
        # Turned an eighth back, as an item frame turns one, so each hangs upright.
        turned(layer, item, k, x, 66, math.radians(-45), pivot=(8, 8))
        sprite = outlined(layer)
        shadow(canvas, sprite, -1, -1, 3)
        put(canvas, sprite, -1, -1)
    return canvas


def shields():
    """Three trimmed shields hung side by side on a dark oak wall."""
    k = 3
    canvas = wall(texture("block/dark_oak_planks.png"), k, 0.75)
    hung = [("vex", "diamond", 0, 30), ("silence", "gold", 43, 22), ("bolt", "redstone", 86, 30)]
    for pattern, material, left, top in hung:
        sprite = outlined(scaled(shield(pattern, material), k))
        shadow(canvas, sprite, left, top, 3)
        put(canvas, sprite, left, top)
    return canvas


VARIANTS = {"1": frames, "2": elytra, "3": rack, "4": shields}
DEFAULT = "3"


def main():
    args = sys.argv[1:]
    variant, out, jar = DEFAULT, OUT, []
    while args:
        a = args.pop(0)
        if a == "--variant":
            variant = args.pop(0)
        elif a == "--out":
            out = args.pop(0)
        else:
            jar = [a]
    if variant not in VARIANTS:
        sys.exit("--variant is one of " + ", ".join(sorted(VARIANTS)))
    sys.argv[1:] = jar  # generate_trims finds the jar from the first argument
    icon = VARIANTS[variant]()
    assert len(icon) == SIZE and len(icon[0]) == SIZE, "mod menu icons are 128x128"
    write_png(out, icon)


if __name__ == "__main__":
    main()
