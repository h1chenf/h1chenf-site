// 路前头的地，第二十二件：开了一半的大石头。地里露出来的一大块石头，石匠顺着凿了一溜楔子眼，劈下来半边，那半边往前头歪出去，又断成了两截，中间一条直直的黑缝，汪着水；石头面上后头又凿了一溜眼，没来得及劈。跟前几块毛坯，一块劈歪了扔在那儿；一地碎石片。
// 谁做的：修这条路的石匠，路上的石板就是从这儿开的。怎么坏的：路修到半截停了，人走了，坑里积了水，毛坯让草漫上来。
// 影子：低低一大块平顶的石头，斜着一条直缝把它劈成两半，缝里黑；前头三四块四方不齐的毛坯。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 120;
#define VERGE_TOP -0.22f
#include "verge.hpp"
#include "crag.hpp"
static const v3 BED = V(0.200f, 0.974f, -0.105f);          // 整块往右前头扎进地里；平着搁，四面都直，远看是个掀了盖的石头箱子
// 劈开的那一面朝左前头；两半当中的缝左头窄、右头宽，两个顶各朝各的歪
static const float FX = -0.36f, FZ = 0.93f;
static const crag ROCK[] = {
	{V(5.050f, -0.840f, 5.350f), 1.75f, BED, 0.120f, 0.040f, 91, {{0.200f, 0.974f, -0.105f, 0.205f}, {FX, 0.02f, FZ, 0.440f}, {0.94f, 0.16f, 0.30f, 1.380f}, {-0.96f, 0.14f, -0.22f, 1.060f}, {0.20f, 0.12f, -0.97f, 0.820f}, {0.66f, 0.62f, -0.42f, 1.060f}, {-0.70f, 0.60f, -0.40f, 0.900f}, {0.0f, -1.0f, 0.0f, 0.42f}}, 8, 0.055f, 0.022f},
	{V(4.900f, -1.040f, 6.240f), 1.05f, V(-0.06f, 0.95f, 0.30f), 0.120f, 0.036f, 92, {{-0.06f, 0.95f, 0.30f, 0.290f}, {0.50f, -0.10f, -0.86f, 0.250f}, {-0.30f, 0.16f, 0.94f, 0.330f}, {0.88f, 0.12f, 0.46f, 0.600f}, {-0.92f, 0.10f, 0.36f, 0.470f}, {0.62f, 0.56f, 0.55f, 0.500f}, {0.0f, -1.0f, 0.0f, 0.40f}}, 7, 0.060f, 0.024f},
	{V(3.780f, -1.030f, 6.260f), 0.95f, V(-0.44f, 0.85f, 0.28f), 0.115f, 0.040f, 93, {{-0.44f, 0.85f, 0.28f, 0.250f}, {0.44f, -0.10f, -0.89f, 0.250f}, {-0.16f, 0.18f, 0.97f, 0.300f}, {0.93f, 0.05f, -0.36f, 0.420f}, {-0.78f, 0.16f, 0.60f, 0.440f}, {-0.86f, 0.30f, -0.42f, 0.500f}, {0.30f, 0.62f, 0.72f, 0.330f}, {0.0f, -1.0f, 0.0f, 0.40f}}, 8, 0.055f, 0.022f},          // 往外歪的时候又断成两截，左头这截栽进坑里了；整整齐齐一长条像口棺材
	{V(4.560f, -0.600f, 5.020f), 0.95f, BED, 0.075f, 0.030f, 94, {{0.200f, 0.974f, -0.105f, 0.085f}, {-0.16f, 0.10f, 0.98f, 0.240f}, {0.80f, 0.14f, 0.58f, 0.480f}, {-0.94f, 0.12f, 0.30f, 0.460f}, {0.16f, 0.10f, -0.98f, 0.420f}, {0.93f, 0.20f, -0.30f, 0.520f}, {0.0f, -1.0f, 0.0f, 0.20f}}, 7, 0.050f, 0.020f},          // 面上还贴着一层没揭走的
};
static const int ROCKS = sizeof(ROCK) / sizeof(ROCK[0]);
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.4f, 3.5f, z * 1.4f), 13008), v = z + 0.24f * gn(V(x * 1.4f, 6.5f, z * 1.4f), 13008);
	const float n = gn(V(u * 1.20f, 0.5f, v * 1.00f), 13009) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.6f), 13018) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 13019);
	return step01(0.03f, 0.23f, n) * (0.48f + 0.9f * sat(n));
}
static float pit(float x, float z) { return 1.0f - std::hypot((x - 2.95f) / 1.25f, (z - 6.35f) / 1.30f) + 0.20f * gn(V(x * 0.8f, 0.5f, z * 0.8f), 13001) + 0.09f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 13002); }          // 起走石头留下的坑，积着水
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z), g = pit(x, z), near_ = step01(0.75f, 0.20f, std::fabs(crags(V(x, -0.66f, z), ROCK, ROCKS)));
	y += far * (0.045f * gn(V(x * 0.60f, 0.5f, z * 0.46f), 13003) + 0.022f * gn(V(x * 1.7f, 0.5f, z * 1.3f), 13004)) + far * 0.095f * tufts(x, z) * (1.0f - near_) * step01(0.0f, -0.35f, g);
	y += far * 0.055f * near_ * step01(6.0f, 4.5f, z);                                     // 石头后头让泥埋上来一点
	y = mix(y, std::fmin(y, -0.862f - 0.16f * std::fmax(g, 0.0f) - 0.10f * std::fmin(g, 0.0f) + 0.030f * facets(V(x, 0.5f, z), 0.20f, 13005) + 0.016f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 13006)), far * step01(-0.65f, -0.10f, g));
	y += 0.140f * bell(std::hypot((x - 6.75f) / 0.95f, (z - 8.30f) / 1.25f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 13007), 0.82f) + 0.120f * bell(std::hypot((x - 1.30f) / 0.95f, (z - 3.60f) / 1.15f) + 0.22f * gn(V(x * 1.2f, 4.5f, z * 1.2f), 13007), 0.82f);
	return y;
}
static float WATER(float x, float z) { return pit(x, z) > -0.35f ? -0.868f : -9.0f; }
static const float STONE_LIT = 0.80f;
#define STONE_DIM 0.56f
#define HUSH_ROCK 1
static float BRIGHT(float x, float z) { return std::fmax(step01(-0.10f, 0.05f, pit(x, z)), 0.75f * bell((x - 4.6f) * FX + (z - 6.0f) * FZ, 0.36f) * step01(2.6f, 3.4f, x) * step01(6.9f, 6.0f, x)); }
static float SPARED(float x, float z) { return mix(0.7f, 0.25f, tufts(x, z)) * step01(0.0f, -0.3f, pit(x, z)); }
static mixes TILT(float x, float z) {
	const float g = pit(x, z), chip = bell(std::hypot((x - 4.6f) / 1.9f, (z - 7.3f) / 0.9f), 0.9f); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.32f - 0.9f * step01(-0.35f, -0.05f, g) - 0.6f * chip - 0.25f * step01(2.0f, 1.5f, z); m.grit = 0.65f * chip - 0.13f; m.litter = -0.03f;
	return m;
}
static void STONES(std::vector<block>& q) {
	// 毛坯：四方不齐，棱上还留着半个楔子眼；一块劈歪了，断成一大一小
	auto put = [&](float x, float z, float up, v3 half, float yaw, float pitch, float roll, int seed, int broken, int snap, float tone) { q.push_back({V(x, LAND(x, z, lie(z)) + half.y * up, z), half, yaw, pitch, roll, seed, 0.62f, broken, 0, tone, 0, snap, 0.018f, 0}); };
	put(6.150f, 7.150f, 0.60f, V(0.300f, 0.135f, 0.185f), 0.55f, 0.05f, 0.07f, 13021, 2, 0, 0.88f); put(6.620f, 6.500f, 0.55f, V(0.215f, 0.150f, 0.190f), -0.35f, -0.04f, 0.10f, 13022, 2, 0, 0.80f);
	put(3.620f, 8.250f, 0.50f, V(0.250f, 0.105f, 0.200f), 1.05f, 0.08f, -0.12f, 13023, 3, 0, 0.92f); put(4.080f, 8.500f, 0.45f, V(0.150f, 0.100f, 0.170f), 0.80f, 0.16f, 0.22f, 13024, 4, 0, 0.94f); put(5.350f, 8.050f, 0.55f, V(0.190f, 0.090f, 0.140f), -0.70f, 0.06f, -0.10f, 13025, 2, 0, 0.84f);
	for (int i = 0; i < 150; i++) {                                                       // 碎石片：扁的、利的，堆在劈口前头，越往外越稀
		const float a = 6.28f * rnd1(i, 13030), d = std::pow(rnd1(i, 13031), 0.7f), x = 4.65f + 2.1f * d * std::cos(a), z = 7.25f + 1.15f * d * std::sin(a); if (x < 0.4f || x > 7.6f || crags(V(x, -0.80f, z), ROCK, ROCKS) < 0.03f || pit(x, z) > 0.1f) continue;
		const float r = 0.026f + 0.085f * std::pow(rnd1(i, 13032), 2.6f); drop_stone(q, x, z, V(r * (1.1f + 0.8f * rnd1(i, 13033)), r * (0.28f + 0.35f * rnd1(i, 13034)), r), 6.28f * rnd1(i, 13035), 0.6f * (rnd1(i, 13036) - 0.5f), 0.6f * (rnd1(i, 13037) - 0.5f), 13050 + i, 0.20f, 0.78f + 0.24f * rnd1(i, 13038), 0.80f, 3, 0.0f);
	}
	for (int i = 0; i < 26; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 13210), z = 1.75f + 8.1f * rnd1(i, 13211), r = 0.026f + 0.070f * std::pow(rnd1(i, 13212), 2.4f); if (pit(x, z) > -0.1f || crags(V(x, -0.75f, z), ROCK, ROCKS) < 0.05f) continue;
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 13213)), r * (0.55f + 0.3f * rnd1(i, 13214)), r), 6.28f * rnd1(i, 13215), 0.4f * (rnd1(i, 13216) - 0.5f), 0.4f * (rnd1(i, 13217) - 0.5f), 13220 + i, 0.30f + 0.25f * rnd1(i, 13218), 0.65f + 0.3f * rnd1(i, 13219), 1.0f, 1, 0.0f);
	}
}
// 楔子眼：劈开的那条棱上一溜半个的；石头面上后头还有一溜没劈的。隔得不匀，漏了几个
static float wedges(v3 p, const crag& c, float sgn) {
	const v3 n = norm(V(FX, 0.02f, FZ)), t = norm(V(FZ, 0, -FX)), b = norm(c.bed); const v3 g = p - ROCK[0].at; const float u = dot(g, t); float d = 9.0f;
	if (std::fabs(u) > 1.3f) return d; const int i = (int)std::floor(u / 0.165f + 0.5f);
	for (int k = i - 1; k <= i + 1; k++) {
		if (rnd1(k + 40, 13241) < 0.16f) continue; const float u0 = k * 0.165f + 0.030f * (rnd1(k + 40, 13242) - 0.5f), top = dot(p - c.at, b) - c.f[0].off, deep = 0.085f + 0.05f * rnd1(k + 40, 13243);
		const float across = dot(g, n) - ROCK[0].f[1].off - sgn * 0.004f, across2 = dot(g, n) + 0.14f + 0.02f * (rnd1(k + 40, 13244) - 0.5f);
		d = std::fmin(d, std::fmax(std::hypot(u - u0, across) - 0.030f + 0.010f * step01(0.0f, -deep, top), -top - deep));
		if (sgn > 0 && k > -5 && k < 4 && rnd1(k + 40, 13245) > 0.12f) d = std::fmin(d, std::fmax(std::fmax(std::fabs(u - u0) - 0.040f, std::fabs(across2) - 0.020f), -top - 0.050f));
	}
	return d;
}
static float extra(v3 p, int* k) {
	*k = 4; float a = crag_d(p, ROCK[0]), b = std::fmin(std::fmin(crag_d(p, ROCK[1]), crag_d(p, ROCK[2])), crag_d(p, ROCK[3])); if (std::fabs(a) < 0.16f) a = smax(a, -wedges(p, ROCK[0], 1.0f), 0.004f);
	return std::fmin(a, b);
}
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
static int which_(v3 p) { int w = 0; crags(p, ROCK, ROCKS, &w); return w; }
static inline float bed_(v3 p) { const crag& c = ROCK[which_(p)]; return dot(p - c.at, norm(c.bed)) + 0.012f * gn(p * 1.7f, 13250); }
#define ROCK_BED(p) bed_(p)
#define ROCK_LIP(p) (-0.40f - (p).y)
#define ROUGH_PITS 0.30f
#include "verge_skin.hpp"
