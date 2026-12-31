// 塌下来的夯土：坡上早先有座夯土的台子，整一角滑下来，碎成四大坨横在路上，没人搬得动，过路的就从上头踩着走，年头一长，踩出了一级一级的坎。每坨上头还看得见一层压一层的夯印，四坨各歪各的，一看就是一整块碎开的。四米升两米，八级。
// 谁做的：土是早年的人夹着木板一层一层夯的，台阶是后来的脚踩的。怎么坏的：雨水顺着夯层往里渗，一层一层地酥，掰下来就是一大片；当中那坨压在底下那坨的角上，翘起半人高的一个尖。
// 影子：四个方不方、斜不斜的大土块，一坨翘一头；前头让脚踩出来的缺口一级一级往上走。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) (step01(0.37f, 0.47f, x) * step01(3.74f, 3.66f, x))
#define PLUG 0.0f
#define GULLY 0.7f
#define NICKS 90
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.80f}};
static const int VAR = 156;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.50f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const block BLOCK[] = {
	{V(0.760f, -0.440f, 1.260f), V(0.080f, 0.050f, 0.065f),  0.400f, 0.100f,  0.120f, 15601, 0.88f, 2, 0, 0.62f, 0, 0, 0, 0},          // 土底下露出来的几块石头
	{V(1.960f,  0.060f, 1.060f), V(0.130f, 0.070f, 0.080f), -0.200f, 0.060f,  0.220f, 15602, 0.84f, 2, 0, 0.60f, 0, 0, 0.012f, 0},
	{V(3.240f,  0.640f, 1.040f), V(0.110f, 0.060f, 0.075f),  0.500f, 0.080f, -0.100f, 15603, 0.86f, 2, 0, 0.58f, 0, 0, 0, 0},
	{V(3.560f,  1.340f, 0.900f), V(0.140f, 0.070f, 0.110f),  0.080f, 0.040f,  0.060f, 15604, 0.72f, 1, 0, 0.56f, 0, 0, 0.010f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
// 夯层：一层九厘米上下，厚薄不一；层面上夯得最实，层底下松，先掉
static const float PLY = 0.098f;
static inline float course(float x, float y, float* g) { const float t = -y / PLY + 0.62f * gn(V(x * 0.7f, y * 4.5f, 0.5f), 15611) + 0.10f * gn(V(x * 3.6f, y * 4.0f, 0.5f), 15612); const float i = std::floor(t); *g = t - i; return i; }
static float recess(float x, float y) {                                    // 这一层往里缩多少、层底掏进去多少：有的层缝看得清，有的早糊到一块了，不许像砖缝
	float g; const int i = (int)course(x, y, &g); auto own_ = [&](int k) { return 0.040f * sqr(rnd1(k + 40, 15613)) + 0.022f * gn(V(x * 1.5f, k * 3.7f, 0.5f), 15614); };
	const float r = rnd1(i + 40, 15616);                                   // 十层里头也就三四层的缝掏得深，别的看不大出来：缝一般深、一般宽就成了一摞木板
	return mix(own_(i), own_(i + 1), step01(0.70f, 1.0f, g)) + (0.004f + 0.040f * r * r * r) * step01(0.40f, 0.95f, g) * step01(1.0f, 0.95f, g) * step01(-0.20f, 0.40f, gn(V(x * 1.5f, i * 2.9f, 0.5f), 15615));
}
struct clod { v3 at, half; float yaw, pitch, roll; };
static const int BIG = 4, ALL = 16;
static const clod CLOD[ALL] = {
	{{0.965f,  0.220f, -0.020f}, {0.500f, 0.320f, 1.000f},  0.050f,  0.030f,  0.100f},          // 垫在底下的一坨
	{{1.800f,  0.960f,  0.040f}, {0.560f, 0.460f, 1.040f},  0.090f, -0.045f, -0.240f},          // 压在它角上、翘起左头的一坨
	{{2.930f,  1.240f, -0.040f}, {0.480f, 0.420f, 0.990f}, -0.110f,  0.050f,  0.300f},          // 翘起右头的一坨
	{{3.500f,  1.800f, -0.010f}, {0.210f, 0.250f, 1.000f},  0.040f,  0.000f, -0.080f},
	{{0.600f, -0.300f,  1.150f}, {0.170f, 0.110f, 0.130f},  0.300f,  0.180f, -0.250f}, {{1.280f, -0.120f, 1.200f}, {0.220f, 0.140f, 0.160f}, -0.400f, 0.220f, 0.350f}, {{1.640f, 0.010f, 1.300f}, {0.100f, 0.070f, 0.090f}, 0.700f, 0.100f, 0.200f},
	{{2.440f,  0.580f,  1.080f}, {0.160f, 0.120f, 0.130f},  0.200f,  0.250f,  0.500f}, {{2.680f,  0.150f, 1.370f}, {0.200f, 0.120f, 0.150f},  0.600f, 0.200f, -0.280f}, {{3.020f, 0.450f, 1.290f}, {0.120f, 0.080f, 0.100f}, -0.700f, 0.150f, 0.180f},
	{{3.380f,  1.020f,  1.010f}, {0.140f, 0.100f, 0.110f}, -0.300f,  0.200f,  0.220f}, {{2.100f, -0.140f, 1.450f}, {0.080f, 0.058f, 0.070f},  0.900f, 0.300f, -0.150f},
	{{2.310f,  1.390f, -0.760f}, {0.160f, 0.110f, 0.140f},  0.400f, -0.100f,  0.300f}, {{0.620f,  0.330f, -0.740f}, {0.150f, 0.100f, 0.130f}, -0.300f, 0.050f, -0.200f}, {{0.900f, -0.480f, 1.440f}, {0.090f, 0.060f, 0.075f}, 0.200f, 0.300f, 0.100f}, {{1.380f, 0.640f, 1.000f}, {0.090f, 0.055f, 0.090f}, 0.300f, 0.100f, 0.250f},
};
static const int NT = 8;
static inline float nose(int k, float z) { return 0.415f + 0.4080f * k + (k && k < NT - 1 ? 0.060f * (rnd1(k, 15621) - 0.5f) + 0.034f * gn(V(z * 2.4f, k * 3.7f, 0.5f), 15622) + 0.014f * gn(V(z * 8.0f, k * 3.7f, 0.5f), 15623) + 0.09f * (rnd1(k, 15624) - 0.5f) * z : 0.0f); }
static inline float level(int k) { return 0.250f * (k + 1) + (k < NT - 1 ? 0.034f * (rnd1(k, 15625) - 0.5f) : 0.0f); }
static float trod(float x, float z) {                                    // 脚踩出来的坎：顺着那一坨的夯层歪一点，沿口磨圆了
	int k = -1; while (k < NT - 1 && x > nose(k + 1, z)) k++;
	if (k < 0) return 0.0f;
	const float a = nose(k, z), u = x - a, lean = x < 1.44f ? 0.10f : x < 2.42f ? -0.24f : x < 3.28f ? 0.30f : 0.0f, y = level(k) + (k < NT - 1 ? 0.22f * lean * (u - 0.2f) : 0.0f) - 0.018f * bell(z - 0.12f, 0.36f) + 0.010f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 15626);
	return mix(k ? level(k - 1) : 0.0f, y, step01(-0.004f, 0.050f + 0.030f * gn(V(z * 3.1f, k * 2.3f, 0.5f), 15627), u));
}
// 掉在坡上的小坨：掰开来的，几个平茬面，别圆
struct face_ { v3 n; float r; };
static face_ FACE_[ALL][6];
static bool cleave() { for (int i = 0; i < ALL; i++) for (int k = 0; k < 6; k++) { const int h = i * 8 + k; const float a = 6.28318f * (k + 0.7f * rnd1(h, 15671)) / 6.0f, b = 1.5f * rnd1(h, 15672) - 0.75f, c = std::sqrt(1.0f - b * b); FACE_[i][k] = {V(c * std::cos(a), b, c * std::sin(a)), 0.44f + 0.26f * rnd1(h, 15673)}; } return true; }
static const bool CLOVEN = cleave();
static float lumps(v3 p, v3* e_, int* w) {
	float d = 0.12f; *w = -1;
	for (int i = 0; i < ALL; i++) {
		const clod& c = CLOD[i]; const v3 g = p - c.at; const float R = len(c.half); if (len(g) - R > d) continue;
		const v3 e = into(g, c.yaw, c.pitch, c.roll); const float f = i < BIG ? 0.040f : 0.07f * R, q = i < BIG ? 2.6f : 7.0f; const v3 u = e + V(gn(e * q + V(i * 3.1f, 0, 0), 15631), gn(e * q + V(i * 3.1f, 0, 0), 15632), gn(e * q + V(i * 3.1f, 0, 0), 15633)) * f;
		float t = smax(smax(std::fabs(u.x) - c.half.x, std::fabs(u.z) - c.half.z, i < BIG ? 0.075f : 0.030f), std::fabs(u.y) - c.half.y, i < BIG ? 0.060f : 0.024f) + (i < BIG ? 0.040f * chips(e + V(i * 5.7f, 0, 0), 0.34f, 15634) + 0.018f * chips(e, 0.12f, 15635) + 0.014f * gn(e * V(5.0f, 3.0f, 5.0f), 15639) : 0.0f) + (i < BIG ? 1.0f : 0.12f) * recess(e.x + i * 2.3f + 0.6f * e.z, e.y - 0.3f);
		if (i >= BIG) { for (int k = 0; k < 6; k++) t = smax(t, dot(u, FACE_[i][k].n) - R * FACE_[i][k].r, 0.014f); t += 0.0050f * gn(e * 26.0f, 15640); }
		if (i < BIG) {                                                     // 四大坨：前头让脚踩下去一级一级的，靠里的角还立着
			const float back = p.z + 0.420f + 0.11f * gn(V(p.x * 1.7f, p.y * 1.4f, 0.5f), 15636) + 0.040f * chips(p, 0.19f, 15637);
			t = smax(t, smin(back, (p.y - trod(p.x + 0.012f * gn(p * 9.0f, 15638), p.z)) * 0.8f, 0.040f), 0.016f);
		}
		if (t < d) { d = t; *w = i; *e_ = e; }
	}
	return d;
}
static float extra(v3 p, int* k) { *k = 30; v3 e; int w; return p.x < 0.36f || p.x > 3.72f ? 9.0f : lumps(p, &e, &w); }
#include "way.hpp"
static inline float slope(float x) { return clampf((x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE; }
static float mud_top(v3 p) { return slope(p.x) - 0.330f * step01(0.40f, 0.62f, p.x) * step01(3.72f, 3.50f, p.x) + 0.030f * gn(V(p.x * 2.6f, 0.5f, p.z * 2.6f), 15641) + 0.012f * gn(V(p.x * 9.0f, 0.5f, p.z * 9.0f), 15642) - ramp(p.x) - 0.10f * step01(0.80f, 1.02f, p.z); }
static float mud_lean(v3 p, float y) {
	const float mine = 0.700f + 0.12f * step01(-0.10f, -0.34f, y) + 0.12f * step01(-0.26f, -0.50f, y) + 0.40f * sqr(step01(-0.34f, -0.80f, y)) + 0.075f * gn(V(p.x * 2.0f + 0.8f * p.y, p.y * 1.1f, 0.5f), 15643) + 0.040f * gn(V(p.x * 6.0f, p.y * 6.0f, 0.5f), 15644);
	const float road = 0.50f + 0.17f * step01(-0.17f, -0.34f, y) + 0.60f * sqr(step01(-0.32f, -0.72f, y));
	return mix(road, mine, step01(0.40f, 0.80f, p.x) * step01(3.72f, 3.34f, p.x));
}
static float crumbs(v3) { return 9.0f; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static inline void layer_at(v3 p, float* i, float* g) { v3 e; int w; lumps(p, &e, &w); *i = w >= 0 ? course(e.x + w * 2.3f + 0.6f * e.z, e.y - 0.3f, g) + 20.0f * (w + 1) : course(p.x, p.y, g); }
static float extra_skin(v3 p, float d, int) {
	float i, g; layer_at(p, &i, &g);
	d -= 0.0055f * std::fmax(chips(p * V(1.0f, 1.2f, 1.0f), 0.032f, 15651), 0.0f) * step01(0.10f, 0.38f, gn(p * 5.0f, 15652));                          // 土里夹的碎石
	d += 0.0034f * fbm(p * V(24.0f, 40.0f, 24.0f), 4, 15653, 0.55f) + 0.0045f * step01(0.45f, 0.95f, g) * std::fabs(gn(p * V(30.0f, 60.0f, 30.0f), 15654));      // 层底松，起渣
	return d + 0.0035f * step01(0.045f, 0.0f, std::fabs(gn(V(p.x * 6.0f, p.y * 1.7f, p.z * 6.0f), 15655))) * step01(0.0f, 0.3f, gn(p * 2.0f, 15656));                // 干缩的竖纹
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	float i, g; layer_at(p, &i, &g); const float tone = 0.80f + 0.40f * rnd1((int)i + 90, 15661), damp = step01(-0.10f, -0.55f, p.y - slope(p.x) + 0.08f * gn(p * V(4.0f, 3.0f, 4.0f), 15662)), peb = step01(0.0f, 0.15f, chips(p * V(1.0f, 1.2f, 1.0f), 0.032f, 15651)) * step01(0.10f, 0.38f, gn(p * 5.0f, 15652));
	float t = 0.190f * tone * (1.0f + 0.28f * fbm(p * V(6.0f, 11.0f, 6.0f), 3, 15663) + 0.18f * gn(p * 42.0f, 15664) + 0.6f * edge) * mix(1.0f, 0.78f, step01(0.55f, 0.98f, g)) * mix(1.0f, 0.36f, cave) * mix(1.0f, 0.62f, damp);
	Paint c{mix(V(1.07f, 1.0f, 0.85f) * t, V(0.27f, 0.27f, 0.26f) * mix(1.0f, 0.4f, cave), 0.7f * peb), mix(0.93f, 0.82f, damp), 0.35f + 0.40f * damp};
	const float run = step01(0.5f, 1.6f, flow) * step01(0.95f, 0.5f, n.y); c.alb = c.alb * mix(1.0f, 0.62f, run); c.damp = std::fmax(c.damp, 0.8f * run); return c;
}
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? -0.5f : AT.kind == 30 ? (p.z > -0.42f ? p.y - trod(p.x, p.z) : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
