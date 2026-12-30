// 先不做（主美 12-30：这是墙，等塔外的建法挑定）。只编译过，形还没看过，没登记到 sets/ways.py。
// 泥路柒：路从一道塌平了的老土墙上头过。墙是夯出来的，一层压一层，层层看得清，当中还留着一排穿棍子的圆眼；墙根让雨水淘进去一道长槽，右边塌了一角，碎成一坨一坨的硬土块。
// 谁做的：早年间围寨子的人，拿两块板夹着土，一层一层往下夯；墙塌平以后，人嫌底下泥软，就从墙头上走。怎么坏的：根上返潮，先酥了；上头没了托，一掰一大块。
// 影子：一面齐的、一道一道横纹的墙，底下往里收，像书脊；右边忽然缺了，一堆碎块。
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
static const int VAR = 44;
static const float CELL = 0.0060f;
static inline float walled(float x) { return step01(0.30f, 0.50f, x) * step01(3.40f, 3.10f, x); }
#define MUD_RUT(x) (1.0f - 0.60f * walled(x))
#define MUD_BITE(p, y) (0.060f * walled((p).x))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.20f, -0.030f, -0.02f, 0.140f}, {0.40f, 0.020f, 0.02f, 0.050f}, {3.00f, 0.030f, 0.03f, 0.060f}, {3.28f, -0.030f, -0.03f, 0.160f}, {3.55f, 0.030f, 0.01f, 0.090f}, {3.80f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) ((p).z > 0.85f && (p).x > 0.4f && (p).x < 3.2f ? 0.45f : step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.180f, -0.650f, 1.300f), V(0.070f, 0.042f, 0.056f),  0.400f,  0.100f, 0.120f,  4401, 0.90f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(3.560f, -0.330f, 0.900f), V(0.075f, 0.046f, 0.060f), -0.300f,  0.050f, 0.080f,  4402, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(2.380f, -0.668f, 1.620f), V(0.050f, 0.032f, 0.042f),  0.900f,  0.100f, -0.100f, 4403, 0.90f, 1, 0, 0.74f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
// 夯层：一层九厘米上下，厚薄不一；层面上夯得最实，层底下松，先掉
static const float PLY = 0.088f;
static inline float course(float x, float y, float* g) { const float t = -y / PLY + 0.16f * gn(V(x * 0.8f, y * 2.0f, 0.5f), 4411) + 0.05f * gn(V(x * 4.0f, y * 4.0f, 0.5f), 4412); const float i = std::floor(t); *g = t - i; return i; }
static float recess(float x, float y) {                                    // 这一层往里缩多少、层缝掏进去多少
	float g; const int i = (int)course(x, y, &g); auto own_ = [&](int k) { return 0.022f * sqr(rnd1(k + 40, 4413)) + 0.012f * gn(V(x * 1.7f, k * 3.7f, 0.5f), 4414); };
	return mix(own_(i), own_(i + 1), step01(0.86f, 1.0f, g)) + 0.017f * step01(0.62f, 0.98f, g) * (0.55f + 0.9f * gn(V(x * 2.3f, i * 2.9f, 0.5f), 4415)) + 0.010f * bell(g - 0.99f, 0.05f);
}
struct hole_ { float x, y, r; };
static const hole_ HOLE[] = {{0.930f, -0.232f, 0.027f}, {1.655f, -0.246f, 0.029f}, {2.330f, -0.226f, 0.026f}};
static inline float fall_(v3 p) { return p.x - 2.62f + 0.55f * (p.y + 0.10f) - 0.40f * (p.z - 0.95f) + 0.07f * gn(p * V(2.6f, 2.6f, 2.6f), 4416) + 0.05f * facets(p, 0.16f, 4417); }      // 右边塌掉的那一角：正的一边没了
static float rammed(v3 p) {
	if (p.x < 0.25f || p.x > 3.40f || p.z < 0.40f || p.z > 1.25f || p.y > 0.05f) return 9.0f;
	const float x = p.x + 0.010f * gn(p * 6.0f, 4418), under = (0.125f + 0.06f * gn(V(x * 1.1f, 0.5f, 0.5f), 4419) + 0.05f * bell(x - 1.35f, 0.40f)) * std::pow(step01(-0.34f, -0.62f, p.y + 0.03f * gn(V(x * 2.0f, 1.5f, 0.5f), 4420)), 1.4f);
	float d = p.z - 1.105f + 0.05f * (p.y + 0.3f) + recess(x, p.y) + under + 0.006f * gn(p * 13.0f, 4421) + 0.012f * facets(p, 0.10f, 4422);
	d = smax(d * 0.82f, 0.43f + 0.10f * (p.y + 0.3f) - p.x + 0.05f * facets(p, 0.14f, 4423), 0.040f);                                 // 左头：老早就断了
	d = smax(d, p.y + 0.040f + 0.030f * p.z - 0.014f * gn(V(p.x * 2.4f, 0.5f, p.z * 2.4f), 4424) + 0.030f * step01(0.99f, 1.10f, p.z), 0.022f);
	d = smax(d, fall_(p) * 0.75f, 0.012f);
	for (const hole_& h : HOLE) {                                             // 穿棍子的眼：口上磕大了一圈
		const float r = std::hypot(p.x - h.x, p.y - h.y) + 0.004f * gn(p * 30.0f, 4425); if (r > 0.09f) continue;
		d = smax(d, -std::fmax(r - h.r - 0.020f * step01(1.02f, 1.10f, p.z), 0.84f - p.z), 0.006f);
	}
	const float crack = std::fabs(p.x - 1.98f - 0.05f * gn(V(0.5f, p.y * 5.0f, p.z * 3.0f), 4426) - 0.03f * gn(V(0.5f, p.y * 17.0f, 0.5f), 4427)) - 0.007f * step01(-0.58f, -0.20f, p.y);        // 一道从上头裂下来的缝
	return smax(d, -crack, 0.006f);
}
// 掉下来的硬土块：还看得见一层一层的
struct clod { v3 at, half; float yaw, pitch, roll; int seed; };
static const clod CLOD[] = {
	{{2.840f, -0.540f, 1.180f}, {0.190f, 0.125f, 0.150f}, 0.35f, 0.22f, -0.30f, 1}, {{3.160f, -0.600f, 1.360f}, {0.130f, 0.090f, 0.110f}, -0.50f, 0.30f, 0.35f, 2}, {{2.560f, -0.620f, 1.440f}, {0.105f, 0.070f, 0.090f}, 0.90f, -0.15f, 0.20f, 3},
	{{2.920f, -0.655f, 1.600f}, {0.075f, 0.050f, 0.062f}, 0.20f, 0.40f, -0.15f, 4}, {{3.360f, -0.655f, 1.260f}, {0.070f, 0.048f, 0.058f}, -0.80f, 0.10f, 0.25f, 5}, {{2.900f, -0.350f, 1.020f}, {0.100f, 0.080f, 0.090f}, -0.20f, 0.10f, 0.45f, 6}, {{3.080f, -0.420f, 1.080f}, {0.070f, 0.055f, 0.060f}, 0.70f, 0.25f, -0.35f, 7}};
static float clods(v3 p, v3* e_, int* w) {
	float d = 0.12f; *w = -1; if (p.x < 2.3f || p.z < 0.80f) return d;
	for (int i = 0; i < 7; i++) {
		const clod& c = CLOD[i]; const v3 g = p - c.at; const float R = len(c.half); if (len(g) - R > d) continue;
		const v3 e = into(g, c.yaw, c.pitch, c.roll), u = e + V(gn(e * 7.0f + V(i * 3.1f, 0, 0), 4431), gn(e * 7.0f + V(i * 3.1f, 0, 0), 4432), gn(e * 7.0f + V(i * 3.1f, 0, 0), 4433)) * (0.16f * R);
		float t = smax(smax(std::fabs(u.x) - c.half.x, std::fabs(u.z) - c.half.z, 0.030f), std::fabs(u.y) - c.half.y, 0.024f) + 0.14f * R * facets(e + V(i * 5.7f, 0, 0), 0.8f * R, 4434) + 0.6f * recess(e.x + i * 2.3f, e.y - 0.3f);
		if (t < d) { d = t; *w = i; *e_ = e; }
	}
	return d;
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	*k = 30; float d = rammed(p); v3 e; int w; const float c = clods(p, &e, &w); d = std::fmin(d, c);
	if (p.y < -0.32f && p.z > 0.8f && p.x > 3.2f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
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
static inline void layer_at(v3 p, float* i, float* g) { v3 e; int w; clods(p, &e, &w); *i = w >= 0 ? course(e.x + w * 2.3f, e.y - 0.3f, g) + 20.0f * (w + 1) : course(p.x, p.y, g); }
static float extra_skin(v3 p, float d, int) {
	float i, g; layer_at(p, &i, &g);
	d -= 0.0050f * std::fmax(chips(p * V(1.0f, 1.2f, 1.0f), 0.030f, 4441), 0.0f) * step01(0.15f, 0.42f, gn(p * 5.0f, 4442));                          // 土里夹的碎石
	d += 0.0032f * fbm(p * V(24.0f, 40.0f, 24.0f), 4, 4443, 0.55f) + 0.0040f * step01(0.45f, 0.95f, g) * std::fabs(gn(p * V(30.0f, 60.0f, 30.0f), 4444));      // 层底松，起渣
	return d + 0.0030f * step01(0.045f, 0.0f, std::fabs(gn(V(p.x * 6.0f, p.y * 1.7f, p.z * 6.0f), 4445))) * step01(0.0f, 0.3f, gn(p * 2.0f, 4446));                // 干缩的竖纹
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	float i, g; layer_at(p, &i, &g); const float tone = 0.84f + 0.34f * rnd1((int)i + 90, 4451), damp = step01(-0.34f, -0.62f, p.y + 0.06f * gn(p * V(4.0f, 3.0f, 4.0f), 4452)), peb = step01(0.0f, 0.15f, chips(p * V(1.0f, 1.2f, 1.0f), 0.030f, 4441)) * step01(0.15f, 0.42f, gn(p * 5.0f, 4442));
	float t = 0.205f * tone * (1.0f + 0.28f * fbm(p * V(6.0f, 11.0f, 6.0f), 3, 4453) + 0.18f * gn(p * 42.0f, 4454) + 0.6f * edge) * mix(1.0f, 0.80f, step01(0.55f, 0.98f, g)) * mix(1.0f, 0.36f, cave) * mix(1.0f, 0.58f, damp);
	Paint c{mix(V(1.07f, 1.0f, 0.85f) * t, V(0.27f, 0.27f, 0.26f) * mix(1.0f, 0.4f, cave), 0.7f * peb), mix(0.93f, 0.80f, damp), 0.30f + 0.45f * damp};
	const float run = step01(0.5f, 1.6f, flow) * step01(0.95f, 0.5f, n.y); c.alb = c.alb * mix(1.0f, 0.62f, run); c.damp = std::fmax(c.damp, 0.8f * run); return c;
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
