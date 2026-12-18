# Smithing Templates

<a href="https://fatlard1993.github.io/ender-index/mod/github/fatlard1993/smithing-templates"><img src="https://fatlard1993.github.io/ender-index/badge.svg" alt="Get it on ender index"></a>

The armor trim templates trim tools, bows, maces, elytra and shields too.

![A pack of tools, elytra and shields, each in a different trim material](screenshots/trimmed-tools.png)

## Features

- **The same table, the same three slots**: a trim template, a tool and a trim material go in the smithing table where a template, a piece of armor and a material go now, and a trimmed tool comes out. The templates are vanilla's own; nothing new is crafted or found.
- **Every vanilla tool worth inlaying**: swords, pickaxes, axes, shovels, hoes and spears, in copper, iron, gold, diamond and netherite, all take every pattern. Wooden and stone tools do not: too plain a stock to inlay.
- **Bows, crossbows and the mace**: each takes every pattern. A bow's inlay sits on the middle of its limbs and the grip, and a crossbow's on the arms of its bow and the butt of its stock, the parts that hold still while the string is drawn, so the trim stays through the whole shot and never covers the string or a loaded arrow. The mace carries its inlay on its head.
- **The suite's gear too**: [Emerald Tools](https://github.com/fatlard1993/emerald-tools) and [Quartz Tools](https://github.com/fatlard1993/quartz-tools) take every pattern when they are installed, drawn on them the same as on vanilla's. [Emerald Armor](https://github.com/fatlard1993/emerald-armor) and [Quartz Armor](https://github.com/fatlard1993/quartz-armor) take armor trims and show them on their icons.
- **Elytra too, in flight**: an elytra takes every pattern as well. Its icon shows the trim as an armor icon does, and the wings you wear show the pattern itself, vanilla's own worn trim for it: the helmet's band and the chestplate's emblem. A broken elytra's torn icon shows no trim; the wings still do.
- **Shields too, on the face**: a shield takes every pattern across the front of its plate, vanilla's own worn trim for it, the helmet's band over the chestplate's emblem, shown on the icon and on the shield itself whether carried or raised to block, by you or anyone holding it. It sits over any banner pattern the shield already has.
- **Every pattern its own inlay, in the material's colour**: a tool's icon shows which pattern it carries, a small inlay of the material on the head in that pattern's own motif, fitted to each kind of tool: Bolt is a lightning stroke down a sword's blade, Eye an eye at its base, Rib bars across it. Shields and worn elytra, where there is room, show vanilla's own worn pattern. Every trim material colours the inlay the way it colours armor, and a tool in a trim of its own metal takes the darker shade, as iron trim on iron armor does.
- **Shown where the tool is**: in the inventory, in the hand, on the ground, in an item frame, and on the smithing table's preview. A spear held in the hand switches to vanilla's larger in-hand model, which carries no trim yet.
- **A trim strengthens what it is on**: any trimmed piece, armor or tool, lasts a quarter longer than a plain one. Trimming it again in another pattern or material swaps the look; it does not add a second quarter.
- **Gold trim placates piglins**: a piglin leaves you alone if any armor you wear, an elytra included, has a gold trim, just as it does if you wear a piece made of gold. A gold-trimmed tool in your hand does not count, the same as vanilla's gold rule.
- **Templates that say so**: the patterns drop "Armor" from their names (Sentry Trim, not Sentry Armor Trim), each template lists tools, weapons, elytra and shields beside armor, and the empty base slot asks for armor, a tool, a weapon, an elytra or a shield.

![Three shields in item frames, in amethyst Silence, diamond Vex and gold Ward](screenshots/trimmed-shields.jpg)

![An elytra in gold Silence, worn, seen from behind](screenshots/trimmed-elytra.jpg)

![A netherite sword trimmed in gold Silence at the smithing table](screenshots/smithing-table.png)

![Emerald and quartz tools and armor from the suite, trimmed](screenshots/trimmed-suite-gear.png)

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
