package justfatlard.smithing_templates.gametest;

import justfatlard.pandorical.gametest.Pictures;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerConnection;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.fabricmc.fabric.api.client.gametest.v1.screenshot.TestScreenshotOptions;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.equipment.trim.ArmorTrim;
import net.minecraft.world.item.equipment.trim.TrimMaterial;
import net.minecraft.world.item.equipment.trim.TrimMaterials;
import net.minecraft.world.item.equipment.trim.TrimPattern;
import net.minecraft.world.item.equipment.trim.TrimPatterns;
import net.minecraft.world.phys.Vec3;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/**
 * Pictures of trimmed tools, to set one version's trims beside another's: a pack of them in the
 * inventory, and the same tools large on display in the world, where a shade that is off shows.
 * With {@code -Ppictures} only, into {@code build/run/clientGameTest/screenshots/} and nowhere else.
 */
public final class TrimLook implements FabricClientGameTest {
	private static final long SEED = 20261021L;

	private static final Item[] TOOLS = {
		Items.IRON_SWORD, Items.DIAMOND_PICKAXE, Items.NETHERITE_AXE, Items.GOLDEN_SHOVEL, Items.SHIELD,
	};
	private static final List<ResourceKey<TrimMaterial>> MATERIALS = List.of(
		TrimMaterials.GOLD, TrimMaterials.DIAMOND, TrimMaterials.IRON, TrimMaterials.AMETHYST,
		TrimMaterials.REDSTONE, TrimMaterials.EMERALD, TrimMaterials.NETHERITE);
	private static final List<ResourceKey<TrimPattern>> PATTERNS = List.of(
		TrimPatterns.SILENCE, TrimPatterns.WARD, TrimPatterns.SNOUT, TrimPatterns.COAST);

	@Override
	public void runTest(ClientGameTestContext context) {
		if (!Pictures.wanted()) return;
		try (TestSingleplayerContext world = Pictures.world(context, SEED)) {
			TestServerContext server = world.getServer();
			TestServerConnection connection = world.getConnection();
			Pictures.stage(context, server, Pictures.MORNING);

			List<ItemStack> kit = new ArrayList<>();
			server.runOnServer(s -> {
				var registries = s.registryAccess();
				for (int i = 0; i < 27; i++) {
					ItemStack stack = new ItemStack(TOOLS[i % TOOLS.length]);
					stack.set(DataComponents.TRIM, new ArmorTrim(
						registries.lookupOrThrow(Registries.TRIM_MATERIAL).getOrThrow(MATERIALS.get(i % MATERIALS.size())),
						registries.lookupOrThrow(Registries.TRIM_PATTERN).getOrThrow(PATTERNS.get(i / 9 % PATTERNS.size()))));
					kit.add(stack);
				}
			});

			// Large in the world: one row of the kit on fixed displays, against the sky.
			BlockPos at = server.computeOnServer(s -> Pictures.ground(s.overworld(), 0, 0)).above(3);
			for (int i = 0; i < 9; i++) {
				int n = i * 3;
				server.runCommand(("summon minecraft:item_display %d %d %d {item:{id:\"%s\",components:{\"minecraft:trim\":"
					+ "{material:\"%s\",pattern:\"%s\"}}}}").formatted(
					at.getX() - 4 + i, at.getY(), at.getZ(),
					net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(TOOLS[n % TOOLS.length]),
					MATERIALS.get(n % MATERIALS.size()).identifier(), PATTERNS.get(n / 9 % PATTERNS.size()).identifier()));
			}
			Pictures.look(server, Vec3.atCenterOf(at).add(0, -1.62, 4.5), Vec3.atCenterOf(at));
			System.out.println("[smithing-templates test] picture " + take(context, connection, "trim-look-world").toAbsolutePath());

			// Small, as most players meet them: the inventory.
			server.runCommand("gamemode survival @a");
			Pictures.carry(server, connection, kit.toArray(ItemStack[]::new));
			context.setScreen(() -> new InventoryScreen(Minecraft.getInstance().player));
			context.waitTicks(10);
			// The whole window: Pictures.shootScreen, which crops to the panel, would copy it into screenshots/.
			System.out.println("[smithing-templates test] picture " + take(context, connection, "trim-look-inventory").toAbsolutePath());
		}
	}

	/** Settled and taken, but left in the run folder: these are for looking over a change, not for the readme. */
	private static Path take(ClientGameTestContext context, TestServerConnection connection, String name) {
		Pictures.settle(context, connection);
		context.runOnClient(client -> client.gui.hud.getChat().clearMessages(false));
		context.waitTick();
		return context.takeScreenshot(TestScreenshotOptions.of(name).withSize(Pictures.WIDTH, Pictures.HEIGHT).disableCounterPrefix());
	}
}
