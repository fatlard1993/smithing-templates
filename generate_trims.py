#!/usr/bin/env python3
"""Generate everything Smithing Templates ships: the trim art for every vanilla
tool, the models and item definitions that put it on them, the smithing
recipes, and the wording that tells players the templates take tools.

Vanilla is the source of truth for what exists. The patterns come from its own
armor trim recipes, the colours from its own trim palettes, the tools from its
own tool tags, and each tool's item definition is vanilla's with the trim
layered on top. All this script adds is the art in art/: one inlay per pattern per
kind of tool, drawn once over the silhouette every tool of that kind shares, so a
tool's icon shows which pattern it carries. A shield's face and a worn elytra's
wings take vanilla's own worn trim for the pattern instead.

Each inlay is one model, whatever the material: one white mask per shade, each its
own layer, tinted at draw time with the material palette's colour for that shade.
White times the tint is the tint, so it draws exactly the pixels vanilla's paletted
atlas would have, and the game bakes one model per tool and pattern rather than one
per tool, pattern and material.

A pattern vanilla adds that has no art stops the script rather than shipping a
trim with nothing drawn on it.

Pure stdlib PNG reader and writer (zlib + struct) so it runs without Pillow, the
same script generated art approach as the rest of the suite. Deterministic:
re-running produces identical bytes.

Usage: python3 generate_trims.py [path/to/minecraft.jar]
"""

import glob
import json
import os
import shutil
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MOD_ID = "smithing-templates-justfatlard"
RESOURCES = os.path.join(HERE, "src/main/resources")
ASSETS = os.path.join(RESOURCES, "assets", MOD_ID)
DATA = os.path.join(RESOURCES, "data", MOD_ID)
ART = os.path.join(HERE, "art")

_JAR = None


def minecraft_version():
    """The version this mod targets, so the sprite is cut from the same jar the
    mod is built against rather than whatever happens to be cached."""
    path = os.path.join(HERE, "gradle.properties")
    if not os.path.exists(path):
        return None
    for line in open(path):
        key, sep, value = line.partition("=")
        if sep and key.strip() == "minecraft_version":
            return value.strip()
    return None


def find_jar():
    """Loom caches the remapped Minecraft jars after a build; that is where the
    vanilla files come from. Override with an argument or $MINECRAFT_JAR."""
    global _JAR
    if _JAR:
        return _JAR
    if len(sys.argv) > 1:
        _JAR = sys.argv[1]
        return _JAR
    if os.environ.get("MINECRAFT_JAR"):
        _JAR = os.environ["MINECRAFT_JAR"]
        return _JAR
    cache = os.path.expanduser("~/.gradle/caches/fabric-loom")
    names = ("minecraft-merged.jar", "minecraft-client.jar")
    found = []
    version = minecraft_version()
    if version:
        for name in names:
            found += glob.glob(os.path.join(cache, version, name))
    if not found:
        for name in names:
            found += glob.glob(os.path.join(cache, "*", name))
    if not found:
        sys.exit("no cached Minecraft jar found: build the mod once, "
                 "or pass a jar path as the first argument")
    _JAR = max(found, key=os.path.getmtime)
    return _JAR


def decode_png(data):
    """Minimal PNG reader: no interlacing, every colour type and bit depth
    vanilla actually ships. Returns rows of RGBA tuples."""
    pos = 8
    idat = b""
    width = height = depth = ctype = None
    palette = trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert interlace == 0, "interlaced PNG not supported"
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    # Greyscale and RGB images mark their bare pixels with one key colour in tRNS.
    key = None
    if trns and ctype == 0:
        key = struct.unpack(">H", trns[:2])[0]
    elif trns and ctype == 2:
        key = struct.unpack(">HHH", trns[:6])
    stride = (width * channels * depth + 7) // 8
    step = max(1, (channels * depth) // 8)
    raw = zlib.decompress(idat)
    out = bytearray(stride * height)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if filt == 1:
            for i in range(step, stride):
                line[i] = (line[i] + line[i - step]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                b = prev[i]
                c = prev[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line

    pixels = []
    if depth < 8:
        per = 8 // depth
        mask = (1 << depth) - 1
        for y in range(height):
            base = y * stride
            row = []
            for x in range(width):
                i = x * channels
                value = (out[base + i // per] >> (8 - depth * (i % per + 1))) & mask
                if ctype == 3:
                    r, g, b = palette[value * 3:value * 3 + 3]
                    a = trns[value] if trns and value < len(trns) else 255
                    row.append((r, g, b, a))
                else:
                    v = value * 255 // mask
                    row.append((v, v, v, 0 if value == key else 255))
            pixels.append(row)
        return pixels

    for y in range(height):
        base = y * stride
        row = []
        for x in range(width):
            i = base + x * channels
            if ctype == 6:
                row.append(tuple(out[i:i + 4]))
            elif ctype == 2:
                rgb = (out[i], out[i + 1], out[i + 2])
                row.append(rgb + (0 if rgb == key else 255,))
            elif ctype == 4:
                row.append((out[i], out[i], out[i], out[i + 1]))
            elif ctype == 0:
                row.append((out[i], out[i], out[i], 0 if out[i] == key else 255))
            else:
                r, g, b = palette[out[i] * 3:out[i] * 3 + 3]
                a = trns[out[i]] if trns and out[i] < len(trns) else 255
                row.append((r, g, b, a))
        pixels.append(row)
    return pixels


def write_png(path, pixels):
    """pixels: rows of RGBA tuples."""
    height = len(pixels)
    width = len(pixels[0])
    raw = b"".join(b"\x00" + b"".join(bytes(px) for px in row) for row in pixels)

    def chunk(tag, body):
        c = tag + body
        return struct.pack(">I", len(body)) + c + struct.pack(">I", zlib.crc32(c))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%dx%d)" % (path, width, height))


def jar_read(path):
    with zipfile.ZipFile(find_jar()) as jar:
        return jar.read(path)


def jar_json(path):
    return json.loads(jar_read(path))


def jar_list(prefix, suffix):
    with zipfile.ZipFile(find_jar()) as jar:
        return sorted(n for n in jar.namelist() if n.startswith(prefix) and n.endswith(suffix))


def write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(value, f, indent=2)
        f.write("\n")


def write_definition(path, value):
    """An item definition, without indentation. A trimmed tool's runs to hundreds of
    cases, and Pandorical holds every byte of it in memory on the server and on each
    client for as long as they are connected, so the spaces would cost what they weigh."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(value, f, separators=(",", ":"))
        f.write("\n")


def path_of(identifier):
    return identifier.split(":", 1)[-1]


# What takes a trim besides armor, by kind: a vanilla tag, or the items themselves
# where vanilla has no tag for them.
KINDS = {
    "sword": "swords",
    "pickaxe": "pickaxes",
    "axe": "axes",
    "shovel": "shovels",
    "hoe": "hoes",
    "spear": "spears",
    "bow": ["minecraft:bow"],
    "crossbow": ["minecraft:crossbow"],
    "mace": ["minecraft:mace"],
    "elytra": ["minecraft:elytra"],
}

# A bow and a crossbow change drawing as they are drawn and loaded. Every drawing takes the
# inlay, so the trim stays on through the shot.
FRAMES = {
    "minecraft:bow": ["bow_pulling_0", "bow_pulling_1", "bow_pulling_2"],
    "minecraft:crossbow": ["crossbow_pulling_0", "crossbow_pulling_1", "crossbow_pulling_2",
                           "crossbow_arrow", "crossbow_firework"],
}

# Where there is room for a pattern, on a shield's face and a worn elytra's wings, it is
# vanilla's own worn trim, read from the armor texture rather than redrawn: the helmet's band
# over the chestplate's front, each taken with a little of the sides it wraps onto. That
# window is twelve wide and twenty tall, the size of a shield's plate inside its rim.
WORN_HEAD = (6, 8, 18, 16)
WORN_BODY = (18, 20, 30, 32)
WORN_WIDTH, WORN_HEIGHT = 12, 20

# The game draws one wing texture on both wings; the window sits on that wing's broad face.
WINGS_TEXTURE = "assets/minecraft/textures/entity/equipment/wings/elytra.png"
WINGS_LEFT, WINGS_TOP = 34, 1

# A tool in the trim of its own metal takes the darker shade, the way iron trim on
# iron armor does, so the inlay still reads against a head of the same metal.
TIER_PALETTE = {
    "copper": "copper",
    "iron": "iron",
    "golden": "gold",
    "diamond": "diamond",
    "netherite": "netherite",
}

# Letters in art/, as indexes into vanilla's trim_base palette: the same four shades
# vanilla's own armor trim icons are drawn in.
SHADES = {"W": 0, "H": 1, "M": 2, "D": 6}

# An item/generated model reads at most this many layers, and stops at the first one missing.
GENERATED_LAYERS = 5

# A mask: the pixels of one shade, white, so the tint laid on them is the colour drawn.
WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)


def read_art(kind):
    """Drawing name to its sixteen rows of sixteen, from art/<kind>.txt."""
    art = {}
    name = None
    for line in open(os.path.join(ART, kind + ".txt")):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        if not line.strip(".WHMD"):
            art[name].append(line)
        else:
            name = line
            art[name] = []
    for name, rows in art.items():
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), "%s/%s is not 16x16" % (kind, name)
    return art


def vanilla_patterns():
    """Pattern id to template id, from vanilla's armor trim recipes."""
    found = {}
    for name in jar_list("data/minecraft/recipe/", "_smithing_trim.json"):
        recipe = jar_json(name)
        if recipe.get("type") == "minecraft:smithing_trim":
            found[recipe["pattern"]] = recipe["template"]
    return found


def trim_permutations():
    """Palette name to palette texture, from the paletted source vanilla's armor
    trim icons are built with, so a material vanilla adds is picked up here too."""
    for source in jar_json("assets/minecraft/atlases/items.json")["sources"]:
        if source.get("palette_key") == "minecraft:trim_base":
            return source["palette_key"], source["permutations"]
    sys.exit("vanilla's items atlas has no trim palette source")


def materials():
    """Trim material id to the palette it draws with."""
    found = {}
    for name in jar_list("data/minecraft/trim_material/", ".json"):
        material = "minecraft:" + os.path.basename(name)[:-len(".json")]
        found[material] = path_of(jar_json(name)["palette_id"]).split("/")[-1]
    return found


def tools(kind):
    """The items of a kind that take a trim: wooden and stone tools are too plain a stock to inlay."""
    source = KINDS[kind]
    if not isinstance(source, list):
        source = jar_json("data/minecraft/tags/item/%s.json" % source)["values"]
    return [item for item in source if not path_of(item).startswith(("wooden_", "stone_"))]


# The masks' own folder, so the items atlas takes them by directory without also taking
# vanilla's armor trim icons from trims/items.
INLAYS = "trim_inlays"


def mask_texture(kind, pattern, shade):
    """One shade of one inlay, named for its index in trim_base."""
    return "%s:%s/%s/%s_%d" % (MOD_ID, INLAYS, kind, path_of(pattern), shade)


def overlay_model(kind, pattern):
    return "%s:item/trim/%s/%s" % (MOD_ID, kind, path_of(pattern))


def flat_models(tool):
    """The tool's flat inventory model and every frame it changes to."""
    return ["minecraft:item/" + name for name in [path_of(tool)] + FRAMES.get(tool, [])]


def vanilla_texture(model):
    layer0 = jar_json("assets/minecraft/models/%s.json" % path_of(model))["textures"]["layer0"]
    return decode_png(jar_read("assets/minecraft/textures/%s.png" % path_of(layer0)))


def inlays(kind, patterns):
    """Pattern to its drawing for this kind of tool. A pattern with no drawing stops
    the script rather than shipping a trim with nothing on it."""
    art = read_art(kind)
    missing = [path_of(p) for p in patterns if path_of(p) not in art]
    if missing:
        sys.exit("art/%s.txt has no drawing for %s" % (kind, ", ".join(missing)))
    return {pattern: art[path_of(pattern)] for pattern in patterns}


def check_fits(kind, drawings, silhouettes):
    """Every lit pixel lands on every tool of its kind, so no material ever paints
    a pixel into the air beside one, and on a pixel every frame of the tool draws
    alike, so no inlay covers a string or a loaded arrow."""
    for tool, frames in silhouettes.items():
        for pattern, rows in drawings.items():
            for y, line in enumerate(rows):
                for x, c in enumerate(line):
                    if c == ".":
                        continue
                    if any(frame[y][x][3] == 0 for frame in frames):
                        sys.exit("%s/%s paints off %s at %d,%d" % (kind, path_of(pattern), tool, x, y))
                    if any(frame[y][x] != frames[0][y][x] for frame in frames):
                        sys.exit("%s/%s paints over what moves on %s at %d,%d" % (kind, path_of(pattern), tool, x, y))


def write_masks(kind, pattern, shades_of_pixels):
    """One white mask per shade the drawing uses, from rows of trim_base indexes (None where
    bare). Returns the shades lightest first: the order of the model's layers and of the
    tints laid on them."""
    shades = sorted({s for row in shades_of_pixels for s in row if s is not None})
    for shade in shades:
        pixels = [[WHITE if s == shade else CLEAR for s in row] for row in shades_of_pixels]
        write_png(os.path.join(ASSETS, "textures", path_of(mask_texture(kind, pattern, shade)) + ".png"), pixels)
    return shades


def write_overlays(kind, drawings):
    """Pattern to the shades its inlay is drawn in, for the layers and the tints."""
    return {pattern: write_masks(kind, pattern, [[SHADES[c] if c != "." else None for c in line] for line in rows])
            for pattern, rows in drawings.items()}


def parent_layers(model):
    """The layers a model's parents already give it: an overlay that leaves out a layer one
    of them sets would draw that layer, the tool itself, tinted, over the tool."""
    found = set()
    while model and not model.startswith("builtin/"):
        data = jar_json("assets/minecraft/models/%s.json" % path_of(model))
        found |= {k for k in data.get("textures", {}) if k.startswith("layer")}
        model = data.get("parent")
    return found


def write_models(kind, layers, tool_ids):
    """Each overlay is held the way its tool's own model is, so the two stay lined
    up in the hand: a sword is handheld, an elytra is not. A bow's own model says how
    it is held, so its overlay is parented on the bow itself, and every layer the bow
    sets is set again here."""
    flat = flat_models(tool_ids[0])[0]
    model = jar_json("assets/minecraft/models/%s.json" % path_of(flat))
    parent = flat if "display" in model else model["parent"]
    inherited = parent_layers(parent)
    for pattern, shades in layers.items():
        if len(shades) > GENERATED_LAYERS:
            sys.exit("%s/%s is drawn in %d shades; a model takes %d layers" % (kind, path_of(pattern), len(shades), GENERATED_LAYERS))
        textures = {"layer%d" % n: mask_texture(kind, pattern, shade) for n, shade in enumerate(shades)}
        if inherited - set(textures):
            sys.exit("%s/%s leaves %s of %s showing" % (kind, path_of(pattern), ", ".join(sorted(inherited - set(textures))), parent))
        write_json(os.path.join(ASSETS, "models", path_of(overlay_model(kind, pattern)) + ".json"), {
            "parent": parent,
            "textures": textures,
        })


def palette_colours(permutations):
    """Palette name to its colours, one per trim_base shade, as the tints that stand in for
    the paletted atlas. A tint is opaque, so a palette that is not cannot be matched by one."""
    colours = {}
    for name, texture in sorted(permutations.items()):
        row = decode_png(jar_read("assets/minecraft/textures/palettes/%s.png" % path_of(texture)))[0]
        if any(px[3] != 255 for px in row):
            sys.exit("the %s trim palette is not opaque; a tint cannot draw it" % name)
        colours[name] = [(r << 16) | (g << 8) | b for r, g, b, _ in row]
    return colours


def palette_for(palette, darker, colours):
    """A tool in the trim of its own metal takes the darker shade, as armor does."""
    if palette == darker and palette + "_darker" in colours:
        return palette + "_darker"
    return palette


def tints(colours, shades):
    """One tint per layer, each the palette's colour for the shade that layer masks."""
    return [{"type": "minecraft:constant", "value": colours[shade]} for shade in shades]


def trimmed(leaf, select):
    """The leaf with a trim drawn over it; with no trim the select draws nothing."""
    return {"type": "minecraft:composite", "models": [leaf, dict(select, fallback={"type": "minecraft:empty"})]}


def by_pattern(kind, layers, colours, material_palettes, darker=None):
    """The pattern picks the drawing and the material its colour: every material names
    the same model and lays its own palette's colours on its layers."""
    return {
        "type": "minecraft:select",
        "property": "minecraft:component",
        "component": "minecraft:trim",
        "cases": [{"when": {"material": material, "pattern": pattern},
                   "model": {"type": "minecraft:model",
                             "model": overlay_model(kind, pattern),
                             "tints": tints(colours[palette_for(palette, darker, colours)], shades)}}
                  for pattern, shades in layers.items() for material, palette in sorted(material_palettes.items())],
    }


def uses(models):
    """Matches every use of the tool's flat models and nothing else: a spear's model
    in the hand is a different, larger drawing that this art does not fit, and a torn
    elytra's icon shows no trim."""
    return lambda node: node.get("type") == "minecraft:model" and node.get("model") in models


def models_in(node):
    if isinstance(node, list):
        return set().union(*map(models_in, node))
    if not isinstance(node, dict):
        return set()
    found = {node["model"]} if node.get("type") == "minecraft:model" else set()
    return found.union(*map(models_in, node.values()))


def dress(node, matches, wrap):
    """Wrap every node that matches, wherever it sits in the definition, and leave
    everything else alone."""
    if isinstance(node, list):
        return [dress(n, matches, wrap) for n in node]
    if not isinstance(node, dict):
        return node
    if matches(node):
        return wrap(node)
    return {k: dress(v, matches, wrap) for k, v in node.items()}


def undress(node):
    """A definition as it was before this script wrapped it, so dressing it again
    never wraps a trim inside a trim."""
    if isinstance(node, list):
        return [undress(n) for n in node]
    if not isinstance(node, dict):
        return node
    models = node.get("models")
    if node.get("type") == "minecraft:composite" and len(models) == 2 \
            and (models[1].get("component") == "minecraft:trim"
                 or models[1].get("property") == "minecraft:trim_material"):
        return undress(models[0])
    return {k: undress(v) for k, v in node.items()}


def write_item_definitions(kind, layers, colours, material_palettes, tool_ids):
    """Vanilla's own definition for each tool, with the trim drawn over it. A tool
    with no trim draws nothing on top and looks exactly as it always has."""
    for tool in tool_ids:
        name = path_of(tool)
        darker = TIER_PALETTE.get(name.split("_")[0])
        definition = jar_json("assets/minecraft/items/%s.json" % name)
        missing = set(flat_models(tool)) - models_in(definition)
        if missing:
            sys.exit("%s's item definition never uses %s" % (tool, ", ".join(sorted(missing))))
        dressed = dress(definition, uses(flat_models(tool)),
            lambda leaf: trimmed(leaf, by_pattern(kind, layers, colours, material_palettes, darker)))
        write_definition(os.path.join(RESOURCES, "assets/minecraft/items/%s.json" % name), dressed)


def write_atlas():
    """Atlas sources from every pack are merged, so this adds the masks beside vanilla's
    own sprites rather than replacing its list. The masks are taken as they are: their
    colour is the tint's, laid on as they are drawn, not one sprite per material."""
    write_json(os.path.join(RESOURCES, "assets/minecraft/atlases/items.json"), {
        "sources": [{
            "type": "minecraft:directory",
            "source": INLAYS,
            "prefix": INLAYS + "/",
        }]
    })


def write_data(patterns, tool_ids, suite_ids):
    """The suite's tools are optional entries, so the tag still loads on a server
    that runs this mod without them."""
    tag = "%s:trimmable" % MOD_ID
    values = tool_ids + [{"id": item, "required": False} for item in suite_ids]
    write_json(os.path.join(DATA, "tags/item/trimmable.json"), {"values": values})
    for pattern, template in sorted(patterns.items()):
        write_json(os.path.join(DATA, "recipe/%s_trim.json" % path_of(pattern)), {
            "type": "minecraft:smithing_trim",
            "addition": "#minecraft:trim_materials",
            "base": "#" + tag,
            "pattern": pattern,
            "template": template,
        })


# The suite's own gear, beside this mod in the same folder. Their tools share vanilla's
# silhouettes, so this mod's art fits them; their item definitions are theirs, so the
# trim is written into each mod's own file rather than shipped over it from here.
SUITE = os.path.dirname(HERE)
SUITE_TOOLS = ["emerald-tools", "quartz-tools"]
SUITE_ARMOR = ["emerald-armor", "quartz-armor"]
ARMOR_PIECES = ["helmet", "chestplate", "leggings", "boots"]


def suite_assets(mod):
    namespace = mod + "-justfatlard"
    return namespace, os.path.join(SUITE, mod, "src/main/resources/assets", namespace)


def suite_tools(kind):
    """Item id to its definition file, for every suite tool of this kind found."""
    found = {}
    for mod in SUITE_TOOLS:
        namespace, assets = suite_assets(mod)
        items = os.path.join(assets, "items")
        if not os.path.isdir(items):
            print("skipping %s: not beside this mod" % mod)
            continue
        for name in sorted(os.listdir(items)):
            if name.endswith("_%s.json" % kind):
                found["%s:%s" % (namespace, name[:-len(".json")])] = os.path.join(items, name)
    return found


def suite_texture(item):
    namespace, path = item.split(":", 1)
    assets = suite_assets(namespace[:-len("-justfatlard")])[1]
    model = json.load(open(os.path.join(assets, "models/item", path + ".json")))
    texture = path_of(model["textures"]["layer0"])
    return decode_png(open(os.path.join(assets, "textures", texture + ".png"), "rb").read())


def dress_suite_tools(kind, layers, colours, material_palettes, found):
    for item, path in found.items():
        namespace, name = item.split(":", 1)
        definition = undress(json.load(open(path)))
        dressed = dress(definition, uses(["%s:item/%s" % (namespace, name)]),
            lambda leaf: trimmed(leaf, by_pattern(kind, layers, colours, material_palettes)))
        if dressed == definition:
            sys.exit("%s's item definition never uses %s:item/%s" % (item, namespace, name))
        write_definition(path, dressed)


def dress_suite_armor(material_palettes):
    """Armor trims are vanilla's and need nothing from this mod to work, but the
    suite's armor icons never showed them. Each piece gets the same select vanilla's
    iron armor uses: a model per material, its own icon with the trim laid over it."""
    for mod in SUITE_ARMOR:
        namespace, assets = suite_assets(mod)
        if not os.path.isdir(assets):
            print("skipping %s: not beside this mod" % mod)
            continue
        prefix = mod.split("-")[0]
        for piece in ARMOR_PIECES:
            name = "%s_%s" % (prefix, piece)
            plain = json.load(open(os.path.join(assets, "models/item", name + ".json")))
            cases = []
            for material, palette in sorted(material_palettes.items()):
                trim_model = "%s_%s_trim" % (name, path_of(material))
                write_json(os.path.join(assets, "models/item", trim_model + ".json"), {
                    "parent": plain["parent"],
                    "textures": {
                        "layer0": plain["textures"]["layer0"],
                        "layer1": "minecraft:trims/items/%s_trim_%s" % (piece, palette),
                    },
                })
                cases.append({"when": material,
                              "model": {"type": "minecraft:model", "model": "%s:item/%s" % (namespace, trim_model)}})
            write_json(os.path.join(assets, "items", name + ".json"), {
                "model": {
                    "type": "minecraft:select",
                    "property": "minecraft:trim_material",
                    "cases": cases,
                    "fallback": {"type": "minecraft:model", "model": "%s:item/%s" % (namespace, name)},
                }
            })


# A shield is no flat icon: the game draws it as a model, held up or lowered, and its
# trim is a sheet laid on the plate's face in the same place.
SHIELD = "minecraft:shield"
SHIELD_WIDTH, SHIELD_HEIGHT = 12, 22


def worn(pattern, base):
    """The pattern's worn window: rows of trim_base colours, None where bare."""
    namespace, name = jar_json("data/minecraft/trim_pattern/%s.json" % path_of(pattern))["asset_id"].split(":", 1)
    armor = decode_png(jar_read("assets/%s/textures/trims/entity/humanoid/%s.png" % (namespace, name)))
    shades = set(base)
    rows = []
    for left, top, right, bottom in (WORN_HEAD, WORN_BODY):
        for y in range(top, bottom):
            row = [armor[y][x] if armor[y][x][3] else None for x in range(left, right)]
            if any(px is not None and px not in shades for px in row):
                sys.exit("%s's armor trim has a colour outside the trim palette" % path_of(pattern))
            rows.append(row)
    return rows


def write_shield(patterns, colours, material_palettes, base):
    """Each mask sits in a sixteen by thirty-two sprite, a size the items atlas packs
    without cutting its mipmaps short. Each of the shield's two poses gets its own model,
    taking that pose's place in the hand from vanilla's, and the face is drawn in the
    shield's own coordinates, which the item definition flips the same way for both: one
    sheet per shade, all in the one plane, each tinted as its shade."""
    layers = {}
    for pattern in patterns:
        shades = [[None] * 16 for _ in range(32)]
        for y, row in enumerate(worn(pattern, base)):
            for x, px in enumerate(row):
                if px is not None:
                    shades[y + 1][x] = base.index(px)
        layers[pattern] = write_masks("shield", pattern, shades)

    def face(n, shade):
        return {
            "from": [-SHIELD_WIDTH // 2, -SHIELD_HEIGHT // 2, -2.1],
            "to": [SHIELD_WIDTH // 2, SHIELD_HEIGHT // 2, -2.1],
            "faces": {"north": {"uv": [SHIELD_WIDTH, SHIELD_HEIGHT // 2, 0, 0],
                                "texture": "#shade%d" % shade, "tintindex": n}},
        }

    definition = jar_json("assets/minecraft/items/shield.json")
    poses = set()

    def wrap(leaf):
        pose = path_of(leaf["base"]).split("/")[-1]
        poses.add((pose, leaf["base"]))
        return trimmed(leaf, by_pattern(pose, layers, colours, material_palettes))

    dressed = dress(definition, lambda node: node.get("type") == "minecraft:special", wrap)
    if not poses:
        sys.exit("the shield's item definition has no special model to trim")
    for pose, parent in sorted(poses):
        for pattern, shades in layers.items():
            write_json(os.path.join(ASSETS, "models", path_of(overlay_model(pose, pattern)) + ".json"), {
                "parent": parent,
                "textures": {"shade%d" % shade: mask_texture("shield", pattern, shade) for shade in shades},
                "elements": [face(n, shade) for n, shade in enumerate(shades)],
            })
    write_definition(os.path.join(RESOURCES, "assets/minecraft/items/shield.json"), dressed)


def write_lang(patterns):
    """The templates stop saying armor: each pattern is named for itself, and the
    template says what it applies to now."""
    vanilla = json.loads(jar_read("assets/minecraft/lang/en_us.json"))
    lang = {
        "item.minecraft.smithing_template.armor_trim.applies_to": "Armor, Tools, Weapons, Elytra and Shields",
        "item.minecraft.smithing_template.armor_trim.base_slot_description": "Add armor, a tool, a weapon, an elytra or a shield",
    }
    for pattern in sorted(patterns):
        key = "trim_pattern.minecraft.%s" % path_of(pattern)
        name = vanilla[key]
        if not name.endswith(" Armor Trim"):
            sys.exit("%s is named %r, not '<Name> Armor Trim'" % (key, name))
        lang[key] = name[:-len(" Armor Trim")] + " Trim"
    # In vanilla's own namespace: a key anywhere else loses to vanilla's text or not
    # depending on the order the game happens to load namespaces in. Pandorical merges
    # this with any other mod's copy of the same file.
    write_json(os.path.join(RESOURCES, "assets/minecraft/lang/en_us.json"), lang)


def write_wings(patterns, base):
    """The trim on a worn elytra. The game looks for it where it looks for an armor
    trim, under the wings layer's name, and recolours it per material the same way:
    the metadata beside each texture is vanilla's own, naming the palette. The wing
    tapers, so what of the window falls off it is left off."""
    wings = decode_png(jar_read(WINGS_TEXTURE))
    meta = jar_read("assets/minecraft/textures/trims/entity/humanoid/%s.png.mcmeta" % path_of(sorted(patterns)[0]))
    for pattern in patterns:
        pixels = [[(0, 0, 0, 0)] * len(wings[0]) for _ in wings]
        for y, row in enumerate(worn(pattern, base)):
            for x, px in enumerate(row):
                tx, ty = WINGS_LEFT + x, WINGS_TOP + y
                if px is not None and wings[ty][tx][3]:
                    pixels[ty][tx] = px
        asset = jar_json("data/minecraft/trim_pattern/%s.json" % path_of(pattern))["asset_id"]
        namespace, name = asset.split(":", 1)
        path = os.path.join(RESOURCES, "assets", namespace, "textures/trims/entity/wings", name + ".png")
        write_png(path, pixels)
        with open(path + ".mcmeta", "wb") as f:
            f.write(meta)


def clear(*paths):
    """What this script owns is rebuilt from nothing, so a pattern or tool that
    goes away leaves no file behind."""
    for path in paths:
        if os.path.isdir(path):
            shutil.rmtree(path)


if __name__ == "__main__":
    patterns = vanilla_patterns()
    ordered = sorted(patterns)
    palette_key, permutations = trim_permutations()
    base = decode_png(jar_read("assets/minecraft/textures/palettes/%s.png" % path_of(palette_key)))[0]
    colours = palette_colours(permutations)
    material_palettes = materials()
    missing = sorted(set(material_palettes.values()) - set(colours))
    if missing:
        sys.exit("no trim palette for %s" % ", ".join(missing))

    clear(os.path.join(ASSETS, "textures/trim_inlays"), os.path.join(ASSETS, "models/item/trim"),
          os.path.join(DATA, "recipe"), os.path.join(RESOURCES, "assets/minecraft/items"),
          os.path.join(ASSETS, "lang"), os.path.join(RESOURCES, "assets/minecraft/textures/trims"),
          os.path.join(DATA, "tags"))

    all_tools = []
    suite_ids = []
    for kind in KINDS:
        tool_ids = tools(kind)
        found = suite_tools(kind)
        silhouettes = {tool: [vanilla_texture(m) for m in flat_models(tool)] for tool in tool_ids}
        silhouettes.update({item: [suite_texture(item)] for item in found})
        drawings = inlays(kind, ordered)
        check_fits(kind, drawings, silhouettes)
        layers = write_overlays(kind, drawings)
        write_models(kind, layers, tool_ids)
        write_item_definitions(kind, layers, colours, material_palettes, tool_ids)
        dress_suite_tools(kind, layers, colours, material_palettes, found)
        suite_ids += list(found)
        all_tools += tool_ids

    write_shield(ordered, colours, material_palettes, base)
    all_tools.append(SHIELD)

    write_atlas()
    write_data(patterns, all_tools, suite_ids)
    dress_suite_armor(material_palettes)
    write_wings(ordered, base)
    write_lang(patterns)
