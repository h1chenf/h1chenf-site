// 路前头的地，第二十一件：带拐角的田沟，拐角上一个小闸口。沟是人挖的，直直一段、折过来又直直一段；折角那儿两根矮石桩夹着，桩上凿了槽，插过闸板，如今闸板倒在沟里，一头还支着；水从折角漫出来，淌到右前头田里去了。
// 谁做的：种地的人。怎么坏的：沟帮子塌了几口，泥把沟堵了半截，水就从闸口旁边另找了一条路。
// 影子：左后头直直一道亮，到当中折一下，往左前头又直直一道；折角上一高一矮两根石桩、一块斜支着的板子；右前头散开一小片碎碎的亮。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 119;
#define VERGE_TOP -0.18f
#include "verge.hpp"
static const trail R = {{7.60f, 0, 1.55f}, {6.60f, 0, 2.45f}, {5.30f, 0, 3.62f}, {4.30f, 0, 4.52f}, {3.98f, 0, 4.84f}, {3.86f, 0, 5.20f}, {3.70f, 0, 6.30f}, {3.46f, 0, 7.90f}, {3.20f, 0, 9.60f}, {3.02f, 0, 10.80f}};          // 沟：两段直的，当中一个折角
static const trail LEAK = {{4.05f, 0, 5.00f}, {4.80f, 0, 5.75f}, {5.35f, 0, 6.75f}, {5.60f, 0, 7.80f}, {6.10f, 0, 8.90f}};          // 从闸口旁边漫出去的
struct flow { float a, t, s, w, la, ls; };
static flow flow_at(float x, float z) {
	float s, ls; const float a = R.at(x, z, &s) + 0.035f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 12901) + 0.030f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 12902), la = LEAK.at(x, z, &ls) + 0.12f * gn(V(x * 1.5f, 2.5f, z * 1.5f), 12903) + 0.05f * gn(V(x * 4.4f, 2.5f, z * 4.4f), 12904);
	const float slump = 0.22f * step01(0.10f, 0.34f, gn(V(s * 0.95f, a > 0 ? 0.5f : 4.5f, 0.5f), 12905)), w = 0.27f + 0.03f * gn(V(s * 1.3f, a > 0 ? 0.5f : 3.5f, 0.5f), 12906) + slump;          // 塌了口的地方宽出去
	return {a, std::fabs(a) / w, s, w, std::fabs(la) / (0.26f + 0.30f * step01(0.5f, 3.4f, ls)), ls};
}
static inline float level(float z) { return lie(z) - 0.080f; }
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.4f, 3.5f, z * 1.4f), 12908), v = z + 0.24f * gn(V(x * 1.4f, 6.5f, z * 1.4f), 12908);
	const float n = gn(V(u * 1.20f, 0.5f, v * 1.00f), 12909) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.6f), 12918) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 12919);
	return step01(0.03f, 0.23f, n) * (0.48f + 0.9f * sat(n));
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z); const flow q = flow_at(x, z); const float front = q.a > 0 && q.s < 5.4f ? step01(2.0f, 0.7f, q.a) : 0.0f, wet = step01(1.7f, 1.0f, q.la) * step01(0.0f, 0.5f, q.ls);
	y += far * (0.040f * gn(V(x * 0.60f, 0.5f, z * 0.46f), 12910) + 0.020f * gn(V(x * 1.7f, 0.5f, z * 1.3f), 12911)) * (1.0f - 0.7f * front) + far * 0.095f * tufts(x, z) * step01(1.6f, 2.6f, q.t) * (1.0f - 0.9f * front) * (1.0f - wet);
	// 挖沟翻上来的土堆在里头那边，一段高一段矮；靠人这边平着，不然把水挡住
	y += far * (q.a < 0 ? 0.080f + 0.05f * gn(V(q.s * 1.2f, 0.5f, 0.5f), 12912) : 0.020f) * bell(std::fabs(q.a) - q.w - 0.26f - 0.10f * gn(V(x * 2.0f, 0.5f, z * 2.0f), 12913), 0.24f) * (1.0f - wet);
	const float bed = level(z) - 0.060f + 0.018f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 12914) + 0.075f * step01(0.25f, 0.42f, gn(V(q.s * 0.75f, 0.5f, 0.5f), 12915) + 0.10f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 12916));          // 有几段淤满了
	y = mix(y, std::fmin(y, bed), step01(1.25f, 0.85f, q.t + 0.14f * gn(V(x * 3.1f, 0.5f, z * 3.1f), 12917)) * step01(1.2f, 1.8f, z));
	y = mix(y, std::fmin(y, level(z) - 0.022f + 0.030f * sqr(q.la) + 0.022f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 12920) + 0.010f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 12921)), far * wet);
	y += 0.140f * bell(std::hypot((x - 1.50f) / 1.05f, (z - 7.40f) / 1.35f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 12922), 0.82f) + 0.070f * bell(std::hypot((x - 6.90f) / 0.80f, (z - 5.40f) / 1.05f) + 0.22f * gn(V(x * 1.2f, 4.5f, z * 1.2f), 12922), 0.82f);
	return y;
}
static float WATER(float x, float z) { const flow q = flow_at(x, z); return (q.t < 1.4f || (q.la < 1.5f && q.ls > 0.1f)) && z > 1.7f ? level(z) + 0.004f : -9.0f; }
static const float STONE_LIT = 0.82f;
static float BRIGHT(float x, float z) { const flow q = flow_at(x, z); return std::fmax(step01(1.2f, 0.95f, q.t) * step01(1.6f, 2.4f, z), 0.60f * step01(1.3f, 0.9f, q.la) * step01(0.1f, 0.6f, q.ls)); }
static float SPARED(float x, float z) { const flow q = flow_at(x, z); return mix(0.6f, 0.2f, tufts(x, z)) * step01(1.4f, 2.2f, q.t) * step01(1.2f, 1.8f, q.la); }
static mixes TILT(float x, float z) {
	const flow q = flow_at(x, z); const float in = std::fmax(step01(1.3f, 1.0f, q.t), step01(1.5f, 1.0f, q.la) * step01(0.1f, 0.6f, q.ls)); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.34f * step01(1.3f, 1.8f, q.t) - 1.0f * in - 0.25f * step01(2.0f, 1.5f, z); m.grit = -0.10f; m.litter = 0.12f * in - 0.03f; m.bar = 0.5f * in;
	return m;
}
static void STONES(std::vector<block>& q) {
	// 闸口：两根石桩一高一矮，各歪各的；底下一道石坎，板子一头支在矮的那根上
	q.push_back({V(3.540f, -0.620f, 4.760f), V(0.092f, 0.225f, 0.110f), 0.52f, 0.08f, 0.17f, 12930, 0.60f, 3, 0, 0.86f, 0, 0, 0.016f, 0}); q.push_back({V(4.200f, -0.700f, 5.200f), V(0.080f, 0.165f, 0.095f), 0.70f, -0.08f, -0.16f, 12931, 0.62f, 3, 0, 0.92f, 0, 0.022f, 0.014f, 0});
	q.push_back({V(3.880f, -0.840f, 4.990f), V(0.330f, 0.060f, 0.090f), -0.60f, 0.03f, 0.03f, 12932, 0.60f, 2, 0, 0.80f, 0, 0, 0.012f, 0});
	// 沟帮子上砌过的几块：剩一段
	for (int i = 0; i < 9; i++) { const float s = 1.35f + 0.33f * i + 0.10f * rnd1(i, 12933); if (rnd1(i, 12934) < 0.18f) continue; const v3 c = R.pos(s); const float w = R.yaw(s), o = -0.33f - 0.03f * rnd1(i, 12935); q.push_back({V(c.x + o * std::sin(w), lie(c.z) - 0.040f + 0.02f * rnd1(i, 12936), c.z - o * std::cos(w)), V(0.150f + 0.03f * rnd1(i, 12937), 0.062f, 0.075f), w + 0.14f * (rnd1(i, 12938) - 0.5f), 0.14f * (rnd1(i, 12939) - 0.5f), 0.10f * (rnd1(i, 12940) - 0.5f), 12950 + i, 0.6f, 2, 0, 0.70f + 0.25f * rnd1(i, 12941), 0, 0, 0.012f, 0}); }
	for (int i = 0; i < 40; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 12960), z = 1.75f + 8.1f * rnd1(i, 12961); const flow f = flow_at(x, z); const bool out = f.la < 1.6f && f.ls > 0.2f; if (f.t < 1.3f) continue; const float r = (0.024f + 0.070f * std::pow(rnd1(i, 12962), 2.4f)) * (out ? 1.25f : 1.0f);
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 12963)), r * (0.55f + 0.3f * rnd1(i, 12964)), r), 6.28f * rnd1(i, 12965), 0.4f * (rnd1(i, 12966) - 0.5f), 0.4f * (rnd1(i, 12967) - 0.5f), 12970 + i, 0.30f + 0.25f * rnd1(i, 12968), 0.65f + 0.3f * rnd1(i, 12969), 1.0f, 2, 0.0f);
	}
}
// 倒了的闸板：三块旧板子拿横档钉在一起，歪在沟里
static const float RINGW = 0.013f, RELIEF = 0.0050f;
static const knot KNOT[] = {{0.30f, 90.0f, 0.020f}, {10.55f, 120.0f, 0.018f}, {20.20f, 80.0f, 0.022f}};
static const split SPLIT[] = {{90.0f, 0.02f, 0.40f, 0.0060f, 0.030f, 1}, {88.0f, 10.30f, 10.72f, 0.0060f, 0.030f, 2}};
#include "beams.hpp"
const beam BEAM[] = {
	{V(4.140f, -0.545f, 5.090f), V(4.560f, -0.860f, 5.560f), 0.092f, 0.018f, 0.36f, 12981, 0.0f, 0.004f, 2, 3, 0.030f, 0.050f, 0.62f, 0.30f},
	{V(4.300f, -0.590f, 4.985f), V(4.700f, -0.870f, 5.430f), 0.080f, 0.017f, 0.30f, 12982, 0.0f, 0.003f, 0, 2, 0.030f, 0.040f, 0.56f, 0.34f},
	{V(4.090f, -0.612f, 5.300f), V(4.560f, -0.655f, 5.020f), 0.034f, 0.020f, 0.20f, 12983, 0.0f, 0.000f, 0, 3, 0.020f, 0.040f, 0.70f, 0.24f},
};
const int NBM = 3;
const slot SLOT[] = {{0, 1, 0.12f, 0.020f, 0.008f, 0.008f, 0.040f}};
const int NSL = 1;
static const bool SET = pose();
static float soil_near(v3 p) { return p.y - LAND(p.x, p.z, lie(p.z)); }
static float trodden(v3) { return 0.0f; }
static float extra(v3 p, int* k) { int w; const float d = beams(p, &w); *k = 20 + std::max(w, 0); return d; }
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { LEANING = 0.30f * step01(0.60f, 0.95f, n.y); return beam_paint(p, n, flow, cave, edge, k - 20); }
#include "verge_skin.hpp"
