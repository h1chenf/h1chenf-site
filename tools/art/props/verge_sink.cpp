// 路前头的地，第十七件：小水走着走着没了。一股水从左后头过来，弯到右前头，撞上一道矮矮的石坎，从石坎底下一条横着的缝里钻进去，再也不出来；石坎前头一段干河，全是石子，下大雨才有水。
// 谁做的：水。石灰岩让它一点一点化开，底下早就通了。怎么坏的：石坎往前塌过一回，一大片石头斜着盖在缝口上，掉下来的卡着几根枯枝。
// 影子：弯弯一道亮，从左后头走到右边，忽然断在一条黑缝里；黑缝上头一道矮石坎，斜的，一层一层；前头是灰的干石子。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 115;
#define VERGE_TOP -0.14f
#include "verge.hpp"
#include "crag.hpp"
#include "strand.hpp"
static const trail R = {{0.55f, 0, 1.70f}, {1.10f, 0, 2.60f}, {2.10f, 0, 3.35f}, {3.30f, 0, 3.75f}, {4.35f, 0, 4.40f}, {4.95f, 0, 5.35f}, {5.25f, 0, 6.20f}, {5.15f, 0, 7.10f}, {4.60f, 0, 8.05f}, {4.35f, 0, 9.10f}, {4.55f, 0, 10.60f}};
static const float SINK = 7.05f;                                                          // 顺着水走多远就钻下去了
static inline float level(float s) { return -0.800f - 0.011f * s; }
struct flow { float t, s, w, side; };
static flow flow_at(float x, float z) {
	float s; const float a = R.at(x, z, &s) + 0.09f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 12001) + 0.04f * gn(V(x * 4.5f, 0.5f, z * 4.5f), 12002), w = 0.47f + 0.22f * bell(s - 6.3f, 1.1f) + 0.09f * gn(V(s * 0.9f, a > 0 ? 0.5f : 3.5f, 0.5f), 12003);
	return {std::fabs(a) / w, s, w, a / w};
}
// 石坎：三大块，层都往右前头栽；当中底下空着一条缝
static const v3 BED = V(0.20f, 0.95f, 0.24f);
static const crag ROCK[] = {
	{V(5.900f, -0.800f, 6.620f), 1.05f, BED, 0.085f, 0.055f, 71, {{0.20f, 0.95f, 0.24f, 0.400f}, {-0.90f, 0.10f, -0.42f, 0.620f}, {-0.18f, 0.10f, -0.98f, 0.300f}, {0.94f, 0.20f, 0.26f, 0.860f}, {0.16f, 0.24f, 0.96f, 0.420f}, {-0.70f, 0.60f, 0.40f, 0.560f}, {0.0f, -1.0f, 0.0f, 0.42f}}, 7, 0.060f, 0.020f},
	{V(4.450f, -0.900f, 6.900f), 0.80f, V(0.12f, 0.97f, 0.20f), 0.080f, 0.048f, 72, {{0.12f, 0.97f, 0.20f, 0.340f}, {-0.92f, 0.16f, 0.36f, 0.560f}, {0.10f, 0.08f, -0.99f, 0.240f}, {0.96f, 0.10f, -0.26f, 0.480f}, {-0.10f, 0.24f, 0.96f, 0.330f}, {0.0f, -1.0f, 0.0f, 0.36f}}, 6, 0.050f, 0.018f},
	// 塌下来斜盖着缝口的那一片
	{V(5.080f, -0.700f, 6.230f), 0.78f, V(-0.26f, 0.80f, -0.54f), 0.060f, 0.030f, 73, {{-0.26f, 0.80f, -0.54f, 0.085f}, {0.26f, -0.80f, 0.54f, 0.085f}, {-0.93f, -0.10f, 0.34f, 0.520f}, {0.95f, 0.26f, 0.10f, 0.460f}, {-0.10f, -0.55f, -0.83f, 0.330f}, {0.10f, 0.56f, 0.82f, 0.360f}, {-0.60f, 0.40f, 0.68f, 0.440f}}, 7, 0.030f, 0.014f},
};
static const int ROCKS = sizeof(ROCK) / sizeof(ROCK[0]);
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.4f, 3.5f, z * 1.4f), 12008), v = z + 0.24f * gn(V(x * 1.4f, 6.5f, z * 1.4f), 12008);
	const float n = gn(V(u * 1.20f, 0.5f, v * 1.00f), 12009) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.6f), 12018) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 12019);
	return step01(0.03f, 0.23f, n) * (0.48f + 0.9f * sat(n));
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.3f, z); const flow q = flow_at(x, z); const float dry = step01(SINK - 0.1f, SINK + 0.5f, q.s);
	y += far * (0.045f * gn(V(x * 0.60f, 0.5f, z * 0.46f), 12004) + 0.022f * gn(V(x * 1.7f, 0.5f, z * 1.3f), 12005)) + far * 0.100f * tufts(x, z) * step01(1.15f, 1.7f, q.t);
	// 水前头一溜低滩，慢慢斜上来：高了就把水挡在后头，看不见它从哪儿来
	const float in = q.side < 0 && q.s < SINK ? (-q.side - 1.0f) * q.w : 9.0f; if (in < 4.0f) y = mix(y, level(q.s) + 0.012f + 0.048f * std::pow(std::fmax(in, 0.0f), 0.9f) + 0.012f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 12013), far * step01(2.3f, 1.1f, in) * step01(SINK, SINK - 1.2f, q.s) * step01(0.5f, 1.5f, q.s));
	// 石坎后头高、前头低：干河比水面还矮一截
	y += far * 0.080f * bell(std::hypot((x - 6.45f) / 1.15f, (z - 6.75f) / 0.75f) + 0.2f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 12006), 0.85f);
	const float L = level(std::fmin(q.s, SINK)), wet = L - 0.055f + 0.020f * gn(V(x * 3.2f, 0.5f, z * 3.2f), 12007), bone = L + 0.015f - 0.018f * (q.s - SINK) + 0.030f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 12010) + 0.014f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 12011);
	y = mix(y, std::fmin(y, mix(wet, bone, dry)), step01(1.14f, 0.92f, q.t) * step01(1.45f, 2.0f, z));
	// 缝口：石坎底下掏进去的一窝，水在这儿转一圈
	y -= 0.150f * step01(1.0f, 0.45f, std::hypot((x - 5.12f) / 0.62f, (z - 5.98f) / 0.42f));
	y += 0.170f * bell(std::hypot((x - 1.55f) / 1.35f, (z - 8.75f) / 1.05f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 12012), 0.82f);
	return y;
}
static float WATER(float x, float z) { const flow q = flow_at(x, z); return ((q.t < 1.25f && q.s < SINK) || std::hypot((x - 5.12f) / 0.75f, (z - 5.95f) / 0.52f) < 1.0f) && z > 1.7f ? level(std::fmin(q.s, 6.2f)) : -9.0f; }
static const float STONE_LIT = 0.72f;
#define STONE_DIM 0.48f
#define HUSH_ROCK 1
static float BRIGHT(float x, float z) { const flow q = flow_at(x, z); return step01(1.14f, 0.94f, q.t) * mix(1.0f, 0.22f, step01(SINK - 0.5f, SINK, q.s)); }
static float SPARED(float x, float z) { const flow q = flow_at(x, z); return mix(0.7f, 0.25f, tufts(x, z)) * step01(0.95f, 1.25f, q.t); }
static mixes TILT(float x, float z) {
	const flow q = flow_at(x, z); const float in = step01(1.10f, 0.92f, q.t), dry = step01(SINK - 0.3f, SINK + 0.3f, q.s); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.32f * step01(1.1f, 1.5f, q.t) - 1.0f * in - 0.25f * step01(2.0f, 1.5f, z); m.grit = in * mix(0.55f, 0.95f, dry) + 0.18f * bell(q.t - 1.2f, 0.2f) - 0.14f; m.litter = 0.26f * bell(std::hypot(x - 5.0f, z - 5.85f) - 0.55f, 0.20f) - 0.03f;
	return m;
}
static void STONES(std::vector<block>& q) {
	for (int i = 0; i < 96; i++) {                                                        // 干河里的石子：石坎跟前大，往前头越走越小
		const float s = SINK + 0.25f + 3.9f * std::pow(rnd1(i, 12020), 0.85f), o = (rnd1(i, 12021) - 0.5f) * 1.8f; const v3 c = R.pos(s); const float w = R.yaw(s); const flow f = flow_at(c.x, c.z); const float x = c.x + o * f.w * std::sin(w), z = c.z - o * f.w * std::cos(w); if (z > 10.15f) continue;
		const float r = (0.026f + 0.100f * std::pow(rnd1(i, 12022), 2.0f)) * mix(1.15f, 0.65f, sat((s - SINK) / 3.5f)); drop_stone(q, x, z, V(r * (1.05f + 0.5f * rnd1(i, 12023)), r * (0.60f + 0.3f * rnd1(i, 12024)), r), 6.28f * rnd1(i, 12025), 0.4f * (rnd1(i, 12026) - 0.5f), 0.4f * (rnd1(i, 12027) - 0.5f), 12030 + i, 0.26f, 0.66f + 0.3f * rnd1(i, 12028), 1.0f, 4, 0.0f);
	}
	for (int i = 0; i < 26; i++) {                                                        // 水里露头的几颗
		const float s = 1.6f + 4.6f * rnd1(i, 12130), o = (rnd1(i, 12131) - 0.5f) * 1.8f; const v3 c = R.pos(s); const float w = R.yaw(s), f = flow_at(c.x, c.z).w, x = c.x + o * f * std::sin(w), z = c.z - o * f * std::cos(w), r = 0.030f + 0.075f * std::pow(rnd1(i, 12132), 2.0f);
		q.push_back({V(x, level(s) - 0.35f * r + 0.012f, z), V(r * 1.3f, r * 0.80f, r), 6.28f * rnd1(i, 12133), 0.3f * (rnd1(i, 12134) - 0.5f), 0.3f * (rnd1(i, 12135) - 0.5f), 12140 + i, 1.0f, 4, 0, 0.80f + 0.18f * rnd1(i, 12136), 0, 0, 0.008f, 0});
	}
	for (int i = 0; i < 22; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 12180), z = 1.75f + 8.1f * rnd1(i, 12181), r = 0.026f + 0.075f * std::pow(rnd1(i, 12182), 2.4f); if (flow_at(x, z).t < 1.25f) continue;
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 12183)), r * (0.55f + 0.3f * rnd1(i, 12184)), r), 6.28f * rnd1(i, 12185), 0.4f * (rnd1(i, 12186) - 0.5f), 0.4f * (rnd1(i, 12187) - 0.5f), 12190 + i, 0.30f + 0.25f * rnd1(i, 12188), 0.65f + 0.3f * rnd1(i, 12189), 1.0f, 1, 0.0f);
	}
}
// 卡在缝口的枯枝
static const v3 T1[] = {V(4.420f, -0.770f, 5.700f), V(4.760f, -0.800f, 5.880f), V(5.150f, -0.830f, 5.940f), V(5.560f, -0.800f, 5.840f), V(5.860f, -0.740f, 5.660f)};
static const v3 T2[] = {V(4.900f, -0.720f, 5.480f), V(5.020f, -0.810f, 5.760f), V(5.060f, -0.880f, 6.060f)};
static const v3 T3[] = {V(5.560f, -0.800f, 5.840f), V(5.640f, -0.700f, 5.640f), V(5.760f, -0.650f, 5.440f)};
static const strand STRAND[] = {{T1, 5, 0.040f, 0.016f, 11, 12071}, {T2, 3, 0.022f, 0.012f, 11, 12072}, {T3, 3, 0.017f, 0.007f, 11, 12073}};
static const bool STRUNG = (string_up(STRAND, 3, 0.35f), true);
static int which_(v3 p) { int w = 0; crags(p, ROCK, ROCKS, &w); return w; }
static float extra(v3 p, int* k) { const float d = crags(p, ROCK, ROCKS); const on_cord o = cords(p); *k = o.d < d ? 11 : 4; return std::fmin(o.d, d); }
static float extra_skin(v3 p, float d, int) { const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { const on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
static inline float bed_(v3 p) { const crag& c = ROCK[which_(p)]; return dot(p - c.at, norm(c.bed)) + 0.012f * gn(p * 1.7f, 12080); }
#define ROCK_BED(p) bed_(p)
#define ROCK_LIP(p) (-0.40f - (p).y)
#define ROUGH_PITS 0.40f
#include "verge_skin.hpp"
