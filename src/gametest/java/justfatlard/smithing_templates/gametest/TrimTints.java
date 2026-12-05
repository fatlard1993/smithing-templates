package justfatlard.smithing_templates.gametest;

import justfatlard.pandorical.gametest.Pictures;
import justfatlard.pandorical.gametest.Smoke;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.data.AtlasIds;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.equipment.trim.ArmorTrim;
import net.minecraft.world.item.equipment.trim.TrimMaterial;
import net.minecraft.world.item.equipment.trim.TrimMaterials;
import net.minecraft.world.item.equipment.trim.TrimPattern;
import net.minecraft.world.item.equipment.trim.TrimPatterns;

import java.util.ArrayList;
import java.util.List;

/**
 * A trim on a tool is one model per tool and pattern, coloured as it is drawn: its layers, one
 * per shade, take the material palette's colour for their shade. So a trimmed tool's trim layer
 * carries exactly those colours, a different material on the same pattern carries its own, a
 * tool in a trim of its own metal carries the darker palette, and a shield's face does the same.
 * The masks the layers draw are in the items atlas rather than its missing sprite.
 *
 * <p>The colours are vanilla's trim palettes ({@code textures/palettes/trim/*.png}), the shades
 * each drawing uses read from {@code art/}: Silence on a sword is drawn in trim_base's shades
 * 0 to 2, Ward on a shield's face in 0 to 5. A vanilla palette that changes fails here, which is
 * the cue to re-run {@code generate_trims.py}.
 */
public final class TrimTints implements FabricClientGameTest {
	private static final long SEED = 20261021L;
	private static final String MOD_ID = "smithing-templates-justfatlard";

	private static final List<Integer> GOLD = List.of(0xfffd90, 0xecd93f, 0xdeb12d, 0xb16712, 0xa0450a, 0x803503);
	private static final List<Integer> DIAMOND = List.of(0xcbfff5, 0x6eecd2, 0x2cbaa8);
	private static final List<Integer> IRON_DARKER = List.of(0xa2b0b3, 0x8a9291, 0x6f7676);

	@Override
	public void runTest(ClientGameTestContext context) {
		if (!Smoke.full()) return;
		try (TestSingleplayerContext world = Pictures.world(context, SEED)) {
			context.waitTicks(5);
			context.runOnClient(client -> {
				TextureAtlas items = client.getAtlasManager().getAtlasOrThrow(AtlasIds.ITEMS);
				for (String mask : List.of("trim_inlays/sword/silence_0", "trim_inlays/sword/silence_2", "trim_inlays/shield/ward_5")) {
					check(items.getSprite(Identifier.fromNamespaceAndPath(MOD_ID, mask)) != items.missingSprite(),
						"the items atlas has no " + mask);
				}

				check(trimTints(client, Items.IRON_SWORD, TrimMaterials.GOLD, TrimPatterns.SILENCE)
						.equals(opaque(GOLD.subList(0, 3))),
					"a gold Silence sword's trim is not drawn in gold's shades");
				check(trimTints(client, Items.IRON_SWORD, TrimMaterials.DIAMOND, TrimPatterns.SILENCE)
						.equals(opaque(DIAMOND)),
					"a diamond Silence sword's trim is not drawn in diamond's shades");
				check(trimTints(client, Items.IRON_SWORD, TrimMaterials.IRON, TrimPatterns.SILENCE)
						.equals(opaque(IRON_DARKER)),
					"an iron sword in an iron trim is not drawn in iron's darker shades");
				check(trimTints(client, Items.SHIELD, TrimMaterials.GOLD, TrimPatterns.WARD)
						.equals(opaque(GOLD)),
					"a gold Ward shield's face is not drawn in gold's shades");
			});
		}
	}

	/** The tints of the one layer that carries any, for the stack as the inventory draws it. */
	private static List<Integer> trimTints(Minecraft client, Item item, ResourceKey<TrimMaterial> material,
			ResourceKey<TrimPattern> pattern) {
		var registries = client.level.registryAccess();
		ItemStack stack = new ItemStack(item);
		stack.set(DataComponents.TRIM, new ArmorTrim(
			registries.lookupOrThrow(Registries.TRIM_MATERIAL).getOrThrow(material),
			registries.lookupOrThrow(Registries.TRIM_PATTERN).getOrThrow(pattern)));

		List<ItemStackRenderState.LayerRenderState> layers = new ArrayList<>();
		ItemStackRenderState state = new ItemStackRenderState() {
			@Override
			public ItemStackRenderState.LayerRenderState newLayer() {
				ItemStackRenderState.LayerRenderState layer = super.newLayer();
				layers.add(layer);
				return layer;
			}
		};
		client.getItemModelResolver().updateForLiving(state, stack, ItemDisplayContext.GUI, client.player);

		List<List<Integer>> tinted = new ArrayList<>();
		for (ItemStackRenderState.LayerRenderState layer : layers) {
			if (!layer.tintLayers().isEmpty()) tinted.add(List.copyOf(layer.tintLayers()));
		}
		check(layers.size() >= 2, item + " in " + material.identifier() + " drew " + layers.size() + " layer(s), not itself and a trim");
		check(tinted.size() == 1, item + " in " + material.identifier() + " has " + tinted.size() + " tinted layers, not one trim");
		return tinted.getFirst();
	}

	private static List<Integer> opaque(List<Integer> rgb) {
		return rgb.stream().map(c -> 0xFF000000 | c).toList();
	}

	private static void check(boolean ok, String complaint) {
		if (!ok) throw new AssertionError(complaint);
	}
}
