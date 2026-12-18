# Smithing Templates

<a href="https://fatlard1993.github.io/ender-index/mod/github/fatlard1993/smithing-templates"><img src="https://fatlard1993.github.io/ender-index/badge.svg" alt="Get it on ender index"></a>

The armor trim templates trim tools, bows, maces, elytra and shields too.

![A pack of tools, elytra and shields, each in a different trim material](screenshots/trimmed-tools.png)

## What it does

- **The same table, the same three slots**: a trim template, a tool and a trim material go in the smithing table, and a trimmed tool comes out. The templates are vanilla's own; nothing new is crafted or found.
- **What takes a trim**: swords, pickaxes, axes, shovels, hoes and spears, in copper, iron, gold, diamond and netherite; bows, crossbows and the mace; elytra and shields; and the suite's emerald and quartz gear when it is installed. Wooden and stone tools do not: too plain a stock to inlay.
- **Every pattern its own inlay, in the material's colour**, shown in the inventory, in the hand, on the ground, in an item frame, and on the smithing table's preview.
- **A trim strengthens what it is on**: any trimmed piece, armor or tool, lasts a quarter longer than a plain one.
- **Gold trim placates piglins**: a piglin leaves you alone if any armor you wear, an elytra included, has a gold trim.

![Three shields in item frames, in amethyst Silence, diamond Vex and gold Ward](screenshots/trimmed-shields.jpg)

## Learn more

- [Features](docs/features.md): each kind of gear and where its inlay sits, the patterns and colours, durability, piglins and the templates' wording, with pictures of shields, elytra, the smithing table and the suite's gear.

## For server owners

### Pandorical

Smithing Templates runs server-side, and needs [Fabric API](https://modrinth.com/mod/fabric-api) and [Pandorical](https://github.com/fatlard1993/pandorical) there: the server will not load this mod without them. Trimming, the extra durability and the piglins are all decided on the server, so they hold for every player. The trim's art and the templates' wording reach clients through Pandorical's content sync.

**The Pandorical mod must be installed client-side** to see the trim on the tool. Without it a trimmed tool looks like a plain one, and its tooltip still names the pattern and material.

### Mods that do the same job

Trimmable Tools and Goat's Tool Trims trim tools, and Elytra Trims trims elytra, as this does. Each is listed as a conflict in this mod's manifest, so the loader says so at startup.

### Development

Installing and the art pipeline are in [DEVELOPMENT.md](DEVELOPMENT.md).

### License

MIT, see [LICENSE](LICENSE).
