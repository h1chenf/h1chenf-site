// 路沿底下水边上，贰拾：一滩大圆石头。发大水的时候从上头推下来的，水退了就搁在路脚，大的靠着路根，小的一路铺到水里；石头和石头中间全是水。
// 谁做的：水。滚了不知多少里，棱角早磨没了。怎么坏的：当中有一块摔裂过，露出一面平茬。
// 影子：水面上一个一个圆顶，左后头挤着高的，往右前头越来越稀、越来越矮，最后几个只剩一条亮边。
#define VERGE_TOP 0.02f
#define VERGE_LEN 5.2f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.65f}}
#define KNOCKS 40
static const int VAR = 143;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
#define EGG_GRID static const int EGG_NX = 78, EGG_NZ = 24; static const float EGG_X = -0.10f, EGG_Z = 0.85f, EGG_CELL = 0.125f, EGG_STEP = 0.07f;
#include "egg.hpp"
static inline float far_(float x, float z) { const float u = x - 1.55f - 0.55f * (z - 0.95f), v = z - 0.90f; return std::hypot(u / (u > 0 ? 2.75f : 1.45f), v / 2.35f) + 0.10f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 14301); }          // 0 在堆上，1 到了边
static float LAND(float x, float z, float y) {
	const float r = far_(x, z); return std::fmax(y, mix(-0.268f, -0.62f, step01(0.22f, 1.18f, r))) + 0.022f * gn(V(x * 2.7f, 0.5f, z * 2.7f), 14302) + 0.010f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 14303);
}
static const float STONE_LIT = 0.64f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.50f, 0.20f, std::fabs((z - 1.85f) - 0.42f * (x - 2.5f))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float, float) { mixes m{0, 0, 0}; m.sod = -0.6f; m.grit = 0.50f; m.litter = -0.10f; return m; }
static void STONES(std::vector<block>& q) { crumbs(q, 60, 14340, 0.3f, 4.6f, 1.02f, 3.1f, 0.014f, 0.030f, [](float x, float z) { return far_(x, z) < 0.95f ? 1.0f : 0.0f; }); }
static bool sow() {
	// 头几块大的自己摆：正中 x、z，多大，顶比水面高多少
	static const float BIG[][4] = {{0.92f, 1.30f, 0.270f, 0.200f}, {1.48f, 1.22f, 0.215f, 0.235f}, {1.96f, 1.52f, 0.285f, 0.170f}, {1.20f, 1.82f, 0.200f, 0.110f}, {2.56f, 1.24f, 0.190f, 0.150f}, {2.72f, 1.98f, 0.225f, 0.105f}, {0.42f, 1.62f, 0.160f, 0.080f}, {3.42f, 1.62f, 0.175f, 0.085f}, {2.02f, 2.36f, 0.180f, 0.070f}, {3.36f, 2.52f, 0.200f, 0.066f}, {4.20f, 2.12f, 0.150f, 0.050f}, {4.36f, 2.92f, 0.165f, 0.040f}};
	int id = 14310; for (const auto& b : BIG) { const float half = b[2] * (0.52f + 0.30f * rnd1(id, 4212)) * 0.95f; egg_put(V(b[0], SEA + b[3] - half, b[1]), b[2], id, 0.5f, 0.0f, 0.95f); id++; }
	for (int i = 0; i < 900; i++) {
		const float x = 0.15f + 4.7f * rnd1(i, 14321), z = 1.02f + 2.4f * rnd1(i, 14322), r0 = far_(x, z); if (r0 > 1.02f || rnd1(i, 14323) < 0.55f * sqr(r0)) continue;
		const float r = (0.050f + 0.105f * std::pow(rnd1(i, 14324), 1.9f)) * mix(1.12f, 0.82f, r0), g = set_on(x, z), half = r * (0.52f + 0.30f * rnd1(id, 4212)) * 0.95f; if (egg_put(V(x, g + half * (0.55f + 0.35f * rnd1(i, 14325)), z), r, id, 0.92f, 0.0f, 0.95f)) id++;
	}
	egg_sort(); return true;
}
static float extra(v3 p, int* k) { static const bool SOWN = sow(); (void)SOWN; int w; *k = 30; return eggs(p, &w); }
static float extra_skin(v3 p, float d, int) { return egg_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	Paint c = egg_paint(p, n, flow, cave, edge); const float off = 1.0f - BRIGHT(p.x, p.z); c.alb = c.alb * mix(0.52f, 0.34f, off); c.rough = mix(std::fmax(c.rough, 0.58f), 0.84f, off); c.damp *= mix(0.8f, 0.4f, off); LEANING = 0.10f + 0.30f * off * step01(0.4f, 0.95f, n.y); return c;
}
#include "verge_skin.hpp"
