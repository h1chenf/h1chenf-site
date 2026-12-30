// 立箱：一只圆背的小箱子竖起来放，守箱笼的老人当凳子坐。锁扣是横着的（箱子本来躺着），顶上那头坐出一个窝，搭着块旧垫布，前头耷拉下来。
// 底下那道铁箍断了，一头弹出来。
#include "core.hpp"
static const box BOX{V(-0.36f, -0.03f, -0.34f), V(0.42f, 0.66f, 0.42f)};
static const float CELL = 0.0038f, LOW = 0.13f;
#define SEWN
#include "goods.hpp"

static const float H = 0.520f, X0 = -0.200f, XS = 0.062f, ZW = 0.188f, DX = 0.150f, Q = 1.5707963f;          // 高、背板在哪、箱身和盖子的缝在哪、半宽、圆背鼓出来多少
static inline v3 local(v3 p) { return into(p - V(0.0f, -0.045f, 0.0f), 0.40f, 0.020f, -0.060f); }
static float plan(float x, float z) {                                // 从上往下看的轮廓：左边方，右边圆
	if (x < XS) return std::fmax(std::fabs(z) - ZW, X0 - x);
	float a = (x - XS) / DX, b = z / ZW, e = std::sqrt(a * a + b * b); return (e - 1.0f) * (0.5f * (DX + ZW)) * mix(0.90f, 1.05f, std::fabs(b));
}
static const plank WALLS[] = {
	{V(-0.1390f, H / 2, ZW - 0.012f), V(H / 2, 0.0650f, 0.0125f), 0, 0, Q, 11, false, 0.005f}, {V(0.0000f, H / 2, ZW - 0.012f), V(H / 2, 0.0715f, 0.0125f), 0, 0, Q, 12, false, 0.006f, 0.003f},
	{V(-0.1250f, H / 2, -ZW + 0.012f), V(H / 2, 0.0800f, 0.0125f), 0, 0, Q, 13, false, 0.005f}, {V(0.0150f, H / 2, -ZW + 0.012f), V(H / 2, 0.0590f, 0.0125f), 0, 0, Q, 14, false, 0.005f},
	{V(X0 + 0.012f, H / 2, 0.088f), V(H / 2, 0.0125f, 0.0850f), 0, 0, Q, 15, true, 0.006f}, {V(X0 + 0.012f, H / 2, -0.090f), V(H / 2, 0.0125f, 0.0900f), 0, 0, Q, 16, true, 0.006f}};
static const int NS = 7;
static plank slat(int k) {                                          // 圆背：七条窄板拼的，每条朝一个方向
	float a0 = -Q + 3.14159265f * k / NS, a1 = a0 + 3.14159265f / NS; v3 p = V(XS + DX * std::cos(a0), 0, ZW * std::sin(a0)), q = V(XS + DX * std::cos(a1), 0, ZW * std::sin(a1)), d = q - p, m = (p + q) * 0.5f; float th = std::atan2(-d.x, d.z);
	return {V(m.x - 0.0105f * std::cos(th) + 0.003f * (rnd1(k, 731) - 0.5f), H / 2, m.z - 0.0105f * std::sin(th)), V(H / 2 - 0.002f * rnd1(k, 732), 0.0115f, len(d) * 0.5f - 0.0012f), th, 0, Q, 21 + k, true, 0.0045f, 0.0f, 0.0f, 0.9f, 0.90f + 0.2f * rnd1(k, 733)};
}
static const plank SLATS[NS] = {slat(0), slat(1), slat(2), slat(3), slat(4), slat(5), slat(6)};
static hit cap(v3 q, float y0, bool top) {                              // 两头的堵板：箱身一块，盖子一块
	hit h; h.id = top ? (q.x < XS ? 31 : 32) : 33; h.t = q.z; h.a = q.x + 0.07f; h.b = q.y - y0; h.L = 0.20f; h.W = 0.14f; h.deep = 0.8f;
	float d = smax(plan(q.x, q.z) - 0.004f, std::fabs(q.y - y0) - 0.0135f, 0.005f + 0.003f * gn(q * V(9, 0, 9), 734));
	if (top) {
		float r = std::sqrt(sqr((q.x + 0.030f) * 1.1f) + sqr(q.z - 0.020f)), bowl = 0.0195f * bell(r, 0.115f) + 0.010f * bell(std::sqrt(sqr(q.x + 0.02f) + sqr(q.z - ZW)), 0.060f);
		d = smax(d, q.y - (y0 + 0.0135f - bowl) - 0.0010f * gn(V(q.x * 24.0f, 0.5f, q.z * 9.0f), 735), 0.004f);
		d = smax(d, 0.0016f - std::fabs(q.x - XS), 0.002f);                       // 盖子跟箱身的缝
		for (float z : {-0.060f, 0.060f}) d = smax(d, 0.0125f - std::sqrt(sqr(q.x + 0.075f) + sqr(q.z - z)), 0.004f);          // 穿提手的两个眼
		h.worn = 0.95f * bell(r, 0.135f) + 0.6f * bell(std::sqrt(sqr(q.x + 0.02f) + sqr(q.z - ZW)), 0.07f); h.worn = sat(h.worn);
	}
	h.d = d; return h;
}
static hit band(v3 q, float y, float w, int id) {                      // 一道铁箍
	float D = plan(q.x, q.z), lift = 0.0f, over = -9.0f, th = std::atan2(q.z, q.x - XS + 0.04f);
	if (id == 73) { lift = 0.060f * sqr(step01(0.45f, -0.25f, th)) * (q.x > XS - 0.02f ? 1.0f : 0.0f) ; over = q.x > 0.0f && th < -0.34f && th > -1.35f ? (-0.34f - th) * 0.18f : -9.0f; }        // 底下那道从右后头断了，往外弹
	float d = std::fabs(D - 0.0028f - lift - 0.0007f * gn(q * 22.0f, 736)) - 0.0034f;
	d = smax(d, std::fabs(q.y - y - 0.0040f * gn(V(q.x * 5.0f, id, q.z * 5.0f), 737) + 0.15f * lift) - w * (1.0f + 0.10f * gn(V(q.x * 30.0f, id, q.z * 30.0f), 738)), 0.0022f);
	if (id != 73) over = 0.0022f - std::fabs(q.x - XS);                    // 盖子那半跟箱身那半是两截
	return iron(std::fmax(d, over), V(q.x + q.z, q.y, D), id, 0.25f);
}
static outline eye(float w, float top, float bot, int n = 12) {
	outline o;
	for (int i = 0; i <= n; i++) { float a = 3.14159265f * i / n; o.q.push_back(V(w * std::cos(a), top - w + w * std::sin(a), 0)); }
	for (int i = 1; i < n; i++) { float t = i / (float)n; o.q.push_back(V(-w * std::pow(1 - t, 0.75f), mix(top - w, bot, t), 0)); }
	o.q.push_back(V(0, bot, 0));
	for (int i = n - 1; i > 0; i--) { float t = i / (float)n; o.q.push_back(V(w * std::pow(1 - t, 0.75f), mix(top - w, bot, t), 0)); }
	return o;
}
static const outline PLATE = eye(0.044f, 0.050f, -0.088f);
static const v3 LK = V(XS - 0.042f, 0.262f, ZW);

// 垫布：真的落上去的
static const int NX = 50, NY = 62;
static const float SP = 0.0088f;
static float under(v3 q) {
	float r = std::sqrt(sqr((q.x + 0.030f) * 1.1f) + sqr(q.z - 0.020f)), top = q.y - (H + 0.0175f - 0.0195f * bell(r, 0.115f));
	return smax(smax(plan(q.x, q.z) - 0.004f, top, 0.008f), -q.y - 0.1f, 0.01f);
}
static void pad() {
	sheet c; c.stiff = 0.085f; c.thick = 0.0100f; c.stretch = 0.4f; c.rub = 0.75f; c.floor_y = -1.0f;
	float a = 0.22f; v3 ex = V(std::cos(a), 0, std::sin(a)), ez = V(-std::sin(a), 0, std::cos(a));
	c.flat(NX, NY, SP, V(-0.004f, H + 0.040f, 0.062f) - ex * (NX * SP * 0.5f) - ez * (NY * SP * 0.5f), ex, ez);
	c.fall(1500, under, [&](int t) { if (t == 900) c.damp = 0.985f; });
	CLOTH_.add(c); CLOTH_.take(0.0042f, 0.0031f);
}
struct quilt { float line, along, in, hem; };                            // line 离最近一行针脚多远；along 在这行上走到第几针；in 1 在补丁里；hem 离补丁边多远
static quilt sewn(const hit& q) {
	quilt u; float a = q.a + 0.0055f * gn(V(q.t * 8.0f, q.a * 3.0f, 2.5f), 744), v = a / 0.046f; int row = (int)std::floor(v);           // 手纳的：行距大，走得弯
	u.line = (v - row - 0.5f) * 0.046f; u.along = q.t / 0.0128f + 0.7f * rnd1(row, 745) + 0.25f * gn(V(q.t * 30.0f, row, 0.5f), 746);
	float x = q.t - 0.262f, y = q.a - 0.452f, c = std::cos(0.16f), s = std::sin(0.16f);                                                     // 前头耷拉下来那片上补过一块
	u.hem = std::fmin(0.047f - std::fabs(c * x + s * y), 0.039f - std::fabs(-s * x + c * y)) + 0.0018f * gn(V(q.t * 55.0f, q.a * 55.0f, 0.5f), 747); u.in = step01(-0.0008f, 0.0008f, u.hem); return u;
}
static float stitched(const hit& q) {                                   // 三层布纳在一起的：一针扎下去一个小坑，坑跟坑中间的布鼓着、起皱；边上包了一道
	float e = std::fmin(std::fmin(q.t, (NX - 1) * SP - q.t), std::fmin(q.a, (NY - 1) * SP - q.a)); quilt u = sewn(q);
	float f = std::fabs(u.along - std::floor(u.along) - 0.5f), dip = step01(0.10f, 0.34f, f), n = std::fabs(u.line);                       // dip 1 线扎下去的地方，0 露在面上的那一针
	float puff = 0.0027f * bell(n, 0.0092f) * mix(0.66f, 1.0f, dip) + 0.0009f * std::cos(6.2831853f * u.along) * bell(n - 0.006f, 0.0085f);
	float thread = -0.0013f * step01(0.0016f, 0.0008f, n) * step01(0.36f, 0.26f, f);                                                       // 露出来的线
	float crum = 0.0016f * gn(V(q.t * 34.0f, q.a * 15.0f, 3.5f), 748) + 0.0008f * gn(V(q.t * 80.0f, q.a * 44.0f, 5.5f), 749);
	float whip = (q.t * 1.0f + q.a * 1.0f) / 0.0105f; whip = std::fabs(whip - std::floor(whip) - 0.5f);
	float patch = -0.0017f * u.in + 0.0020f * bell(u.hem - 0.0045f, 0.0020f) * step01(0.16f, 0.30f, whip) - 0.0012f * step01(0.0062f, 0.0050f, std::fabs(u.hem - 0.001f)) * step01(0.20f, 0.12f, whip);
	return mix(puff + thread, 0.35f * puff, u.in) + crum + patch - 0.0019f * step01(0.019f, 0.015f, e) + 0.0016f * bell(e - 0.0205f, 0.0022f);
}
static void build(v3 p, hit& h) {
	v3 q = local(p);
	float D = plan(q.x, q.z), far = std::fmax(D, std::fmax(-q.y, q.y - H - 0.02f));
	hit w;
	if (far > 0.10f) { w.d = far - 0.03f; }
	else {
		for (const plank& b : WALLS) put(w, board(q, b));
		for (const plank& b : SLATS) put(w, board(q, b));
		put(w, cap(q, H + 0.004f, true)); put(w, cap(q, 0.0f, false));
		hit core; core.mat = WOOD; core.id = 9; core.tone = 0.2f; core.d = std::fmax(D + 0.014f, std::fmax(-q.y, q.y - H)); core.t = q.y; core.a = q.x; core.b = q.z; put(w, core);         // 里头填实，省得板缝透光
		cut(w, std::fmax(std::fabs(q.x - XS) - 0.0017f, std::fmax(-D - 0.012f, D - 0.05f)), 0.0015f);
		// 前脸下半截让脚后跟磕出来的一溜坑
		if (q.z > ZW - 0.03f && q.y < 0.32f) w.d += 0.0040f * step01(0.10f, 0.45f, gn(V(q.x * 34.0f, q.y * 40.0f, 0.5f), 739)) * bell(q.y - 0.175f, 0.050f) * bell(q.x + 0.05f, 0.10f);
	}
	put(h, w);
	if (far < 0.14f) {
		hit c = cloth(q, CLOTH_, 1, 0.86f);
		if (std::fabs(c.d) < 0.010f && c.t + c.a > 0) { cut(c, std::fmin(c.t, (NX - 1) * SP - c.t) - 0.004f - 0.003f * gn(V(c.a * 60.0f, 0.5f, 0), 742), 0.002f); cut(c, std::fmin(c.a, (NY - 1) * SP - c.a) - 0.004f - 0.003f * gn(V(c.t * 60.0f, 3.5f, 0), 743), 0.002f); }
		put(h, c);
	}
	if (far < 0.10f) {
		put(h, band(q, 0.424f, 0.0165f, 71)); put(h, band(q, 0.098f, 0.0165f, 73));
		for (int i = 0; i < 2; i++) for (int j = 0; j < 4; j++) {
			float y = i == 0 ? 0.424f : 0.098f, x = -0.165f + 0.066f * j;
			if (std::fabs(q.x - x) < 0.03f && std::fabs(q.y - y) < 0.03f) put(h, nail(q, V(x, y + 0.004f * (rnd1(i * 7 + j, 740) - 0.5f), ZW + 0.0062f), V(0, 0, 1), 0.0070f, 700 + i * 10 + j));
		}
		v3 l = q - LK;                                                        // 锁牌：原来尖头朝下，箱子竖起来它就横着了
		if (std::fabs(l.y) < 0.12f && l.x > -0.14f && l.x < 0.16f && l.z > -0.03f && l.z < 0.06f) {
			float o = PLATE.at(l.y, l.x), hole = std::sqrt(sqr(l.y) + sqr(l.x + 0.012f)) - 0.0068f;
			put(h, iron(smax(smax(o + 0.0016f * gn(q * 45.0f, 741), std::fabs(l.z - 0.0034f) - 0.0034f, 0.002f), -hole, 0.0015f), q, 80, 0.4f));
			float s = std::fmax(std::fabs(l.y + 0.002f) - 0.0165f * mix(1.0f, 0.75f, step01(0.05f, 0.0f, l.x)), std::fmax(0.012f - l.x, l.x - 0.128f));
			put(h, iron(smax(s, std::fabs(l.z - 0.0095f + 0.40f * std::fmax(l.x - 0.062f, 0.0f)) - 0.0032f, 0.002f), q, 81, 0.35f));              // 搭扣
			for (int i = 0; i < 3; i++) put(h, nail(q, LK + V(i == 0 ? -0.052f : 0.004f, i == 0 ? 0.0f : (i == 1 ? 0.030f : -0.030f), 0.0070f), V(0, 0, 1), 0.0066f, 801 + i));
		}
	}
	float away = std::fmax(D, -0.03f);
	if (p.y < 0.11f && away < 0.22f) put(h, silt(p, away - 0.006f, mix(0.022f, 0.040f, step01(-0.25f, 0.25f, p.x)), 0.110f, 95));
	if (h.d < 0.03f && p.y < 0.40f) {                                      // 背阴的左脚往上长的苔
		float cover = step01(0.55f, 1.0f, 0.75f * step01(0.26f, 0.02f, q.y) + 0.45f * step01(-0.05f, -0.22f, q.x) + 0.55f * gn(q * V(9, 6, 9), 816) + 0.25f * gn(q * V(24, 20, 24), 817) - 0.25f * step01(-0.05f, 0.1f, q.x));
		if (cover > 0.02f) put(h, cushion(h.d + 0.0035f - 0.0130f * cover * (0.7f + 0.5f * moss_up(q)), p, 90));
	}
}
extern "C" void prepare() { pad(); cast(1.6f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { v3 q = local(p); return step01(0.13f, 0.03f, q.y + 0.05f * gn(q * V(8, 2, 8), 818)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	v3 l = local(p);
	if (q.mat == CLOTH) {                                                    // 坐的地方磨薄了，油亮；边上那道包边颜色深
		float e = std::fmin(std::fmin(q.t, (NX - 1) * SP - q.t), std::fmin(q.a, (NY - 1) * SP - q.a)), up = step01(0.4f, 0.85f, n.y);
		quilt u = sewn(q); float dirt = bell(std::fabs(u.line), 0.0060f) * (1.0f - u.in);
		c.alb = c.alb * mix(1.0f, 0.55f, step01(0.020f, 0.016f, e)) * mix(1.0f, 0.74f, up) * (1.0f - 0.34f * dirt) * mix(1.0f, 1.32f, u.in) * (1.0f + 0.22f * gn(V(q.t * 9.0f, q.a * 9.0f, 6.5f), 750)); c.rough = mix(c.rough, 0.70f, 0.5f * up);
		return;
	}
	if (q.mat != WOOD) return;
	if (l.z > ZW - 0.03f) {                                                 // 锈顺着往下拖
		for (float y : {0.424f, 0.262f}) { float dy = y - 0.016f - l.y; if (dy > 0 && dy < 0.16f) c.alb = mix(c.alb, V(0.130f, 0.074f, 0.042f), 0.55f * step01(0.15f, 0.0f, dy) * sat(0.35f + 1.3f * gn(V(l.x * 70.0f, l.y * 2.5f, y * 9.0f), 823))); }
	}
	for (float z : {-0.060f, 0.060f}) if (l.y > H) c.alb = c.alb * mix(1.0f, 0.35f, step01(0.022f, 0.012f, std::sqrt(sqr(l.x + 0.075f) + sqr(l.z - z))));
}
#include "goods_end.hpp"
