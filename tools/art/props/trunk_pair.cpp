// 捆在一起的两口箱：左边一口高的木箱，右边一口矮的铁皮箱，当初一根绳捆在一处。泥软，两口都往里歪，头碰着头，底下张开一道缝。
// 铁皮那口锈穿了，盖子塌下去；木的那口压在它肩膀上，还没散。
#include "core.hpp"
static const box BOX{V(-0.58f, -0.03f, -0.36f), V(0.66f, 0.74f, 0.44f)};
static const float CELL = 0.0042f, LOW = 0.17f;
#include "goods.hpp"

static const float Q = 1.5707963f;
struct seat { v3 c; float yaw, pitch, roll; };
static const seat SA{V(-0.232f, 0.232f, -0.005f), 0.07f, 0.02f, -0.155f}, SB{V(0.290f, 0.170f, 0.012f), 0.16f, -0.02f, 0.115f};
static inline v3 in_(v3 p, const seat& s) { return into(p - s.c, s.yaw, s.pitch, s.roll); }
static v3 out_(v3 l, const seat& s) {                                  // 反过来：箱子里的一点在世界里的哪儿
	float c = std::cos(s.roll), n = std::sin(s.roll); v3 a = V(c * l.x - n * l.y, n * l.x + c * l.y, l.z);
	c = std::cos(s.pitch); n = std::sin(s.pitch); a = V(a.x, c * a.y - n * a.z, n * a.y + c * a.z); return roty(a, -s.yaw) + s.c;
}
static const v3 RA = V(0.230f, 0.268f, 0.178f), RB = V(0.245f, 0.200f, 0.168f);

// ---- 木箱：框子夹着薄板，盖子一掌多深 ----
static const float LIDS = 0.168f;                                        // 盖子跟箱身的缝在哪
static hit wall(v3 m, float hw, int id0, bool mid) {                    // 一面：两根立边、上下横档、当中一根，格子里是薄板；上头是盖子的围板。m.z 朝外，面在 0
	const float yt = LIDS - 0.002f, yb = -RA.y + 0.004f, yc = 0.5f * (yt + yb), hh = 0.5f * (yt - yb), in = hw - 0.056f, ch = mid ? 0.0270f : 0.0f;
	hit h; put(h, board(m, {V(-hw + 0.0290f, yc, -0.0130f), V(hh, 0.0285f, 0.0130f), 0, 0, Q, id0, false, 0.005f})); put(h, board(m, {V(hw - 0.0290f, yc, -0.0130f), V(hh, 0.0285f, 0.0130f), 0, 0, Q, id0 + 1, false, 0.005f}));
	put(h, board(m, {V(0, yt - 0.0300f, -0.0150f), V(in, 0.0285f, 0.0120f), 0, 0, 0.004f, id0 + 2, false, 0.004f})); put(h, board(m, {V(0, yb + 0.0440f, -0.0150f), V(in, 0.0420f, 0.0120f), 0, 0, -0.005f, id0 + 3, false, 0.004f}));
	if (mid) put(h, board(m, {V(0.004f, yc + 0.007f, -0.0150f), V(hh - 0.070f, 0.0265f, 0.0120f), 0, 0, Q + 0.008f, id0 + 4, false, 0.004f}));
	for (int e = 0; e < 2; e++) {                                         // 每格两片板，有一片裂开、歪了
		float g = e ? 1.0f : -1.0f, w = 0.25f * (in - ch) * (mid ? 1.0f : 2.0f), x0 = mid ? g * (ch + 2.0f * w) : g * w; if (!mid) w *= 0.5f;
		for (int j = 0; j < 2; j++) { if (!mid && j) break; float o = mid ? (j ? 1.0f : -1.0f) * w : 0.0f; bool bad = mid && e && j; hit t = board(m, {V(x0 + o, yc + 0.010f, bad ? -0.0185f : -0.0240f), V(hh - 0.066f, (mid ? w : 2.0f * w) - 0.0012f, 0.0065f), 0, bad ? 0.035f : 0.0f, Q + (bad ? 0.030f : 0.004f * g), id0 + 5 + e * 2 + j, false, 0.003f, 0.0f, 0.004f * (j ? 1 : -1)}); t.deep = 0.45f; put(h, t); }
	}
	put(h, board(m, {V(0, 0.5f * (RA.y + LIDS) + 0.002f, -0.0100f), V(hw + 0.002f, 0.5f * (RA.y - LIDS) - 0.003f, 0.0130f), 0, 0, 0.0f, id0 + 9, false, 0.005f}));
	return h;
}
static outline eye(float w, float top, float bot, int n = 12) {
	outline o;
	for (int i = 0; i <= n; i++) { const float a = 3.14159265f * i / n; o.q.push_back(V(w * std::cos(a), top - w + w * std::sin(a), 0)); }
	for (int i = 1; i < n; i++) { float t = i / (float)n; o.q.push_back(V(-w * std::pow(1 - t, 0.70f), mix(top - w, bot, t), 0)); }
	o.q.push_back(V(0, bot, 0));
	for (int i = n - 1; i > 0; i--) { float t = i / (float)n; o.q.push_back(V(w * std::pow(1 - t, 0.70f), mix(top - w, bot, t), 0)); }
	return o;
}
static const outline LOCKA = eye(0.0300f, 0.0400f, -0.0480f), KEYA = eye(0.0068f, 0.0120f, -0.0170f, 8);
static const plank LIDA[] = {{V(-0.004f, RA.y + 0.0120f, 0.099f), V(0.246f, 0.0140f, 0.0990f), 0.010f, 0, 0, 61, true, 0.009f, 0.004f, 0.003f}, {V(0.004f, RA.y + 0.0135f, -0.096f), V(0.242f, 0.0135f, 0.0930f), -0.008f, 0, 0, 62, true, 0.009f, 0.003f, -0.004f}};
static const strand GRIP = lay({V(-RA.x + 0.02f, 0.092f, -0.062f), V(-RA.x - 0.014f, 0.090f, -0.060f), V(-RA.x - 0.040f, 0.066f, -0.046f), V(-RA.x - 0.046f, 0.030f, -0.012f), V(-RA.x - 0.046f, 0.022f, 0.022f), V(-RA.x - 0.036f, 0.056f, 0.056f), V(-RA.x - 0.012f, 0.088f, 0.070f), V(-RA.x + 0.02f, 0.092f, 0.070f)}, 0.0105f, 56, 0.95f);        // 左头的绳提手
static void tall(v3 p, hit& h) {
	v3 l = in_(p, SA); float far = brick(l, RA + V(0.02f, 0.03f, 0.02f), 0.0f);
	if (far > 0.08f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	if (l.z > 0) put(h, wall(V(l.x, l.y, l.z - RA.z), RA.x, 11, true));
	{ bool r = l.x > 0; put(h, wall(V(r ? -l.z : l.z, l.y, std::fabs(l.x) - RA.x), RA.z - 0.004f, r ? 31 : 41, false)); }
	hit core; core.id = 9; core.tone = 0.25f; core.d = brick(l, RA - V(0.026f, 0.004f, 0.026f), 0.002f); if (l.z < 0) core.d = brick(l, RA - V(0.026f, 0.004f, 0.004f), 0.004f); core.t = l.y; core.a = l.x; core.b = l.z; if (l.z < -0.1f) core.tone = 0.8f; put(h, core);
	for (const plank& b : LIDA) put(h, board(l, b));
	cut(h, l.y > LIDS - 0.03f && l.y < LIDS + 0.03f && far < 0.01f ? std::fmax(std::fabs(l.y - LIDS) - 0.0018f, -brick(l, RA - V(0.016f, -0.1f, 0.016f), 0.0f)) : 9.0f, 0.0015f);
	// 锁片钉在当中那根立档上，搭扣从盖子上搭下来
	if (std::fabs(l.x - 0.004f) < 0.07f && l.z > RA.z - 0.05f && l.y > 0.02f) {
		v3 k = V(l.x - 0.004f, l.y - 0.112f, l.z - RA.z + 0.0010f);
		float d = smax(LOCKA.at(k.x, k.y), std::fabs(k.z) - 0.0032f - 0.0016f * bell(LOCKA.at(k.x, k.y), 0.006f), 0.0014f); d = smax(d, -std::fmax(KEYA.at(k.x, k.y + 0.014f), 0.0005f - k.z), 0.001f);
		put(h, iron(d, k, 71, 0.2f)); put(h, iron(brick(V(k.x, l.y - 0.186f, k.z - 0.0062f), V(0.0130f, 0.0560f, 0.0030f), 0.0016f), k, 72, 0.3f));
		for (int j = 0; j < 2; j++) put(h, nail(l, V(0.004f, 0.226f - 0.034f * j, RA.z + 0.0085f), V(0, 0, 1), 0.0060f, 740 + j));
	}
	for (int i = 0; i < 4; i++) if (l.z > 0.1f) put(h, nail(l, V(i % 2 ? RA.x - 0.029f : -RA.x + 0.029f, i < 2 ? 0.134f : -0.222f, RA.z + 0.0005f), V(0, 0, 1), 0.0056f, 730 + i));
	put(h, rope(l, GRIP));
}

// ---- 铁皮箱：压出来的棱、铆着的边，右下角锈穿了 ----
static float eaten(v3 l) {                                               // 锈穿的洞：小于 0 就没铁了
	float a = std::sqrt(sqr((l.x - 0.110f) * 0.80f) + sqr(l.y + 0.075f)) - 0.066f, b = std::sqrt(sqr(l.x + 0.020f) + sqr((l.y + 0.028f) * 1.3f)) - 0.020f, c = std::sqrt(sqr(l.x - 0.205f) + sqr(l.y - 0.022f)) - 0.018f;
	return std::fmin(a, std::fmin(b, c)) + 0.026f * gn(V(l.x * 21.0f, l.y * 21.0f, 0.5f), 751) + 0.012f * gn(V(l.x * 55.0f, l.y * 55.0f, 0.5f), 752) + 0.005f * gn(V(l.x * 150.0f, l.y * 150.0f, 0.5f), 753);
}
static float sunk(float x, float z) {                                  // 盖子塌下去多深
	return 0.068f * bell(x - 0.035f + 0.02f * gn(V(z * 6.0f, 0.5f, 0), 754), 0.125f) * bell(z - 0.010f, 0.190f) + 0.030f * bell(x + 0.225f, 0.050f) * bell(z + 0.01f, 0.13f) + 0.004f * gn(V(x * 22.0f, 3.5f, z * 22.0f), 755);
}
static const float LIDY = 0.082f;
static const outline LOCKB = eye(0.0280f, 0.0360f, -0.0460f);
static void low_(v3 p, hit& h) {
	v3 l = in_(p, SB); float far = brick(l, RB + V(0.015f, 0.015f, 0.015f), 0.0f);
	if (far > 0.08f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	bool lid = l.y > LIDY; float top = RB.y - sunk(l.x, l.z) * step01(0.0f, 0.02f, l.y);
	float buckle = 0.0045f * gn(V(l.x * 9.0f, l.y * 9.0f, l.z * 9.0f), 756) - 0.010f * bell(l.y - 0.052f, 0.020f) * step01(0.05f, 0.0f, RB.x - std::fabs(l.x)) * step01(0.05f, 0.0f, RB.z - std::fabs(l.z));      // 绳勒的那圈角上瘪进去
	v3 r = RB + V(lid ? 0.0050f : 0.0f, 0, lid ? 0.0050f : 0.0f); r = r + V(buckle, 0, buckle);
	float d = brick(V(l.x, l.y > 0 ? l.y - (top - RB.y) : l.y, l.z), r, 0.0130f);
	bool front = std::fabs(l.z) - RB.z > std::fabs(l.x) - RB.x; float side = front ? l.x : l.z;
	d -= 0.0052f * (bell(l.y + 0.105f, 0.0075f) + bell(l.y - 0.018f, 0.0075f)) * step01(0.0f, 0.02f, (front ? RB.x : RB.z) - std::fabs(side) - 0.030f);                                        // 横着两道压出来的棱
	d = smax(d, 0.0013f - std::fabs(l.y - LIDY), 0.0020f);
	d = smin(d, std::sqrt(sqr(l.y - LIDY - 0.006f) + sqr(std::fmax(std::fabs(l.x) - RB.x, std::fabs(l.z) - RB.z) - 0.005f)) - 0.0058f, 0.003f);      // 盖沿卷的边
	if (l.z > 0) {                                                       // 洞和里头
		float e = eaten(l);
		float in = brick(l - V(0.075f, -0.050f, 0.060f), V(0.150f, 0.118f, 0.1000f), 0.012f);
		d = smax(d, -in, 0.0030f);
		d = smax(d, -std::fmax(e, 0.120f - l.z), 0.0016f + 0.0012f);
		if (e < 0.03f && l.z > 0.13f) d += 0.0035f * bell(e, 0.010f) * (0.3f + 0.7f * sat(gn(V(l.x * 40.0f, l.y * 40.0f, 2.5f), 757) + 0.5f));                     // 边上锈薄了，翘着
	}
	bool in_side = l.z > 0 && brick(l - V(0.075f, -0.050f, 0.060f), V(0.150f, 0.118f, 0.1000f), 0.012f) < 0.004f && l.z < RB.z - 0.012f;
	hit k = iron(d, l, in_side ? 29 : 21 + lid, 0.0f, in_side ? 0.12f : 1.0f); put(h, k);
	// 角上铆的护片
	if (std::fabs(l.x) > RB.x - 0.075f && l.z > 0) {
		float g = l.x > 0 ? 1.0f : -1.0f, y = l.y < 0 ? l.y + RB.y : 9.0f; float t = std::fmax(RB.x + 0.012f - std::fabs(l.x), y) - 0.062f + 0.5f * std::fmax(0.0f, std::fmin(RB.x - std::fabs(l.x), y) - 0.0f) * 0.0f;
		if (y < 0.10f) put(h, iron(smax(std::fabs(d - 0.0026f) - 0.0022f, smax(t, (RB.x - std::fabs(l.x)) + y - 0.082f, 0.004f), 0.0012f), l, 24 + (g > 0), 0.1f));
		for (int i = 0; i < 2; i++) put(h, nail(l, V(g * (RB.x - 0.018f - 0.030f * i), -RB.y + 0.048f - 0.026f * i, RB.z + 0.0052f), V(0, 0, 1), 0.0052f, 760 + i + (g > 0 ? 2 : 0)));
	}
	if (std::fabs(l.x + 0.055f) < 0.06f && l.z > RB.z - 0.04f) {           // 锁片
		v3 k2 = V(l.x + 0.055f, l.y - 0.072f, l.z - RB.z - 0.0060f); put(h, iron(smax(LOCKB.at(k2.x, k2.y), std::fabs(k2.z) - 0.0030f, 0.0014f), k2, 27, 0.0f));
		put(h, iron(brick(k2 - V(0.0f, 0.040f, 0.0050f), V(0.0115f, 0.0330f, 0.0028f), 0.0014f), k2, 28, 0.0f));
	}
}

// ---- 绳：两圈，从高的左边绕到矮的右边 ----
static const float R = 0.0118f;
static strand girdle(float ya, float yb, int id, float wob) {
	std::vector<v3> k; const float o = R * 0.75f;
	k.push_back(out_(V(-RA.x - o, ya - 0.004f, RA.z + o), SA)); k.push_back(out_(V(RA.x - 0.010f, ya + 0.010f, RA.z + o), SA)); k.push_back(out_(V(-RB.x + 0.030f, yb + 0.006f, RB.z + o * 1.2f), SB)); k.push_back(out_(V(RB.x - 0.004f, yb, RB.z - 0.001f), SB));
	k.push_back(out_(V(RB.x - 0.004f, yb + 0.004f, -RB.z), SB)); k.push_back(out_(V(-RB.x + 0.02f, yb + 0.008f, -RB.z - o), SB)); k.push_back(out_(V(RA.x, ya + 0.012f, -RA.z - o), SA)); k.push_back(out_(V(-RA.x - o, ya, -RA.z - o), SA));
	return route(k, 0.022f, R, id, true, wob, 1.0f);
}
static const strand GA = girdle(0.012f, 0.066f, 51, 0.0030f), GB = girdle(-0.017f, 0.040f, 52, 0.0040f);
static const v3 KN = out_(V(0.118f, 0.002f, RA.z + R * 2.6f), SA);
static const strand KNOT_ = trefoil(KN, V(0.10f, 0.15f, 1.0f), V(0.35f, 1, 0), 0.031f, R, 53, 1.0f, 0.60f, 0.5f);
static const strand T1 = lay({KN + V(-0.012f, -0.012f, 0.006f), KN + V(-0.028f, -0.040f, 0.014f), KN + V(-0.036f, -0.085f, 0.008f), KN + V(-0.030f, -0.135f, 0.004f), KN + V(-0.036f, -0.180f, 0.008f)}, R * 0.98f, 54, 0.96f, 0.9f);
static const strand T2 = lay({KN + V(0.014f, -0.010f, 0.006f), KN + V(0.034f, -0.032f, 0.016f), KN + V(0.046f, -0.070f, 0.010f), KN + V(0.044f, -0.110f, 0.002f)}, R * 0.98f, 55, 0.96f, 1.0f);
static float foot_away(v3 p, const seat& s, v3 r) { v3 l = in_(p, s); return len(V(std::fmax(std::fabs(l.x) - r.x, 0.0f), 0, std::fmax(std::fabs(l.z) - r.z, 0.0f))); }
static void build(v3 p, hit& h) {
	tall(p, h); low_(p, h);
	for (const strand* k : {&GA, &GB, &KNOT_, &T1, &T2}) put(h, rope(p, *k));
	// 木箱盖上的苔，左边、靠里多
	{ v3 l = in_(p, SA); if (l.y > RA.y && l.y < RA.y + 0.06f && std::fabs(l.x) < 0.26f && std::fabs(l.z) < 0.22f) {
		float cover = step01(0.40f, 0.95f, 0.55f * step01(0.10f, -0.20f, l.x) + 0.45f * step01(0.05f, -0.16f, l.z) - 0.35f * step01(0.12f, 0.19f, l.z) + 0.45f * bell(l.z, 0.018f) + 0.55f * gn(l * V(8, 8, 8), 816) + 0.30f * gn(l * V(23, 23, 23), 817));
		if (cover > 0.02f) { hit t; for (const plank& b : LIDA) put(t, board(l, b)); put(h, cushion(t.d + 0.0035f - 0.0170f * cover * (0.7f + 0.5f * moss_up(l)), p, 90)); } } }
	if (p.y < 0.10f) { float a = std::fmin(foot_away(p, SA, V(RA.x + 0.012f, 0, RA.z + 0.012f)), foot_away(p, SB, RB)); if (a < 0.16f) put(h, silt(p, a - 0.004f, 0.034f, 0.095f, 95)); }
}
extern "C" void prepare() { cast(1.7f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { v3 l = in_(p, SA); return 0.55f * step01(0.10f, 0.02f, p.y + 0.03f * gn(p * V(7, 3, 7), 818)) + 0.25f * step01(-0.22f, -0.27f, l.y); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	v3 a = in_(p, SA), b = in_(p, SB);
	if (q.mat == IRON && q.id == 29) { c.alb = V(0.012f, 0.011f, 0.010f); c.rough = 0.95f; c.damp = 0.0f; return; }      // 锈穿的洞里头，黑着
	if (q.mat == IRON && q.id >= 21 && q.id <= 28) {                   // 铁皮：漆早没了，一片片起皮的锈；洞口边上锈成酥的，往下淌一道一道
		float e = b.z > 0.12f ? eaten(b) : 9.0f, near_ = step01(0.050f, 0.0f, e + 0.012f * gn(b * 60.0f, 831)), run_ = 0; 
		if (b.z > 0.12f) { float up = eaten(V(b.x + 0.006f * gn(V(b.x * 30.0f, b.y * 6.0f, 0), 832), b.y + 0.050f, b.z)); run_ = step01(0.03f, -0.02f, up) * step01(-0.10f, 0.3f, gn(V(b.x * 80.0f, b.y * 5.0f, 0.5f), 833)); }
		float flake = step01(0.02f, 0.16f, gn(b * 16.0f, 834) + 0.5f * gn(b * 45.0f, 835)), r = std::fmax(near_, 0.65f * flake);
		c.alb = mix(c.alb, V(0.330f, 0.215f, 0.130f) * (0.80f + 0.55f * gn(b * 120.0f, 836) + 0.45f * gn(b * 30.0f, 837)), 0.85f * r); c.alb = mix(c.alb, V(0.060f, 0.040f, 0.028f), 0.6f * std::fmax(run_, bell(e, 0.004f)));
		c.rough = mix(c.rough, 0.93f, std::fmax(r, near_)); c.damp *= 1.0f - 0.7f * r;
	}
	if (q.mat == WOOD && a.z > RA.z - 0.03f && std::fabs(a.x) < RA.x) {      // 锁片往下的锈印
		float s = step01(0.022f, 0.004f, std::fabs(a.x - 0.004f + 0.004f * gn(V(a.x * 40.0f, a.y * 5.0f, 0), 838))) * step01(0.070f, 0.055f, a.y) * step01(-0.22f, 0.04f, a.y); c.alb = mix(c.alb, V(0.140f, 0.080f, 0.046f), 0.55f * s);
		float y = a.y + 0.002f; c.alb = c.alb * mix(1.0f, 0.62f, bell(y, 0.030f) * 0.8f);                       // 绳底下那一圈捂得发黑
	}
}
#include "goods_end.hpp"
