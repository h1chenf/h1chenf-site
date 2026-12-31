// 灰坡：这一截路沿全埋在灰底下，一道缓坡一直铺到坡脚。雨在坡上冲出一树一树的沟；当中一大片壳连着皮往下溜了一截，后头撕开一道弯弯的坎，前头挤碎了。一块石板的角、几块垒路基的石头从灰里露出来。
// 谁做的：雨。怎么坏的：坡脚让水泡软了，上头的跟着走。
#include "core.hpp"
static const int VAR = 5;
static const slab S[] = {
	{0.02f, 0.76f, -0.10f, 0.99f, 0.160f,  0.004f,  0.012f, -0.008f,  0.00f,  0.05f}, {0.80f, 1.52f, -0.16f, 0.80f, 0.130f, -0.012f,  0.008f,  0.010f,  0.05f, -0.03f}, {1.57f, 2.46f, -0.08f, 0.88f, 0.160f,  0.000f, -0.010f, -0.006f, -0.03f,  0.05f}, {2.51f, 3.30f, -0.12f, 0.84f, 0.150f, -0.006f,  0.012f,  0.008f,  0.05f, -0.04f}, {3.35f, 3.99f, -0.14f, 1.02f, 0.140f,  0.002f,  0.012f,  0.008f, -0.04f,  0.00f},
	{0.36f, 1.18f, -1.02f, -0.14f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, -0.05f}, {1.23f, 2.10f, -0.96f, -0.20f, 0.150f, 0.004f, 0.006f, -0.006f, -0.05f, 0.02f}, {2.15f, 2.86f, -1.05f, -0.14f, 0.150f, -0.008f, 0.006f, 0.006f, 0.02f, 0.06f}, {2.92f, 3.50f, -0.98f, -0.17f, 0.150f,  0.006f, -0.006f, 0.004f, 0.06f, 0.00f}, {3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f,  0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 10, FRONT = 5;
static const chunk FALLEN[] = {{1.06f, -0.270f, 1.20f, 0.300f, 0.080f, 0.220f, 0.55f, 0.36f, -0.46f}, {2.98f, -0.330f, 1.50f, 0.150f, 0.120f, 0.130f, -0.4f, 0.2f, 0.4f}, {2.62f, -0.540f, 2.02f, 0.105f, 0.075f, 0.090f, 0.9f, -0.1f, 0.2f}};
#define PLATES {{0}}
#define GULLIES {{0.74f, 0.24f, 0.024f, 0.30f}, {3.10f, 0.42f, 0.036f, 0.25f}, {1.70f, 0.16f, 0.018f, -0.20f}}
#define SPLITS {{1.40f, 0.60f, 1.96f, 0.48f, 0.0060f}, {1.96f, 0.48f, 2.66f, 0.62f, 0.0070f}}
#define SPILLS {{1.95f, 2.50f, 0.66f, 0.18f, 34, 0.020f, 0.170f}, {0.90f, 1.62f, 0.20f, 0.14f, 6, 0.016f, 0.050f}, {3.40f, 1.85f, 0.24f, 0.30f, 5, 0.030f, 0.180f}}
#define JOIN_L 1
#define JOIN_R 1
#define SAG(x, z) sag_(x, z)
static float sag_(float x, float z);
#include "ash.hpp"
static float THIN(float, float) { return 1.0f; }
static float LAP(float x) { return 0.03f * bell(x - 1.2f, 0.3f) - 0.05f * bell(x - 2.3f, 0.3f); }
static float BURY(float, float) { return 1.0f; }
static float sag_(float x, float z) {                                                         // 溜下去的那一片：后沿一道弯坎，前头鼓出来一点
	const float n = 0.7f * ragged(x, z, 953), back = 1.10f + 0.62f * sqr((x - 1.52f) / (x < 1.52f ? 0.42f : 1.35f)) + n, side = std::fabs(x - 1.98f) - 0.86f + n, in = step01(0.0f, 0.012f, z - back) * step01(0.02f, -0.02f, side);
	return in * (-0.085f * step01(2.75f, 1.60f, x) + 0.085f * step01(1.60f, 2.30f, z + 0.25f * (x - 2.0f)) * step01(2.62f, 2.44f, z + 0.25f * (x - 2.0f) + n));
}
#include "kernels.hpp"
