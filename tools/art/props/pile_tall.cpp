// 寄居巷头一家门口：刚到的。底下一口宽箱，上头立着抽屉柜，再压一只皮箱，椅子倒扣在顶上；柜子旁边空出来的那一格里，搁着一把小椅子，跟大的是同一双手做的。
// 绳子从箱角拉到箱角，还绷着；箱缝上交叉的封条一条没断。他们以为住两天就走。
#include "core.hpp"
static const box BOX{V(-0.60f, -0.03f, -0.42f), V(0.52f, 1.64f, 0.46f)};
static const float CELL = 0.0048f, LOW = 0.05f;
#define OWNED
#include "case.hpp"

static const v3 RA = V(0.370f, 0.165f, 0.230f), RM = V(0.158f, 0.292f, 0.165f), RB = V(0.282f, 0.084f, 0.176f);
static const seat SA{V(0.0f, 0.172f, 0.0f), 0.17f, -0.012f, -0.012f};                            // 宽箱
static const seat SM{out_(V(-0.128f, RA.y + 0.012f + RM.y, -0.022f), SA), 0.30f, -0.018f, 0.030f};      // 抽屉柜，往左歪一点
static const seat SB{out_(V(0.062f, RM.y + 0.012f + RB.y, 0.010f), SM), 0.10f, 0.015f, 0.012f};           // 皮箱，右头悬在外面
static const chair BIG{seat{out_(V(-0.118f, RB.y + 0.013f, 0.100f), SB), 0.93f, 3.14159f - 0.02f, 0.050f}, 1.0f, 1.0f, 200};
static const chair KID{seat{out_(V(0.206f, RA.y + 0.012f + 0.430f * 0.55f, 0.010f), SA), -0.98f, 0.0f, 0.0f}, 0.55f, 1.20f, 260};
static v3 A_(float x, float y, float z) { return out_(V(x, y, z), SA); }
static v3 M_(float x, float y, float z) { return out_(V(x, y, z), SM); }
static v3 B_(float x, float y, float z) { return out_(V(x, y, z), SB); }
static v3 C_(float x, float y, float z) { return BIG.world(V(x, y, z)); }

// ---- 宽箱：横板，盖子一掌深，前脸交叉的封条 ----
static const float LIDA = 0.082f;
static const outline LOCK = eye(0.0290f, 0.0400f, -0.0480f), KEY_ = eye(0.0064f, 0.0116f, -0.0165f, 8);
static void wide(v3 p, hit& h) {
	v3 l = in_(p, SA); float far = brick(l, RA + V(0.02f, 0.02f, 0.02f), 0.0f); if (far > 0.10f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	const float TH = 0.0115f, yb = 0.5f * (LIDA - RA.y), hb = 0.5f * (LIDA + RA.y) - 0.0012f, yl = 0.5f * (LIDA + RA.y), hl = 0.5f * (RA.y - LIDA) - 0.0012f, G = 0.0070f; bool f = l.z > 0, r = l.x > 0;
	{ v3 m = f ? V(l.x, l.y - yb, l.z - RA.z) : V(-l.x, l.y - yb, -l.z - RA.z), n = m; n.y = l.y - yl; n.z -= G; wall(h, m, RA.x, hb, 2, false, f ? 11 : 13, TH, 0.46f, 0.78f); wall(h, n, RA.x + G, hl, 1, false, f ? 15 : 16, TH, 0.46f, 0.92f); }
	{ v3 m = r ? V(-l.z, l.y - yb, l.x - RA.x) : V(l.z, l.y - yb, -l.x - RA.x), n = m; n.y = l.y - yl; n.z -= G; wall(h, m, RA.z - 0.020f, hb, 2, false, r ? 17 : 19, TH, 0.50f, 0.74f); wall(h, n, RA.z + G - 0.022f, hl, 1, false, r ? 21 : 22, TH, 0.50f, 0.90f); }
	wall(h, l.y > 0 ? V(l.x, -l.z, l.y - RA.y - 0.0060f) : V(l.x, l.z, -l.y - RA.y), RA.x + (l.y > 0 ? G + 0.004f : -0.02f), RA.z + (l.y > 0 ? G + 0.004f : -0.02f), 3, false, l.y > 0 ? 23 : 26, l.y > 0 ? 0.0100f : TH, 0.50f, 0.95f);
	{ hit c; c.id = 9; c.tone = 0.25f; c.d = brick(l, RA - V(0.022f, 0.022f, 0.022f), 0.002f); c.t = l.x; c.a = l.y; c.b = l.z; put(h, c); }
	// 角上的铁：从前脸折到两头，剪成一片叶子尖
	for (float g : {-1.0f, 1.0f}) {
		float x = RA.x - g * l.x, y = l.y + RA.y - 0.050f, b = std::fmax(l.z - RA.z, -x); if (l.z < RA.z - 0.14f || x > 0.16f || x < -0.03f || std::fabs(y) > 0.06f) continue;
		bool on_front = l.z - RA.z > -x; float along = on_front ? x : RA.z - l.z, e = std::fmax(std::fabs(y) - 0.0180f * step01(0.112f, 0.070f, along), along - 0.108f);
		put(h, iron(smax(std::fabs(b) - 0.0026f, e, 0.0012f), V(along, y, b), 71 + (g > 0), 0.2f)); for (int j = 0; j < 2; j++) put(h, nail(l, V(g * (RA.x - 0.022f - 0.040f * j), -RA.y + 0.050f, RA.z + 0.0020f), V(0, 0, 1), 0.0054f, 710 + j + (g > 0 ? 2 : 0)));
	}
	if (l.z > RA.z - 0.03f && std::fabs(l.x - 0.040f) < 0.09f && l.y > -0.06f) {      // 锁片在箱身上，搭扣从盖子上搭下来
		v3 k = V(l.x - 0.040f, l.y - 0.022f, l.z - RA.z - 0.0008f); float lk = LOCK.at(k.x, k.y), d = smax(lk, std::fabs(k.z) - 0.0030f - 0.0014f * bell(lk, 0.006f), 0.0014f); d = smax(d, -std::fmax(KEY_.at(k.x, k.y + 0.014f), 0.0005f - k.z), 0.001f);
		put(h, iron(d, k, 73, 0.35f)); put(h, iron(brick(V(k.x, l.y - 0.086f, k.z - 0.0085f), V(0.0125f, 0.0540f, 0.0030f), 0.0016f), k, 74, 0.4f)); put(h, nail(l, V(0.040f, 0.122f, RA.z + 0.0190f), V(0, 0, 1), 0.0060f, 720));
	}
	if (l.z > RA.z - 0.02f) { v3 m = V(l.x, l.y, l.z - RA.z - G * step01(LIDA - 0.004f, LIDA + 0.001f, l.y)); put(h, seal(m, 0.222f, 0.052f, 0.80f, 0.130f, 0.0145f, 51)); put(h, seal(m - V(0, 0, 0.0012f), 0.226f, 0.050f, -0.74f, 0.124f, 0.0145f, 52, 0.30f)); }
}
// ---- 抽屉柜：三只抽屉，一只比一只高，木头钮 ----
static const float DY[4] = {-0.262f, -0.052f, 0.118f, 0.262f};
static void drawers(v3 p, hit& h) {
	v3 l = in_(p, SM); float far = brick(l, RM + V(0.03f, 0.02f, 0.03f), 0.0f); if (far > 0.10f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	const float TH = 0.0100f; bool r = l.x > 0;
	wall(h, r ? V(-l.z, l.y, l.x - RM.x) : V(l.z, l.y, -l.x - RM.x), RM.z, RM.y, 2, true, r ? 111 : 113, TH, 0.44f, 0.82f);                                      // 两边的板，竖纹
	if (l.z < 0) wall(h, V(-l.x, l.y, -l.z - RM.z + 0.004f), RM.x - 0.018f, RM.y - 0.012f, 2, true, 115, 0.006f, 0.6f, 0.7f);
	put(h, board(l, {V(0, RM.y + 0.002f, 0.004f), V(RM.x + 0.016f, 0.0100f, RM.z + 0.012f), 0, 0, 0, 118, true, 0.0055f, 0.001f, 0.001f})); put(h, board(l, {V(0, -RM.y + 0.014f, 0.0f), V(RM.x - 0.019f, 0.0130f, RM.z - 0.004f), 0, 0, 0, 119, true, 0.004f}));
	if (l.z > 0) {
		{ hit k = board(l, {V(0, RM.y - 0.0215f, RM.z - 0.0125f), V(RM.x - 0.0200f, 0.0145f, 0.0105f), 0, 0, 0, 123, false, 0.004f}); k.deep = 0.4f; put(h, k); }      // 最上头那只抽屉顶上的横档
		for (int i = 1; i < 3; i++) put(h, board(l, {V(0, DY[i], RM.z - 0.030f), V(RM.x - 0.019f, 0.0075f, 0.0270f), 0, 0, 0, 120 + i, true, 0.003f}));
		for (int i = 0; i < 3; i++) {
			float y0 = DY[i] + (i ? 0.0090f : 0.0030f), y1 = DY[i + 1] - 0.0090f, out = i == 1 ? 0.0050f : i == 2 ? -0.0030f : -0.0045f, c = 0.5f * (y0 + y1); hit k = board(l, {V(0, c, RM.z - 0.0125f + out), V(RM.x - 0.0215f, 0.5f * (y1 - y0) - 0.0010f, 0.0100f), i == 1 ? 0.022f : 0.0f, 0, i == 1 ? 0.008f : 0.0f, 124 + i, false, 0.0045f}); k.deep = 0.40f; k.tone = i == 1 ? 1.05f : 0.95f; put(h, k);
			for (float g : {-1.0f, 1.0f}) { v3 e = l - V(g * 0.072f, c + 0.004f, RM.z + out); float q = std::sqrt(e.x * e.x + e.y * e.y), kn = std::fmin(smax(q - 0.0062f, std::fabs(e.z) - 0.012f, 0.002f), std::sqrt(q * q + sqr((e.z - 0.0155f) * 1.35f)) - 0.0128f); if (i == 0 && g > 0) kn = 9.0f; hit t; t.id = 130 + i * 2 + (g > 0); t.d = kn; t.t = e.z; t.a = e.x; t.b = e.y; t.L = 0.03f; t.W = 0.012f; t.deep = 0.2f; t.tone = 0.72f; t.worn = 0.8f; put(h, t); }      // 有一只钮早掉了，换过一截绳扣
		}
		v3 e = l - V(0.072f, 0.5f * (DY[0] + DY[1]), RM.z - 0.002f); float ring = std::sqrt(sqr(std::sqrt(sqr(e.x * 1.2f) + sqr(e.y + 0.016f)) - 0.0165f) + sqr(e.z - 0.004f - 0.12f * std::fabs(e.y))) - 0.0036f; hit t; t.mat = ROPE; t.id = 139; t.d = ring; t.W = 0.0036f; t.t = std::atan2(e.y + 0.016f, e.x) * 0.0165f; t.a = std::atan2(e.z, std::sqrt(e.x * e.x + sqr(e.y + 0.016f)) - 0.0165f); t.L = 9; put(h, t);
	}
	hit c; c.id = 109; c.tone = 0.18f; c.d = brick(l, RM - V(0.019f, 0.019f, 0.028f), 0.002f); c.t = l.y; c.a = l.x; c.b = l.z; put(h, c);
}
// ---- 皮箱：木头里子蒙的皮，盖沿钉一溜泡钉 ----
static const float LIDY = 0.030f;
static void pelt(v3 p, hit& h) {
	v3 l = in_(p, SB); float far = brick(l, RB + V(0.02f, 0.02f, 0.02f), 0.0f); if (far > 0.09f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	bool lid = l.y > LIDY; v3 r = RB + V(lid ? 0.0045f : 0.0f, 0, lid ? 0.0045f : 0.0f); float puff = 0.0045f * gn(l * V(5.0f, 7.0f, 5.0f), 756) + 0.0030f * bell(l.x, 0.16f) * step01(0.05f, 0.09f, l.y);
	float d = brick(l, r + V(puff, puff, puff), 0.0150f); d = smax(d, 0.0014f - std::fabs(l.y - LIDY), 0.0030f); bool front = std::fabs(l.z) - RB.z > std::fabs(l.x) - RB.x; put(h, own(d, front ? l.x : l.z, l.y, front ? l.z : l.x, lid ? 61 : 62));
	float side = front ? l.x : l.z, lim = (front ? RB.x : RB.z) - 0.012f, step = 0.0310f; int i = (int)std::floor(side / step + 0.5f);
	if (std::fabs(side) < lim + 0.02f && std::fabs(l.y - LIDY - 0.0130f) < 0.03f && std::fabs(i * step) < lim) {      // 泡钉
		float s = front ? (l.z > 0 ? 1.0f : -1.0f) : (l.x > 0 ? 1.0f : -1.0f); v3 c = front ? V(i * step, LIDY + 0.0130f, s * (RB.z + 0.0060f)) : V(s * (RB.x + 0.0060f), LIDY + 0.0130f, i * step); if (rnd1(i + (front ? 40 : 80) + (s > 0 ? 200 : 0), 741) > 0.10f) put(h, nail(l, c, front ? V(0, 0, s) : V(s, 0, 0), 0.0064f, 640 + ((i + 20) & 31)));
	}
	if (std::fabs(l.x - 0.102f) < 0.05f && l.z > RB.z - 0.02f) { v3 k = V(l.x - 0.102f, l.y - 0.004f, l.z - RB.z - 0.0040f); put(h, iron(smax(LOCK.at(k.x * 1.25f, k.y * 1.25f) * 0.8f, std::fabs(k.z) - 0.0030f, 0.0012f), k, 75, 0.3f)); put(h, iron(brick(k - V(0, 0.040f, 0.0040f), V(0.0100f, 0.0300f, 0.0028f), 0.0014f), k, 76, 0.3f)); }
}

// ---- 绳：左右一大圈从箱角拉到箱角，前后一大圈，拦腰两圈把倒挂的椅背捆在柜子上，椅子腿上再斜着拉一道 ----
static const float R = 0.0082f, o = R * 0.9f;
static const strand SIDE_ = route({A_(RA.x + 0.008f + o, -RA.y - o, 0.030f), A_(RA.x + 0.012f + o, RA.y + 0.016f, 0.030f), B_(RB.x + o, -RB.y - 0.002f, 0.030f), B_(RB.x + 0.004f + o, RB.y + 0.010f, 0.030f), B_(-RB.x - 0.004f - o, RB.y + 0.010f, 0.012f), B_(-RB.x - o, -RB.y - 0.002f, 0.012f), A_(-RA.x - 0.012f - o, RA.y + 0.016f, 0.020f), A_(-RA.x - 0.008f - o, -RA.y - o, 0.020f)}, 0.014f, R, 101, true, 0.0008f);
static const strand FORE = route({A_(-0.098f, -RA.y - o, RA.z + o), A_(-0.100f, RA.y + 0.014f, RA.z + 0.012f + o), B_(-0.120f, -RB.y, RB.z + o), B_(-0.118f, RB.y + 0.012f, RB.z + o), C_(0.02f, -0.016f, 0.19f), B_(-0.130f, RB.y + 0.012f, -RB.z - o), B_(-0.130f, -RB.y, -RB.z - o), A_(-0.110f, RA.y + 0.014f, -RA.z - 0.012f - o), A_(-0.110f, -RA.y - o, -RA.z - o)}, 0.014f, R, 102, true, 0.0008f);
static strand hoop(float y, float dy, int id) {                          // 从两根椅背柱子外头绕过去
	float cy = 0.40f - y, z = BIG.hz(cy) - 0.028f - o; return route({C_(-0.172f, cy, z), C_(0.172f, cy, z), M_(RM.x + o, y - 0.02f + dy, RM.z + 0.014f + o), M_(RM.x + o, y - 0.02f + dy, -RM.z - o), M_(-RM.x - o, y + dy, -RM.z - o)}, 0.016f, R, id, true, 0.0008f);
}
static const strand H1 = hoop(-0.044f, 0.0f, 103), H2 = hoop(-0.062f, -0.004f, 104);
// 绳在一根棍子上缠两道，再走开
static strand wrap_(v3 c, v3 d, float rad, v3 from, float turns, int id) {
	d = norm(d); v3 u = norm(from - d * dot(from, d)), w = cross(d, u); std::vector<v3> q; int n = (int)(turns * 12); for (int i = 0; i <= n; i++) { float a = 6.2831853f * turns * i / n; q.push_back(c + (u * std::cos(a) + w * std::sin(a)) * (rad + R * 0.85f) + d * ((i / (float)n - 0.5f) * turns * 2.05f * R)); } strand k; k.r = R; k.id = id; k.q = q; return k.finish();
}
static const v3 LEG = C_(0.2025f, -0.240f, 0.1845f), LEGD = C_(0.2055f, -0.40f, 0.1905f) - C_(0.201f, -0.20f, 0.183f);
static const strand TIE = route({LEG + norm(V(0.2f, 0, 1)) * 0.022f, B_(RB.x + 0.004f + o, RB.y + 0.012f, 0.052f), B_(RB.x + o, -RB.y, 0.056f), A_(RA.x + 0.012f + o, RA.y + 0.016f, 0.062f), A_(RA.x + 0.008f + o, -0.02f, 0.066f)}, 0.012f, R, 105, false, 0.0006f), WRAP = wrap_(LEG, LEGD, 0.0145f, V(0.2f, 0, 1), 2.25f, 106);
static const v3 KN = A_(-0.099f, RA.y + 0.115f, RA.z + 0.004f);
static const strand KNOT = trefoil(KN, V(-0.2f, 0.1f, 1.0f), V(0.3f, 1, 0), 0.024f, R, 107, 1.0f, 0.60f, 0.4f), TAIL = lay({KN + V(0.006f, -0.014f, 0.006f), KN + V(0.020f, -0.048f, 0.016f), KN + V(0.024f, -0.105f, 0.022f), KN + V(0.034f, -0.170f, 0.020f), KN + V(0.030f, -0.236f, 0.022f)}, R * 0.96f, 108, 0.96f, 0.9f), EAR = lay({KN + V(-0.008f, 0.010f, 0.006f), KN + V(-0.036f, 0.022f, 0.022f), KN + V(-0.064f, -0.006f, 0.020f), KN + V(-0.050f, -0.034f, 0.012f), KN + V(-0.010f, -0.014f, 0.010f)}, R * 0.96f, 109, 0.98f);
static const std::vector<const strand*> CORDS = {&SIDE_, &FORE, &H1, &H2, &TIE, &WRAP, &KNOT, &TAIL, &EAR};
static bool sew() { for (const strand* k : CORDS) THIN.push_back(thread(*k, 0.0022f, 5)); return true; }
static const bool SEWN_ = sew();
static float foot_away(v3 p) { v3 l = in_(p, SA); return len(V(std::fmax(std::fabs(l.x) - RA.x, 0.0f), 0, std::fmax(std::fabs(l.z) - RA.z, 0.0f))); }
static void build(v3 p, hit& h) {
#ifdef PART_ONLY
	if (NO_THIN) { BIG.put_in(p, h); KID.put_in(p, h); return; }
#endif
	wide(p, h); drawers(p, h); pelt(p, h); if (!NO_THIN) { BIG.put_in(p, h); KID.put_in(p, h); }
	if (!NO_THIN) for (const strand* k : CORDS) put(h, rope(p, *k));
	{ v3 l = into(p - V(0.330f, 0.002f, 0.150f), 0.5f, 0.02f, 0.03f); hit t; t.mat = STONE; t.id = 91; t.t = l.x; t.a = l.y; t.b = l.z; t.tone = 0.8f; t.d = brick(l, V(0.105f, 0.0130f, 0.075f), 0.004f) + 0.006f * gn(l * V(22, 5, 22), 742) + 0.0016f * chips(l, 0.03f, 743); put(h, t); }       // 垫平的一片碎石板
	if (p.y < 0.08f) { float a = foot_away(p); if (a < 0.12f) put(h, silt(p, a - 0.002f, 0.012f, 0.050f, 95)); }
}
extern "C" void prepare() { cast_thin(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static float soak(v3) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	v3 l = in_(p, SA);
	if (q.mat == WOOD && q.id < 30 && l.z > RA.z - 0.012f) { rust(c, l.x - 0.040f, -0.052f - l.y, 0.070f, 0.009f, 0.50f, l); for (float g : {-1.0f, 1.0f}) rust(c, g * l.x - RA.x + 0.040f, -RA.y + 0.034f - l.y, 0.030f, 0.030f, 0.55f, l); }      // 锁片、角铁底下淌的锈
	for (const chair* k : {&BIG, &KID}) if (q.id >= k->id && q.id < k->id + 40) {
		v3 m = in_(p, k->at) * (1.0f / k->s); float f = q.mat == WOOD ? step01(-0.375f, -0.420f, m.y + 0.014f * gn(m * 38.0f, 833)) : 0.0f; c.alb = mix(c.alb, V(0.052f, 0.046f, 0.040f) * (1.0f + 0.4f * gn(m * 70.0f, 835)), 0.80f * f); c.rough = mix(c.rough, 0.92f, f);          // 椅子脚在老家地上站黑了一截
		if (q.mat == ROPE) { float in = 1.0f - sat(std::fmax(std::fabs(m.x) / 0.17f, std::fabs(m.z - 0.02f) / 0.16f)); c.alb = c.alb * mix(1.0f, 0.62f, step01(0.0f, 0.45f, in + 0.25f * gn(m * 14.0f, 836))); }                       // 座面当中坐得发暗
	}
	if (q.mat == WOOD || q.mat == OWN) splash(p, n, c, 0.30f, 1.0f);
}
#include "goods_end.hpp"
