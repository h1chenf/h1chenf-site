// 路前头的地，第十三件：石头地。底下整块是青石灰岩，土只有薄薄一层，雨把石头顺着两个方向的裂缝越泡越宽，土全漏到缝里去了；石头面露着，缝里黑，长着草。
// 谁做的：雨水，几万年。种地的人只在缝宽的地方点过几颗豆子。
// 怎么坏的：石头面上也在烂：一个一个浅窝，积着雨；往低处淌出一道一道槽。有几块底下空了，歪着。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 107;
#define VERGE_TOP -0.24f
#include "verge.hpp"
// 石头露得最多的一条：从左后头斜到右前头。中间的石头面最高，往两边一块一块矮下去，让土盖住
static const trail SPINE = {{1.55f, 0, 1.55f}, {2.00f, 0, 2.75f}, {2.80f, 0, 3.70f}, {3.25f, 0, 5.05f}, {4.35f, 0, 6.05f}, {4.65f, 0, 7.40f}, {5.45f, 0, 8.55f}, {5.70f, 0, 10.60f}};
static inline float off(float x, float z, float* s) { return SPINE.at(x, z, s); }
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 10908), v = z + 0.24f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 10908);
	const float n = gn(V(u * 1.25f, 0.5f, v * 1.00f), 10909) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.5f), 10918) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 10919);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.7f, z); float s; const float t = off(x, z, &s), in = step01(1.75f, 1.05f, std::fabs(t) + 0.30f * gn(V(x * 0.9f, 0.5f, z * 0.9f), 10910));
	y += far * (0.050f * gn(V(x * 0.55f, 0.5f, z * 0.42f), 10903) + 0.026f * gn(V(x * 1.6f, 0.5f, z * 1.2f), 10904) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 10905));
	y += far * 0.125f * tufts(x, z) * (1.0f - in);
	y -= far * 0.105f * in;                                                                                        // 石头当中的土漏下去了
	y += far * (0.230f * bell(std::hypot((x - 6.45f) / 1.15f, (z - 3.90f) / 1.10f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 10906), 0.80f) + 0.200f * bell(std::hypot((x - 1.55f) / 0.95f, (z - 8.40f) / 1.10f) + 0.22f * gn(V(x * 1.2f, 4.5f, z * 1.2f), 10906), 0.80f));
	return y;
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.56f;
#define STONE_DIM 0.38f
#define STONE_LEAN 0.24f
#define HUSH_ROCK 1
static float BRIGHT(float x, float z) { float s; const float t = off(x, z, &s) + 0.16f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 10930) + 0.05f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 10931); return step01(-0.62f, -0.44f, t) * step01(0.66f, 0.46f, t) * step01(0.3f, 1.2f, s); }
static float SPARED(float x, float z) { return mix(1.0f, 0.3f, tufts(x, z)); }
static mixes TILT(float x, float z) {
	float s; const float t = std::fabs(off(x, z, &s)); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.28f * step01(0.9f, 1.8f, t) + 0.10f * step01(1.2f, 0.4f, t) - 0.25f * step01(2.2f, 1.5f, z); m.grit = 0.08f * bell(t - 1.2f, 0.4f) - 0.14f; m.litter = 0.16f * step01(1.3f, 0.6f, t) - 0.05f;
	return m;
}
// 裂缝两组，都不直：一组顺着左上右下，长；另一组横过来，走走就断，两边错开。每条缝宽窄自己变，有的地方并死了
struct rift { float d; int id; float g; };                              // 离缝多远、缝哪一边的哪一条、两条缝当中走到几成
static rift family(float u, float v, float gap, int seed) {             // v 横着穿过这一组
	const float w = v / gap + 0.36f * gn(V(u * 0.55f, v * 0.30f, seed * 1.7f), 10940) + 0.13f * gn(V(u * 1.9f, v * 0.9f, seed * 2.3f), 10941) + 0.030f * gn(V(u * 7.0f, v * 3.0f, seed * 3.1f), 10942) + 200.0f; const int i = (int)std::floor(w); const float f = w - i;
	const auto at = [&](int k) { return 0.34f * (rnd1(k, 10943 + seed) - 0.5f); };                                  // 一条疏一条密
	const float a = at(i), b = 1.0f + at(i + 1);
	if (f < a) return {(a - f) * gap, i - 1, 1.0f}; if (f > b) return {(f - b) * gap, i + 1, 0.0f};
	return {std::fmin(f - a, b - f) * gap, i, (f - a) / (b - a)};
}
static const float TURN_A = 0.98f, TURN_B = -0.62f;                       // 两组缝的走向，不垂直
static float rock(v3 p) {
	const float x = p.x, z = p.z; float s; const float t = off(x, z, &s), side = std::fabs(t); if (side > 2.6f) return side - 2.3f;
	const float ua = x * std::cos(TURN_A) + z * std::sin(TURN_A), va = -x * std::sin(TURN_A) + z * std::cos(TURN_A), ub = x * std::cos(TURN_B) + z * std::sin(TURN_B), vb = -x * std::sin(TURN_B) + z * std::cos(TURN_B);
	const rift A = family(ua, va, 0.66f, 1); const rift B = family(ub + 0.47f * (A.id % 2), vb + 0.41f * rnd1(A.id, 10950), 0.86f, 5);          // 横缝碰到长缝就错开一截
	const int id = (A.id * 131 + B.id * 17) & 0xffff; const float r0 = rnd1(id, 10951), r1 = rnd1(id, 10952), r2 = rnd1(id, 10953);
	// 缝：上宽下窄，边让水泡圆了；一段张着、一段合着
	const float deep = -0.50f - p.y, wa = 0.050f + 0.060f * gn(V(ua * 0.75f, A.id * 1.3f, 0.5f), 10954) + 0.030f * gn(V(ua * 2.6f, A.id * 1.3f, 0.5f), 10955) + 0.030f * rnd1(A.id, 10956) - 0.09f * sat(deep), wb = 0.030f + 0.055f * gn(V(ub * 0.9f, B.id * 2.1f, A.id * 0.7f), 10957) + 0.022f * gn(V(ub * 3.0f, B.id * 2.1f, 0.5f), 10958) - 0.08f * sat(deep);
	const float slit = smin(A.d - wa, B.d - wb, 0.050f);
	// 面：每块自己的高低和歪法；整条当中高两边低；上头有窝、有槽
	const float top = -0.560f - 0.115f * sqr(side / 1.25f) + 0.070f * (r0 - 0.5f) + 0.085f * (A.g - 0.5f) * (r1 - 0.5f) + 0.080f * (B.g - 0.5f) * (r2 - 0.5f) + (r0 > 0.90f ? 0.050f : 0.0f) - 0.10f * step01(1.5f, 0.0f, z - 1.5f);
	const float pan = step01(0.22f, 0.34f, gn(V(x * 2.4f, id * 0.37f, z * 2.4f), 10960)), runnel = step01(0.17f, 0.02f, std::fabs(gn(V(x * 5.2f + 0.8f * gn(p * 2.0f, 10961), id * 0.21f, z * 1.9f), 10962))) * step01(0.16f, 0.05f, slit + 0.02f);
	const float face = p.y - top + 0.030f * pan + 0.022f * runnel + 0.016f * gn(V(x * 3.0f, p.y * 2.0f, z * 3.0f), 10963) + 0.007f * gn(p * 9.0f, 10964) + 0.013f * step01(0.4f, 1.0f, r2) * chips(p, 0.11f, 10965);
	const float brim = std::fmax(side - 1.50f - 0.42f * gn(V(x * 1.1f, 0.5f, z * 1.1f), 10966) - 0.40f * (r1 - 0.5f), std::fmax(0.95f - x, x - 7.05f) + 0.22f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 10967) - 0.20f * (r2 - 0.5f));                  // 最外头的几块，一块有一块没有；两头留一米给左右接的那块
	return smax(smax(face, -slit * 0.92f, 0.034f), brim * 0.8f, 0.05f);
}
static inline float bed_(v3 p) { return p.y + 0.05f * gn(p * 0.7f, 10970) + 0.012f * gn(p * 3.0f, 10971); }
static void STONES(std::vector<block>& q) {
	int id = 10980;
	for (int i = 0; i < 26; i++) {                                                                      // 崩下来的碎块，掉在缝口和石头边上
		const float a = 0.6f + (SPINE.end() - 1.6f) * rnd1(i, 10981), o = 2.5f * (rnd1(i, 10982) - 0.5f), w = SPINE.yaw(a), r = 0.030f + 0.075f * std::pow(rnd1(i, 10983), 1.9f); const v3 c = SPINE.pos(a); const float x = c.x - o * std::sin(w), z = c.z + o * std::cos(w); if (x < 0.5f || x > 7.5f || z < 1.8f || z > 10.0f) continue;
		drop_stone(q, x, z, V(r * (1.2f + 0.6f * rnd1(i, 10984)), r * (0.50f + 0.3f * rnd1(i, 10985)), r), 6.28f * rnd1(i, 10986), 0.5f * (rnd1(i, 10987) - 0.5f), 0.5f * (rnd1(i, 10988) - 0.5f), id++, 0.22f, 0.72f + 0.22f * rnd1(i, 10989), 1.0f, 2, 0.0f);
	}
	for (int i = 0; i < 30; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 10990), z = 1.75f + 8.1f * rnd1(i, 10991); float s; if (std::fabs(off(x, z, &s)) < 1.9f) continue;
		const float r = 0.030f + 0.085f * std::pow(rnd1(i, 10992), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 10993)), r * (0.55f + 0.3f * rnd1(i, 10994)), r), 6.28f * rnd1(i, 10995), 0.4f * (rnd1(i, 10996) - 0.5f), 0.4f * (rnd1(i, 10997) - 0.5f), id++, 0.25f + 0.25f * rnd1(i, 10998), 0.65f + 0.3f * rnd1(i, 10999), 1.0f, 1, 0.0f);
	}
}
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define ROCK_BED(p) bed_(p)
#define ROCK_LIP(p) (-0.56f - bed_(p))
#define ROUGH_PITS 0.45f
#include "verge_skin.hpp"
