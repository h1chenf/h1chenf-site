// 盖着的行李堆：一村人的箱子码在一处，拿一块旧油布盖着，两道绳勒住，绳头压着石头。箱角一个个顶出来；右边油布短了一截，露出底下一只木箱。
#include "core.hpp"
static const box BOX{V(-1.36f, -0.03f, -0.82f), V(1.30f, 1.32f, 0.92f)};
static const float CELL = 0.0085f, LOW = 0.22f;
#define SEWN
#include "goods.hpp"

struct bx { v3 c, r; float yaw; int id; };
static const bx B[] = {
	{V(-0.340f, 0.285f, -0.050f), V(0.420f, 0.300f, 0.300f), 0.07f, 11}, {V(-0.250f, 0.775f, -0.070f), V(0.330f, 0.195f, 0.235f), -0.16f, 12}, {V(-0.410f, 1.035f, -0.060f), V(0.165f, 0.068f, 0.140f), 0.30f, 13},
	{V(0.505f, 0.215f, 0.000f), V(0.360f, 0.230f, 0.275f), -0.10f, 14}, {V(0.430f, 0.545f, -0.050f), V(0.270f, 0.105f, 0.200f), 0.22f, 15}, {V(-0.985f, 0.110f, 0.040f), V(0.165f, 0.125f, 0.200f), 0.35f, 16}};
static inline v3 in_box(v3 p, const bx& b) { return roty(p - b.c, b.yaw); }
static float boxes(v3 p) { float d = 9.0f; for (const bx& b : B) d = std::fmin(d, brick(in_box(p, b), b.r, 0.012f)); return d; }
// 看得见的那只箱子：四面横板，一块一块的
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
	return h;
}

// 两道绳：在这个平面里绕着箱子拉直（凸壳），油布让它勒进去
static const float TX[2] = {-0.560f, 0.250f};
struct hoop_ { std::vector<v3> p; outline o; };                          // p：从前头地上绕过顶到后头地上；x 存 z，y 存 y
static hoop_ taut(float x, float zf, float zb) {
	std::vector<v3> q; q.push_back(V(zf, 0.012f, 0)); q.push_back(V(zb, 0.012f, 0));
	for (const bx& b : B) for (int k = 0; k < 720; k++) {                      // 箱子跟这个平面的交线上取点
		float a = k * 6.2831853f / 720; v3 e = V(std::cos(a), 0, std::sin(a)); float m = std::fmin(b.r.x / std::fmax(std::fabs(e.x), 1e-5f), b.r.z / std::fmax(std::fabs(e.z), 1e-5f)); v3 w = roty(e * m, -b.yaw) + b.c;
		if (std::fabs(w.x - x) < 0.006f) for (float s : {-1.0f, 1.0f}) q.push_back(V(w.z, b.c.y + s * b.r.y, 0));
	}
	std::sort(q.begin(), q.end(), [](v3 a, v3 b) { return a.x < b.x || (a.x == b.x && a.y < b.y); });
	std::vector<v3> up; for (v3 e : q) { while (up.size() > 1) { v3 a = up[up.size() - 2], b = up.back(); if ((b.x - a.x) * (e.y - a.y) - (b.y - a.y) * (e.x - a.x) >= 0) up.pop_back(); else break; } up.push_back(e); }
	hoop_ h; h.p.assign(up.rbegin(), up.rend()); h.o.q = up; h.o.q.push_back(V(up.back().x, -0.5f, 0)); h.o.q.push_back(V(up.front().x, -0.5f, 0)); return h;
}
static const hoop_ HP[2] = {taut(TX[0], 0.560f, -0.560f), taut(TX[1], 0.600f, -0.540f)};

static const int NX = 138, NY = 104;
static const float SP = 0.0205f, ST = 0.0085f;
static float solid(v3 p) { return boxes(p); }
static void cover() {
	sheet c; c.stiff = 0.55f; c.thick = 0.0175f; c.stretch = 0.2f; c.rub = 0.62f; c.floor_y = 0.010f; c.dt = 1.0f / 600.0f;
	float a = -0.07f; v3 ex = V(std::cos(a), 0, std::sin(a)), ez = V(-std::sin(a), 0, std::cos(a));
	c.flat(NX, NY, SP, V(-0.205f, 1.150f, 0.020f) - ex * (NX * SP * 0.5f) - ez * (NY * SP * 0.5f), ex, ez);
	for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) { v3& p = c.x[c.id(i, j)]; p.y += 0.020f * gn(V(p.x * 2.4f, 0.5f, p.z * 2.4f), 735); }
	c.q = c.x;
	c.fall(2600, solid, [&](int t) {
		float k = sat((t - 700) / 700.0f); if (t == 1900) c.damp = 0.985f; if (k <= 0) return;
		#pragma omp parallel for schedule(static)
		for (int m = 0; m < NX * NY; m++) for (int e = 0; e < 2; e++) if (std::fabs(c.x[m].x - TX[e]) < 0.016f) {
			v3& p = c.x[m]; float d = HP[e].o.at(p.z, p.y) - 0.011f; if (d <= 0) continue;
			const float q = 0.004f; float gz = HP[e].o.at(p.z + q, p.y) - HP[e].o.at(p.z - q, p.y), gy = HP[e].o.at(p.z, p.y + q) - HP[e].o.at(p.z, p.y - q), l = std::sqrt(gz * gz + gy * gy) + 1e-9f, mv = std::fmin(d, 0.0016f * k + 0.0001f);
			p.z -= gz / l * mv; p.y -= gy / l * mv;
		}
	});
	CLOTH_.add(c); CLOTH_.take(0.0062f, 0.0078f, 0.009f);
}
static strand cord(int e) {
	std::vector<v3> c; const hoop_& h = HP[e];
	for (v3 q : h.p) c.push_back(V(TX[e] + 0.004f * gn(V(q.x * 3.0f, e, q.y * 3.0f), 736), q.y + 0.014f + 0.010f * step01(0.1f, 0.5f, q.y), q.x + (q.x > 0 ? 0.020f : -0.020f)));
	std::vector<v3> k; for (v3 q : c) if (k.empty() || len(q - k.back()) > 0.05f) k.push_back(q);         // 挨得太近的拐点并掉
	return route(k, 0.055f, 0.0125f, 41 + e, false, 0.003f, 1.15f);
}
static const strand C0 = cord(0), C1 = cord(1);
struct rock { v3 c, r; float yaw; int id; };
static const rock RK[] = {{V(-0.575f, 0.060f, 0.655f), V(0.150f, 0.082f, 0.095f), 0.3f, 81}, {V(0.268f, 0.050f, 0.690f), V(0.115f, 0.068f, 0.088f), -0.5f, 82}, {V(-1.120f, 0.045f, 0.330f), V(0.100f, 0.062f, 0.080f), 0.9f, 83}};
static hit stone(v3 p, const rock& k) {
	v3 l = roty(p - k.c, k.yaw); float far = len(l) - 0.20f; hit h; h.mat = STONE; h.id = k.id; h.t = l.x; h.a = l.y; h.b = l.z; h.tone = 0.62f; if (far > 0.05f) { h.d = far; return h; }
	plane f[9]; for (int i = 0; i < 9; i++) { float a = 0.7f * i + 0.5f * rnd1(k.id * 9 + i, 737), u = (i % 3 - 1) * 0.75f + 0.3f * (rnd1(k.id * 9 + i, 738) - 0.5f); v3 n = norm(V(std::cos(a), u, std::sin(a))); f[i] = {n, len(n * k.r) * (0.86f + 0.16f * rnd1(k.id * 9 + i, 739))}; }
	h.d = hull(l, f, 9, 0.028f) + 0.006f * fbm(l * 14.0f + V(k.id, 0, 0), 3, 740); return h;
}
static const v3 HN = V(0.866f, 0.262f, 0.0f);                                  // 露出来那只箱子右头的提手
static const strand GRIP = lay({in_box(V(0, 0, 0), B[3]) * 0.0f + V(0.838f, 0.268f, -0.052f), V(0.878f, 0.266f, -0.056f), V(0.902f, 0.242f, -0.044f), V(0.908f, 0.204f, -0.014f), V(0.908f, 0.190f, 0.024f), V(0.900f, 0.208f, 0.060f), V(0.884f, 0.252f, 0.086f), V(0.846f, 0.268f, 0.090f)}, 0.0110f, 44, 1.0f);

static const v3 PATCH[3] = {V(1.62f, 1.52f, 0.13f), V(0.72f, 1.66f, 0.10f), V(2.20f, 1.20f, 0.11f)};              // 补丁：布上哪儿、半宽
static float patch_at(const hit& q, float* hem) {                      // 1 在补丁里；hem 离边多远
	float b = -9.0f; for (int i = 0; i < 3; i++) { float x = q.t - PATCH[i].x, y = q.a - PATCH[i].y, c = std::cos(0.3f * i - 0.2f), s = std::sin(0.3f * i - 0.2f); b = std::fmax(b, std::fmin(PATCH[i].z - std::fabs(c * x + s * y), PATCH[i].z * 0.8f - std::fabs(-s * x + c * y)) + 0.004f * gn(V(q.t * 20.0f, q.a * 20.0f, i), 741)); }
	*hem = b; return step01(-0.001f, 0.001f, b);
}
static float stitched(const hit& q) {
	if (q.id != 1) return 0.0f;
	float e = std::fmin(std::fmin(q.t, (NX - 1) * SP - q.t), std::fmin(q.a, (NY - 1) * SP - q.a)), hem, in = patch_at(q, &hem), f = (q.t + q.a) / 0.026f; f = std::fabs(f - std::floor(f) - 0.5f);
	float seam_ = std::fmin(std::fabs(q.a - 0.69f), std::fabs(q.a - 1.40f));                         // 三幅布拼的，拼缝压了两道线
	return -0.0022f * in + 0.0014f * bell(hem - 0.012f, 0.003f) - 0.0022f * bell(hem - 0.012f, 0.0035f) * step01(0.28f, 0.18f, f) - 0.0024f * step01(0.026f, 0.023f, e) - 0.0026f * step01(0.013f, 0.010f, seam_) + 0.0016f * bell(seam_ - 0.007f, 0.0018f);
}
static void build(v3 p, hit& h) {
	put(h, crate(p, B[3], 3)); put(h, crate(p, B[0], 4));
	hit core; core.id = 9; core.tone = 0.10f; core.d = std::fmax(boxes(p) + 0.018f, -p.y); core.t = p.x; core.a = p.y; core.b = p.z; put(h, core);
	hit c = cloth(p, CLOTH_, 1, 0.40f);
	if (std::fabs(c.d) < 0.0079f && c.t + c.a > 0) { cut(c, std::fmin(c.t, (NX - 1) * SP - c.t) - 0.006f - 0.010f * gn(V(c.a * 9.0f, 0.5f, 0), 742) - 0.004f * gn(V(c.a * 50.0f, 0.5f, 0), 743), 0.003f); cut(c, std::fmin(c.a, (NY - 1) * SP - c.a) - 0.006f - 0.010f * gn(V(c.t * 9.0f, 3.5f, 0), 744) - 0.004f * gn(V(c.t * 50.0f, 3.5f, 0), 745), 0.003f); }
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
	cell w = worley(V(q.t * 30.0f, q.a * 30.0f, 0.5f), 822); float craze = step01(0.10f, 0.03f, w.f2 - w.f1) * step01(-0.05f, 0.30f, gn(V(q.t * 3.0f, q.a * 3.0f, 2.5f), 823));
	c.alb = c.alb * mix(1.0f, 1.55f, bell(crease, 0.006f) * (0.4f + 0.8f * sat(gn(V(q.t * 30.0f, q.a * 6.0f, 0.5f), 824) + 0.4f))) * (1.0f - 0.35f * craze) * mix(1.0f, 1.45f, in) * mix(1.0f, 0.66f, up);
	c.rough = mix(mix(0.62f, 0.78f, in), 0.46f + 0.16f * gn(p * 14.0f, 825), 0.75f * up); c.damp = std::fmax(c.damp, 0.25f + 0.40f * up);
}
#include "goods_end.hpp"
