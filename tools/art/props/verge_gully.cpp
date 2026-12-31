// 路前头的地，第二十五件：雨水冲出来的深沟。从路脚底下一头扎下去，越往人这边越深，当中岔进来一条短的；沟帮子一块一块往下坐，草皮连着土掉在沟里，沟底一线水发亮。
// 谁做的：雨。路上的水没处走，年年从这一个口子下去。怎么坏的：头一年只是一道车辙，后来一年深一拳。
// 影子：一道黑口子从右后头弯弯地劈到左前头，当中吸着一条细细的亮；右边搭进来一条短的。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 128;
#define VERGE_TOP -0.24f
#define NO_EXTRA
#include "verge.hpp"
#include "verge_bits.hpp"
static const trail MAIN = {{5.55f, 0, 1.75f}, {5.35f, 0, 2.55f}, {4.80f, 0, 3.55f}, {4.55f, 0, 4.75f}, {4.60f, 0, 5.70f}, {4.05f, 0, 6.85f}, {3.45f, 0, 8.00f}, {3.35f, 0, 9.30f}, {3.05f, 0, 10.80f}};
static const trail SIDE = {{6.95f, 0, 4.00f}, {6.35f, 0, 4.55f}, {5.70f, 0, 4.85f}, {5.15f, 0, 5.40f}, {4.70f, 0, 5.85f}};
struct cutin { float t, s, deep, w; int side; };
// 沟：离沟底当中多远、顺着走多远、这儿多深、口子半宽
static cutin in_cut(float x, float z) {
	const float wx = x + 0.13f * gn(V(x * 1.0f, 0.5f, z * 1.0f), 13301), wz = z + 0.13f * gn(V(x * 1.0f, 7.5f, z * 1.0f), 13301);
	float s, r; const float a = MAIN.at(wx, wz, &s), b = SIDE.at(wx, wz, &r); const float da = mix(0.15f, 0.43f, step01(0.1f, 3.0f, s)) - 0.05f * step01(6.5f, 9.0f, s), db = mix(0.10f, 0.33f, step01(0.2f, 2.0f, r));
	const float ha = 0.30f + 0.42f * step01(0.1f, 3.4f, s) + 0.10f * gn(V(s * 0.9f, a > 0 ? 0.5f : 4.5f, 0.5f), 13303), hb = 0.24f + 0.26f * step01(0.2f, 2.0f, r) + 0.08f * gn(V(r * 1.1f, b > 0 ? 0.5f : 4.5f, 0.5f), 13304);
	const float ta = std::fabs(a) / ha, tb = std::fabs(b) / hb;
	return ta < tb ? cutin{ta, s, da, ha, a > 0 ? 1 : -1} : cutin{tb, r + 20.0f, db, hb, b > 0 ? 1 : -1};
}
// 断面：沟底平一点，两边是塌下来的土坡，一疙瘩一疙瘩的；最上头一道直上直下的新断口。断口弯来弯去，不是一排齿
static float wall_(const cutin& q, float x, float z) {
	const float t = q.t + 0.13f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 13313) + 0.075f * chips(V(x, 0.5f, z), 0.60f, 13314), cap = 0.42f + 0.22f * gn(V(q.s * 0.9f, q.side * 3.0f, 0.5f), 13305);          // 断口占几成高
	const float u = sat((t - 0.24f) / 0.68f), talus = (1.0f - cap) * (0.62f * u + 0.38f * u * u), lump = 0.085f * facets(V(x, 0.5f, z), 0.26f, 13315) + 0.035f * chips(V(x, 0.5f, z), 0.13f, 13316);
	return talus + lump * bell(t - 0.60f, 0.42f) + cap * step01(0.80f, 0.99f, t + 0.05f * gn(V(x * 4.1f, 0.5f, z * 4.1f), 13317));          // 太陡了格子会露出一排竖齿
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.1f, z); const cutin q = in_cut(x, z);
	const float bed = lie(z) - q.deep;
	y += far * (swell(x, z, 13307) + 0.095f * tuft(x, z, 13310) * step01(1.0f, 1.35f, q.t));
	y -= far * 0.035f * step01(1.7f, 1.0f, q.t);                                               // 沟沿的地先往下坐一点
	if (q.t < 1.30f) y = mix(y, mix(bed, y, sat(wall_(q, x, z))), step01(1.35f, 1.9f, z) * step01(1.30f, 1.16f, q.t));
	y += far * (0.150f * mound(x, z, 1.55f, 5.10f, 1.15f, 1.5f, 13320) + 0.090f * mound(x, z, 6.60f, 7.60f, 0.95f, 1.3f, 13321));
	return y;
}
static float WATER(float x, float z) { const cutin q = in_cut(x, z); return q.s < 18.0f && q.s > 0.5f && q.t < 0.42f ? lie(z) - q.deep + 0.018f + 0.012f * gn(V(q.s * 1.1f, 0.5f, 0.5f), 13312) : -9.0f; }
static const float STONE_LIT = 0.74f;
static float BRIGHT(float x, float z) { const cutin q = in_cut(x, z); return q.s < 18.0f ? step01(0.62f, 0.34f, q.t) * step01(0.2f, 0.9f, q.s) : 0.35f * step01(0.5f, 0.3f, q.t); }
static float SPARED(float x, float z) { const cutin q = in_cut(x, z); return mix(0.6f, 0.2f, tuft(x, z, 13310)) * step01(1.45f, 2.1f, q.t); }          // 沟沿上一根雨水沟都不许有：一根根冲下去，沟帮就成了一排竖褶子，像帘子
static mixes TILT(float x, float z) {
	const cutin q = in_cut(x, z); const float in = step01(1.04f, 0.94f, q.t); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.34f * (1.0f - in) - 0.9f * in - 0.20f * step01(2.0f, 1.5f, z); m.grit = 0.42f * step01(0.60f, 0.25f, q.t) - 0.10f; m.litter = 0.10f * in - 0.03f;
	return m;
}
static void STONES(std::vector<block>& q) {
	// 沟底卡着的石头：大的卡在窄的地方，水绕着走
	static const float S[][4] = {{1.05f, 0.05f, 0.110f, 0.5f}, {1.95f, -0.12f, 0.135f, 1.2f}, {2.85f, 0.14f, 0.095f, 2.2f}, {3.70f, -0.06f, 0.155f, 0.3f}, {4.55f, 0.16f, 0.105f, 1.7f}, {5.30f, -0.16f, 0.125f, 2.6f}, {6.20f, 0.08f, 0.150f, 0.9f}, {7.10f, -0.12f, 0.100f, 1.4f}, {7.90f, 0.12f, 0.130f, 0.1f}};
	int id = 13330; for (const auto& k : S) { const v3 c = MAIN.pos(k[0]); const float w = MAIN.yaw(k[0]), x = c.x + k[1] * std::sin(w), z = c.z - k[1] * std::cos(w); q.push_back({V(x, set_on(x, z) + 0.28f * k[2], z), V(k[2] * 1.3f, k[2] * 0.75f, k[2]), k[3], 0.3f * (rnd1(id, 13331) - 0.5f), 0.4f * (rnd1(id, 13332) - 0.5f), id, 0.86f, 1 + id % 3, 0, 0.72f + 0.2f * rnd1(id, 13333), 0, 0, 0.016f, 0}); id++; }
	// 沟帮子里露着的石头头
	for (int i = 0; i < 13; i++) { const float s = 0.8f + 7.6f * rnd1(i, 13340), sd = rnd1(i, 13341) < 0.5f ? -1.0f : 1.0f; const v3 c = MAIN.pos(s); const float w = MAIN.yaw(s), o = sd * (0.40f + 0.22f * step01(0.1f, 3.4f, s)), x = c.x + o * std::sin(w), z = c.z - o * std::cos(w), r = 0.055f + 0.055f * rnd1(i, 13342); if (z < 1.8f || z > 10.0f) continue; q.push_back({V(x, set_on(x, z) - 0.02f, z), V(r * 1.4f, r * 0.8f, r), w + 0.5f * (rnd1(i, 13343) - 0.5f), 0.2f * (rnd1(i, 13344) - 0.5f), 0.3f * (rnd1(i, 13345) - 0.5f), id++, 0.84f, 2, 0, 0.68f + 0.2f * rnd1(i, 13346), 0, 0, 0.014f, 0}); }
	scatter(q, 40, 13360, [](float x, float z) { const cutin c = in_cut(x, z); return c.t > 0.45f && c.t < 1.1f ? 0.0f : c.t < 0.5f ? 1.15f : 0.9f; });
}
#include "verge_skin.hpp"
