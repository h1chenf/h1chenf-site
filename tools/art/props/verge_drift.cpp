// 路前头的地，第十二件：涨过水留下的沙。水退得慢，把一层细沙铺在低处，沙面上一道一道波纹；水最后停住的那条边上，浮着的枯枝、烂草、一截断了的树干全搁在那儿，弯弯地排成一溜。
// 谁做的：水。哪一年涨的没人记得，那一溜枯枝还在，说明后来再没有涨到这么高。
// 怎么坏的：沙干了又湿，边上让风和雨啃出一道小坎；有人拣走过粗的当柴，剩下的都是没人要的细枝。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 106;
#define VERGE_TOP -0.24f
#include "verge.hpp"
// 水停住的那条线：从右后头弯到左前头。线的左后头是沙（负的），右前头是原来的地
static const trail TIDE_LINE = {{6.75f, 0, 1.60f}, {6.25f, 0, 2.65f}, {5.15f, 0, 3.35f}, {4.85f, 0, 4.45f}, {4.02f, 0, 5.20f}, {3.95f, 0, 6.45f}, {3.00f, 0, 7.30f}, {2.55f, 0, 8.55f}, {1.75f, 0, 9.35f}, {1.35f, 0, 10.70f}};
static inline float line(float x, float z, float* s) { return TIDE_LINE.at(x, z, s) + 0.10f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 10710) + 0.045f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 10711); }
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 10708), v = z + 0.24f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 10708);
	const float n = gn(V(u * 1.25f, 0.5f, v * 1.00f), 10709) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.5f), 10718) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 10719);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
// 波纹：一道一道不直，走几步就并成一道或者断开；背水的那面陡
static inline float ripple(float x, float z) {
	const float a = 0.55f, u = x * std::cos(a) + z * std::sin(a), v = -x * std::sin(a) + z * std::cos(a), w = v / 0.135f + 1.15f * gn(V(u * 1.1f, 0.5f, v * 1.3f), 10712) + 0.42f * gn(V(u * 3.6f, 0.5f, v * 2.2f), 10713) + 100.0f, f = w - std::floor(w);
	return (f < 0.68f ? f / 0.68f : (1.0f - f) / 0.32f) - 0.5f;
}
static inline float sandy(float x, float z, float* s) { const float t = line(x, z, s); return step01(0.03f, -0.10f, t) * step01(1.5f, 2.3f, z); }
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.6f, z); float s; const float t = line(x, z, &s), sand = sandy(x, z, &s);
	const float hummock = 0.055f * gn(V(x * 0.55f, 0.5f, z * 0.42f), 10703) + 0.028f * gn(V(x * 1.6f, 0.5f, z * 1.2f), 10704) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 10705) + 0.130f * tufts(x, z) * step01(0.05f, 0.45f, t);
	const float smooth = 0.030f * gn(V(x * 0.40f, 4.5f, z * 0.34f), 10714) - 0.012f, calm = step01(-0.30f, 0.25f, gn(V(x * 0.75f, 8.5f, z * 0.60f), 10715));
	y += far * mix(hummock + 0.030f * step01(0.0f, 0.5f, t), smooth + 0.016f * ripple(x, z) * calm * step01(-0.12f, -0.45f, t), sand);
	y -= far * 0.050f * bell(t + 0.42f, 0.30f) * step01(-0.6f, 0.4f, gn(V(s * 0.8f, 0.5f, 0.5f), 10716));                                     // 边上后来冲出来的一溜浅沟
	y += far * 0.034f * bell(t, 0.13f) * (0.6f + 0.8f * gn(V(s * 1.7f, 0.5f, 0.5f), 10717));                                                      // 枯枝底下兜住的泥
	y += far * (0.200f * bell(std::hypot((x - 6.45f) / 1.00f, (z - 7.10f) / 1.30f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 10706), 0.80f));
	return y;
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.60f;
// 亮的是沙面上贴着那条线的一溜，越往左后头越暗
static float BRIGHT(float x, float z) { float s; const float t = line(x, z, &s); return 0.92f * step01(0.05f, -0.03f, t) * step01(-1.05f - 0.25f * gn(V(s * 0.9f, 0.5f, 0.5f), 10731), -0.45f, t) * step01(0.4f, 1.3f, s); }
static float SPARED(float x, float z) { float s; return mix(1.0f, 0.3f, tufts(x, z)) * mix(1.0f, 0.08f, sandy(x, z, &s)); }
static mixes TILT(float x, float z) {
	float s; const float t = line(x, z, &s), sand = sandy(x, z, &s); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.24f * step01(0.10f, 0.45f, t) - 1.4f * sand - 0.20f * step01(2.1f, 1.5f, z); m.grit = -0.16f - 0.6f * sand + 0.20f * bell(t - 0.22f, 0.16f); m.bar = 0.94f * sand;
	m.litter = 0.95f * bell(t - 0.02f, 0.11f) + 0.30f * bell(t - 0.16f, 0.20f) - 0.06f;
	return m;
}
// 搁住的枯枝：全照着那条线走。一截断了的树干、几根胳膊粗的、一堆细的
#include "roots.hpp"
static std::vector<std::vector<v3>> TWIG;
static std::vector<root> ROOT;
static bool strew() {
	const auto lay_ = [](float s, float o, float L, float turn, float r0, float r1, int big, int seed, float bend, float lift) {
		const v3 c = TIDE_LINE.pos(s); const float w = TIDE_LINE.yaw(s), cx = c.x - o * std::sin(w), cz = c.z + o * std::cos(w), a = w + turn; std::vector<v3> q; const int n = L > 0.6f ? 5 : 4;
		const float elbow = 0.55f * (rnd1(seed, 10759) - 0.5f);                    // 弯在一个地方折一下，不是匀着弯：匀着弯的近看像牛角、像虫
		for (int i = 0; i < n; i++) { const float u = (float)i / (n - 1) - 0.5f, b = bend * L * (u < elbow ? (u + 0.5f) / (elbow + 0.5f) : (0.5f - u) / (0.5f - elbow)) * (seed & 1 ? 1.0f : -1.0f), x = cx + L * u * std::cos(a) - b * std::sin(a) + 0.05f * L * (rnd1(seed * 11 + i, 10741) - 0.5f), z = cz + L * u * std::sin(a) + b * std::cos(a) + 0.05f * L * (rnd1(seed * 11 + i, 10742) - 0.5f), r = mix(r0, r1, u + 0.5f); q.push_back({x, set_on(x, z) + r * 0.55f + lift * (u + 0.5f) + 0.012f * rnd1(seed * 11 + i, 10743), z}); }
		TWIG.push_back(q); ROOT.push_back({nullptr, n, r0, r1, big, seed});
	};
	TWIG.reserve(80);
	lay_(4.55f, 0.12f, 2.05f, 0.10f, 0.118f, 0.070f, 2, 10745, 0.10f, 0.05f);          // 断了的树干：一头撕开，一头还带着根疙瘩
	lay_(4.05f, 0.02f, 0.95f, 0.85f, 0.044f, 0.014f, 1, 10746, 0.10f, 0.30f);          // 架在树干上翘起来的几根
	lay_(4.75f, -0.04f, 0.80f, -0.70f, 0.036f, 0.012f, 1, 10747, 0.12f, 0.22f);
	lay_(5.15f, 0.06f, 1.10f, 0.42f, 0.040f, 0.014f, 1, 10738, 0.14f, 0.26f);
	lay_(4.40f, 0.20f, 0.78f, -0.62f, 0.028f, 0.010f, 1, 10739, 0.07f, 0.16f);
	lay_(2.30f, 0.05f, 1.25f, -0.16f, 0.048f, 0.020f, 2, 10748, 0.12f, 0.12f);
	lay_(7.10f, -0.04f, 1.45f, 0.20f, 0.056f, 0.022f, 2, 10749, 0.10f, 0.14f);
	lay_(7.45f, 0.05f, 0.75f, -0.80f, 0.028f, 0.011f, 1, 10737, 0.14f, 0.18f);
	lay_(8.35f, 0.08f, 0.92f, 0.62f, 0.028f, 0.010f, 1, 10750, 0.05f, 0.06f);
	for (int i = 0; i < 44; i++) {
		const float heap = i % 3 ? 0.0f : 1.0f, s = heap > 0 ? 4.55f + 1.4f * (rnd1(i, 10751) - 0.5f) : 0.7f + (TIDE_LINE.end() - 1.6f) * rnd1(i, 10751), L = 0.18f + 0.52f * std::pow(rnd1(i, 10752), 1.6f), r = 0.0075f + 0.0105f * rnd1(i, 10753); const v3 c = TIDE_LINE.pos(s); if (c.x < 0.9f || c.x > 7.1f || c.z > 9.9f) continue;
		lay_(s, 0.17f * (rnd1(i, 10754) + rnd1(i, 10755) - 1.0f), L, (i % 4 == 0 ? 1.9f : 0.75f) * (rnd1(i, 10756) - 0.5f), r, r * 0.55f, 0, 10760 + i, 0.08f + 0.12f * rnd1(i, 10757), (heap > 0 ? 0.20f : 0.09f) * rnd1(i, 10758));
	}
	for (size_t i = 0; i < ROOT.size(); i++) ROOT[i].at = TWIG[i].data();
	return grow(ROOT.data(), (int)ROOT.size(), 0.22f);
}
static bool GROWN = false; static std::once_flag STREWN;
static float extra(v3 p, int* k) { *k = 20; std::call_once(STREWN, [] { GROWN = strew(); }); if (p.z < 1.0f || p.y > -0.2f + 0.3f) return 9.0f; on_root o; return roots(p, &o); }
static float soil_near(v3 p) { return land(p); }
static float trodden(v3) { return 0.0f; }
static float peeled(v3 p, const on_root& o) { return o.which == 0 ? step01(-0.03f, 0.04f, gn(V(o.along * 2.2f, o.ca * 1.4f, o.sa * 1.4f + 2.5f), 10744) + 0.12f * o.sa) : (ROOTS[o.which].seed % 4 ? 1.0f : 0.0f); }
static float extra_skin(v3 p, float d, int) { on_root o; roots(p, &o); if (o.which < 0) return d; RT = o; return root_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; Paint c = root_paint(p, n, flow, cave, edge); c.alb = c.alb * 0.62f; c.rough = std::fmax(c.rough, 0.70f); LEANING = 0.30f * step01(0.40f, 0.9f, n.y); return c; }
static void STONES(std::vector<block>& q) {
	int id = 10820;
	for (int i = 0; i < 9; i++) {                                                                       // 沙里埋着半截的：脚跟前让水掏出一圈浅窝
		const float x = 0.9f + 4.2f * rnd1(i, 10811), z = 2.8f + 6.9f * rnd1(i, 10812); float s; if (line(x, z, &s) > -0.5f) continue; const float r = 0.055f + 0.095f * std::pow(rnd1(i, 10813), 1.4f);
		drop_stone(q, x, z, V(r * (1.1f + 0.5f * rnd1(i, 10814)), r * (0.55f + 0.3f * rnd1(i, 10815)), r), 6.28f * rnd1(i, 10816), 0.4f * (rnd1(i, 10817) - 0.5f), 0.4f * (rnd1(i, 10818) - 0.5f), id++, 0.46f, 0.74f + 0.2f * rnd1(i, 10819), 1.0f, 2, 0.012f);
	}
	for (int i = 0; i < 40; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 10890), z = 1.75f + 8.1f * rnd1(i, 10891); float s; if (line(x, z, &s) < 0.30f) continue;
		const float r = 0.030f + 0.090f * std::pow(rnd1(i, 10892), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 10893)), r * (0.55f + 0.3f * rnd1(i, 10894)), r), 6.28f * rnd1(i, 10895), 0.4f * (rnd1(i, 10896) - 0.5f), 0.4f * (rnd1(i, 10897) - 0.5f), id++, 0.25f + 0.25f * rnd1(i, 10898), 0.65f + 0.3f * rnd1(i, 10899), 1.0f, 1, 0.0f);
	}
}
#include "verge_skin.hpp"
