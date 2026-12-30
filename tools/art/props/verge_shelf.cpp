// 路前头的地，第五件：地里露出来的石层。山石一层一层斜着从左后头出来，往右下扎进泥里；最高那一层断得整整齐齐，脊上让雨洗得发白，当中断开一截，断下来的翻在坎底下。
// 谁做的：天生的。路修到这儿往后让了半步，就是为了躲它。
// 怎么坏的：雨水顺着层缝往里灌，冬天一冻一化，一块一块往下掉；层和层当中的软泥先没了，掏出一道道黑槽。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 25;
#define VERGE_TOP -0.24f
#include "verge.hpp"
// 顺着石层走是 u（往右下），横着穿过石层往镜头这边是 v
static const float TURN = 1.00f;                                          // 镜头平着看，前后压扁四倍，斜得不够陡就成了横的
static inline float along(float x, float z) { return (x - 4.0f) * std::cos(TURN) + (z - 5.1f) * std::sin(TURN); }
static inline float over(float x, float z) { return -(x - 4.0f) * std::sin(TURN) + (z - 5.1f) * std::cos(TURN); }
static inline float tufts(float x, float z) {
	const float u = x + 0.25f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 3008), v = z + 0.25f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 3008);
	const float n = gn(V(u * 1.15f, 0.5f, v * 0.95f), 3009) + 0.45f * gn(V(u * 2.8f, 0.5f, v * 2.5f), 3018) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 3019);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.8f, z), v = over(x, z), u = along(x, z);
	y += far * (0.050f * gn(V(x * 0.58f, 0.5f, z * 0.45f), 3003) + 0.028f * gn(V(x * 1.6f, 0.5f, z * 1.2f), 3004) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 3005));
	y += far * 0.130f * tufts(x, z) * std::fmax(step01(-1.0f, -1.7f, v), step01(1.7f, 2.4f, v));
	y += 0.060f * bell(v + 1.1f, 0.6f) * far;                                                             // 石头后头淤起来的土
	y += 0.075f * bell(std::hypot((u - 3.95f) / 0.95f, (v + 0.10f) / 1.25f) + 0.25f * gn(V(x * 1.4f, 7.5f, z * 1.4f), 3007), 0.85f);                 // 右头让泥漫上来盖住了
	y -= 0.055f * bell(v - 1.55f, 0.42f) * step01(-3.2f, -2.0f, u) * step01(3.4f, 2.4f, u);                 // 坎底下常年滴水，砸出一溜洼
	y += 0.250f * bell(std::hypot((x - 1.35f) / 1.35f, (z - 9.35f) / 0.90f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 3006), 0.80f) + 0.150f * bell(std::hypot((x - 6.4f) / 1.0f, (z - 3.6f) / 0.9f) + 0.2f * gn(V(x * 1.3f, 4.5f, z * 1.3f), 3006), 0.80f);
	return y;
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.62f;                                    // 石头面朝着天，又大又平，压到四格上下，不跟人抢
#define STONE_DIM 0.40f
#define STONE_LEAN 0.20f
#define HUSH_ROCK 1
static float BRIGHT(float x, float z) { const float v = over(x, z) + 0.05f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 3030), u = along(x, z); return step01(-0.62f, -0.44f, v) * step01(0.16f, 0.02f, v) * step01(-4.1f, -3.5f, u) * step01(4.4f, 3.7f, u); }
static float SPARED(float x, float z) { return mix(1.0f, 0.3f, tufts(x, z)); }
static mixes TILT(float x, float z) {
	const float v = over(x, z); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.30f * std::fmax(step01(-0.9f, -1.5f, v), step01(1.8f, 2.4f, v)) - 0.30f * step01(2.4f, 1.6f, z);
	m.grit = 0.42f * bell(v - 1.35f, 0.42f) + 0.12f * bell(v + 0.8f, 0.3f) - 0.12f;
	m.litter = 0.24f * bell(v - 1.70f, 0.30f) - 0.05f;
	return m;
}
// 石层：每层往右后头倒一点点（lie 是层面的高低），前脸顺着竖节理一段一段错开。四层，一层比一层往镜头这边矮
static inline float ply(v3 p) { return p.y - 0.115f * over(p.x, p.z) + 0.040f * along(p.x, p.z) + 0.018f * gn(p * 1.2f, 3010) + 0.006f * gn(p * 5.0f, 3011); }
struct shelf { float top, thick, out, back, u0, u1; int seed; };
static const shelf SHELF[] = {
	{-0.430f, 0.110f, 0.06f, 0.98f, -3.55f, 3.70f, 1}, {-0.572f, 0.094f, 0.44f, 1.30f, -3.75f, 4.10f, 2}, {-0.694f, 0.110f, 0.76f, 1.55f, -3.10f, 3.60f, 3}, {-0.840f, 0.140f, 1.14f, 1.85f, -3.30f, 2.70f, 4}};
static float face(float u, float y, const shelf& s) {                                                   // 这一层的前脸到哪儿
	const float w = 0.62f + 0.20f * rnd1(s.seed, 3020), q = u / w + s.seed * 0.41f + 0.10f * gn(V(u * 0.7f, y * 6.0f, s.seed * 1.7f), 3021); const int i = (int)std::floor(q); const float g = q - i;
	const float a = rnd1(i * 7 + s.seed * 31 + 400, 3022) - 0.5f, b = rnd1((i + 1) * 7 + s.seed * 31 + 400, 3022) - 0.5f;
	return s.out + 0.34f * mix(a, b, step01(0.955f, 0.990f, g)) + 0.07f * (g - 0.5f) * (rnd1(i + s.seed * 13 + 400, 3023) - 0.5f);
}
static float rock(v3 p) {
	const float u = along(p.x, p.z), v = over(p.x, p.z); if (v > 2.0f || v < -1.9f) return std::fmax(v - 1.7f, -v - 1.6f);
	const float l = ply(p), wu = u + 0.05f * gn(p * 2.3f, 3032), wv = v + 0.045f * gn(p * 2.1f, 3033), chip = 0.040f * facets(p * V(1.0f, 1.6f, 1.0f), 0.24f, 3035) + 0.012f * facets(p, 0.080f, 3036);
	float d = 9.0f;
	for (const shelf& s : SHELF) {
		// 竖节理把一层切成一块一块：块和块当中一道缝，高低、歪的方向都差一点
		const float jw = 0.74f + 0.22f * rnd1(s.seed, 3046), jq = (u + 0.22f * v + 0.05f * gn(V(v * 2.2f, s.seed * 1.3f, 0.5f), 3047)) / jw + s.seed * 0.37f + 50.0f; const int ji = (int)std::floor(jq); const float jg = jq - ji, jd = std::fmin(jg, 1.0f - jg) * jw; const int jn = jg < 0.5f ? ji : ji + 1;
		const float lift = 0.050f * (rnd1(ji + s.seed * 57, 3048) - 0.5f) + 0.055f * (jg - 0.5f) * (rnd1(ji + s.seed * 57, 3049) - 0.4f) + 0.030f * v * (rnd1(ji + s.seed * 57, 3050) - 0.5f), slit = rnd1(jn + s.seed * 57, 3051) < 0.72f ? 0.008f + 0.034f * sqr(rnd1(jn + s.seed * 57, 3052)) * (1.0f + 1.5f * gn(V(v * 2.6f, jn * 1.7f, 0.5f), 3053)) : -0.02f;
		const float gone = s.seed == 1 ? 0.95f * step01(0.52f, 0.60f, u + 0.10f * gn(V(v * 3.0f, 0.5f, 0.5f), 3037)) * step01(1.34f, 1.26f, u + 0.10f * gn(V(v * 3.0f, 0.5f, 0.5f), 3038)) : 0.0f;               // 最高那层当中断掉的一截
		const float fr = wv - face(wu, p.y, s) + gone + chip, bk = -wv - s.back + 0.20f * gn(V(u * 1.3f, 0.5f, s.seed * 2.1f), 3039) + 0.5f * chip, e = std::fmax(s.u0 - wu + 0.25f * gn(V(v * 1.7f, 0.5f, s.seed * 1.1f), 3040), wu - s.u1 + 0.25f * gn(V(v * 1.7f, 0.5f, s.seed * 3.1f), 3041)) + chip;
		// 顶上：雨水顺着坡淌出来的浅槽，几个积水的小坑
		const float runnel = s.seed == 1 ? 0.020f * step01(0.13f, 0.03f, std::fabs(gn(V(u * 2.3f, 0.5f, v * 0.45f), 3054))) * step01(-0.9f, -0.2f, v) + 0.024f * step01(0.30f, 0.46f, gn(V(u * 1.9f, 0.5f, v * 1.9f), 3055)) : 0.0f;
		const float lay = l + 0.05f * step01(0.0f, 1.0f, -u - 2.6f) + 0.42f * sqr(sat((u - 2.1f) / 1.9f));              // 两头整层往下弯，扎进泥里
		const float y = std::fmax(lay - s.top - lift + runnel + 0.012f * gn(p * V(4.0f, 0, 4.0f), 3042), s.top - s.thick - lay + 0.014f * gn(p * V(5.0f, 0, 5.0f), 3043));
		d = std::fmin(d, smax(smax(smax(fr * 0.9f, std::fmax(bk, e), 0.03f), y, 0.016f + 0.018f * sat(gn(p * 3.0f, 3044))), (slit - jd) * 0.9f, 0.018f));
	}
	d = std::fmin(d, smax(std::fmax((wv - 0.10f - 0.16f * step01(-0.55f, -0.80f, p.y) + chip) * 0.9f, std::fmax(-wv - 1.2f, std::fabs(wu) - 3.3f + 0.2f * gn(V(v * 1.7f, 0.5f, 0.5f), 3045))), l + 0.52f + 0.60f * sqr(sat((u - 1.9f) / 1.7f)) + 0.5f * sqr(sat((-u - 2.3f) / 0.9f)), 0.03f));                    // 层当中的软石头，凹在里头
	return d;
}
static void STONES(std::vector<block>& q) {
	// 断下来的那一截：翻在坎底下，还看得出是从哪儿掉的
	q.push_back({V(3.05f, set_on(3.05f, 6.55f) + 0.085f, 6.55f), V(0.360f, 0.052f, 0.250f), -TURN + 0.42f, 0.16f, -0.24f, 3101, 0.55f, 2, 0, 0.98f, 0, 0, 0.016f, 0.0f});
	q.push_back({V(2.55f, set_on(2.55f, 5.85f) + 0.050f, 5.85f), V(0.210f, 0.050f, 0.160f), -TURN - 0.60f, 0.05f, 0.30f, 3102, 0.60f, 2, 0, 0.92f, 0, 0, 0.014f, 0.0f});
	q.push_back({V(3.40f, set_on(3.40f, 7.35f) + 0.040f, 7.35f), V(0.170f, 0.045f, 0.120f), 0.9f, -0.10f, 0.16f, 3103, 0.65f, 3, 0, 0.88f, 0, 0, 0.012f, 0.0f});
	// 坎底下一溜碎的
	for (int i = 0; i < 30; i++) {
		const float u = -3.3f + 6.4f * rnd1(i, 3110), v = 1.18f + 0.62f * std::pow(rnd1(i, 3111), 1.4f), x = 4.0f + u * std::cos(TURN) - v * std::sin(TURN), z = 5.1f + u * std::sin(TURN) + v * std::cos(TURN), r = 0.035f + 0.080f * std::pow(rnd1(i, 3112), 1.7f);
		if (x < 0.5f || x > 7.5f || z < 1.5f || z > 10.0f) continue;
		drop_stone(q, x, z, V(r * (1.2f + 0.7f * rnd1(i, 3113)), r * (0.45f + 0.3f * rnd1(i, 3114)), r), 6.28f * rnd1(i, 3115), 0.5f * (rnd1(i, 3116) - 0.5f), 0.6f * (rnd1(i, 3117) - 0.5f), 3120 + i, 0.24f, 0.70f + 0.25f * rnd1(i, 3118), 0.9f, 2, 0.012f);
	}
	for (int i = 0; i < 36; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 3150), z = 1.75f + 8.1f * rnd1(i, 3151), v = over(x, z); if (v > -1.5f && v < 1.9f) continue;
		const float r = 0.030f + 0.085f * std::pow(rnd1(i, 3152), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 3153)), r * (0.55f + 0.3f * rnd1(i, 3154)), r), 6.28f * rnd1(i, 3155), 0.4f * (rnd1(i, 3156) - 0.5f), 0.4f * (rnd1(i, 3157) - 0.5f), 3160 + i, 0.25f + 0.25f * rnd1(i, 3158), 0.65f + 0.3f * rnd1(i, 3159), 1.0f, 1, 0.0f);
	}
}
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define ROCK_BED(p) ply(p)
#define ROCK_LIP(p) (-0.40f - ply(p))
#define ROUGH_PITS 0.30f
#include "verge_skin.hpp"
