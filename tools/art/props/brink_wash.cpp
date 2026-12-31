// 路沿底下水边上，拾陆：洗衣裳的斜石板。一大块，底下垫了石头，一头高一头低，往水里斜下去；几代人在上头搓衣裳，正中搓出一道浅槽，滑得发亮。旁边一块小的是跪着垫膝盖的。
// 谁做的：住在路边上的人。怎么坏的：底下垫的石头滚走了一块，板子往右栽，右前角已经泡在水里；没人来洗了。
// 影子：一整块斜面，干干净净，一条从左后往右前的长边；它是最静的一件，亮只在搓出来的那道槽上。
#define VERGE_TOP 0.02f
#define VERGE_LEN 4.0f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 2.95f}}
static const int VAR = 140;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
#include "crag.hpp"
// 天生的一整块，不是凿出来的：边上六刀，一刀一个方向，往右前头斜下去
static const v3 UP = {0.060f, 0.985f, 0.150f};
static const crag SLAB[] = {{V(1.700f, -0.235f, 1.640f), 1.05f, UP, 0.070f, 0.016f, 51, {{0.060f, 0.985f, 0.150f, 0.080f}, {-0.060f, -0.985f, -0.150f, 0.085f}, {-0.93f, 0.05f, 0.30f, 0.800f}, {-0.42f, 0.02f, 0.90f, 0.560f}, {0.24f, -0.10f, 0.96f, 0.480f}, {0.90f, -0.04f, 0.42f, 0.830f}, {0.62f, 0.02f, -0.80f, 0.700f}, {-0.50f, 0.04f, -0.86f, 0.600f}}, 8, 0.030f, 0.008f}};
static float slab_(v3 p) {
	const v3 n = norm(UP), g = p - SLAB[0].at; const float d = crag_d(p, SLAB[0]); if (d > 0.10f || d < -0.12f) return d;
	const float u = g.x - 0.02f - 0.10f * g.z, up = step01(0.02f, 0.06f, dot(g, n)), run = step01(-0.50f, -0.24f, g.z);          // 搓出来的浅槽：上头窄，越往水边越宽越深
	const float worn = up * run * step01(0.66f, 0.40f, std::fabs(u) + 0.10f * gn(V(g.x * 2.6f, 0.5f, g.z * 2.6f), 14030)), flat = dot(g, n) - 0.074f + 0.006f * gn(V(g.x * 1.7f, 0.5f, g.z * 1.7f), 14031);          // 磨过的地方是平的，外头一圈还是毛的
	return mix(d, std::fmax(d - 0.012f, flat), worn) + up * run * (0.019f * bell(u, 0.150f + 0.05f * g.z) + 0.011f * bell(u - 0.36f, 0.110f));
}
static float LAND(float x, float z, float y) {
	const float a = std::hypot((x - 1.60f) / 1.45f, (z - 0.92f) / 0.60f) + 0.16f * gn(V(x * 1.9f, 0.5f, z * 1.9f), 14001), b = std::hypot((x - 2.95f) / 0.62f, (z - 1.10f) / 0.46f) + 0.14f * gn(V(x * 2.3f, 3.5f, z * 2.3f), 14002);
	return std::fmax(y, std::fmax(mix(-0.300f, -0.62f, step01(0.30f, 1.25f, a)), mix(-0.262f, -0.62f, step01(0.30f, 1.20f, b)))) + 0.022f * gn(V(x * 2.7f, 0.5f, z * 2.7f), 14003) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 14004);
}
static const float STONE_LIT = 0.66f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.06f
static float BRIGHT(float x, float z) { return step01(0.40f, 0.16f, std::fabs((x - 1.62f) - 0.20f * (z - 1.6f))); }
static float SPARED(float, float) { return 0.6f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = 0.10f * step01(0.05f, 0.09f, y) - 0.10f; m.grit = 0.28f * step01(0.12f, 0.02f, y); m.litter = 0.10f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(2.960f, -0.196f, 1.340f), V(0.260f, 0.070f, 0.190f), 0.24f, 0.05f, 0.07f, 14011, 0.50f, 2, 0, 0.88f, 0.018f, 0, 0.008f, 0.0f});          // 垫膝盖的
	q.push_back({V(1.020f, -0.330f, 1.880f), V(0.170f, 0.100f, 0.140f), 0.50f, 0.04f, 0.06f, 14012, 0.80f, 2, 0, 0.78f, 0, 0, 0.012f, 0.0f});          // 底下垫的
	q.push_back({V(1.760f, -0.390f, 1.980f), V(0.190f, 0.090f, 0.120f), -0.30f, 0.05f, -0.08f, 14013, 0.80f, 3, 0, 0.72f, 0, 0, 0.0f, 0.0f});
	q.push_back({V(2.820f, -0.402f, 2.260f), V(0.160f, 0.110f, 0.125f), 0.75f, 0.10f, -0.16f, 14014, 0.82f, 3, 0, 0.80f, 0, 0, 0.012f, 0.0f});          // 滚走的那块
	q.push_back({V(0.560f, -0.392f, 1.360f), V(0.130f, 0.100f, 0.100f), -0.55f, 0.08f, 0.12f, 14015, 0.82f, 2, 0, 0.76f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 30, 14020, 0.4f, 3.6f, 1.02f, 2.3f, 0.016f, 0.045f, [](float x, float z) { return set_on(x, z) > -0.46f ? 1.0f : 0.0f; });
}
static float extra(v3 p, int* k) { *k = 4; return slab_(p); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define HUSH_ROCK 1
#define ROCK_BED(p) (dot((p) - SLAB[0].at, norm(UP)) + 0.010f * gn((p) * 1.7f, 14040))
#define ROCK_LIP(p) (-0.20f - (p).y)
#define ROUGH_PITS 0.30f
#define STONE_WALK(id) ((id) < 1)
#include "verge_skin.hpp"
