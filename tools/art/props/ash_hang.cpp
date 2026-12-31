// 悬着的壳：路沿的两块石板早塌下去了，草根网住的灰壳没跟着掉，薄薄一片伸在半空，前沿往下坠，裂了两道，底下是黑的，垂着一把死草根。
// 谁做的：先是水掏空了路沿，石板掉了；灰是后来落的。怎么坏的：再下一场大雨它就断。
#include "core.hpp"
static const int VAR = 4;
static const slab S[] = {
	{0.02f, 0.76f, -0.10f, 0.99f, 0.160f,  0.004f,  0.012f, -0.008f,  0.00f,  0.05f}, {0.80f, 1.30f, -0.16f, 0.82f, 0.130f, -0.004f,  0.006f,  0.010f,  0.05f, -0.03f}, {1.36f, 2.10f, -0.08f, 0.46f, 0.150f, -0.004f, -0.010f, -0.006f, -0.03f,  0.05f}, {2.15f, 2.80f, -0.12f, 0.42f, 0.150f, -0.010f,  0.008f,  0.006f,  0.05f, -0.04f}, {2.86f, 3.30f, -0.12f, 0.90f, 0.150f, 0.000f, 0.008f, 0.006f, 0.02f, -0.04f}, {3.35f, 3.99f, -0.14f, 1.02f, 0.140f,  0.002f,  0.012f,  0.008f, -0.04f,  0.00f},
	{0.36f, 1.18f, -1.02f, -0.14f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, -0.05f}, {1.23f, 1.92f, -0.96f, -0.20f, 0.150f, 0.004f, 0.006f, -0.006f, -0.05f, 0.02f}, {1.97f, 2.86f, -1.05f, -0.14f, 0.150f, -0.004f, 0.006f, 0.006f, 0.02f, 0.06f}, {2.92f, 3.50f, -0.98f, -0.17f, 0.150f,  0.006f, -0.006f, 0.004f, 0.06f, 0.00f}, {3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f,  0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 11, FRONT = 6;
static const chunk FALLEN[] = {{1.72f, -0.470f, 1.180f, 0.330f, 0.075f, 0.300f, 0.25f, 0.42f, -0.20f}, {2.52f, -0.520f, 1.360f, 0.260f, 0.070f, 0.240f, -0.50f, 0.20f, 0.30f}};
#define PLATES {{4, {{2.36f, 0.66f}, {2.78f, 0.62f}, {2.84f, 1.20f}, {2.40f, 1.20f}}, 2.58f, 1.080f, 0.0f, -0.10f, 0.34f, 0.16f}}
#define GULLIES {{0.60f, 0.22f, 0.022f, 0.30f}, {3.40f, 0.20f, 0.022f, -0.30f}, {1.92f, 0.16f, 0.016f, 0.20f}}
#define SPLITS {{1.46f, 0.56f, 2.36f, 0.66f, 0.0070f}, {1.86f, 0.60f, 1.98f, 1.10f, 0.0050f}}
#define SPILLS {{2.05f, 1.75f, 0.60f, 0.20f, 24, 0.016f, 0.095f}, {0.70f, 1.62f, 0.30f, 0.16f, 8, 0.018f, 0.120f}, {3.36f, 1.72f, 0.24f, 0.20f, 7, 0.018f, 0.130f}}
static float roots(v3 p);
static void grow();
#define MORE(p) roots(p)
#define BEFORE_REST grow();
#include "ash.hpp"
static float THIN(float, float) { return 1.0f; }
static float LAP(float x) { const float e = x + 0.05f * gn(V(x * 3.0f, 0.5f, 0.5f), 952); return 0.120f * step01(1.24f, 1.60f, e) * step01(2.78f, 2.40f, e); }
static float BURY(float x, float z) { const float e = x + ragged(x, z, 941); return 0.12f + 0.24f * step01(0.15f, 0.60f, x) * step01(1.24f, 1.12f, e) + 0.05f * step01(2.9f, 3.1f, e); }
// 死草根：从壳底下垂下来，细的多、粗的两三根
static std::vector<root> ROOT;
static void grow() { ROOT.clear(); for (int i = 0; i < 26; i++) { const uint32_t h = hsh(i, 2, VAR, 961); const float x = 1.36f + 1.36f * rnd(h), z = 0.60f + 0.40f * rnd(mixh(h + 1)); grow_root(ROOT, V(x, ash_at(x, z) - 0.030f, z), 0.10f + 0.36f * sqr(rnd(mixh(h + 2))), i < 3 ? 0.0105f : 0.0050f + 0.0030f * rnd(mixh(h + 7)), h); } }
static float roots(v3 p) { return p.y > 0.05f || p.y < -0.62f || p.z < 0.50f || p.z > 1.20f || p.x < 1.20f || p.x > 2.90f ? 0.06f : roots_d(ROOT, p); }
#include "kernels.hpp"
