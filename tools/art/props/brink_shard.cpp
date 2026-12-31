// 路沿底下水边上，拾贰：路脚搁着一溜碎石板，八米长。都是铺路的薄石板，断了没人要，一块一块往路边上一掀；水推着它们挤在一起，你压着我我压着你，像开春挤在岸边的碎冰。
// 谁做的：换石板的人掀下去的。怎么坏的：都是断茬，没有一块整的；底下的泥松了，有几块一头翘起来。
// 影子：贴着路脚一溜高高低低的斜尖，薄的，朝哪边翘的都有；三堆，当中空着两截水。
#define NO_EXTRA
#define VERGE_TOP 0.04f
#define VERGE_LEN 8.0f
#define VERGE_BOX {{-0.05f, -0.72f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 2.75f}}
#define KNOCKS 260
static const int VAR = 136;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static inline float bank_(float x, float z) { const float a = std::hypot((x - 1.45f) / 1.15f, (z - 0.90f) / 0.70f), b = std::hypot((x - 4.35f) / 1.25f, (z - 0.92f) / 0.86f), c = std::hypot((x - 6.95f) / 0.80f, (z - 0.90f) / 0.55f), r = std::fmin(a, std::fmin(b, c)) + 0.16f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 13601); return mix(-0.275f, -0.62f, step01(0.25f, 1.15f, r)); }
static float LAND(float x, float z, float y) { return std::fmax(y, bank_(x, z)) + 0.018f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 13602) + 0.007f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 13603); }
static const float STONE_LIT = 0.68f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.08f
static float BRIGHT(float x, float z) { return step01(0.50f, 0.18f, std::fabs((z - 1.46f) - 0.16f * (x - 4.0f))); }
static float SPARED(float, float) { return 0.5f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.1f; m.grit = 0.20f; m.litter = 0.16f * bell(y - 0.030f, 0.018f) - 0.08f; return m; }
static void STONES(std::vector<block>& q) {
	// 薄石板：哪儿、多大、怎么歪；roll 正 = 右头翘，pitch 负 = 里头低、朝镜头这边翘
	struct flag { float x, y, z, a, c, t, yaw, pitch, roll, tone, split; }; static const flag F[] = {
		{0.62f, -0.300f, 1.30f, 0.250f, 0.180f, 0.026f,  0.22f,  0.10f,  0.30f, 0.92f, 0.0f}, {1.08f, -0.255f, 1.42f, 0.300f, 0.210f, 0.030f, -0.30f,  0.16f, -0.24f, 0.98f, 0.0f}, {1.52f, -0.215f, 1.24f, 0.220f, 0.170f, 0.024f,  0.62f, -0.08f,  0.46f, 0.86f, 0.0f},
		{1.62f, -0.318f, 1.76f, 0.340f, 0.230f, 0.032f,  0.12f,  0.12f, -0.12f, 0.90f, 0.24f}, {2.12f, -0.300f, 1.46f, 0.190f, 0.150f, 0.022f, -0.80f,  0.06f, -0.38f, 0.82f, 0.0f}, {2.36f, -0.330f, 1.90f, 0.170f, 0.140f, 0.024f,  0.40f,  0.08f,  0.20f, 0.80f, 0.0f},
		{3.36f, -0.318f, 1.34f, 0.200f, 0.160f, 0.024f, -0.18f,  0.10f,  0.34f, 0.84f, 0.0f}, {3.78f, -0.262f, 1.50f, 0.330f, 0.220f, 0.031f,  0.34f,  0.18f,  0.18f, 1.00f, 0.0f}, {4.22f, -0.190f, 1.28f, 0.260f, 0.190f, 0.027f, -0.46f,  0.10f, -0.52f, 0.92f, 0.0f},
		{4.46f, -0.292f, 1.82f, 0.360f, 0.250f, 0.034f, -0.14f,  0.14f, -0.20f, 0.96f, -0.20f}, {4.92f, -0.250f, 1.48f, 0.230f, 0.170f, 0.025f,  0.72f, -0.06f,  0.36f, 0.86f, 0.0f}, {5.30f, -0.322f, 1.72f, 0.210f, 0.160f, 0.026f, -0.36f,  0.10f, -0.30f, 0.82f, 0.0f}, {4.10f, -0.335f, 2.20f, 0.200f, 0.150f, 0.026f,  0.90f,  0.06f,  0.16f, 0.80f, 0.0f},
		{6.52f, -0.300f, 1.32f, 0.230f, 0.170f, 0.026f,  0.16f,  0.14f, -0.32f, 0.92f, 0.0f}, {6.96f, -0.238f, 1.30f, 0.270f, 0.180f, 0.028f, -0.36f,  0.10f,  0.40f, 0.94f, 0.0f}, {7.26f, -0.318f, 1.58f, 0.180f, 0.140f, 0.022f,  0.52f,  0.08f, -0.18f, 0.80f, 0.0f},
	};
	int id = 13610; for (const flag& f : F) { q.push_back({V(f.x, f.y, f.z), V(f.a, f.t, f.c), f.yaw, f.pitch, f.roll, id, 0.62f, 2 + id % 3, 0, f.tone, 0, 0, 0.008f, f.split}); id++; }
	crumbs(q, 90, 13640, 0.3f, 7.6f, 1.00f, 2.2f, 0.015f, 0.055f, [](float x, float z) { return bank_(x, z) > -0.42f ? 1.0f : 0.0f; });
}
#define STONE_WALK(id) ((id) < 16)
#include "verge_skin.hpp"
