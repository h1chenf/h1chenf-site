// 路沿底下水边上，陆：从上头滚下来的几块大石头，停在路脚的水里。最大的一块靠着路根，一层一层的，往右前头歪；后头三块滚得远些，一块比一块小，一块比一块沉得深。
// 谁做的：天生的，不知哪年从坡上滚过来，越过了路。怎么坏的：头一块落地的时候磕掉一个角，碎的散在它脚下，水一直往磕开的那面里舔。
// 影子：左边一个大的、有棱有角，往右下一个一个矮进水里；当中空着两截水，不连成一片。
#define VERGE_TOP 0.02f
#define VERGE_LEN 4.4f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.45f}}
static const int VAR = 108;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "crag.hpp"
static const crag ROCK[] = {
	{V(1.300f, -0.460f, 1.600f), 0.74f, V(0.34f, 0.90f, 0.26f), 0.135f, 0.034f, 41, {{0.30f, 0.92f, 0.24f, 0.292f}, {-0.78f, 0.34f, 0.46f, 0.455f}, {0.52f, 0.12f, 0.82f, 0.430f}, {0.95f, 0.16f, -0.18f, 0.500f}, {-0.95f, 0.05f, -0.25f, 0.560f}, {-0.10f, 0.20f, -1.00f, 0.560f}, {-0.12f, 0.66f, 0.74f, 0.420f}, {0.74f, 0.62f, 0.22f, 0.430f}, {0.00f, -1.00f, 0.00f, 0.300f}}, 9, 0.055f, 0.020f},
	{V(2.560f, -0.455f, 2.050f), 0.54f, V(-0.46f, 0.86f, 0.20f), 0.100f, 0.026f, 42, {{-0.34f, 0.90f, 0.24f, 0.262f}, {-0.70f, 0.08f, 0.70f, 0.350f}, {0.34f, 0.26f, 0.90f, 0.285f}, {0.96f, 0.22f, 0.14f, 0.410f}, {-0.86f, 0.18f, -0.48f, 0.390f}, {0.20f, 0.10f, -1.00f, 0.350f}, {0.58f, 0.78f, 0.20f, 0.300f}, {0.00f, -1.00f, 0.00f, 0.250f}}, 8, 0.045f, 0.016f},
	{V(3.450f, -0.440f, 2.760f), 0.52f, V(0.30f, 0.94f, 0.16f), 0.060f, 0.020f, 43, {{0.26f, 0.95f, 0.18f, 0.150f}, {-0.94f, -0.30f, 0.20f, 0.300f}, {0.22f, 0.10f, 0.97f, 0.215f}, {0.86f, 0.36f, 0.36f, 0.390f}, {0.30f, 0.10f, -0.95f, 0.240f}, {-0.62f, 0.10f, -0.78f, 0.300f}, {-0.52f, 0.30f, 0.80f, 0.265f}, {0.00f, -1.00f, 0.00f, 0.200f}}, 8, 0.030f, 0.012f},
	{V(0.380f, -0.470f, 1.340f), 0.36f, V(-0.18f, 0.94f, 0.30f), 0.090f, 0.020f, 44, {{-0.28f, 0.90f, 0.32f, 0.215f}, {-0.92f, 0.12f, 0.30f, 0.250f}, {0.28f, 0.32f, 0.90f, 0.215f}, {0.94f, 0.22f, 0.12f, 0.230f}, {0.10f, 0.10f, -1.00f, 0.260f}, {0.56f, 0.76f, -0.12f, 0.222f}, {0.00f, -1.00f, 0.00f, 0.200f}}, 7, 0.030f, 0.012f},
};
static const int ROCKS = sizeof(ROCK) / sizeof(ROCK[0]);
static float LAND(float x, float z, float y) {
	const float u = x + 0.12f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 11001), v = z + 0.09f * gn(V(x * 2.0f, 4.5f, z * 2.0f), 11002), a = std::hypot((u - 1.10f) / 1.35f, (v - 1.02f) / 0.62f);
	return std::fmax(y, mix(-0.232f, -0.66f, step01(0.35f, 1.25f, a))) + 0.022f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 11003) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 11004);
}
static const float STONE_LIT = 0.60f;
#define STONE_DIM 0.42f
#define STONE_LEAN 0.10f
#define HUSH_ROCK 1
static float BRIGHT(float x, float z) { return step01(0.52f, 0.20f, std::fabs((z - 1.92f) - 0.62f * (x - 2.1f))); }
static float SPARED(float, float) { return 0.6f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.15f; m.grit = 0.26f * step01(0.12f, 0.02f, y); m.litter = 0.20f * bell(y - 0.035f, 0.020f) - 0.10f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(0.960f, -0.400f, 2.260f), V(0.150f, 0.190f, 0.110f), 0.55f, 0.20f, 0.12f, 11010, 0.80f, 3, 0, 0.90f, 0, 0, 0.012f, 0.0f});          // 磕下来的那个角
	q.push_back({V(1.800f, -0.420f, 2.300f), V(0.110f, 0.170f, 0.085f), -0.50f, 0.12f, -0.18f, 11011, 0.86f, 2, 0, 0.84f, 0, 0, 0.010f, 0.0f});
	q.push_back({V(2.060f, -0.400f, 1.500f), V(0.140f, 0.150f, 0.100f), 0.20f, 0.10f, 0.16f, 11012, 0.80f, 3, 0, 0.80f, 0, 0, 0.012f, 0.0f});
	q.push_back({V(3.060f, -0.440f, 1.720f), V(0.105f, 0.160f, 0.090f), 0.90f, 0.10f, -0.10f, 11013, 0.88f, 2, 0, 0.76f, 0, 0, 0, 0.0f});
	q.push_back({V(3.980f, -0.450f, 2.240f), V(0.085f, 0.150f, 0.070f), -0.30f, 0.08f, 0.10f, 11014, 0.88f, 2, 0, 0.74f, 0, 0, 0, 0.0f});
	for (int i = 0; i < 18; i++) { const float x = 0.3f + 2.1f * rnd1(i, 11020), z = 1.04f + 0.55f * rnd1(i, 11021), r = 0.018f + 0.040f * std::pow(rnd1(i, 11022), 2.0f); drop_stone(q, x, z, V(r * 1.4f, r * 0.8f, r), 6.28f * rnd1(i, 11023), 0.4f * (rnd1(i, 11024) - 0.5f), 0.4f * (rnd1(i, 11025) - 0.5f), 11030 + i, 0.30f, 0.6f + 0.35f * rnd1(i, 11026), 1.0f, 1, 0); }
}
static int which_(v3 p) { int w = 0; crags(p, ROCK, ROCKS, &w); return w; }
static float extra(v3 p, int* k) { *k = 4; return crags(p, ROCK, ROCKS); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
static inline float bed_(v3 p) { const crag& c = ROCK[which_(p)]; return dot(p - c.at, norm(c.bed)) + 0.012f * gn(p * 1.7f, 11040); }
#define ROCK_BED(p) bed_(p)
#define ROCK_LIP(p) (-0.16f - (p).y)
#define ROUGH_PITS 0.40f
#include "verge_skin.hpp"
