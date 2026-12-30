// 盖着的行李堆：一村人的箱子码在一处，拿一块旧油布盖着，两道绳勒在箱子跟箱子的缝里，绳头压着石头。箱角一个个顶出来，右边扣着的凳子把布顶出尖来。
// 右前角的油布早烂掉了，露出一只木箱；箱子前脸烂穿了一块，里头是空的。
#include "core.hpp"
static const box BOX{V(-1.62f, -0.03f, -0.92f), V(1.16f, 1.27f, 1.00f)};
static const float CELL = 0.0085f, LOW = 0.22f;
#define SEWN
#include "goods.hpp"
#include "rods.hpp"

struct bx { v3 c, r; float yaw, roll; int id; };
static const bx B[] = {
	{V(-0.330f, 0.265f, -0.040f), V(0.430f, 0.285f, 0.290f), 0.05f, 0.0f, 11}, {V(-0.290f, 0.745f, -0.070f), V(0.300f, 0.195f, 0.225f), -0.13f, 0.030f, 12}, {V(-0.440f, 1.030f, -0.060f), V(0.160f, 0.092f, 0.140f), 0.22f, -0.060f, 13},
	{V(0.540f, 0.215f, 0.020f), V(0.370f, 0.235f, 0.270f), -0.10f, 0.0f, 14}, {V(0.560f, 0.4680f, 0.040f), V(0.188f, 0.0170f, 0.150f), 0.24f, 0.0f, 15}, {V(-1.050f, 0.400f, -0.020f), V(0.190f, 0.420f, 0.225f), 0.14f, 0.055f, 16}};
static inline v3 in_box(v3 p, const bx& b) { return into(p - b.c, b.yaw, 0.0f, -b.roll); }
// 右边木箱上头扣着一只四条腿的凳子：腿朝天，把油布顶出尖来；右前那条腿从烂掉的布角里露着
static v3 st(float x, float y, float z) { return V(0.560f, 0.468f, 0.040f) + roty(V(x, y, z), -0.24f); }
static limb leg(int k) {
	float a = k & 1 ? 1.0f : -1.0f, b = k & 2 ? 1.0f : -1.0f, h_ = k == 0 ? 0.285f : 0.345f + 0.012f * (rnd1(k, 771) - 0.5f);           // 左后那条断短了一截
	return grow({st(a * 0.140f, 0.008f, b * 0.106f), st(a * 0.149f, 0.45f * h_, b * 0.115f), st(a * (0.160f + 0.006f * (rnd1(k, 772) - 0.5f)), h_, b * 0.126f)}, {0.0190f, 0.0178f, 0.0145f}, 61 + k, 0.95f + 0.2f * rnd1(k, 773));
}
static const limb LG[4] = {leg(0), leg(1), leg(2), leg(3)};
static const limb RUNG[3] = {grow({st(-0.150f, 0.175f, -0.112f), st(-0.152f, 0.172f, 0.114f)}, {0.0098f, 0.0090f}, 66, 1.1f), grow({st(0.150f, 0.186f, -0.112f), st(0.152f, 0.180f, 0.114f)}, {0.0098f, 0.0092f}, 67, 1.1f), grow({st(-0.150f, 0.174f, 0.004f), st(0.151f, 0.183f, -0.004f)}, {0.0095f, 0.0095f}, 68, 1.0f)};
static float legs(v3 p) {                                              // 只给落布的时候碰
	v3 l = roty(p - V(0.560f, 0.468f, 0.040f), 0.24f); if (std::fabs(l.x) > 0.26f || std::fabs(l.z) > 0.23f || l.y > 0.45f || l.y < -0.10f) return std::fmax(std::fmax(std::fabs(l.x) - 0.19f, std::fabs(l.z) - 0.15f), std::fmax(l.y - 0.37f, -l.y));
	float d = 9.0f; for (const limb& m : LG) { v3 a = m.k.q.front(), b = m.k.q.back(), ba = b - a, pa = p - a; float t = sat(dot(pa, ba) / dot(ba, ba)); d = std::fmin(d, len(pa - ba * t) - 0.0175f); } return d;
}
static float boxes(v3 p) {
	float d = 9.0f; for (const bx& b : B) d = std::fmin(d, brick(in_box(p, b), b.r, 0.012f));
	v3 l = p - V(-0.128f, 0.972f, -0.030f), r = V(0.118f, 0.066f, 0.150f), u = V(l.x / r.x, l.y / r.y, l.z / r.z); return std::fmin(std::fmin(d, legs(p)), (len(u) - 1.0f) * 0.066f);          // 最高那只箱子靠左，右边的台子上塞着一个软包袱：一级一级往下斜，正正一个圆顶立着像碑
}
// 看得见的那只箱子：四面横板，一块一块的
static inline float hollow(v3 l) { return brick(l - V(0.075f, -0.005f, 0.150f), V(0.215f, 0.180f, 0.098f), 0.010f); }        // 前脸后头掏空的一块
static hit crate(v3 p, const bx& b, int rows) {
	v3 l = in_box(p, b); hit h; float far = brick(l, b.r, 0.004f);
	if (far > 0.05f) { h.d = far - 0.01f; return h; }
	float bh = 2.0f * b.r.y / rows, v = (l.y + b.r.y) / bh; int i = (int)clampf(std::floor(v), 0.0f, rows - 1.0f); float gap = std::fmin(v - i, i + 1 - v) * bh; if ((i == 0 && v < 0.5f) || (i == rows - 1 && v > rows - 0.5f)) gap = 0.05f;
	float ex = std::fabs(l.x) - b.r.x, ey = std::fabs(l.y) - b.r.y, ez = std::fabs(l.z) - b.r.z; bool side = ex > ez, top = ey > std::fmax(ex, ez);
	h.id = b.id * 100 + i * 4 + (side ? 2 : 0) + ((side ? l.x : l.z) > 0); h.L = side ? b.r.z : b.r.x; h.W = bh * 0.5f; h.deep = 1.1f; h.tone = 0.8f + 0.4f * rnd1(h.id, 731);
	h.t = top ? l.x : side ? l.z : l.x; h.a = top ? l.z : l.y + b.r.y - (i + 0.5f) * bh; h.b = top ? l.y : side ? l.x : l.z;
	v3 r = b.r - V(0.004f * rnd1(h.id, 732), 0, 0.004f * rnd1(h.id, 733));
	h.d = brick(l, r, 0.005f) + 0.0020f * gn(V(l.x * 8.0f, l.y * 30.0f, l.z * 8.0f), 734);
	h.d = smax(h.d, 0.0022f - gap, 0.003f);
	if (b.id == 14) {
		float ho = hollow(l); h.d = smax(h.d, -ho, 0.003f); if (ho < 0.006f && l.z < b.r.z - 0.0235f) h.tone = 0.05f;               // 里头黑着
		// 中间那块板断在里头：两头是长长短短的茬，上下贴着板缝；底下那块也带掉一条
		float tooth = 0.022f * gn(V(l.y * 70.0f, 0.5f, l.x > 0.1f ? 3.5f : 7.5f), 746) + 0.012f * gn(V(l.y * 190.0f, 1.5f, l.x > 0.1f ? 3.5f : 7.5f), 747) + 0.25f * (l.y + 0.02f) * (l.x > 0.1f ? 1.0f : -0.6f);
		float o = std::fmax(std::fabs(l.x - 0.105f) - 0.130f - tooth, std::fmax(l.y - 0.0755f, -0.0775f - 0.030f * bell(l.x - 0.07f, 0.055f) - 0.006f * gn(V(l.x * 60.0f, 0.5f, 0), 748) - l.y)); o = std::fmax(o, 0.200f - l.z);
		h.d = smax(h.d, -o, 0.002f);
		for (float e : {-0.318f, 0.322f}) {                                      // 压条
			v3 m = l - V(e, 0.004f * (e > 0 ? 1.0f : -1.0f), b.r.z + 0.007f); hit k = h; k.id = 1490 + (e > 0); k.L = b.r.y; k.W = 0.032f; k.t = m.y; k.a = m.x; k.b = m.z; k.tone = 1.05f;
			k.d = brick(m, V(0.0310f + 0.002f * gn(V(l.y * 9.0f, e, 0), 749), b.r.y - 0.012f, 0.0100f), 0.004f); if (k.d < h.d) h = k;
			for (int i = 0; i < 3; i++) { hit n = nail(l, V(e + 0.010f * (i % 2 ? 1.0f : -1.0f), -0.150f + 0.155f * i, b.r.z + 0.0170f), V(0, 0, 1), 0.0072f, 760 + i + (e > 0 ? 4 : 0)); if (n.d < h.d) h = n; }
		}
	}
	return h;
}

// 两道绳：勒在缝里，在这个平面里绕着底下的箱子拉直（凸壳），油布让它勒进去
static const float TX[2] = {-0.705f, 0.205f};
struct hoop_ { std::vector<v3> p; outline o; };                          // p：从前头地上绕过顶到后头地上；x 存 z，y 存 y
static hoop_ taut(float x, float zf, float zb) {
	std::vector<v3> q; q.push_back(V(zf, 0.012f, 0)); q.push_back(V(zb, 0.012f, 0));
	for (int j = 0; j < 320; j++) { int first = 0; float last = 0; for (int i = -160; i <= 160; i++) if (boxes(V(x, j * 0.004f, i * 0.004f)) < 0.0f) { if (!first) { q.push_back(V(i * 0.004f, j * 0.004f, 0)); first = 1; } last = i * 0.004f; } if (first) q.push_back(V(last, j * 0.004f, 0)); }
	std::sort(q.begin(), q.end(), [](v3 a, v3 b) { return a.x < b.x || (a.x == b.x && a.y < b.y); });
	std::vector<v3> up; for (v3 e : q) { while (up.size() > 1) { v3 a = up[up.size() - 2], b = up.back(); if ((b.x - a.x) * (e.y - a.y) - (b.y - a.y) * (e.x - a.x) >= 0) up.pop_back(); else break; } up.push_back(e); }
	hoop_ h; h.p.assign(up.rbegin(), up.rend()); h.o.q = up; h.o.q.push_back(V(up.back().x, -0.5f, 0)); h.o.q.push_back(V(up.front().x, -0.5f, 0)); return h;
}
static const hoop_ HP[2] = {taut(TX[0], 0.600f, -0.560f), taut(TX[1], 0.620f, -0.540f)};

// 油布：一开头就顺着箱子一级一级折好（只在左右方向折，布没拉长），再让前后两头垂下来
static const float SP = 0.0235f, ST = 0.0085f;
static const v3 STEP[] = {V(-2.27f, 0.885f, 0), V(-0.775f, 0.885f, 0), V(-0.760f, 0.610f, 0), V(-0.650f, 0.610f, 0), V(-0.640f, 1.170f, 0), V(-0.232f, 1.170f, 0), V(-0.222f, 1.065f, 0), V(0.062f, 1.065f, 0),
	V(0.074f, 0.610f, 0), V(0.150f, 0.605f, 0), V(0.165f, 0.505f, 0), V(0.335f, 0.505f, 0), V(0.345f, 0.880f, 0), V(0.780f, 0.880f, 0), V(0.790f, 0.505f, 0), V(1.120f, 0.500f, 0)};
static float along(float s, v3* at) {                                // 顺着这条折线走 s 米到哪儿；答全长
	float l = 0; const int n = sizeof STEP / sizeof STEP[0]; if (at) *at = STEP[n - 1];
	bool got = !at; for (int i = 0; i + 1 < n; i++) { float d = len(STEP[i + 1] - STEP[i]); if (!got && s < l + d) { *at = mix(STEP[i], STEP[i + 1], std::fmax(s - l, 0.0f) / d); got = true; } l += d; }
	return l;
}
static const int NX = (int)(along(0, nullptr) / SP) + 1, NY = 122;
static const float MID = 0.5f * (NY - 1) * SP - 0.03f;                            // 布上哪一道搭在正中
// 右前角烂掉的那条边：大于 0 就没布了。t 顺着左右，a 顺着前后
static float gone(float t, float a) {
	float z = a - MID, u = t - 3.90f;                                              // u：从右头那道绳算起，往右多远
	float e = z - (0.800f - 0.640f * std::pow(sat(u / 1.02f), 0.90f)) - 9.0f * std::fmax(0.02f - u, 0.0f);
	return e + 0.045f * gn(V(t * 3.6f, a * 3.6f, 0.5f), 744) + 0.022f * gn(V(t * 11.0f, a * 11.0f, 0.5f), 745);
}
static const bool SOFT_ = (CLOTH_.soft = true);
static float solid(v3 p) { return boxes(p); }
static void cover() {
	sheet c; c.stiff = 0.50f; c.thick = 0.0175f; c.stretch = 0.2f; c.rub = 0.55f; c.floor_y = 0.010f; c.dt = 1.0f / 600.0f;
	c.flat(NX, NY, SP, V(0, 0, 0), V(1, 0, 0), V(0, 0, 1));
	for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) { v3 p; along(i * SP, &p); float z = j * SP - MID; p.z = z + 0.05f * (p.x + 0.3f); p.y += 0.004f * gn(V(p.x * 2.4f, 0.5f, z * 2.4f), 735); c.x[c.id(i, j)] = p; if (gone(i * SP, j * SP) > SP * 1.2f) c.hole[c.id(i, j)] = 1; }
	c.q = c.x;
	c.fall(2600, solid, [&](int t) {
		if (t == 1900) c.damp = 0.985f;
		float k = sat(t / 500.0f);
		#pragma omp parallel for schedule(static)
		for (int m = 0; m < NX * NY; m++) for (int e = 0; e < 2; e++) if (std::fabs(c.x[m].x - TX[e]) < 0.018f) {
			v3& p = c.x[m]; float d = HP[e].o.at(p.z, p.y) - 0.011f; if (d <= 0) continue;
			const float q = 0.004f; float gz = HP[e].o.at(p.z + q, p.y) - HP[e].o.at(p.z - q, p.y), gy = HP[e].o.at(p.z, p.y + q) - HP[e].o.at(p.z, p.y - q), l = std::sqrt(gz * gz + gy * gy) + 1e-9f, mv = std::fmin(d, 0.0020f * k + 0.0001f);
			p.z -= gz / l * mv; p.y -= gy / l * mv;
		}
	});
	CLOTH_.add(c, 0, 0, 2, 4); CLOTH_.take(0.0062f, 0.0066f, 0.009f);
}
static strand cord(int e) {
	std::vector<v3> c; const hoop_& h = HP[e];
	for (v3 q : h.p) c.push_back(V(TX[e] + 0.004f * gn(V(q.x * 3.0f, e, q.y * 3.0f), 736), q.y + 0.014f + 0.010f * step01(0.1f, 0.5f, q.y), q.x + (q.x > 0 ? 0.020f : -0.020f)));
	std::vector<v3> k; for (v3 q : c) if (k.empty() || len(q - k.back()) > 0.05f) k.push_back(q);         // 挨得太近的拐点并掉
	return route(k, 0.055f, 0.0125f, 41 + e, false, 0.003f, 1.15f);
}
static const strand C0 = cord(0), C1 = cord(1);
struct rock { v3 c, r; float yaw; int id; };
static const rock RK[] = {{V(-0.720f, 0.060f, 0.690f), V(0.128f, 0.072f, 0.084f), 0.3f, 81}, {V(0.222f, 0.050f, 0.705f), V(0.098f, 0.060f, 0.078f), -0.5f, 82}, {V(-1.390f, 0.045f, 0.250f), V(0.100f, 0.062f, 0.080f), 0.9f, 83}};
static hit stone(v3 p, const rock& k) {
	v3 l = roty(p - k.c, k.yaw); float far = len(l) - 0.20f; hit h; h.mat = STONE; h.id = k.id; h.t = l.x; h.a = l.y; h.b = l.z; h.tone = 0.50f; if (far > 0.05f) { h.d = far; return h; }
	plane f[9]; for (int i = 0; i < 9; i++) { float a = 0.7f * i + 0.5f * rnd1(k.id * 9 + i, 737), u = (i % 3 - 1) * 0.75f + 0.3f * (rnd1(k.id * 9 + i, 738) - 0.5f); v3 n = norm(V(std::cos(a), u, std::sin(a))); f[i] = {n, len(n * k.r) * (0.86f + 0.16f * rnd1(k.id * 9 + i, 739))}; }
	h.d = hull(l, f, 9, 0.028f) + 0.006f * fbm(l * 14.0f + V(k.id, 0, 0), 3, 740); return h;
}
static const v3 HN = V(0.866f, 0.262f, 0.0f);                                  // 露出来那只箱子右头的提手
static const strand GRIP = lay({V(0.880f, 0.268f, -0.032f), V(0.924f, 0.266f, -0.036f), V(0.950f, 0.242f, -0.024f), V(0.957f, 0.204f, 0.006f), V(0.956f, 0.190f, 0.044f), V(0.946f, 0.208f, 0.080f), V(0.926f, 0.252f, 0.106f), V(0.880f, 0.268f, 0.110f)}, 0.0110f, 44, 1.0f);

static const v3 PATCH[3] = {V(2.60f, 2.02f, 0.12f), V(1.18f, 1.96f, 0.10f), V(3.20f, 1.80f, 0.11f)};              // 补丁：布上哪儿、半宽
static float patch_at(const hit& q, float* hem) {                      // 1 在补丁里；hem 离边多远
	float b = -9.0f; for (int i = 0; i < 3; i++) { float x = q.t - PATCH[i].x, y = q.a - PATCH[i].y, c = std::cos(0.3f * i - 0.2f), s = std::sin(0.3f * i - 0.2f); b = std::fmax(b, std::fmin(PATCH[i].z - std::fabs(c * x + s * y), PATCH[i].z * 0.8f - std::fabs(-s * x + c * y)) + 0.004f * gn(V(q.t * 20.0f, q.a * 20.0f, i), 741)); }
	*hem = b; return step01(-0.001f, 0.001f, b);
}
static float stitched(const hit& q) {
	if (q.id != 1) return 0.0f;
	float e = std::fmin(std::fmin(q.t, (NX - 1) * SP - q.t), std::fmin(q.a, (NY - 1) * SP - q.a)), hem, in = patch_at(q, &hem), f = (q.t + q.a) / 0.026f; f = std::fabs(f - std::floor(f) - 0.5f);
	float seam_ = std::fmin(std::fabs(q.a - 0.95f), std::fabs(q.a - 1.90f));                         // 三幅布拼的，拼缝压了两道线
	return -0.0022f * in + 0.0014f * bell(hem - 0.012f, 0.003f) - 0.0022f * bell(hem - 0.012f, 0.0035f) * step01(0.28f, 0.18f, f) - 0.0024f * step01(0.026f, 0.023f, e) - 0.0026f * step01(0.013f, 0.010f, seam_) + 0.0016f * bell(seam_ - 0.007f, 0.0018f);
}
static void build(v3 p, hit& h) {
	put(h, crate(p, B[3], 3)); put(h, crate(p, B[4], 1));
	for (const limb& m : LG) put(h, branch(p, m, 0.0f));
	for (const limb& m : RUNG) put(h, branch(p, m, 0.0f));
	hit core; core.id = 9; core.tone = 0.05f; core.d = std::fmax(std::fmax(boxes(p) + 0.018f, -hollow(in_box(p, B[3]))), -p.y); core.t = p.x; core.a = p.y; core.b = p.z; put(h, core);
	hit c = cloth(p, CLOTH_, 1, 0.50f); c.deep = 0.06f;
	if (std::fabs(c.d) < 0.0079f && c.t + c.a > 0) { cut(c, std::fmin(c.t, (NX - 1) * SP - c.t) - 0.006f - 0.010f * gn(V(c.a * 9.0f, 0.5f, 0), 742) - 0.004f * gn(V(c.a * 50.0f, 0.5f, 0), 743), 0.003f); cut(c, std::fmin(c.a, (NY - 1) * SP - c.a) - 0.006f - 0.010f * gn(V(c.t * 9.0f, 3.5f, 0), 744) - 0.004f * gn(V(c.t * 50.0f, 3.5f, 0), 745), 0.003f);
		cut(c, -gone(c.t, c.a) - 0.006f * gn(V(c.t * 46.0f, c.a * 46.0f, 1.5f), 750) - 0.005f * gn(V(c.t * 130.0f, c.a * 130.0f, 1.5f), 751), 0.003f); }
	put(h, c);
	for (const strand* k : {&C0, &C1, &GRIP}) put(h, rope(p, *k));
	for (const rock& k : RK) put(h, stone(p, k));
	if (p.y < 0.10f) {
		float o = 9.0f; for (int i : {0, 3}) { v3 l = in_box(p, B[i]); o = std::fmin(o, len(V(std::fmax(std::fabs(l.x) - B[i].r.x, 0.0f), 0, std::fmax(std::fabs(l.z) - B[i].r.z, 0.0f)))); } if (o < 0.16f) put(h, silt(p, o - 0.004f, 0.026f, 0.090f, 95));
		for (const rock& k : RK) { float a = std::sqrt(sqr(p.x - k.c.x) + sqr(p.z - k.c.z)) - k.r.x * 0.85f; if (a < 0.12f) put(h, silt(p, std::fmax(a, -0.03f), 0.018f, 0.050f, 96)); }
	}
}
extern "C" void prepare() { cover(); cast(1.7f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return step01(0.18f, 0.03f, p.y + 0.05f * gn(p * V(5, 2, 5), 818) + 0.02f * gn(p * V(20, 6, 20), 819)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != CLOTH) return;
	float hem, in = patch_at(q, &hem), up = step01(0.35f, 0.85f, n.y + 0.2f * gn(p * 9.0f, 820)), crease = std::fabs(std::fmod(q.t + 0.02f * gn(V(q.a * 2.0f, 0.5f, 0), 821), 0.46f) - 0.23f);
	// 油布：涂过桐油，老了龟裂；折过的印子磨得发白，朝天的面淋得发黑发滑
	cell w = worley(V(q.t * 62.0f, q.a * 62.0f, 0.5f), 822); float craze = 0.7f * step01(0.16f, 0.04f, w.f2 - w.f1) * step01(-0.05f, 0.30f, gn(V(q.t * 3.0f, q.a * 3.0f, 2.5f), 823));
	c.alb = c.alb * mix(1.0f, 1.55f, bell(crease, 0.006f) * (0.4f + 0.8f * sat(gn(V(q.t * 30.0f, q.a * 6.0f, 0.5f), 824) + 0.4f))) * (1.0f - 0.35f * craze) * mix(1.0f, 1.45f, in) * mix(1.0f, 0.66f, up);
	c.rough = mix(mix(0.62f, 0.78f, in), 0.46f + 0.16f * gn(p * 14.0f, 825), 0.75f * up); c.damp = std::fmax(c.damp, 0.25f + 0.40f * up);
}
#include "goods_end.hpp"
