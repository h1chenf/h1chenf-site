// 泥路伍：这儿从前是河滩，路从老河床上头过。坎里露着厚厚一层河卵石，圆的扁的挤在一起；右边一片让水掏松了，一颗一颗掉下去，坎上留着一个黑窝，窝边上还剩几颗悬着。
// 谁做的：河。怎么坏的：每回下大雨，坎里的细沙先走，石头跟着就下来了。
// 影子：坎上一片圆疙瘩，有大有小，每个右上角挑一点亮；坎脚滚着几颗最大的。
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.2f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 0.14f, 1.86f}};
static const int VAR = 42;
static const float CELL = 0.0060f;
static inline float bed_(float x) { return step01(0.18f, 0.55f, x) * step01(3.82f, 3.45f, x); }            // 露着老河床的那一段
static inline float scoop(v3 p, float y) { return bell(std::hypot((p.x - 2.62f) / 0.40f, (y + 0.36f) / 0.19f) + 0.14f * gn(V(p.x * 3.0f, y * 4.0f, 0.5f), 4201), 0.80f); }      // 掏空的黑窝
#define MUD_RUT(x) (0.55f + 0.45f * step01(1.0f, 0.2f, (x)) + 0.45f * step01(3.0f, 3.8f, (x)))
#define MUD_BITE(p, y) (bed_((p).x) * (0.040f * step01(-0.66f, -0.52f, y) * step01(-0.13f, -0.17f, y) + 0.200f * scoop(p, y)))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.30f, 0.030f, 0.01f, 0.085f}, {0.55f, -0.034f, -0.02f, 0.120f}, {1.05f, 0.026f, 0.02f, 0.075f}, {1.38f, -0.020f, 0.00f, 0.110f}, {1.90f, 0.042f, 0.03f, 0.070f}, {2.16f, -0.044f, -0.06f, 0.090f}, {2.95f, 0.055f, 0.03f, 0.060f}, {3.20f, -0.022f, -0.01f, 0.115f}, {3.55f, 0.030f, 0.01f, 0.095f}, {3.80f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {{V(0.60f, -0.62f, 1.36f), V(0.050f, 0.030f, 0.040f), 0.3f, 0.1f, 0.1f, 4201, 0.90f, 1, 0, 0.7f, 0, 0, 0, 0}};
static const int NB = 1;
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
// 河卵石：一颗一颗塞进坎里去，挤得紧，不叠着。大的先放，小的填缝；路面上也嵌着些，只露个平顶
struct egg { v3 at, r; float yaw, pitch, roll, tone, flat; int seed; float R; };
static std::vector<egg> EGGS; static std::vector<int> CELLS[64];
static bool scatter() {
	if (!EGGS.empty()) return true;
	auto put = [&](float x, float y, float z, float r, int s, float tight) {
		const float a = 0.72f + 0.55f * rnd1(s, 4211), b = 0.52f + 0.30f * rnd1(s, 4212), c = 0.75f + 0.45f * rnd1(s, 4213);
		egg e{V(x, y, z), V(r * a, r * b, r * c), 6.28f * rnd1(s, 4214), 0.70f * (rnd1(s, 4215) - 0.5f), 0.80f * (rnd1(s, 4216) - 0.5f), 0.60f + 0.70f * rnd1(s, 4217), rnd1(s, 4218), s, 0}; e.R = std::fmax(e.r.x, std::fmax(e.r.y, e.r.z));
		for (const egg& o : EGGS) { const v3 g = o.at - e.at; if (std::hypot(std::hypot(g.x, g.y * 1.25f), g.z * 0.6f) < tight * (o.R + e.R)) return false; }
		EGGS.push_back(e); return true;
	};
	int s = 1;
	for (int size = 0; size < 4; size++) for (int t = 0; t < (size == 0 ? 90 : size == 1 ? 420 : size == 2 ? 900 : 1500); t++, s++) {
		const float r = (size == 0 ? 0.105f : size == 1 ? 0.072f : size == 2 ? 0.047f : 0.030f) * (0.85f + 0.35f * rnd1(s, 4221)), x = 0.24f + 3.52f * rnd1(s, 4222), y = -0.150f - 0.70f * r - (0.46f - 1.2f * r) * rnd1(s, 4223);
		const v3 q = V(x, y, 0.9f); if (bed_(x) < 0.3f + 0.5f * rnd1(s, 4224) || scoop(q, y) > 0.25f + 0.3f * rnd1(s, 4225)) continue;
		put(x, y, 0.905f + 0.32f * sqr(step01(-0.34f, -0.74f, y)) + (0.030f + 0.02f * rnd1(s, 4226)) - 0.42f * r, r, s, 0.80f);
	}
	// 掉下来的：大的滚得远，小的挤在坎根
	for (int i = 0; i < 26; i++, s++) {
		const float r = 0.034f + 0.082f * std::pow(rnd1(s, 4231), 1.8f), x = 2.62f + 0.95f * (rnd1(s, 4232) - 0.45f) * (0.6f + 6.0f * r), z = 1.20f + 0.42f * rnd1(s, 4233) + 1.6f * r;
		put(x, -0.675f + 0.42f * r, z, r, s, 0.86f);
	}
	// 路面上嵌着的，脚磨平了的顶
	for (int i = 0; i < 70; i++, s++) {
		const float r = 0.032f + 0.050f * std::pow(rnd1(s, 4241), 1.6f), x = 0.55f + 2.9f * rnd1(s, 4242), z = -0.80f + 1.55f * rnd1(s, 4243);
		if (gn(V(x * 1.3f, 0.5f, z * 1.6f), 4244) < -0.02f) continue;
		put(x, -0.030f - 0.034f * z - 0.42f * r, z, r, s, 0.95f);
	}
	for (int i = 0; i < (int)EGGS.size(); i++) for (int c = 0; c < 64; c++) { const float lo = -0.44f + 0.07f * c, hi = lo + 0.07f; if (EGGS[i].at.x + EGGS[i].R + 0.09f > lo && EGGS[i].at.x - EGGS[i].R - 0.09f < hi) CELLS[c].push_back(i); }
	return true;
}
static const bool SOWN = scatter();
static float egg_d(v3 p, const egg& e) {
	const v3 g = p - e.at; const float far = len(g) - e.R; if (far > 0.06f) return far;
	const v3 q = into(g, e.yaw, e.pitch, e.roll), u = q + V(gn(q * 9.0f + V(e.seed * 1.7f, 0, 0), 4251), gn(q * 9.0f + V(e.seed * 1.7f, 0, 0), 4252), gn(q * 9.0f + V(e.seed * 1.7f, 0, 0), 4253)) * (0.16f * e.R);
	const float k0 = std::pow(std::pow(std::fabs(u.x / e.r.x), 2.35f) + std::pow(std::fabs(u.y / e.r.y), 2.35f) + std::pow(std::fabs(u.z / e.r.z), 2.35f), 1.0f / 2.35f), k1 = len(V(u.x / sqr(e.r.x), u.y / sqr(e.r.y), u.z / sqr(e.r.z)));
	float d = k0 > 0.2f ? k0 * (k0 - 1.0f) / std::fmax(k1, 1e-3f) : -0.8f * std::fmin(e.r.y, e.r.x);
	if (e.flat < 0.24f) {                                                 // 几颗是摔裂过的：一面平的断茬，棱是利的
		const v3 n = norm(V(rnd1(e.seed, 4255) - 0.5f, 0.35f * (rnd1(e.seed, 4256) - 0.3f), 0.6f)); d = smax(d, dot(u, n) - e.R * (0.26f + 0.25f * rnd1(e.seed, 4257)) + 0.05f * e.R * facets(u + V(e.seed, 0, 0), 0.06f, 4258), 0.004f);
	}
	return d;
}
static float eggs(v3 p, int* which) {
	*which = -1; float d = 0.10f; const int c = (int)((p.x + 0.44f) / 0.07f); if (c < 0 || c > 63) return d;
	for (int i : CELLS[c]) { const float t = egg_d(p, EGGS[i]); if (t < d) { d = t; *which = i; } }
	return d;
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	int w; float d = eggs(p, &w); *k = 30;
	if (p.y < -0.32f && p.z > 0.8f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#include "way.hpp"
#include "dirt.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.24f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int) {                           // 水滚出来的石头：光，细麻点，偶尔一道石筋鼓出来一丝
	int w; eggs(p, &w); if (w < 0) return d; const egg& e = EGGS[w]; const v3 q = into(p - e.at, e.yaw, e.pitch, e.roll) + V(e.seed * 0.37f, 0, 0);
	d += 0.0010f * fbm(q * 40.0f, 3, 4261) + 0.0016f * step01(0.30f, 0.55f, gn(q * 95.0f, 4262)) * step01(-0.1f, 0.3f, gn(q * 11.0f, 4263));
	if (rnd1(e.seed, 4264) < 0.35f) d -= 0.0016f * step01(0.030f, 0.0f, std::fabs(q.y + 0.4f * q.x + 0.12f * e.R * gn(q * 12.0f, 4265) - 0.2f * e.R));
	return d;
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	int w; eggs(p, &w); if (w < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f};
	const egg& e = EGGS[w]; const v3 q = into(p - e.at, e.yaw, e.pitch, e.roll) + V(e.seed * 0.37f, 0, 0);
	const float vein = rnd1(e.seed, 4264) < 0.35f ? step01(0.030f, 0.004f, std::fabs(q.y + 0.4f * q.x + 0.12f * e.R * gn(q * 12.0f, 4265) - 0.2f * e.R)) : 0.0f, silt = step01(0.35f, 0.0f, n.y) * step01(-0.15f, 0.25f, gn(p * V(9.0f, 5.0f, 9.0f), 4266)) * 0.55f;
	const float t = 0.235f * e.tone * (1.0f + 0.22f * fbm(q * 17.0f, 3, 4267) + 0.15f * gn(q * 70.0f, 4268) + 0.35f * edge) * mix(1.0f, 1.55f, vein) * mix(1.0f, 0.38f, cave), wet = step01(-0.15f, 0.25f, gn(p * 2.3f, 4269) + 0.3f * sat(flow));
	Paint c{V(1.0f + 0.04f * (rnd1(e.seed, 4271) - 0.5f), 1.0f, 0.97f) * t, mix(0.74f, 0.50f, wet), 0.35f + 0.55f * wet};
	c.alb = mix(c.alb, V(0.125f, 0.115f, 0.095f), silt); c.rough = mix(c.rough, 0.90f, silt);            // 缝里糊着的细沙
	return c;
}
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 || AT.kind == 30 ? -0.5f : p.y - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.25f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
