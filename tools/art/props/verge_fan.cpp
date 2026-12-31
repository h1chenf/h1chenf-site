// 路前头的地，第十一件：漫过路来的一场大水留下的。水从路面上翻下来，在路脚砸出一个坑，再往右下摊开，把石子一路撒过去；大的走不远，堆在前头，越往外越细。
// 谁做的：雨。那天水漫过了路，路沿没垮，底下成了这样。
// 怎么坏的：后来几场小雨又在石子当中掏出两股道，绕着一丛没冲掉的草分开，再并回去。没走水的地方已经长回草来了。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 105;
#define VERGE_TOP -0.24f
#define KNOCKS 420
#include "verge.hpp"
static const trail RUN = {{2.30f, 0, 1.70f}, {2.62f, 0, 2.55f}, {3.10f, 0, 3.30f}, {3.02f, 0, 4.20f}, {3.72f, 0, 5.20f}, {4.85f, 0, 6.05f}, {5.15f, 0, 7.10f}, {6.05f, 0, 8.20f}, {6.35f, 0, 9.30f}, {6.90f, 0, 10.60f}};
static const trail SIDE = {{3.06f, 0, 3.30f}, {3.72f, 0, 3.85f}, {4.55f, 0, 4.45f}, {5.10f, 0, 5.25f}, {5.02f, 0, 6.10f}};                    // 绕着草丛右边走的那一股
static const trail OLD = {{2.35f, 0, 2.20f}, {1.95f, 0, 3.30f}, {2.10f, 0, 4.60f}, {1.70f, 0, 6.10f}, {2.30f, 0, 7.90f}, {2.20f, 0, 9.60f}};     // 早先走过水、又长上草的
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 10608), v = z + 0.24f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 10608);
	const float n = gn(V(u * 1.25f, 0.5f, v * 1.00f), 10609) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.5f), 10618) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 10619);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
// 离走水的道多远（负的在里头）：道有宽有窄，边上一条舌头一条舌头地伸出去
static inline float bed(float x, float z, float* s) {
	float a, b; const float t = RUN.at(x, z, &a), u = SIDE.at(x, z, &b), n = 0.13f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 10610) + 0.06f * gn(V(x * 4.4f, 0.5f, z * 4.4f), 10611);
	const float wa = 0.26f + 0.16f * bell(a - 1.7f, 0.9f) + 0.13f * gn(V(a * 0.7f, 0.5f, 3.3f), 10612) + 0.10f * step01(6.0f, 9.0f, a), wb = 0.17f + 0.07f * gn(V(b * 1.1f, 0.5f, 7.3f), 10612);
	const float da = std::fabs(t) - wa, db = std::fabs(u) - wb; *s = da < db ? a : 1.9f + b;
	return std::fmin(da, db) + n;
}
// 石子摊开的那一扇：负的在里头
static inline float apron(float x, float z) {
	const float ox = x - 2.0f, oz = z - 1.0f, r = std::hypot(ox, oz), a = std::atan2(oz, ox) - 1.08f, R = 8.6f * (1.0f - 0.95f * sqr(a / 0.78f)) + 0.9f * gn(V(a * 5.0f, 0.5f, 0.5f), 10613) + 0.3f * gn(V(a * 15.0f, r * 0.6f, 0.5f), 10614);
	return r - R;
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.6f, z); float s, so; const float t = bed(x, z, &s), f = apron(x, z), o = std::fabs(OLD.at(x, z, &so));
	y += far * (0.050f * gn(V(x * 0.55f, 0.5f, z * 0.42f), 10603) + 0.026f * gn(V(x * 1.6f, 0.5f, z * 1.2f), 10604) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 10605));
	const float in = step01(0.10f, -0.22f, f + 0.10f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 10615)), r = std::hypot(x - 2.0f, z - 1.0f);
	y += in * step01(1.9f, 3.0f, z) * (0.050f + 0.150f * step01(6.5f, 1.5f, r) + 0.022f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 10616));         // 石子垫高了，边上一道坎
	y += far * 0.125f * tufts(x, z) * step01(0.10f, 0.42f, t) * mix(1.0f, 0.45f, in);
	y += 0.110f * bell(std::hypot((x - 3.95f) / 0.62f, (z - 4.75f) / 0.72f) + 0.24f * gn(V(x * 1.8f, 0.5f, z * 1.8f), 10617), 0.85f);                 // 没冲掉的那丛草
	const float cut = step01(0.06f, -0.12f, t); y -= cut * (0.075f + 0.030f * gn(V(s * 1.1f, 0.5f, 0.5f), 10620)) * step01(0.4f, 1.2f, s); y += far * 0.036f * bell(t - 0.13f, 0.10f) * (0.4f + gn(V(x * 2.0f, 5.5f, z * 2.0f), 10621));
	y -= far * 0.045f * bell(o, 0.24f) * step01(0.3f, 0.9f, so) * step01(OLD.end(), OLD.end() - 1.2f, so);
	y -= 0.200f * bell(std::hypot((x - 2.32f) / 0.72f, (z - 1.78f) / 0.46f) + 0.20f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 10622), 0.85f);                 // 水从路上砸下来的坑
	y += far * (0.200f * bell(std::hypot((x - 6.55f) / 0.95f, (z - 4.10f) / 1.20f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 10606), 0.80f));
	return y;
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.66f;
#define STONE_LEAN 0.14f
static float BRIGHT(float x, float z) { float s; const float t = bed(x, z, &s); return step01(0.05f, -0.06f, t + 0.04f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 10630)) * step01(0.7f, 1.6f, s); }
static float SPARED(float x, float z) { return mix(1.0f, 0.3f, tufts(x, z)) * mix(1.0f, 0.5f, step01(0.1f, -0.2f, apron(x, z))); }
static mixes TILT(float x, float z) {
	float s; const float t = bed(x, z, &s), f = apron(x, z), g = gn(V(x * 1.9f, 0.5f, z * 1.9f), 10631); mixes m{0.0f, 0.0f, 0.0f};
	const float in = step01(0.10f, -0.15f, f), cut = step01(0.05f, -0.06f, t);
	m.sod = 0.24f * (1.0f - in) + (0.05f - 0.30f * in) * step01(0.0f, 0.3f, g) - 0.95f * cut - 0.20f * step01(2.1f, 1.5f, z) + 0.55f * bell(std::hypot((x - 3.95f) / 0.62f, (z - 4.75f) / 0.72f), 0.9f);
	m.grit = 0.62f * cut + 0.30f * in * (0.6f + g) - 0.10f; m.litter = 0.10f * bell(t - 0.16f, 0.10f) - 0.05f;
	return m;
}
static void STONES(std::vector<block>& q) {
	int id = 10640;
	// 走不远的大块：堆在坑口外头，顺着水往下趴着，一块压一块
	static const float BIG[][7] = {{2.86f, 2.62f, 0.235f, 0.150f, 0.185f, 0.70f, 0.26f}, {3.42f, 2.96f, 0.180f, 0.120f, 0.150f, 0.40f, 0.20f}, {2.66f, 3.22f, 0.150f, 0.095f, 0.120f, 1.30f, 0.24f}, {3.36f, 3.42f, 0.130f, 0.085f, 0.115f, -0.30f, 0.30f}, {3.62f, 3.30f, 0.090f, 0.070f, 0.085f, 0.90f, 0.12f}, {2.98f, 3.72f, 0.105f, 0.075f, 0.085f, 0.20f, 0.28f},
		{4.42f, 5.34f, 0.200f, 0.115f, 0.150f, 0.60f, 0.18f}, {4.72f, 5.66f, 0.110f, 0.078f, 0.090f, -0.50f, 0.22f}, {5.55f, 7.20f, 0.170f, 0.100f, 0.125f, 0.90f, 0.20f}, {4.86f, 7.52f, 0.115f, 0.070f, 0.090f, 0.10f, 0.16f}, {5.72f, 8.70f, 0.150f, 0.095f, 0.115f, -0.30f, 0.22f}};
	for (const auto& b : BIG) { drop_stone(q, b[0], b[1], V(b[2], b[3], b[4]), b[5], 0.10f * (rnd1(id, 10641) - 0.5f), b[6], id, 0.20f + 0.16f * rnd1(id, 10642), 0.78f + 0.18f * rnd1(id, 10643), 1.0f, 1 + id % 3, id % 2 ? 0.014f : 0.0f, id % 5 == 1 ? 0.26f : 0.0f); id++; }
	// 道里的石子：上头大、下头小，顺着水躺
	for (int i = 0; i < 96; i++) {
		const bool side = i % 5 == 4; const trail& T = side ? SIDE : RUN; const float a = (side ? 0.2f : 0.9f) + (T.end() - (side ? 0.3f : 1.6f)) * std::pow(rnd1(i, 10650), 1.15f), o = (side ? 0.20f : 0.34f) * (rnd1(i, 10651) + rnd1(i, 10652) - 1.0f), w = T.yaw(a), r = (0.026f + 0.066f * std::pow(rnd1(i, 10653), 1.9f)) * mix(1.25f, 0.75f, a / T.end()); const v3 c = T.pos(a); const float x = c.x - o * std::sin(w), z = c.z + o * std::cos(w); if (x < 0.4f || x > 7.6f || z < 1.9f || z > 10.1f) continue;
		drop_stone(q, x, z, V(r * (1.15f + 0.6f * rnd1(i, 10654)), r * (0.50f + 0.35f * rnd1(i, 10655)), r), w + 1.4f * (rnd1(i, 10656) - 0.5f), 0.3f * (rnd1(i, 10657) - 0.5f), 0.12f + 0.3f * (rnd1(i, 10658) - 0.5f), id++, 0.24f + 0.2f * rnd1(i, 10659), 0.72f + 0.25f * rnd1(i, 10660), 1.0f, 1 + i % 2, 0.0f);
	}
	// 撒在扇面上的：草里头半埋着，外头一圈是推到边上停下来的
	for (int i = 0; i < 74; i++) {
		const float x = 0.5f + 7.0f * rnd1(i, 10670), z = 2.2f + 7.8f * rnd1(i, 10671), f = apron(x, z); float s; if (f > 0.12f || bed(x, z, &s) < 0.05f) continue;
		const float r = (0.026f + 0.060f * std::pow(rnd1(i, 10672), 2.0f)) * (f > -0.5f ? 1.35f : 1.0f); drop_stone(q, x, z, V(r * (1.1f + 0.5f * rnd1(i, 10673)), r * (0.55f + 0.3f * rnd1(i, 10674)), r), 6.28f * rnd1(i, 10675), 0.4f * (rnd1(i, 10676) - 0.5f), 0.4f * (rnd1(i, 10677) - 0.5f), id++, 0.34f + 0.2f * rnd1(i, 10678), 0.66f + 0.25f * rnd1(i, 10679), 1.0f, 1, 0.0f);
	}
	for (int i = 0; i < 16; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 10690), z = 1.75f + 8.1f * rnd1(i, 10691); if (apron(x, z) < 0.3f) continue;
		const float r = 0.030f + 0.080f * std::pow(rnd1(i, 10692), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 10693)), r * (0.55f + 0.3f * rnd1(i, 10694)), r), 6.28f * rnd1(i, 10695), 0.4f * (rnd1(i, 10696) - 0.5f), 0.4f * (rnd1(i, 10697) - 0.5f), id++, 0.25f + 0.25f * rnd1(i, 10698), 0.65f + 0.3f * rnd1(i, 10699), 1.0f, 1, 0.0f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"
