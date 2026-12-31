// 路沿底下水边上，拾捌：护路脚的木笼。圆木一层横一层竖搭成一个架子，里头填石头，一头靠着路根，一头站在水里；右前角散了，最上头那根从当中断开，半截滑进水里，石头跟着滚出来一摊。
// 谁做的：修路的人，拿山上砍的木头搭的。怎么坏的：老在水面上下的那一层先烂，右前角一塌，上头的跟着歪。
// 影子：左头一个搭起来的木头角，横的压着竖的；当中露着一个一个石头；右头一根斜着扎进水里。
#define VERGE_TOP 0.06f
#define VERGE_LEN 4.6f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.25f}}
#define KNOCKS 420
static const int VAR = 142;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static float LAND(float x, float z, float y) {
	const float in = std::fmin(std::fmin(x - 0.86f, 3.05f - x), 2.12f - z) + 0.05f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 14201), spill = std::hypot((x - 3.30f) / 0.75f, (z - 2.05f) / 0.62f) + 0.18f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 14202);
	const float h = std::fmax(mix(-0.62f, -0.185f - 0.10f * step01(2.2f, 3.0f, x) - 0.13f * step01(1.35f, 1.95f, z), step01(-0.03f, 0.16f, in)), mix(-0.350f, -0.64f, step01(0.25f, 1.20f, spill)));
	return std::fmax(y, h) + 0.024f * gn(V(x * 3.2f, 0.5f, z * 3.2f), 14203) + 0.010f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 14204);
}
static const float STONE_LIT = 0.60f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.46f, 0.18f, std::fabs((z - 1.90f) - 0.30f * (x - 2.6f))); }
static float SPARED(float, float) { return 0.1f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; m.sod = -0.25f + 0.40f * step01(1.45f, 1.15f, z); m.grit = 0.50f; m.litter = 0.05f; (void)x; return m; }
static void STONES(std::vector<block>& q) {
	int id = 14210;
	for (int j = 0; j < 5; j++) for (int i = 0; i < 9; i++) {                                                          // 笼子里填的
		const int s = j * 9 + i; const float x = 0.98f + 0.245f * i + 0.10f * (rnd1(s, 14211) - 0.5f) + 0.10f * (j & 1), z = 1.16f + 0.215f * j + 0.08f * (rnd1(s, 14212) - 0.5f); if (x > 3.0f || rnd1(s, 14213) < 0.10f || (x > 2.55f && z > 1.75f)) continue;
		const float r = 0.095f + 0.055f * rnd1(s, 14214), top = -0.058f - 0.075f * step01(2.0f, 3.0f, x) - 0.030f * j / 4.0f + 0.050f * (rnd1(s, 14215) - 0.5f);
		q.push_back({V(x, top - 0.75f * r, z), V(r * (1.05f + 0.35f * rnd1(s, 14216)), r * (0.72f + 0.25f * rnd1(s, 14217)), r), 6.28f * rnd1(s, 14218), 0.5f * (rnd1(s, 14219) - 0.4f), 0.5f * (rnd1(s, 14220) - 0.5f), id++, 0.84f, 1 + s % 3, 0, 0.66f + 0.30f * rnd1(s, 14221), 0, 0, s % 3 == 1 ? 0.012f : 0.0f, 0.0f});
	}
	static const float OUT[][6] = {{3.18f, 2.02f, 0.150f, 0.30f, 0.12f, 0.15f}, {3.46f, 2.34f, 0.125f, -0.55f, 0.18f, -0.20f}, {3.02f, 2.46f, 0.110f, 0.80f, 0.10f, 0.12f}, {3.66f, 1.72f, 0.135f, 0.10f, 0.12f, 0.20f}, {3.90f, 2.10f, 0.090f, -0.30f, 0.10f, -0.10f}, {2.66f, 2.36f, 0.095f, 0.50f, 0.20f, 0.10f}, {3.36f, 1.52f, 0.120f, -0.20f, 0.08f, 0.14f}};
	for (const auto& b : OUT) { q.push_back({V(b[0], std::fmax(set_on(b[0], b[1]), -0.44f) + 0.35f * b[2], b[1]), V(b[2] * 1.3f, b[2] * 0.85f, b[2]), b[3], b[4], b[5], id, 0.84f, 2 + id % 2, 0, 0.72f + 0.24f * rnd1(id, 14222), 0, 0, id % 2 ? 0.012f : 0.0f, 0.0f}); id++; }          // 滚出来的
	crumbs(q, 40, 14230, 0.8f, 4.0f, 1.05f, 2.6f, 0.018f, 0.050f, [](float x, float z) { return set_on(x, z) > -0.50f ? 1.0f : 0.0f; });
}
// 木头：三层横的（顺着路），两层竖的（朝镜头）夹在当中；头都是斧子砍的，探出去的长短不一
static const float RINGW = 0.011f, RELIEF = 0.0070f;
static const knot KNOT[] = {{0.72f, 70.0f, 0.026f}, {1.85f, 110.0f, 0.020f}, {10.95f, 80.0f, 0.024f}, {20.60f, 100.0f, 0.022f}, {31.30f, 84.0f, 0.024f}, {60.40f, 95.0f, 0.020f}, {70.55f, 75.0f, 0.022f}};
static const split SPLIT[] = {{88.0f, 0.02f, 0.70f, 0.0080f, 0.040f, 1}, {95.0f, 11.60f, 12.35f, 0.0075f, 0.035f, 2}, {84.0f, 20.02f, 20.55f, 0.0080f, 0.040f, 3}, {92.0f, 50.02f, 50.40f, 0.0070f, 0.035f, 4}, {90.0f, 80.02f, 80.36f, 0.0070f, 0.035f, 5}};
#define GIRTH(i, u, q) (1.06f - 0.16f * (u) + 0.07f * gn(V((u) * 2.7f, (i) * 1.7f, 0.5f), 14240))
#define GIRTH_MOST 1.25f
#include "beams.hpp"
const beam BEAM[] = {
	{V(0.62f, -0.124f, 2.140f), V(2.10f, -0.142f, 2.170f), 0.074f, 0.072f, 0.3f, 14241, 1.0f, 0.010f, 1, 3, 0.050f, 0.100f, 0.80f, 0.18f},          // 前头最上一根：左半截还在
	{V(2.46f, -0.200f, 2.330f), V(3.62f, -0.520f, 2.780f), 0.070f, 0.068f, 1.1f, 14242, 1.0f, 0.0f, 3, 1, 0.090f, 0.050f, 0.72f, 0.26f},          // 断下来的右半截，斜着扎进水里
	{V(0.58f, -0.332f, 2.180f), V(3.34f, -0.372f, 2.150f), 0.082f, 0.080f, 0.9f, 14243, 1.0f, 0.012f, 1, 2, 0.050f, 0.060f, 0.64f, 0.34f},          // 前头当中一根
	{V(0.74f, -0.500f, 2.200f), V(3.40f, -0.520f, 2.190f), 0.088f, 0.086f, 1.7f, 14244, 1.0f, 0.0f, 1, 1, 0.050f, 0.050f, 0.50f, 0.40f},          // 前头最底下，在水里
	{V(0.98f, -0.026f, 0.96f), V(0.90f, -0.034f, 2.440f), 0.068f, 0.066f, 0.5f, 14245, 1.0f, 0.0f, 1, 1, 0.040f, 0.060f, 0.76f, 0.18f},          // 朝镜头的：左角最上头，压在前头那根上面
	{V(1.86f, -0.228f, 0.96f), V(1.90f, -0.242f, 2.080f), 0.064f, 0.062f, 1.3f, 14246, 1.0f, 0.0f, 1, 2, 0.040f, 0.050f, 0.66f, 0.28f},          // 当中：头缩在横木底下。两个圆头并排露着，远看像车轮子
	{V(2.88f, -0.212f, 0.96f), V(3.04f, -0.330f, 2.280f), 0.068f, 0.066f, 2.1f, 14247, 1.0f, 0.0f, 1, 2, 0.040f, 0.060f, 0.62f, 0.34f},          // 右，头往下栽
	{V(1.06f, -0.236f, 1.10f), V(0.985f, -0.246f, 2.330f), 0.076f, 0.074f, 0.2f, 14248, 1.0f, 0.0f, 1, 1, 0.040f, 0.050f, 0.54f, 0.34f}, {V(2.10f, -0.405f, 1.10f), V(2.06f, -0.418f, 2.380f), 0.070f, 0.068f, 1.0f, 14249, 1.0f, 0.0f, 1, 1, 0.040f, 0.050f, 0.52f, 0.36f},
	{V(0.92f, -0.080f, 1.160f), V(3.10f, -0.125f, 1.180f), 0.066f, 0.064f, 1.6f, 14250, 1.0f, 0.0f, 1, 2, 0.050f, 0.060f, 0.70f, 0.24f},          // 后头最上一根，贴着路根
};
const int NBM = sizeof(BEAM) / sizeof(BEAM[0]);
const slot SLOT[] = {{0, 1, 0.30f, 0.0f, 0.075f, 0.075f, 0.030f}, {0, 3, 0.36f, 0.0f, 0.080f, 0.080f, 0.028f}, {2, 1, 0.34f, 0.0f, 0.080f, 0.080f, 0.030f}, {2, 1, 1.26f, 0.0f, 0.072f, 0.080f, 0.028f}};          // 横竖压着的地方砍的浅口
const int NSL = sizeof(SLOT) / sizeof(SLOT[0]);
static const bool SET = pose();
static float soil_near(v3 p) { return p.y - SEA; }          // 水面上下的地方发黑、烂
static float trodden(v3) { return 0.0f; }
static float extra(v3 p, int* k) { int w; const float d = beams(p, &w); *k = 20 + std::max(w, 0); return d; }
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { LEANING = 0.26f * step01(0.55f, 0.95f, n.y); return beam_paint(p, n, flow, cave, edge, k - 20); }
#include "verge_skin.hpp"
