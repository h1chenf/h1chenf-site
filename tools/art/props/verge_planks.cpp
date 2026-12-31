// 路前头的地，第二十七件：烂泥地上垫的跳板。一块接一块，从右后头斜着垫到左前头，长短宽窄都不一样，底下横着垫了短木头；有一块从当中踩断了，两头翘着，有一块一头陷进泥里，水漫上来了。
// 谁做的：天天打这儿过的人，家里拆下来的旧板子，一人扔一块。怎么坏的：泥越踩越烂，板子一块一块往下沉。
// 影子：一条断断续续的亮带子斜着过去，一节高一节低；两边是黑泥，汪着几小片水。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 130;
#define VERGE_TOP -0.24f
#include "verge.hpp"
#include "verge_bits.hpp"
static const trail R = {{6.95f, 0, 1.85f}, {5.95f, 0, 3.15f}, {4.85f, 0, 4.55f}, {3.65f, 0, 6.00f}, {2.55f, 0, 7.50f}, {1.65f, 0, 9.20f}, {1.20f, 0, 10.70f}};
static inline float bog(float x, float z, float* s = nullptr) { float q; const float a = R.at(x, z, &q); if (s) *s = q; return step01(1.75f, 0.85f, std::fabs(a) + 0.30f * gn(V(x * 1.1f, 0.5f, z * 1.1f), 13501) + 0.12f * gn(V(x * 3.4f, 0.5f, z * 3.4f), 13502)); }
static inline float mire(float z) { return lie(z) - 0.045f; }
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z), b = bog(x, z);
	y += far * (swell(x, z, 13503) * (1.0f - 0.7f * b) + 0.095f * tuft(x, z, 13510) * (1.0f - b));
	// 烂泥：踩得坑坑洼洼，几处汪着水
	cell c = worley(V(x * 2.9f + 0.7f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 13504), 0.5f, z * 2.6f + 0.7f * gn(V(x * 1.6f, 4.5f, z * 1.6f), 13504)), 13505); const float big = 0.20f + 0.26f * rnd(c.id), pit = step01(big + 0.14f, big - 0.08f, c.f1 + 0.10f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 13509)) * (rnd(mixh(c.id + 5)) < 0.40f ? 1.0f : 0.0f) * step01(-0.10f, 0.20f, gn(V(x * 0.9f, 2.5f, z * 0.8f), 13511)), pool = step01(0.05f, 0.34f, gn(V(x * 0.95f, 0.5f, z * 0.85f), 13506) + 0.3f * gn(V(x * 2.6f, 0.5f, z * 2.3f), 13507));
	y = mix(y, mire(z) - 0.052f * pit - 0.060f * pool + 0.018f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 13508) + 0.030f * gn(V(x * 2.4f, 0.5f, z * 2.1f), 13512), far * b);
	y += far * (0.130f * mound(x, z, 6.75f, 6.70f, 0.95f, 1.5f, 13520) + 0.100f * mound(x, z, 1.15f, 3.90f, 0.85f, 1.2f, 13521));
	return y;
}
static float WATER(float x, float z) { return bog(x, z) > 0.55f && z > 2.0f ? mire(z) - 0.034f : -9.0f; }
static const float STONE_LIT = 0.72f;
static float BRIGHT(float x, float z) { return 0.85f * bog(x, z) * step01(1.7f, 2.4f, z); }
static float SPARED(float x, float z) { return mix(0.6f, 0.2f, tuft(x, z, 13510)) * (1.0f - bog(x, z)); }
static mixes TILT(float x, float z) {
	const float b = bog(x, z); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.34f * (1.0f - b) - 0.8f * b - 0.25f * step01(2.0f, 1.5f, z); m.grit = -0.22f * b - 0.06f; m.litter = 0.08f * b - 0.03f; m.bar = 0.25f * b;
	return m;
}
static void STONES(std::vector<block>& q) {
	static const float S[][4] = {{1.20f, 0.42f, 0.105f, 0.4f}, {4.10f, -0.46f, 0.120f, 1.3f}, {6.20f, 0.40f, 0.090f, 2.1f}};          // 塞在板子边上的石头
	int id = 13530; for (const auto& k : S) { const v3 c = R.pos(k[0]); const float w = R.yaw(k[0]); drop_stone(q, c.x + k[1] * std::sin(w), c.z - k[1] * std::cos(w), V(k[2] * 1.4f, k[2] * 0.7f, k[2]), k[3], 0.1f, 0.12f, id++, 0.36f, 0.80f, 0.9f, 3, 0.014f); }
	scatter(q, 34, 13540, [](float x, float z) { return bog(x, z) > 0.4f ? 0.55f : 1.0f; });
}
static const float RINGW = 0.013f, RELIEF = 0.0048f;
static const knot KNOT[] = {{0.62f, 92.0f, 0.020f}, {1.30f, 84.0f, 0.016f}, {10.50f, 90.0f, 0.022f}, {21.10f, 96.0f, 0.018f}, {30.40f, 88.0f, 0.020f}, {40.95f, 94.0f, 0.017f}, {50.60f, 86.0f, 0.021f}, {61.20f, 92.0f, 0.018f}, {70.35f, 90.0f, 0.016f}, {80.80f, 88.0f, 0.020f}};
static const split SPLIT[] = {{90.0f, 0.02f, 0.60f, 0.0060f, 0.030f, 1}, {93.0f, 11.10f, 11.75f, 0.0060f, 0.030f, 2}, {88.0f, 20.05f, 20.70f, 0.0060f, 0.030f, 3}, {91.0f, 40.10f, 40.85f, 0.0065f, 0.030f, 4}, {89.0f, 51.05f, 51.85f, 0.0060f, 0.030f, 5}, {92.0f, 70.05f, 70.70f, 0.0060f, 0.030f, 6}};
#include "beams.hpp"
// 板子：顺着线从 s0 铺到 s1，横着偏 o；两头各离泥多高
static beam plank(float s0, float s1, float o, float skew, float u0, float u1, float ha, float hb, float roll, int e0, int e1, float tone, float rot, int seed) {
	const v3 a = R.pos(s0), b = R.pos(s1); const float w = std::atan2(b.z - a.z, b.x - a.x);
	return {V(a.x + (o - skew) * std::sin(w), mire(a.z) + u0, a.z - (o - skew) * std::cos(w)), V(b.x + (o + skew) * std::sin(w), mire(b.z) + u1, b.z - (o + skew) * std::cos(w)), ha, hb, roll, seed, 0.12f, 0.012f, e0, e1, e0 == 3 ? 0.09f : 0.030f, e1 == 3 ? 0.10f : 0.034f, tone, rot};
}
static beam chock(float s, float l, float r, float up, int seed) {                              // 底下横着垫的短木头
	const v3 c = R.pos(s); const float w = R.yaw(s) + 0.22f * (rnd1(seed, 13550) - 0.5f);
	return {V(c.x - l * std::sin(w), mire(c.z) + up, c.z + l * std::cos(w)), V(c.x + r * std::sin(w), mire(c.z) + up + 0.012f, c.z - r * std::cos(w)), 0.052f + 0.014f * rnd1(seed, 13551), 0.048f + 0.012f * rnd1(seed, 13552), 6.28f * rnd1(seed, 13553), seed, 1.0f, 0.0f, seed % 3 == 1 ? 3 : 1, seed % 2 ? 2 : 1, 0.040f, 0.040f, 0.60f + 0.14f * rnd1(seed, 13554), 0.26f};
}
const beam BEAM[] = {
	plank(0.10f, 1.98f, 0.02f, 0.03f, 0.052f, 0.070f, 0.150f, 0.024f, 0.03f, 0, 1, 0.92f, 0.12f, 13561),
	plank(1.78f, 3.62f, -0.10f, -0.05f, 0.112f, 0.050f, 0.132f, 0.022f, -0.05f, 2, 0, 0.84f, 0.20f, 13562),
	plank(2.02f, 3.30f, 0.21f, 0.02f, 0.044f, 0.050f, 0.110f, 0.021f, 0.06f, 0, 2, 0.98f, 0.14f, 13563),
	plank(3.55f, 4.42f, 0.03f, 0.02f, 0.098f, -0.034f, 0.158f, 0.025f, 0.02f, 1, 3, 0.90f, 0.14f, 13564),          // 踩断了的：前半截
	plank(4.52f, 5.38f, 0.00f, -0.03f, -0.030f, 0.108f, 0.156f, 0.025f, -0.03f, 3, 0, 0.90f, 0.14f, 13565),          // 后半截
	plank(5.20f, 7.12f, -0.05f, 0.06f, 0.156f, 0.052f, 0.140f, 0.023f, 0.04f, 0, 2, 0.86f, 0.18f, 13566),
	plank(6.96f, 8.50f, 0.06f, -0.04f, 0.100f, -0.058f, 0.146f, 0.024f, -0.10f, 1, 0, 0.94f, 0.16f, 13567),          // 一头陷下去了
	plank(5.60f, 6.72f, 0.27f, 0.05f, 0.038f, 0.034f, 0.096f, 0.020f, 0.08f, 3, 1, 1.00f, 0.12f, 13568),
	plank(0.36f, 1.34f, -0.29f, 0.04f, 0.026f, 0.020f, 0.100f, 0.020f, -0.12f, 2, 3, 0.80f, 0.24f, 13569),
	chock(0.42f, 0.34f, 0.36f, 0.000f, 13571), chock(1.86f, 0.40f, 0.44f, 0.018f, 13572), chock(3.44f, 0.42f, 0.36f, 0.002f, 13573), chock(3.72f, 0.26f, 0.34f, 0.026f, 13574), chock(5.26f, 0.38f, 0.42f, 0.030f, 13575), chock(7.02f, 0.40f, 0.34f, 0.004f, 13576),
};
const int NBM = sizeof(BEAM) / sizeof(BEAM[0]);
const slot SLOT[] = {{0, 1, 0.08f, 0.060f, 0.008f, 0.008f, 0.060f}, {0, 1, 1.74f, -0.050f, 0.008f, 0.008f, 0.060f}, {5, 1, 0.12f, 0.050f, 0.050f, 0.034f, 0.060f}, {6, 1, 1.40f, -0.040f, 0.008f, 0.008f, 0.060f}, {1, 1, 1.66f, 0.030f, 0.008f, 0.008f, 0.060f}};          // 钉眼；有一块身上还留着原先的卯眼
const int NSL = sizeof(SLOT) / sizeof(SLOT[0]);
static const bool SET = pose();
static float soil_near(v3 p) { return p.y - LAND(p.x, p.z, lie(p.z)); }
static float trodden(v3 p) { return 0.8f * bell(R.at(p.x, p.z), 0.14f); }
static float extra(v3 p, int* k) { int w; const float d = beams(p, &w); *k = 20 + std::max(w, 0); return d; }
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { LEANING = 0.22f * step01(0.60f, 0.95f, n.y); return beam_paint(p, n, flow, cave, edge, k - 20); }
#include "verge_skin.hpp"
