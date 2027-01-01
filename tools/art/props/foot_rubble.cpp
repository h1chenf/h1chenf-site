// 路脚坡，贰：乱石。山上滚下来的大石头，修路的人嫌它挡道，拿杠子撬下来掀在路根底下，一年一年往上摞，摞到跟路沿一般高。大的三四块斜着插在里头，缝里塞满碎的。
// 谁做的：修路的人，后来过路的人也往上扔。怎么坏的：当中一块从半腰裂开，下半截往外滑了一拃；右边那一片散了，滚到旱地里去。
// 影子：路沿底下那条黑到这儿断了，左边一块大的最高，斜肩膀抵着路沿；往右一块比一块矮，亮着的顶朝哪边歪的都有。
#define VERGE_TOP 0.06f
#define VERGE_LEN 4.6f
#define VERGE_BOX {{-0.05f, -1.04f, 0.86f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.95f}}
#define KNOCKS 420
static const int VAR = 190;
#include "core.hpp"
#include "block.hpp"
#include "foot.hpp"
#include "crag.hpp"
// 四块大的：正中、半径、层朝哪边、一层多厚、错开多少；后头是一个一个面（朝哪、离正中多远）
static const crag BIG[] = {
	{{1.400f, -0.310f, 1.660f}, 0.96f, {0.33f, 0.87f, 0.36f}, 0.130f, 0.022f, 1901, {{0.34f, 0.87f, 0.35f, 0.225f}, {-0.94f, 0.22f, 0.24f, 0.520f}, {0.90f, 0.10f, 0.40f, 0.560f}, {0.20f, 0.14f, 0.97f, 0.440f}, {-0.55f, 0.10f, 0.83f, 0.460f}, {0.10f, -0.2f, -0.97f, 0.560f}, {0.66f, 0.70f, 0.28f, 0.400f}, {0.0f, -1.0f, 0.0f, 0.50f}}, 8, 0.050f, 0.010f},
	{{2.640f, -0.460f, 1.500f}, 0.64f, {0.03f, 0.92f, 0.38f}, 0.105f, 0.020f, 1902, {{0.02f, 0.93f, 0.37f, 0.215f}, {-0.90f, 0.16f, 0.40f, 0.330f}, {0.92f, 0.22f, 0.32f, 0.330f}, {0.10f, 0.02f, 0.99f, 0.320f}, {0.62f, 0.30f, 0.72f, 0.300f}, {0.0f, -0.2f, -0.98f, 0.520f}, {0.0f, -1.0f, 0.0f, 0.40f}}, 7, 0.046f, 0.010f},          // 四块的顶都朝镜头歪二十来度，太阳照得着；往右歪多少各是各的，不然亮斜面排着队像爪子
	{{2.340f, -0.680f, 2.480f}, 0.66f, {0.12f, 0.95f, 0.26f}, 0.115f, 0.020f, 1903, {{0.11f, 0.95f, 0.28f, 0.200f}, {-0.80f, 0.16f, 0.58f, 0.430f}, {0.93f, 0.24f, 0.28f, 0.390f}, {0.12f, 0.20f, 0.97f, 0.300f}, {0.66f, 0.05f, 0.75f, 0.370f}, {0.1f, 0.0f, -1.0f, 0.360f}, {0.0f, -1.0f, 0.0f, 0.36f}}, 7, 0.044f, 0.010f},
	{{3.540f, -0.640f, 1.960f}, 0.50f, {0.42f, 0.86f, 0.28f}, 0.095f, 0.018f, 1905, {{0.40f, 0.88f, 0.25f, 0.170f}, {-0.92f, 0.20f, 0.32f, 0.300f}, {0.88f, 0.05f, 0.46f, 0.320f}, {-0.10f, 0.14f, 0.98f, 0.250f}, {0.0f, 0.0f, -1.0f, 0.320f}, {0.0f, -1.0f, 0.0f, 0.30f}}, 6, 0.036f, 0.010f},
};
static const int NC = sizeof(BIG) / sizeof(BIG[0]);
static inline float rocks(v3 p, int* w = nullptr) { float d = 9.0f; for (int i = 0; i < NC; i++) { const float e = crag_d(p, BIG[i]); if (e < d) { d = e; if (w) *w = i; } } return d; }
static inline float fill_(float x, float z) {                            // 缝里塞着的碎石和土：比大石头的顶矮一截
	const float u = x + 0.14f * gn(V(x * 1.2f, 0.5f, z * 1.1f), 19001) + 0.05f * gn(V(x * 3.6f, 0.5f, z * 3.2f), 19002);
	return ramp(z) - 0.070f + flanks(u, 1.00f, 3.05f, 0.44f, 0.38f) + 0.050f * gn(V(x * 1.4f, 0.5f, z * 1.5f), 19003) + 0.026f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 19004);
}
static float LAND(float x, float z, float y) { return std::fmax(y, fill_(x, z)) + 0.010f * gn(V(x * 11.0f, 0.5f, z * 11.0f), 19005); }
static const float STONE_LIT = 0.72f;
#define STONE_DIM 0.56f
#define STONE_LEAN 0.12f
#define HUSH_ROCK 1
static inline float streak(float x, float z) { return step01(0.55f, 0.18f, std::fabs((z - 1.50f) - 0.34f * (x - 1.9f) + 0.10f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 19006))); }          // 亮的从左上头的大肩膀斜着往右下
static float BRIGHT(float x, float z) { return mix(0.78f, 1.0f, streak(x, z)); }
static float SPARED(float, float) { return 0.05f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float in = step01(-0.90f, -0.78f, fill_(x, z)); m.sod = -0.70f * in; m.grit = 0.55f * in; m.litter = -0.04f; return m; }
static void STONES(std::vector<block>& q) {
	// 中不溜的：掀上去的时候乱七八糟，没有两块朝一个方向。第六块垫在大石板左头底下，得露出来一点，不然看着大石板是悬着的
	static const float MID[][9] = {{2.14f, -0.235f, 1.280f, 0.170f, 0.095f, 0.130f, 0.50f, -0.16f, -0.24f}, {0.70f, -0.400f, 1.380f, 0.210f, 0.125f, 0.165f, -0.55f, 0.22f, 0.34f}, {3.30f, -0.420f, 1.270f, 0.175f, 0.100f, 0.130f, 0.95f, 0.18f, -0.34f}, {2.96f, -0.520f, 2.330f, 0.175f, 0.085f, 0.130f, -0.30f, 0.34f, 0.18f}, {1.46f, -0.670f, 2.540f, 0.185f, 0.105f, 0.140f, 1.05f, 0.30f, -0.12f}, {1.02f, -0.535f, 2.350f, 0.245f, 0.165f, 0.200f, -0.26f, 0.30f, 0.12f}, {3.96f, -0.560f, 1.500f, 0.145f, 0.095f, 0.115f, 0.30f, -0.14f, -0.30f}, {0.42f, -0.610f, 1.620f, 0.140f, 0.090f, 0.110f, -0.20f, 0.14f, 0.30f}, {2.62f, -0.700f, 3.060f, 0.150f, 0.090f, 0.115f, 0.70f, 0.22f, 0.14f}, {3.16f, -0.680f, 2.840f, 0.110f, 0.070f, 0.090f, -0.90f, 0.20f, -0.22f}, {4.22f, -0.700f, 2.240f, 0.120f, 0.080f, 0.095f, 0.10f, 0.16f, -0.20f}, {1.02f, -0.740f, 2.840f, 0.120f, 0.075f, 0.095f, 0.40f, 0.26f, 0.20f}, {2.34f, -0.110f, 1.075f, 0.110f, 0.055f, 0.080f, 0.25f, 0.06f, -0.10f}, {1.94f, -0.450f, 2.060f, 0.105f, 0.065f, 0.085f, -0.60f, 0.28f, 0.16f}, {3.12f, -0.240f, 1.180f, 0.130f, 0.075f, 0.100f, -0.35f, 0.22f, 0.20f}, {3.72f, -0.480f, 1.290f, 0.150f, 0.090f, 0.115f, 0.55f, 0.20f, -0.26f}, {1.02f, -0.220f, 1.130f, 0.120f, 0.080f, 0.095f, 0.80f, 0.16f, 0.24f}, {2.98f, -0.560f, 2.160f, 0.135f, 0.080f, 0.105f, 1.10f, 0.26f, -0.20f}, {1.36f, -0.700f, 2.700f, 0.105f, 0.065f, 0.085f, -0.80f, 0.22f, 0.10f}, {3.00f, -0.420f, 1.260f, 0.085f, 0.055f, 0.070f, 0.20f, -0.10f, 0.30f}};
	int id = 19010;
	for (const auto& m : MID) { q.push_back({V(m[0], m[1], m[2]), V(m[3], m[4], m[5]), m[6], m[7], m[8], id, 0.66f + 0.20f * rnd1(id, 19051), 2 + id % 2, 0, id == 19015 ? 1.70f : 0.76f + 0.22f * rnd1(id, 19052), 0, 0, id % 2 ? 0.014f : 0.0f, id % 5 == 2 ? 0.24f : 0.0f}); id++; }
	for (int i = 0; i < 190; i++) {                                     // 塞在缝里的碎石，越往坡脚滚得越散
		const float x = 0.35f + 3.95f * rnd1(i, 19060), z = 1.04f + 2.35f * std::pow(rnd1(i, 19061), 0.9f); if (fill_(x, z) < -0.94f) continue; const float r = (0.022f + 0.062f * std::pow(rnd1(i, 19062), 2.2f)) * mix(0.9f, 1.25f, sat((z - 1.0f) * 0.5f)); const v3 c = V(x, set_on(x, z) + 0.02f, z); if (rocks(c) < -0.01f) continue;
		drop_stone(q, x, z, V(r * (1.0f + 0.6f * rnd1(i, 19063)), r * (0.55f + 0.35f * rnd1(i, 19064)), r), 6.28f * rnd1(i, 19065), 0.7f * (rnd1(i, 19066) - 0.4f), 0.6f * (rnd1(i, 19067) - 0.5f), id++, 0.26f, 0.60f + 0.36f * rnd1(i, 19068), 1.0f, 2, 0);
	}
}
static float extra(v3 p, int* k) { *k = 4; return rocks(p); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"
