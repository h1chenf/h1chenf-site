// 水从灰里冲开一道：一条弯弯的水沟从路后头过来，把灰冲得干干净净，露出黑的石板；到沿口往下掉，把底下的灰坡也冲开一道小峡谷，两边的壁陡陡的，谷底是垒路基的石头。
// 谁做的：雨水。怎么坏的：路后头积的水找着了一处矮的地方。
#include "core.hpp"
static const int VAR = 2;
static const slab S[] = {
	{0.02f, 0.76f, -0.10f, 0.99f, 0.160f,  0.004f,  0.012f, -0.008f,  0.00f,  0.05f}, {0.80f, 1.60f, -0.16f, 0.86f, 0.130f, -0.004f,  0.006f,  0.010f,  0.05f, -0.03f}, {1.65f, 2.36f, -0.08f, 0.80f, 0.170f, -0.018f, -0.010f, -0.020f, -0.03f,  0.05f}, {2.41f, 3.30f, -0.12f, 0.92f, 0.150f,  0.002f,  0.008f,  0.006f,  0.05f, -0.04f}, {3.35f, 3.99f, -0.14f, 1.02f, 0.140f,  0.002f,  0.012f,  0.008f, -0.04f,  0.00f},
	{0.36f, 1.18f, -1.02f, -0.14f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, -0.05f}, {1.23f, 1.92f, -0.96f, -0.20f, 0.150f, 0.004f, 0.006f, -0.006f, -0.05f, 0.02f}, {1.97f, 2.86f, -1.05f, -0.14f, 0.150f, -0.016f, 0.006f, 0.010f, 0.02f, 0.06f}, {2.92f, 3.50f, -0.98f, -0.17f, 0.150f,  0.006f, -0.006f, 0.004f, 0.06f, 0.00f}, {3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f,  0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 10, FRONT = 5;
static const chunk FALLEN[] = {{2.10f, -0.560f, 1.38f, 0.120f, 0.075f, 0.100f, -0.6f, -0.1f, -0.25f}, {1.86f, -0.610f, 1.78f, 0.070f, 0.045f, 0.060f, 0.4f, 0.1f, 0.2f}};
#define PLATES {{4, {{1.40f, 0.72f}, {1.72f, 0.66f}, {1.76f, 1.12f}, {1.36f, 1.12f}}, 1.62f, 1.360f, -0.02f, 0.30f, 0.36f, 0.34f}}
#define GULLIES {{0.70f, 0.18f, 0.020f, 0.30f}, {2.86f, 0.34f, 0.030f, 0.22f}}
#define SPLITS {{1.40f, 0.72f, 1.22f, 0.46f, 0.0060f}, {2.42f, 0.88f, 2.58f, 0.60f, 0.0050f}}
#define SPILLS {{1.98f, 1.95f, 0.22f, 0.30f, 18, 0.016f, 0.080f}, {0.86f, 1.75f, 0.26f, 0.24f, 14, 0.018f, 0.160f}, {3.25f, 2.05f, 0.40f, 0.30f, 7, 0.030f, 0.190f}}
#define JOIN_R 1
#include "ash.hpp"
static inline float bed_x(float z) { return 2.06f - 0.17f * std::sin(2.3f * z + 0.4f) - 0.05f * z; }                                        // 水沟走到哪儿
static inline float bed_w(float z) { return 0.080f + 0.028f * std::sin(4.1f * z + 1.0f) + 0.075f * step01(0.45f, 1.05f, z) + 0.05f * step01(1.2f, 2.2f, z); }
static float THIN(float x, float z) { return step01(-0.010f, 0.016f, std::fabs(x - bed_x(z)) - bed_w(z) + 0.55f * ragged(x, z, 951)); }
static float LAP(float x) { return -0.06f * bell(x - bed_x(0.95f), 0.30f); }
static float BURY(float x, float z) { const float cut = step01(0.00f, 0.17f, std::fabs(x - bed_x(z)) - bed_w(z) + 0.60f * ragged(x, z, 951)); return cut * (0.17f + 0.35f * step01(0.90f, 1.00f, x + ragged(x, z, 941)) + 0.48f * step01(1.24f, 1.36f, x + ragged(x, z, 951) - 0.10f * (z - 1.2f))); }
#include "kernels.hpp"
