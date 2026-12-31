// 井底·乙：左肩塌下来过一大块，肚子往左张开，左边那头的顶一直敞到五米高。右边窄，只有一级大的石肩。左头的地低下去，积着水。
#pragma once
#include "core.hpp"
#define OFF 8.0f
#define SEAM_X -2.90f
#define WEST -10.70f
#define EAST 5.65f
#define LIFTS 0.0f, 0.66f, 1.52f, 2.06f, 3.04f, 3.62f, 4.50f, 5.16f, 5.86f, 6.32f
// 左边从脖子往下：一小、一大（塌掉那块留下的平顶，两米三）、一小、一大（斜着下来的顶）。右边一级大的，一级小的
#define SILLS \
	{-1.88f, false, -8.20f, 3.20f, 4.50f, 0.14f, 0.06f, 0, 0}, {-1.79f, true, -8.20f, 3.20f, 4.50f, 0.0f, -0.08f, 0, 0}, {-0.92f, false, -8.20f, 3.20f, 4.50f, 0.04f, 0.22f, 0, 0}, {-0.84f, true, -8.20f, 3.20f, 4.50f, -0.08f, -0.04f, 0, 0}, \
	{0.72f, false, -8.28f, 3.30f, 4.50f, 0.20f, 0.10f, -0.06f, 0.10f}, {0.80f, true, -8.40f, 3.56f, 4.70f, -0.04f, -0.04f, 0, 0}, {1.62f, false, -7.86f, 3.46f, 4.50f, 0.08f, 0.20f, 0.52f, 0.0f}, {1.70f, true, -7.30f, 3.44f, 4.45f, -0.06f, 0.0f, 0, 0}, \
	{2.96f, false, -6.14f, 3.38f, 4.25f, 0.24f, 0.08f, 1.30f, -0.12f}, {3.20f, false, -5.26f, 3.32f, 3.90f, 0.04f, 0.24f, 0.0f, 0.0f}, {4.86f, false, -4.56f, 2.54f, 3.60f, 0.12f, 0.02f, 0.14f, -0.06f}, {4.95f, true, -4.70f, 2.48f, 3.20f, -0.06f, -0.06f, 0, 0}, \
	{5.74f, false, -2.72f, 2.36f, 2.80f, 0.22f, 0.20f, 0.90f, -0.16f}, {6.28f, false, -2.16f, 2.10f, 2.45f, 0.06f, 0.08f, 0.0f, 0.0f}
#include "well_foot.hpp"
static float ground_y(float x, float z) {
	const float j = 0.34f * gn(V(0.7f, 0.2f, z * 0.8f), 531) + 0.16f * facets(V(x, 0.2f, z), 0.55f, 532) + 0.05f * facets(V(x, 0.7f, z), 0.18f, 535), u = -x + j;
	float y = -0.13f * step01(4.62f, 4.76f, u) - 0.24f * step01(5.42f, 5.62f, u + 0.10f * z) - 0.10f * step01(6.70f, 6.86f, u);
	y += 0.026f * gn(V(x * 1.2f, 0.3f, z * 1.2f), 533) + 0.016f * facets(V(x, 0.4f, z), 0.80f, 534) + 0.022f * step01(-0.05f, 0.05f, gn(V(x * 0.55f, 1.3f, z * 0.9f), 536));
	y += 0.14f * step01(-3.1f, -4.3f, z) + 0.11f * step01(2.1f, 3.0f, x);
	const float rim = step01(0.42f, 0.72f, z + 0.10f * gn(V(x * 1.3f, 0.5f, 0.2f), 537)) * step01(-4.9f, -5.5f, x);
	y = mix(y, std::fmax(y, -0.09f + 0.05f * gn(V(x * 1.7f, 0.8f, z), 538)), rim);
	return y - 0.26f * std::pow(sat((z - 0.92f - 0.12f * gn(V(x * 1.4f, 0.1f, 0.6f), 539)) / 0.36f), 1.5f);
}
