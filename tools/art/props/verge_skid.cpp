// 路前头的地，第十八件：拖木头的槽。山上砍下来的大木头拴着绳子一根一根从这儿往下拖，地上磨出来一道又滑又深的槽，斜着从右后头到左前头；槽里横着埋过垫木，隔一步一根，烂剩了几根。末了一根没拖走，滚到槽右边斜着躺下，陷在泥里；里头那一头削尖了，好拖。
// 谁做的：砍树的人。怎么坏的：没人再拖了，槽成了水沟，雨水顺着往下淌，把垫木底下掏空了；两边让木头蹭起来的泥埂长了草。
// 影子：斜斜一道亮槽，里头横着一根一根黑的，长短、歪斜、间隔都不一样；右前头一根大木头斜躺着，长长一条。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 116;
#define VERGE_TOP -0.16f
#include "verge.hpp"
#include "strand.hpp"
static const trail R = {{7.55f, 0, 0.70f}, {7.10f, 0, 2.10f}, {6.20f, 0, 3.35f}, {5.05f, 0, 4.45f}, {3.95f, 0, 5.60f}, {3.05f, 0, 6.85f}, {2.45f, 0, 8.25f}, {2.05f, 0, 9.60f}, {1.85f, 0, 10.80f}};
static float groove(float x, float z, float* s) { const float a = R.at(x, z, s) + 0.06f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 12201) + 0.028f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 12202); return a / (0.40f + 0.13f * gn(V(*s * 0.75f, a > 0 ? 0.5f : 3.5f, 0.5f), 12203) + 0.05f * gn(V(*s * 2.3f, a > 0 ? 1.5f : 4.5f, 0.5f), 12226)); }          // 离槽当中几倍半宽。两边各宽各的：齐着走就成了铁轨
static inline float bed_(float z) { return lie(z) - 0.092f; }                              // 槽底比地低不到一拃：再深，前头那道沿子就把槽挡住了
static inline float level(float s) { return bed_(R.pos(s).z); }
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.4f, 3.5f, z * 1.4f), 12208), v = z + 0.24f * gn(V(x * 1.4f, 6.5f, z * 1.4f), 12208);
	const float n = gn(V(u * 1.20f, 0.5f, v * 1.00f), 12209) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.6f), 12218) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 12219);
	return step01(0.03f, 0.23f, n) * (0.48f + 0.9f * sat(n));
}
// 两边塌进槽里的泥：正中在槽的哪儿（s、a）、顺着多长、横着多宽、多高。塌过的地方水只剩一窄条，槽就不是一格一格的方块了
static const float FELL[3][5] = {{3.35f, -1.05f, 0.62f, 1.50f, 0.135f}, {5.42f, 1.15f, 0.46f, 1.35f, 0.105f}, {7.55f, -0.95f, 0.50f, 1.05f, 0.120f}};
static inline float fell(float s, float a, float x, float z) { float y = 0.0f; for (const auto& f : FELL) y = std::fmax(y, f[4] * step01(1.0f, 0.42f, std::hypot((s - f[0]) / f[2], (a - f[1]) / f[3]) + 0.24f * gn(V(x * 2.1f, 7.5f, z * 2.1f), 12227) + 0.12f * gn(V(x * 6.0f, 7.5f, z * 6.0f), 12228)) * (0.80f + 0.45f * facets(V(x, 0.5f, z), 0.13f, 12229))); return y; }
// 垫木：顺着槽走到哪儿、往前后歪多少、左右各伸出去多长、粗细、陷下去多少。隔得有远有近，倒数第三根让水泡松了，漂起来斜在槽里
struct sleeper { float s, skew, left, right, r, deep; };
static const sleeper TIE[] = {{1.75f, 0.10f, 0.52f, 0.60f, 0.062f, 0.030f}, {2.55f, -0.16f, 0.66f, 0.40f, 0.055f, 0.046f}, {4.20f, 0.22f, 0.58f, 0.52f, 0.058f, 0.040f}, {4.85f, -0.06f, 0.62f, 0.16f, 0.052f, 0.050f}, {6.02f, 1.55f, 0.30f, 0.27f, 0.066f, 0.016f}, {6.90f, -0.24f, 0.60f, 0.54f, 0.056f, 0.044f}, {8.15f, 0.08f, 0.26f, 0.58f, 0.060f, 0.034f}};
static const int TIES = sizeof(TIE) / sizeof(TIE[0]);
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z); float s; const float a = groove(x, z, &s), t = std::fabs(a), low = a > 0 ? step01(5.2f, 2.0f, a) : 0.0f;          // 槽前头那一溜放平：草一高就把槽挡在后头了
	y += far * (0.045f * gn(V(x * 0.60f, 0.5f, z * 0.46f), 12204) + 0.022f * gn(V(x * 1.7f, 0.5f, z * 1.3f), 12205)) * (1.0f - 0.7f * low) + far * 0.095f * tufts(x, z) * step01(1.5f, 2.1f, t) * (1.0f - 0.85f * low);
	y += far * (a > 0 ? 0.022f * bell(t - 1.35f, 0.30f) : (0.080f + 0.06f * gn(V(s * 1.1f, 5.5f, 0.5f), 12206)) * bell(t - 1.95f - 0.35f * gn(V(x * 1.7f, 2.5f, z * 1.7f), 12212), 0.75f) + (0.040f * facets(V(x, 0.5f, z), 0.16f, 12213) + 0.030f * gn(V(x * 4.2f, 0.5f, z * 4.2f), 12214)) * bell(t - 1.35f, 0.50f));                       // 木头蹭起来的泥埂，都堆在里头那边
	float bed = bed_(z) + 0.050f * sqr(t) + 0.010f * gn(V(s * 2.2f, a * 0.6f, 0.5f), 12207) + 0.007f * gn(V(s * 0.9f, a * 7.0f, 1.5f), 12210);          // 槽底是圆的，顺着走磨出一道一道细印
	for (int i = 0; i < TIES; i++) { const float e = s - TIE[i].s - TIE[i].skew * a * 0.40f; bed += 0.018f * bell(e + 0.13f, 0.09f) - 0.030f * bell(e - 0.12f, 0.10f); }          // 垫木后头积泥，前头冲出一个窝
	bed += fell(s, a, x, z);
	y = mix(y, std::fmin(y, bed), step01(a > 0 ? 1.20f : 1.55f, a > 0 ? 0.90f : 0.85f, t + 0.16f * gn(V(x * 2.6f, 1.5f, z * 2.6f), 12215)) * step01(1.05f, 1.7f, z));
	y += 0.150f * bell(std::hypot((x - 6.35f) / 1.15f, (z - 8.70f) / 1.10f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 12211), 0.82f) + 0.110f * bell(std::hypot((x - 2.05f) / 1.10f, (z - 3.70f) / 0.95f) + 0.22f * gn(V(x * 1.3f, 4.5f, z * 1.3f), 12211), 0.80f);
	return y;
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.70f;
static float BRIGHT(float x, float z) { float s; const float t = std::fabs(groove(x, z, &s)); return step01(1.05f, 0.80f, t) * step01(1.5f, 2.4f, z); }
static float SPARED(float x, float z) { float s; const float a = groove(x, z, &s), t = std::fabs(a); return 0.45f * mix(1.0f, 0.3f, tufts(x, z)) * (a < 0 ? step01(2.0f, 2.8f, t) : step01(0.95f, 1.3f, t)); }          // 里头那道坎雨水少冲：冲多了一道道竖沟，像一排瀑布
static mixes TILT(float x, float z) {
	float s; const float t = std::fabs(groove(x, z, &s)); mixes m{0.0f, 0.0f, 0.0f}; const float in = step01(1.1f, 0.9f, t);
	m.sod = 0.30f * step01(1.1f, 1.5f, t) - 1.0f * in - 0.25f * step01(2.0f, 1.5f, z); const float mud = step01(0.02f, 0.07f, fell(s, groove(x, z, &s), x, z)); m.bar = 0.85f * step01(0.95f, 0.70f, t) * (1.0f - 0.7f * mud); m.grit = -0.16f; m.litter = 0.10f * bell(t - 1.05f, 0.12f) - 0.03f;
	return m;
}
static void STONES(std::vector<block>& q) {
	auto by = [&](float s, float off, v3 half, float yaw, float pitch, float roll, int seed) { const v3 c = R.pos(s); const float w = R.yaw(s); drop_stone(q, c.x + off * std::sin(w), c.z - off * std::cos(w), half, yaw, pitch, roll, seed, 0.36f, 0.80f, 0.9f, 3, 0.014f); };
	by(5.40f, 0.66f, V(0.170f, 0.105f, 0.130f), 0.4f, 0.10f, 0.16f, 12220); by(5.05f, 0.80f, V(0.110f, 0.070f, 0.085f), 1.3f, 0.06f, -0.10f, 12221); by(7.55f, -0.70f, V(0.150f, 0.090f, 0.115f), -0.5f, 0.10f, 0.12f, 12222);          // 搬到边上的石头
	for (int i = 0; i < 26; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 12230), z = 1.75f + 8.1f * rnd1(i, 12231), r = 0.026f + 0.072f * std::pow(rnd1(i, 12232), 2.4f); float s; if (std::fabs(groove(x, z, &s)) < 1.25f) continue;
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 12233)), r * (0.55f + 0.3f * rnd1(i, 12234)), r), 6.28f * rnd1(i, 12235), 0.4f * (rnd1(i, 12236) - 0.5f), 0.4f * (rnd1(i, 12237) - 0.5f), 12240 + i, 0.30f + 0.25f * rnd1(i, 12238), 0.65f + 0.3f * rnd1(i, 12239), 1.0f, 1, 0.0f);
	}
}
// 垫木和落下的那根大木头。垫木半埋着，只露一道背；大木头滚到槽右边的地上，斜着躺：横在槽前头会把槽全挡住，顺着朝人又只看得见一个短短的圆头，像根桩子
static const float RINGW = 0.016f, RELIEF = 0.0055f;
static const knot KNOT[] = {{0.55f, 210.0f, 0.040f}, {1.62f, 95.0f, 0.052f}, {2.70f, 160.0f, 0.046f}, {3.35f, 300.0f, 0.036f}, {10.40f, 120.0f, 0.022f}, {30.70f, 60.0f, 0.026f}, {50.30f, 100.0f, 0.021f}, {70.55f, 80.0f, 0.025f}};
static const split SPLIT[] = {{95.0f, 0.10f, 1.60f, 0.0110f, 0.070f, 1}, {150.0f, 1.90f, 3.60f, 0.0090f, 0.060f, 2}, {60.0f, 2.40f, 3.10f, 0.0070f, 0.045f, 3}, {90.0f, 10.10f, 10.80f, 0.0060f, 0.030f, 4}, {110.0f, 30.05f, 30.70f, 0.0065f, 0.030f, 5}, {80.0f, 60.20f, 61.00f, 0.0060f, 0.030f, 6}};
#include "beams.hpp"
static v3 on_slot(float s, float off) { const v3 c = R.pos(s); const float w = R.yaw(s); return V(c.x + off * std::sin(w), level(s) + 0.052f * sqr(off / 0.40f) * step01(0.55f, 0.30f, std::fabs(off)), c.z - off * std::cos(w)); }
static beam lay(int i) {
	const sleeper& t = TIE[i]; v3 a = on_slot(t.s - t.skew * t.left, -t.left), b = on_slot(t.s + t.skew * t.right, t.right); const float y = level(t.s) + t.r - t.deep + 0.008f;
	a.y = y + 0.035f * (rnd1(i, 12290) - 0.35f); b.y = y + 0.035f * (rnd1(i, 12291) - 0.35f);
	return {a, b, t.r, t.r * 0.94f, 6.28f * rnd1(i, 12292), 12300 + i, 1.0f, -0.012f, i % 3 == 1 ? 3 : 1, i % 4 == 2 ? 3 : i % 2 ? 2 : 1, 0.05f, 0.06f, 0.52f + 0.14f * rnd1(i, 12293), 0.22f + 0.22f * rnd1(i, 12294)};
}
const beam BEAM[] = {
	{V(4.300f, -0.690f, 9.080f), V(6.930f, -0.610f, 7.560f), 0.205f, 0.196f, 0.60f, 12320, 1.0f, 0.020f, 1, 1, 0.09f, 0.26f, 0.60f, 0.16f},
	lay(0), lay(1), lay(2), lay(3), lay(4), lay(5), lay(6),
};
const int NBM = 8;
const slot SLOT[] = {{0, 1, 3.02f, 0.010f, 0.052f, 0.040f, 0.085f}, {0, 0, 3.04f, 0.000f, 0.045f, 0.040f, 0.060f}};          // 削尖那头凿的拴绳子的眼
const int NSL = 2;
static const bool SET = pose();
static float soil_near(v3 p) { return p.y - LAND(p.x, p.z, lie(p.z)); }
static float trodden(v3) { return 0.35f; }
static float extra(v3 p, int* k) { int w; const float d = beams(p, &w); *k = 20 + std::max(w, 0); return d; }
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { LEANING = 0.40f * step01(0.60f, 0.95f, n.y); return beam_paint(p, n, flow, cave, edge, k - 20); }
#include "verge_skin.hpp"
