// 河滚石垒的石阶：河边人家从滩上一块一块背上来的圆石头，一级横着挤四五块，踩人的地方磨平了，缝里拿小石子和泥塞死。朝镜头那面全是圆石头，大的压着小的。四米升两米，十级。
// 谁做的：住在河边的人，滩上没有别的石头。怎么坏的：圆石头咬不住，泥一冲就滚。第六级外头两块滚下去了，一块卡在第三级边上，一块躺在坡脚；豁口里的泥跟着淌下来。
// 影子：一溜圆鼓鼓的台阶，大小不一，靠里几块没磨过的高出来一点；第六级豁一口。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) (step01(0.37f, 0.45f, x) * step01(3.74f, 3.66f, x))
#define PLUG 0.0f
#define GULLY 0.9f
#define NICKS 20
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.78f}};
static const int VAR = 63;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.43f, -0.10f, 0.99f, 0.150f,  0.002f, 0.010f, -0.006f,  0.00f, 0.03f},
	{3.68f, 3.99f, -0.12f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.34f, 0.45f, -1.02f, -0.14f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.70f, 4.32f, -1.00f, -0.16f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 10, GONE = 5;
static inline float nose(int i) { return 0.402f + 0.3230f * i + (i ? 0.034f * (rnd1(i, 6901) - 0.5f) : 0.0f); }
static inline float high(int i) { return i == NS - 1 ? RISE - 0.004f : 0.2000f * (i + 1) + 0.020f * (rnd1(i, 6902) - 0.5f); }
static inline int step_at(float x, float late) { int s = 0; while (s + 1 < NS && nose(s + 1) + late < x) s++; return s; }
static inline float slope_(float x) { return RISE * sat((x - R0) / (R1 - R0)); }
static inline float face_z(float x, float up) { return 0.900f + 0.150f * step01(0.12f, -0.05f, up) + 0.12f * step01(-0.05f, -0.40f, up) + 0.40f * sqr(step01(-0.26f, -0.78f, up)); }          // 朝镜头那面的土坡鼓到哪儿
// 只有几块不是滚圆的：碎在坡脚的
static const block BLOCK[] = {
	{V(0.980f, -0.300f, 1.250f), V(0.085f, 0.055f, 0.070f), 0.40f, 0.10f, 0.20f, 6901, 0.84f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(1.560f, 0.060f, 1.180f), V(0.070f, 0.046f, 0.060f), -0.30f, 0.10f, 0.35f, 6902, 0.86f, 1, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = 2;
struct egg { v3 at, r; float yaw, pitch, roll, tone, flat, top; int seed; float R; };                 // top：顶上让脚磨平到哪儿，9 = 没磨过
static std::vector<egg> EGGS; static std::vector<int> CELLS[64];
static void put(v3 at, v3 r, float yaw, float pitch, float roll, float top, int s) { egg e{at, r, yaw, pitch, roll, 0.62f + 0.62f * rnd1(s, 6917), rnd1(s, 6918), top, s, 0}; e.R = std::fmax(r.x, std::fmax(r.y, r.z)); EGGS.push_back(e); }
static bool room(v3 at, float r, float tight) { for (const egg& o : EGGS) { const v3 g = o.at - at; if (std::hypot(std::hypot(g.x, g.y * 1.10f), g.z * 0.55f) < tight * (0.5f * (o.r.x + o.r.y) + r)) return false; } return true; }
static bool scatter() {
	if (!EGGS.empty()) return true;
	int s = 1;
	for (int i = 0; i < NS; i++) {                                         // 每级的沿：一排大的，从里往外挤
		float z = -1.07f + 0.05f * rnd1(i, 6903); const float end = 1.00f + 0.15f * (rnd1(i, 6904) - 0.35f);
		for (int k = 0; k < 7 && z < end - 0.10f; k++, s++) {
			float l = 0.31f + 0.27f * std::pow(rnd1(s, 6905), 1.3f); if (end - z - l < 0.24f) l = end - z;
			const float cz = z + 0.5f * l, rx = 0.160f + 0.055f * rnd1(s, 6906), ry = 0.148f + 0.036f * rnd1(s, 6907); z += 0.975f * l;
			if (i == GONE && cz > 0.36f) continue;
			const bool wild = cz < -0.70f && rnd1(s, 6908) < 0.45f;                          // 最里头那几块没人踩，鼓着
			put(V(nose(i) + 0.93f * rx + 0.022f * (rnd1(s, 6909) - 0.5f), high(i) - (wild ? 0.42f : 0.70f) * ry, cz), V(rx, ry, 0.525f * l), 0.40f * (rnd1(s, 6911) - 0.5f), 0.14f * (rnd1(s, 6912) - 0.5f), 0.22f * (rnd1(s, 6913) - 0.5f), wild ? 9.0f : high(i) - 0.012f * rnd1(s, 6914), s);
		}
	}
	// 滚下去的两块
	put(V(1.235f, high(2) + 0.066f, 0.840f), V(0.158f, 0.108f, 0.205f), 0.5f, 0.10f, 0.20f, 9.0f, s++);
	put(V(0.640f, -0.545f, 1.440f), V(0.200f, 0.150f, 0.170f), -0.4f, 0.12f, -0.10f, 9.0f, s++);
	// 踏步当中填的：小石子，露个平顶
	for (int t = 0; t < 420; t++, s++) {
		const float r = 0.034f + 0.052f * std::pow(rnd1(s, 6921), 1.5f), x = 0.50f + 3.10f * rnd1(s, 6922), z = -0.98f + 1.86f * rnd1(s, 6923); const int i = step_at(x, 0.06f);
		if (i == GONE && z > 0.30f) continue;
		const v3 at = V(x, high(i) - 0.022f - 0.52f * r, z); if (!room(V(at.x, at.y, at.z), r, 0.84f)) continue;
		put(at, V(r * (0.85f + 0.4f * rnd1(s, 6924)), 0.75f * r, r * (0.85f + 0.4f * rnd1(s, 6925))), 6.28f * rnd1(s, 6926), 0.2f * (rnd1(s, 6927) - 0.5f), 0.2f * (rnd1(s, 6928) - 0.5f), high(i) - 0.016f, s);
	}
	// 朝镜头那面：大的先放，小的填缝
	static const float SIZE[5] = {0.168f, 0.122f, 0.084f, 0.056f, 0.036f}; static const int TRY[5] = {160, 500, 1200, 2400, 3000};
	for (int size = 0; size < 5; size++) for (int t = 0; t < TRY[size]; t++, s++) {
		const float r = SIZE[size] * (0.86f + 0.30f * rnd1(s, 6931)), x = 0.46f + 3.12f * rnd1(s, 6932), up = -0.02f - 0.62f * std::pow(rnd1(s, 6933), 0.85f), y = slope_(x) + up;
		const int i = step_at(x - 0.5f * r, 0.0f); if (y + 0.80f * r > high(i) - 0.05f) continue;                              // 别顶穿踏步
		if (up < -0.36f - 0.26f * rnd1(s, 6934)) continue;
		if (std::fabs(x - nose(GONE) - 0.02f + 0.55f * (up + 0.1f)) < 0.17f && rnd1(s, 6935) < 0.80f) continue;               // 豁口底下淌泥的那一道
		const v3 at = V(x, y, face_z(x, up) + 0.045f + 0.02f * rnd1(s, 6936) - 0.46f * r); if (!room(at, r, 0.80f)) continue;
		put(at, V(r * (0.90f + 0.45f * rnd1(s, 6937)), r * (0.72f + 0.30f * rnd1(s, 6938)), r * (0.85f + 0.35f * rnd1(s, 6939))), 0.8f * (rnd1(s, 6941) - 0.5f), 0.6f * (rnd1(s, 6942) - 0.5f), 0.9f * (rnd1(s, 6943) - 0.5f), 9.0f, s);
	}
	for (int t = 0; t < 40; t++, s++) {                                     // 坡脚滚散的
		const float r = 0.030f + 0.070f * std::pow(rnd1(s, 6944), 2.0f), x = 0.55f + 1.9f * rnd1(s, 6945), z = 1.24f + 0.40f * rnd1(s, 6946), y = slope_(x) - 0.70f - 0.10f * (z - 1.2f) + 0.35f * r; if (!room(V(x, y, z), r, 0.9f)) continue;
		put(V(x, y, z), V(r * 1.15f, 0.78f * r, r), 6.28f * rnd1(s, 6947), 0.3f * (rnd1(s, 6948) - 0.5f), 0.5f * (rnd1(s, 6949) - 0.5f), 9.0f, s);
	}
	for (int i = 0; i < (int)EGGS.size(); i++) for (int c = 0; c < 64; c++) { const float lo = -0.44f + 0.07f * c, hi = lo + 0.07f; if (EGGS[i].at.x + EGGS[i].R + 0.09f > lo && EGGS[i].at.x - EGGS[i].R - 0.09f < hi) CELLS[c].push_back(i); }
	return true;
}
static const bool SOWN = scatter();
static float egg_d(v3 p, const egg& e) {
	const v3 g = p - e.at; const float far = len(g) - e.R; if (far > 0.06f) return far;
	const v3 q = into(g, e.yaw, e.pitch, e.roll), o = V(e.seed * 1.7f, 0, 0), u = q + V(gn(q * 6.0f + o, 6951), gn(q * 6.0f + o, 6952), gn(q * 6.0f + o, 6953)) * (0.17f * e.R);
	const float k0 = std::pow(std::pow(std::fabs(u.x / e.r.x), 2.5f) + std::pow(std::fabs(u.y / e.r.y), 2.5f) + std::pow(std::fabs(u.z / e.r.z), 2.5f), 0.4f), k1 = len(V(u.x / sqr(e.r.x), u.y / sqr(e.r.y), u.z / sqr(e.r.z)));
	float d = k0 > 0.2f ? k0 * (k0 - 1.0f) / std::fmax(k1, 1e-3f) : -0.8f * std::fmin(e.r.y, e.r.x);
	if (e.flat < 0.26f && e.top > 8.0f) {                                  // 几颗是摔裂过的：一面平的断茬，棱是利的
		const v3 n = norm(V(rnd1(e.seed, 6955) - 0.5f, 0.35f * (rnd1(e.seed, 6956) - 0.3f), 0.6f)); d = smax(d, dot(u, n) - e.R * (0.30f + 0.25f * rnd1(e.seed, 6957)) + 0.05f * e.R * chips(u + V(e.seed, 0, 0), 0.06f, 6958), 0.004f);
	}
	if (e.top < 8.0f) d = smax(d, p.y - e.top - 0.006f * gn(p * 5.0f + o, 6959) - 0.020f * sat((p.x - e.at.x) / e.r.x * -0.5f + 0.1f), 0.020f);      // 脚磨平的顶，前沿磨得低一点
	return d;
}
static float eggs(v3 p, int* which) {
	*which = -1; float d = 0.10f; const int c = (int)((p.x + 0.44f) / 0.07f); if (c < 0 || c > 63) return d;
	for (int i : CELLS[c]) { const float t = egg_d(p, EGGS[i]); if (t < d) { d = t; *which = i; } }
	return d;
}
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { int w; *k = 30; return eggs(p, &w); }
#include "way.hpp"
// 土面：缝里塞的泥，比石头矮一指；豁口那儿塌下去一块
static float gone(float x, float z) { return bell(x - nose(GONE) - 0.12f - 0.10f * (z - 0.6f), 0.150f) * step01(0.26f, 0.56f, z + 0.05f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 6961)); }
static float tread_y(float x, float z) {
	const int s = step_at(x, 0.10f); const float a = nose(s) + 0.20f, b = s + 1 < NS ? nose(s + 1) + 0.10f : 3.78f, t = sat((x - a) / (b - a));
	return high(s) - 0.026f - 0.012f * bell(z - 0.10f, 0.44f) + 0.030f * t * t * (s + 1 < NS ? 1.0f : 0.0f) - 0.165f * gone(x, z);
}
static float mud_top(v3 p) { return tread_y(p.x, p.z) - ramp(p.x) + 0.010f * gn(V(p.x * 3.4f, 0.5f, p.z * 3.0f), 6962) + 0.007f * gn(V(p.x * 11.0f, 0.5f, p.z * 11.0f), 6963) - 0.05f * step01(0.78f, 1.00f, p.z + 0.08f * gn(V(p.x * 4.0f, 0.5f, 0.5f), 6964)); }
static float mud_lean(v3 p, float y) {
	const float g = bell(p.x - nose(GONE) - 0.06f + 0.55f * (y + 0.1f), 0.12f + 0.10f * step01(-0.1f, -0.6f, y));
	const float mine = face_z(p.x, y) + 0.050f * gn(V(p.x * 2.4f, p.y * 2.4f, 0.5f), 6965) + 0.024f * gn(V(p.x * 7.0f, p.y * 7.0f, 0.5f), 6966) - 0.080f * g * step01(0.10f, -0.05f, y) * step01(-0.75f, -0.55f, y) + 0.10f * bell(y + 0.70f, 0.14f) * bell(p.x - nose(GONE) + 0.33f, 0.30f);
	const float road = 0.50f + 0.17f * step01(-0.17f, -0.34f, y) + 0.60f * sqr(step01(-0.32f, -0.72f, y));          // 两头慢慢收到石板路那个断面上，别竖着一道坎
	return mix(road, mine, step01(0.40f, 0.90f, p.x) * step01(3.72f, 3.24f, p.x));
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
static float extra_skin(v3 p, float d, int) {                           // 水滚出来的石头：光，细麻点，偶尔一道石筋鼓出来一丝；踩过的顶更光
	int w; eggs(p, &w); if (w < 0) return d; const egg& e = EGGS[w]; const v3 q = into(p - e.at, e.yaw, e.pitch, e.roll) + V(e.seed * 0.37f, 0, 0);
	const float worn = e.top < 8.0f ? step01(0.030f, 0.004f, e.top - p.y) : 0.0f;
	d += (0.0016f * fbm(q * 26.0f, 3, 6971) + 0.0022f * step01(0.28f, 0.55f, gn(q * 80.0f, 6972)) * step01(-0.1f, 0.3f, gn(q * 9.0f, 6973))) * (1.0f - 0.7f * worn);
	d += 0.0030f * step01(0.10f, 0.02f, std::fabs(gn(q * 5.0f, 6976))) * step01(0.0f, 0.4f, gn(q * 3.0f, 6977));                                                // 发丝粗的裂
	if (rnd1(e.seed, 6974) < 0.30f) d -= 0.0018f * step01(0.030f, 0.0f, std::fabs(q.y + 0.4f * q.x + 0.12f * e.R * gn(q * 12.0f, 6975) - 0.2f * e.R));
	return d;
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	int w; eggs(p, &w); if (w < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f};
	const egg& e = EGGS[w]; const v3 q = into(p - e.at, e.yaw, e.pitch, e.roll) + V(e.seed * 0.37f, 0, 0);
	const float worn = e.top < 8.0f ? step01(0.030f, 0.004f, e.top - p.y) * step01(0.6f, 0.9f, n.y) : 0.0f;
	const float vein = rnd1(e.seed, 6974) < 0.30f ? step01(0.030f, 0.004f, std::fabs(q.y + 0.4f * q.x + 0.12f * e.R * gn(q * 12.0f, 6975) - 0.2f * e.R)) : 0.0f, silt = step01(0.35f, -0.1f, n.y) * step01(-0.15f, 0.25f, gn(p * V(9.0f, 5.0f, 9.0f), 6981)) * 0.60f;
	const float t = 0.205f * e.tone * (1.0f + 0.24f * fbm(q * 13.0f, 3, 6982) + 0.17f * gn(q * 60.0f, 6983) + 0.30f * edge + 0.10f * worn) * mix(1.0f, 1.45f, vein) * mix(1.0f, 0.34f, cave), wet = step01(-0.15f, 0.25f, gn(p * 2.3f, 6984) + 0.3f * sat(flow));
	Paint c{V(1.0f + 0.04f * (rnd1(e.seed, 6985) - 0.5f), 1.0f, 0.97f) * t, mix(0.76f, 0.52f, wet), 0.35f + 0.55f * wet};
	c.alb = mix(c.alb, V(0.105f, 0.097f, 0.081f), silt); c.rough = mix(c.rough, 0.92f, silt);            // 缝里糊着的泥
	return c;
}
#include "stonework.hpp"
static float walk(v3 p) { if (AT.kind == 3) return -0.5f; if (AT.kind == 30) { int w; eggs(p, &w); return w >= 0 && EGGS[w].top < 8.0f ? p.y - EGGS[w].top : -0.5f; } return p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
