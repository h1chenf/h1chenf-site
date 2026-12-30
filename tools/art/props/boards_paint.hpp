// 船和码头的木头是什么颜色：先是露天的灰木头，往上一层一层盖——没掉光的桐油、磨亮的棱、断头洇进去的水、缝里的桐油灰、钉锈、水线、泥、苔。
// 每一层只看“这一点碰过什么”：淋不淋得着雨、离缝多远、离水面多高、在不在断头边上。
#pragma once
#include "boards.hpp"

struct Ctx {
	v3 p, n; float ao, rain, near; int part;                                  // 世界里在哪、朝哪、看得见多少天、淋着多少雨、离挨着的木头多远
	float s, u, v, corner, toend, H, dark, puddle, smooth;                    // 局部坐标；是不是棱上；离断头多远；凹多少；缝里多暗；汪着水；磨平了几成
	float under, band, scum, slime, low, stain, ring; Node nd;                // 水下、水边上湿的一条、白垢、滑腻的一层、从前泡过的、爬上来的黑水渍和它干了留下的边
};

// 水线：上头一道道白垢，边是毛的；底下发黑发滑。now = 1 是现在的水面，0 是从前的（船歪了，老水线也跟着歪）
static void waterlines(const Part& P, Ctx& c) {
	c.under = c.band = c.scum = c.slime = c.low = c.stain = c.ring = 0;
	for (int i = 0; i < W.nw; i++) {
		const Water& w = W.w[i];
		float h = dot(w.n, c.p) - w.d;
		if (h > 0.5f + w.stain) continue;
		int sd = W.seed * 17 + i * 50 + 300;
		float wob = w.wob * (0.8f * gn(V(c.p.x * 2.1f, 3.1f, c.p.z * 2.1f), sd) + 0.5f * gn(V(c.p.x * 8.0f, c.p.y * 1.5f, c.p.z * 8.0f), sd + 1) + 0.35f * gn(V(c.p.x * 31.0f, c.p.y * 5.0f, c.p.z * 31.0f), sd + 2)), y = h + wob;
		float a = step01(-0.25f, 0.25f, gn(V(c.p.x * 1.9f, 0.7f, c.p.z * 1.9f), sd + 3)), b = step01(-0.05f, 0.35f, gn(V(c.p.x * 2.7f, 5.7f, c.p.z * 2.7f), sd + 4)), grit = 0.6f + 0.8f * gn(c.p * V(46.0f, 90.0f, 46.0f), sd + 5);
		if (w.now > 0.5f) { c.under = std::fmax(c.under, step01(0.004f, -0.004f, h)); c.band = std::fmax(c.band, step01(w.tide + 0.040f, w.tide - 0.030f, y)); }
		c.scum = std::fmax(c.scum, w.scum * grit * (bell(y - w.tide - 0.010f, 0.015f) * mix(0.35f, 1.0f, a) + 0.75f * bell(y - w.tide - 0.052f, 0.008f) * b + 0.5f * bell(y - w.tide - 0.098f, 0.006f) * a * b));
		c.slime = std::fmax(c.slime, w.slime * step01(w.tide * 0.72f + 0.004f, w.tide * 0.72f - 0.044f - w.tide * 0.30f, y + 0.18f * w.tide * gn(V(c.p.x * 23.0f, c.p.y * 4.0f, c.p.z * 23.0f), sd + 6)));
		if (w.stain > 0) {                                                       // 水顺着木纹往上爬，一条高一条低，越往上越淡，干了留下一道深边
			float x = h + w.stain * (0.42f * gn(V(c.p.x * 6.0f, 0.3f, c.p.z * 6.0f), sd + 7) + 0.26f * gn(V(c.p.x * 21.0f, c.p.y * 1.1f, c.p.z * 21.0f), sd + 8) + 0.12f * gn(V(c.p.x * 68.0f, c.p.y * 3.0f, c.p.z * 68.0f), sd + 9)), z = step01(w.stain * 1.02f, w.stain * 0.12f, x);
			c.stain = std::fmax(c.stain, std::sqrt(z)); c.ring = std::fmax(c.ring, bell(x - w.stain * 0.93f, 0.011f) + 0.6f * bell(x - w.stain * 0.66f, 0.008f));
		}
		if (w.now < 0.5f) c.low = std::fmax(c.low, step01(0.02f, -0.02f, y));
	}
	c.smooth = sat(0.8f * c.under + 0.7f * c.slime);
}

static inline float moss_at(const Part& P, const Ctx& c, v3 p) {
	if (W.moss <= 0 || c.n.y < 0.15f) return 0.0f;
	float a = fbm(p * 5.2f, 3, W.seed + 801, 0.6f), b = gn(p * 26.0f, W.seed + 802);
	float nook = std::fmax(std::fmax(step01(0.045f, 0.0f, c.near), 0.8f * step01(0.10f, 0.0f, c.toend)), 0.9f * step01(0.0020f, 0.0060f, c.H));      // 苔长在缝里、断头上、裂口里，光溜溜的板面上没有
	return W.moss * step01(0.15f, 0.65f, c.n.y) * step01(0.10f, 0.34f, a + 0.16f * b + 0.34f * nook - 0.27f);
}
// 桐油灰：板缝上抹的一道，有的地方掉光了。两边的板按世界里的位置问，对得上
static inline float putty_at(const Part& P, const Ctx& c, v3 p, float u, float v) {
	if (P.putty <= 0 || P.kind != BOARD || v < 0 || !(P.flags & 3)) return 0.0f;
	float e = 1.0f;
	if (P.flags & 1) e = std::fmin(e, c.nd.e1 - u);
	if (P.flags & 2) e = std::fmin(e, c.nd.e0 + u);
	float w = 0.0150f + 0.0065f * gn(p * V(9.0f, 5.0f, 9.0f), W.seed + 811) + 0.0040f * gn(p * V(37.0f, 21.0f, 37.0f), W.seed + 812);
	float there = gn(V(p.x * 1.15f, p.y * 3.0f, p.z * 3.0f), W.seed + 813) + 0.45f * gn(V(p.x * 5.1f, p.y * 4.0f, p.z * 4.0f), W.seed + 814);
	return step01(w, w - 0.0030f, e) * step01(-0.02f, 0.05f, there + P.putty * 1.1f - 0.55f);
}
// 长在、抹在面上的东西有多厚（往外是负的）
static float grown(const Part& P, const Ctx& c, v3 p) {
	if (P.kind == ROPE || P.kind == IRON) return 0.0f;
	float h = 0;
	float m = moss_at(P, c, p);
	if (m > 0) h -= m * (0.0030f + 0.0026f * gn(p * 70.0f, 821) + 0.0012f * gn(p * 190.0f, 822));
	if (c.slime > 0 || c.scum > 0) h -= 0.0010f * c.scum * (0.5f + gn(p * 130.0f, 823)) + 0.0009f * c.slime * fbm(p * V(38.0f, 90.0f, 38.0f), 2, 824);
	if (P.putty > 0 && P.kind == BOARD) {
		v3 e = p - c.nd.c; float u = dot(e, c.nd.a), v = dot(e, c.nd.b), q = putty_at(P, c, p, u, v);
		h -= q * (0.0016f + 0.0009f * gn(p * 85.0f, 825));
	}
	return h;
}

// 往下淌的锈：从钉子、锔子那儿顺着重力往下
static float rust_at(const Part& P, const Ctx& c, float* spot) {
	float r = 0; *spot = 0;
	v3 dn = V(-c.nd.t.y, -c.nd.a.y, -c.nd.b.y);
	float l = std::sqrt(dn.x * dn.x + dn.y * dn.y), gx = l > 0.2f ? dn.x / l : 0, gy = l > 0.2f ? dn.y / l : -1, steep = step01(0.15f, 0.6f, l);
	bool round_ = P.kind != BOARD && P.kind != ROCK && !(P.kind == HALF && c.nd.hb - c.v < 0.01f);
	for (int i = P.f0; i < P.f0 + P.nf; i++) {
		const Feat& f = FEATS[i];
		if (f.kind != F_RUST) continue;
		if (P.kind == BOARD && f.side * c.v < 0 && std::fabs(c.v) > c.nd.hb * 0.7f) continue;
		float ds = c.s - f.s, dl;
		if (round_) { float g = std::atan2(c.v, c.u) - f.u; g -= 6.2831853f * std::floor(g / 6.2831853f + 0.5f); dl = g * c.nd.e1; } else dl = c.u - f.u;
		if (std::fabs(ds) > f.l + 0.05f || std::fabs(dl) > f.l + 0.05f) continue;
		float along = ds * gx + dl * gy, across = ds * gy - dl * gx, d = std::sqrt(ds * ds + dl * dl);
		*spot = std::fmax(*spot, f.d * bell(d + 0.004f * gn(V(ds * 90.0f, dl * 90.0f, 0), f.seed), f.w * 1.15f));
		if (steep <= 0 || along < -0.01f || along > f.l) continue;
		float t = along / f.l, w = f.w * (0.55f + 0.7f * t), comb = 0.75f + 0.55f * gn(V(across * 170.0f, along * 6.0f, 0), f.seed + 1);
		across += 0.35f * f.w * gn(V(along * 14.0f, 0.5f, 0), f.seed + 2);
		r = std::fmax(r, f.d * steep * step01(-0.008f, 0.006f, along) * std::pow(1.0f - t, 0.75f) * bell(across, w) * comb);
	}
	return sat(r);
}

static Paint paint(const Part& P, const Mark& m, Ctx& c, v3 nn) {
	Paint o;
	const int sd = P.seed * 131 + 9000;
	c.puddle = 0;
	if (P.kind == ROPE) {
		float t = 0.34f * P.tone * (0.50f + 0.75f * (1.0f - m.strand)) * (1.0f + 0.30f * m.fibre) * (1.0f + 0.35f * gn(V(c.s * 3.0f, 0.5f, 0), sd));
		float low = std::fmax(c.band * 0.8f, c.under);
		t = mix(t, t * 0.35f, low); t = mix(t, 0.026f, 0.8f * c.slime);
		o.alb = V(1.10f, 1.0f, 0.80f) * t; o.rough = mix(0.94f, 0.68f, low); o.damp = mix(0.55f, 1.0f, low);
		c.dark = (1.0f - 0.65f * m.strand) * mix(0.5f, 1.0f, c.ao);
		return o;
	}
	if (P.kind == IRON && P.mat == 1) {                                            // 皮条：黑皮子，磨掉的棱、裂开的口子露出里头干的黄皮，泡过的那截发黑发滑
		float big = fbm(V(c.s * 5.0f, c.u * 20.0f, 0.5f), 3, sd), low = std::fmax(c.band * 0.8f, c.under), dry = step01(0.05f, 0.45f, 0.8f * big + 0.6f * m.h) * (1.0f - low);
		float t = 0.082f * P.tone * (1.0f + 0.35f * big + 0.12f * m.fibre) * (1.0f + 0.9f * c.corner) * mix(1.0f, 1.55f, dry) * (1.0f - 0.72f * m.crack) * (1.0f - 0.35f * m.groove);
		t = mix(t, 0.24f * (1.0f + 0.3f * m.fibre), 0.85f * m.nail);              // 针脚是麻线，浅一点
		t = mix(t, t * 0.5f, low); t = mix(t, 0.030f, 0.8f * c.slime);
		float spot, run = rust_at(P, c, &spot); t = mix(t, 0.034f, std::fmax(run, spot) * 0.8f);
		if (W.lift != 1.0f) t *= mix(0.3f + 0.7f * W.lift, 1.0f, step01(-0.15f, 0.25f, dot(c.n, V(0.45f, 0.55f, -0.70f))));
		o.alb = V(1.12f, 1.0f, 0.84f) * t; o.rough = clampf(mix(0.60f + 0.10f * m.h, 0.84f, dry) + 0.15f * m.crack, 0.4f, 0.95f); o.damp = mix(0.35f, 0.95f, low); c.dark = mix(0.45f, 1.0f, c.ao) * (1.0f - 0.5f * m.crack);
		return o;
	}
	if (P.kind == IRON) {
		float t = 0.046f * (1.0f + 0.55f * m.h + 0.35f * m.fibre) * (1.0f + 0.7f * c.corner);
		if (P.mat == 2) t *= mix(1.3f * W.lift, 0.55f, step01(-0.15f, 0.25f, dot(c.n, V(0.45f, 0.55f, -0.70f)))) * (1.0f - 0.30f * c.corner);      // 家什上的铁：手常摸，亮一点；背着光的跟着木头一起提
		o.alb = V(1.45f, 0.95f, 0.62f) * t; o.rough = clampf(0.56f + 0.22f * m.h - 0.10f * c.corner + (P.mat >= 2 ? 0.24f + 0.10f * c.corner : 0.0f), 0.35f, P.mat >= 2 ? 0.95f : 0.85f); o.damp = 0.6f - (P.mat >= 2 ? 0.38f * c.corner : 0.0f); c.dark = mix(0.5f, 1.0f, c.ao);      // 2 家什上的铁箍铁片，3 手摸的环和钉帽：都不许闪过 8.8
		return o;
	}
	bool stone = P.kind == ROCK;
	const float n3 = m.fibre, big = stone ? fbm(c.p * 3.1f, 3, sd + 1) : fbm(V(c.u * 4.5f, c.s * 0.55f, c.v * 4.5f), 3, sd + 1), mid = stone ? fbm(c.p * 13.0f, 3, sd + 2) : fbm(V(c.u * 19.0f, c.s * 0.75f, c.v * 19.0f), 3, sd + 2), small = stone ? gn(c.p * 47.0f, sd + 3) : gn(V(c.u * 60.0f, c.s * 2.6f, c.v * 60.0f), sd + 3);
	const float hard = 0.72f * m.h + 0.28f * m.h2, ex = c.rain, up = c.n.y;
	// 露天多年的灰木头：硬纹亮，软纹暗
	const float A = P.age, flank = step01(0.80f, 0.40f, std::fabs(up));
	float see = step01(-0.30f, 0.40f, 0.9f * big + 0.6f * mid);                   // 木纹不是处处都看得清
	float t = 0.54f * P.tone * mix(0.36f + 0.90f * hard, mix(0.70f, 0.40f + 0.66f * hard, 0.25f + 0.75f * see), A) * (1.0f + mix(0.26f, 0.42f, A) * n3) * (1.0f + 0.38f * big + 0.18f * mid) * mix(0.80f, 1.05f, ex) * mix(1.0f, 0.48f, step01(0.45f, 0.95f, up) * ex);      // 朝天的面让雨泡着，深一点
	if (A > 0 && !stone) {                                                        // 几十年的脏：一片一片的黑霉、雨水带下来的黑道子，只有凸着的丝还是银灰的
		float lane = gn(V(c.u * 34.0f, c.s * 0.8f, c.v * 34.0f), sd + 10) + 0.6f * gn(V(c.u * 88.0f, c.s * 2.0f, c.v * 88.0f), sd + 11);      // 一缕一缕顺着长的
		float grime = step01(-0.30f, 0.50f, 0.80f * big + 0.34f * mid + 0.52f * lane + 0.22f * n3 - 0.10f * ex);
		float tall = 2 * c.nd.hb * std::fabs(c.nd.b.y) + (c.nd.e0 + c.nd.e1) * std::fabs(c.nd.a.y) + P.L * std::fabs(c.nd.t.y);      // 这一面从上到下有多高：矮的板边上淌不出长道子
		float runs_ = flank * mix(0.30f, 1.0f, step01(0.05f, 0.22f, tall)) * step01(0.02f, 0.46f, 0.72f * gn(V(c.p.x * 31.0f, c.p.y * 1.7f, c.p.z * 31.0f), sd + 7) + 0.55f * gn(V(c.p.x * 9.0f, c.p.y * 0.8f, c.p.z * 9.0f), sd + 8) + 0.42f * gn(V(c.p.x * 87.0f, c.p.y * 5.0f, c.p.z * 87.0f), sd + 12) + 0.24f * n3);
		float specks = step01(0.20f, 0.42f, gn(V(c.u * 210.0f, c.s * 16.0f, c.v * 210.0f), sd + 9) + 0.35f * mid);
		t *= mix(1.0f, 0.60f * (1.0f - 0.52f * grime) * (1.0f - 0.45f * runs_) * (1.0f - 0.30f * specks) * (1.0f - 0.35f * (1.0f - m.h2) * see) * (1.0f + 0.55f * ex * step01(0.15f, 0.65f, n3 + 0.5f * small) * (1.0f - grime)), A);
		t *= 1.0f + 0.30f * m.strand * (0.4f + 0.6f * ex);                         // 刚揭掉皮的地方，里头的木头浅一点
	}
	v3 hue = mix(V(1.07f, 1.0f, 0.88f), V(0.98f, 1.0f, 1.03f), ex);
	float rough = 0.92f - 0.11f * hard - 0.07f * step01(0.05f, 0.45f, mid + 0.5f * big) + 0.05f * step01(0.05f, 0.45f, -mid), damp = 0.30f + 0.10f * ex * step01(0.2f, 0.9f, up);
	if (stone) {                                                                  // 石灰岩：浅灰，朝天的面发黑，顺着往下淌几道黑水痕
		float ink = sat(step01(0.05f, 0.45f, gn(V(c.p.x * 9.0f, c.p.y * 1.1f, c.p.z * 9.0f), sd + 5) + 0.35f * up) * (0.35f + 0.65f * ex));
		t = 0.40f * P.tone * (1.0f + 0.28f * big + 0.20f * mid + 0.10f * n3) * (0.78f + 0.34f * m.h) * (1.0f - 0.55f * ink) * (1.0f - 0.22f * m.h2);
		if (P.adze > 0) t *= 0.86f + 0.22f * m.hewn;
		hue = V(1.03f, 1.0f, 0.95f); rough = 0.80f - 0.12f * ink; damp = 0.30f + 0.45f * ink;
	}
	// 桐油的黑皮：淋得少的地方还在，淋多了一片一片掉
	float keep = P.oil * step01(0.20f, -0.16f, (ex - 0.50f) * 0.8f + 0.62f * big + 0.50f * mid + 0.30f * c.corner + 0.02f);
	t = mix(t, 0.215f * (0.55f + 0.75f * hard) * (1.0f + 0.35f * big + 0.18f * n3), 0.88f * keep); hue = mix(hue, V(1.32f, 1.0f, 0.66f), keep); rough = mix(rough, 0.56f + 0.10f * small, keep);
	// 棱上磨亮、常踩的地方磨平
	t *= 1.0f + 0.65f * c.corner * (0.35f + 0.65f * ex) * step01(-0.35f, 0.15f, small + mid);
	if (m.worn > 0) { t = mix(t, 0.46f * (0.75f + 0.4f * hard) * (1 + 0.15f * n3), 0.65f * m.worn); rough = mix(rough, 0.60f, m.worn); }
	if (m.groove > 0) { t *= 1.0f - 0.35f * m.groove; rough = mix(rough, 0.55f, m.groove); }
	// 断头：水从木头的管子里往里洇，一缕一缕的
	float wick = P.soak * step01(0.24f, 0.00f, c.toend + 0.12f * gn(V(c.u * 48.0f, c.s * 1.3f, c.v * 48.0f), sd + 4) + 0.08f * big);
	t *= mix(1.0f, mix(0.46f, 0.36f, A), wick); damp += 0.30f * wick;
	t *= 1.0f - 0.62f * A * step01(0.060f, 0.004f, c.toend + 0.022f * gn(V(c.u * 60.0f, c.s * 4.0f, c.v * 60.0f), sd + 6));      // 头上一指宽烂黑了
	t *= mix(1.0f, mix(0.80f, mix(0.42f, 0.55f, A), P.soak), m.endgrain); rough = mix(rough, 0.95f, m.endgrain);
	if ((c.s < P.L * 0.5f ? P.e[0].kind : P.e[1].kind) == E_SNAP) { float z = step01(0.03f, -0.01f, c.toend); t = mix(t, t * 0.55f, z); rough = mix(rough, 0.96f, z); }
	t *= (1.0f - 0.62f * m.knot) * (1.0f - 0.35f * m.rim) * (1.0f - 0.88f * m.crack);
	// 脏：挨着别的木头的那一溜、背着天的地方
	float seam = step01(0.015f, 0.001f, c.near + 0.004f * small) * step01(-0.014f, -0.005f, c.near);
	t *= (1.0f - 0.55f * seam) * mix(0.50f, 1.0f, step01(0.05f, 0.55f, c.ao));
	// 桐油灰
	float pt = std::fmax(putty_at(P, c, c.p, c.u, c.v), m.plug);
	if (pt > 0) { float g = gn(c.p * 120.0f, 831), k = 0.42f * (0.84f + 0.35f * g + 0.25f * big) * mix(0.70f, 1.0f, ex * 0.6f + 0.4f * c.ao) * (1.0f - 0.40f * A * m.plug); t = mix(t, k, 0.90f * pt); hue = mix(hue, V(1.09f, 1.0f, 0.82f), pt); rough = mix(rough, 0.93f, pt); damp *= 1.0f - 0.5f * pt; }
	t *= 1.0f - 0.86f * m.hole;
	// 钉子和锈
	float spot, run = rust_at(P, c, &spot);
	if (m.nail > 0) { t = mix(t, 0.036f * (1 + 0.4f * n3), m.nail); hue = mix(hue, V(1.45f, 0.95f, 0.62f), m.nail); rough = mix(rough, 0.58f, m.nail); }
	{ float r = std::fmax(run * 0.90f, spot * 0.80f) * (1.0f - 0.5f * pt) * (1.0f - m.nail); t = mix(t, mix(0.055f, 0.030f, A) * (1.0f + 0.4f * n3), r); hue = mix(hue, V(1.62f, 0.92f, 0.42f), r); }
	// 从前泡过的那一截：油掉了，糊着干了的泥浆，发灰发白，一块块的
	if (c.low > 0) { float g = c.low * step01(-0.20f, 0.25f, mid + 0.6f * big + 0.15f); t = mix(t, 0.40f * (1.0f + 0.35f * small + 0.3f * mid), 0.62f * g); rough = mix(rough, 0.95f, g); hue = mix(hue, V(1.10f, 1.0f, 0.80f), g); }
	// 爬上来的黑水渍
	if (c.stain > 0) { float z = c.stain * (0.80f + 0.35f * mid); t *= mix(1.0f, 0.30f, sat(z)); damp = mix(damp, 0.85f, 0.7f * sat(z)); rough = mix(rough, 0.74f, 0.7f * sat(z)); }
	t *= 1.0f - 0.40f * sat(c.ring);
	// 水线
	t = mix(t, 0.27f * (1.0f + 0.25f * small), 0.60f * sat(c.scum)); rough = mix(rough, 0.95f, sat(c.scum));
	t *= mix(1.0f, 0.44f, c.band * (1.0f - 0.7f * sat(c.scum))); damp = mix(damp, 0.95f, c.band); rough = mix(rough, 0.74f, 0.8f * c.band * (1.0f - sat(c.scum)));      // 再滑，逆光里就白得跟火一样亮了
	{ float g = sat(c.slime); t = mix(t, 0.075f * (1.0f + 0.60f * mid + 0.45f * n3), 0.88f * g); hue = mix(hue, V(0.98f, 1.03f, 0.70f), g); rough = mix(rough, 0.72f, g); damp = mix(damp, 0.80f, g); }
	// 苔
	float ms = moss_at(P, c, c.p) * (1.0f - m.worn);
	if (ms > 0) { t = mix(t, 0.085f * (1.0f + 0.5f * gn(c.p * 85.0f, 832)), 0.88f * ms); hue = mix(hue, V(0.90f, 1.08f, 0.52f), ms); rough = mix(rough, 0.97f, ms); damp *= 1.0f - 0.55f * ms; }
	// 平处凹的地方汪着雨水
	c.puddle = step01(0.991f, 0.998f, up) * ex * step01(0.12f, 0.26f, fbm(V(c.p.x * 4.2f, 0.5f, c.p.z * 4.2f), 3, W.seed + 841) + 55.0f * (c.H - 0.0025f)) * (1.0f - ms) * (1.0f - m.knot);
	if (c.puddle > 0) { t *= mix(1.0f, 0.62f, c.puddle); rough = mix(rough, 0.12f, c.puddle); damp = mix(damp, 1.0f, c.puddle); }
	// 整件侧着、背着光的，正面黑成一片：只把照不到直射光的那几面提起来，朝右上迎着光的棱照旧，不然棱白过了头
	if (W.lift != 1.0f && !stone) t *= mix(mix(W.lift, 1.0f + 0.15f * (W.lift - 1.0f), step01(-0.15f, 0.25f, dot(c.n, V(0.45f, 0.55f, -0.70f)))), 1.0f, 0.85f * pt);
	o.alb = hue * clampf(t, 0.010f, 0.80f); o.rough = clampf(rough, 0.05f, 1.0f); o.damp = sat(damp);
	c.dark = mix(0.30f, 1.0f, c.ao) * (1.0f - 0.72f * m.crack) * (1.0f - 0.55f * m.hole) * (1.0f - 0.30f * m.rim) * (1.0f - 0.30f * (1.0f - hard) * mix(0.4f, 1.0f, ex)) * (1.0f - 0.35f * seam);
	if (!stone) c.dark = 1.0f - (1.0f - c.dark) * (1.0f - W.airy);
	return o;
}

// ---------------- 泥、积在船底的水：一张高低不平的面 ----------------
// mat：0 湿泥，1 积水（死水面上漂着浮渣）
static float shore() { float d = 1e9f; for (int i = 0; i < W.nw; i++) if (W.w[i].now > 0.5f) d = std::fmin(d, W.w[i].d); return d; }      // 最低的那道水面
static float mud_h(const Part& P, v3 p) {
	const int sd = P.seed * 131 + 9500;
	if (P.mat == 1) return 0.0f;
	// 退了水的烂泥：大处软软地起伏；面上一粒粒、一坨坨，是水退的时候留下来的；水往低处走，几股细沟并来并去，沟底是平的、汪着水
	v3 q = p + V(0.050f * gn(p * V(3.1f, 0, 3.1f), sd + 1) + 0.012f * gn(p * V(13.0f, 0, 13.0f), sd + 3), 0, 0.050f * gn(p * V(3.1f, 0, 3.1f) + V(7, 0, 3), sd + 2) + 0.012f * gn(p * V(13.0f, 0, 13.0f) + V(2, 0, 9), sd + 4));
	float big = fbm(q * V(3.4f, 0, 5.2f), 3, sd), a = 0.0070f * big;
	float where = step01(-0.12f, 0.30f, fbm(p * V(2.6f, 0, 3.6f) + V(4, 0, 4), 2, sd + 5));                                    // 有的地方是一坨坨的，有的地方抹平了
	cell l1 = worley(V(q.x * 19.0f, 0, q.z * 24.0f), sd + 6), l2 = worley(V(q.x * 47.0f, 0, q.z * 55.0f), sd + 7);
	a += where * (0.0046f * (0.55f - l1.f1 * l1.f1) * (0.3f + rnd(l1.id)) + 0.0026f * (0.50f - l2.f1 * l2.f1)) + 0.0016f * fbm(p * 70.0f, 3, sd + 9);
	// 细沟：大体朝着镜头这边淌，弯弯曲曲，有的地方深、有的地方就没了，不连成格子
	for (int i = 0; i < 2; i++) {
		float fx = i ? 9.5f : 4.0f, g = std::fabs(gn(V(q.x * fx + (i ? 0.8f : 1.3f) * gn(p * V(2.2f, 0, 2.6f), sd + 20 + i), 0.5f, q.z * (i ? 1.9f : 0.8f)), sd + 22 + i)), on = step01(0.02f, 0.40f, gn(p * V(1.7f, 0, 2.1f) + V(i * 5.0f, 0, 1), sd + 26 + i));
		a -= (i ? 0.0034f : 0.0070f) * on * step01(i ? 0.085f : 0.070f, 0.012f, g);
	}
	{                                                                                                                         // 水退一点停一停，沿着岸留下一道一道的小坎，越往上越淡
		float y = p.y - shore() + 0.011f * gn(p * V(2.3f, 0, 2.3f), sd + 30) + 0.0045f * gn(p * V(9.0f, 0, 9.0f), sd + 31), on = step01(0.115f, 0.030f, y) * step01(-0.012f, 0.004f, y) * step01(-0.35f, 0.15f, gn(p * V(1.9f, 0, 1.9f), sd + 32));
		if (on > 0) { float x = std::pow(std::fmax(y, 0.0f) / 0.115f, 0.70f) * 6.5f, z = x - std::floor(x); a += on * 0.0052f * (z * z - 0.35f - 0.9f * step01(0.90f, 1.0f, z)); }
	}
	cell w = worley(V(p.x, 0, p.z) * 23.0f, sd + 24);
	a -= 0.0050f * step01(0.12f, 0.05f, w.f1) * (rnd(w.id) < 0.10f ? 1.0f : 0.0f);                                            // 泥里小虫的眼
	a += 0.0050f * step01(0.28f, 0.10f, w.f1) * (rnd(w.id) > 0.94f ? 1.0f : 0.0f);                                            // 碎石子、碎木渣
	return a;
}
// 泥面真正的高低：网格只抓得住大形，水舔出来的一级一级小坎从一张密格子里问
struct Relief {
	const float* h = nullptr; int part = -1, nx = 0, nz = 0; float x0 = 0, z0 = 0, step = 1;
	float at(float x, float z) const {
		float a = clampf((x - x0) / step, 0.0f, nx - 1.001f), b = clampf((z - z0) / step, 0.0f, nz - 1.001f); int i = (int)a, j = (int)b; a -= i; b -= j;
		const float* q = h + (size_t)i * nz + j;
		return mix(mix(q[0], q[1], b), mix(q[nz], q[nz + 1], b), a);
	}
};
static Relief LAND;
static Paint sheet_skin(const Part& P, Ctx& c, v3* wn, float* disp) {
	const int sd = P.seed * 131 + 9500;
	Paint o;
	const float e = 0.0012f;
	float sunk = 0;
	if (LAND.h && PARTS + LAND.part == &P) {
		const float g = LAND.step * 1.25f, x = c.p.x, z = c.p.z, y = LAND.at(x, z);
		c.n = norm(V(LAND.at(x - g, z) - LAND.at(x + g, z), 2 * g, LAND.at(x, z - g) - LAND.at(x, z + g)));
		sunk = c.p.y - y; c.p.y = y;
	}
	v3 n = c.n, a = norm(std::fabs(n.y) < 0.9f ? cross(V(0, 1, 0), n) : cross(V(1, 0, 0), n)), b = cross(n, a);
	float h = mud_h(P, c.p), ha = (mud_h(P, c.p + a * e) - mud_h(P, c.p - a * e)) / (2 * e), hb = (mud_h(P, c.p + b * e) - mud_h(P, c.p - b * e)) / (2 * e);
	*disp = h + sunk; *wn = norm(n - a * ha - b * hb);
	float mid = fbm(c.p * 9.0f, 3, sd + 30), g = gn(c.p * 60.0f, sd + 31);
	float low = std::fmax(step01(-0.0030f, -0.0062f, h + 0.0012f * mid), step01(0.045f, 0.012f, c.near + 0.012f * mid) * step01(0.80f, 0.97f, c.n.y));      // 沟里、木头脚边一圈汪着水
	float wash = 0;                                                                                                           // 水边上一条，水刚舔过，亮的、平的
	if (shore() < 1e8f) wash = step01(0.024f, 0.004f, c.p.y - shore() + 0.010f * mid);
	if (P.mat == 1) {
		float scum = step01(0.10f, 0.30f, fbm(c.p * V(6.0f, 1.0f, 6.0f), 4, sd + 40, 0.6f) - 0.10f + 0.5f * step01(0.05f, 0.0f, c.near));
		o.alb = mix(V(0.018f, 0.019f, 0.015f), V(0.085f, 0.082f, 0.060f) * (1.0f + 0.4f * g), scum); o.rough = mix(0.04f, 0.80f, scum); o.damp = 1.0f - 0.6f * scum; c.dark = mix(0.4f, 1.0f, c.ao);
		if (scum < 0.5f) *wn = n;
		return o;
	}
	const float scarp = step01(0.975f, 0.80f, c.n.y);                                                                          // 小坎的立面：湿的、深的
	// 离水越近越湿越深；水停过的地方留一线碎渣草屑，上头镶一线干了的白沫
	const float up = shore() < 1e8f ? c.p.y - shore() + 0.010f * gn(c.p * V(1.7f, 0, 1.7f), sd + 50) + 0.0035f * gn(c.p * V(11.0f, 0, 11.0f), sd + 51) : 9.0f, wet = std::fmax(wash, 0.75f * step01(0.075f, 0.012f, up + 0.012f * mid));
	float litter = 0, froth = 0;
	for (int i = 0; i < 4; i++) {
		const float at_ = 0.017f + 0.0215f * i + 0.004f * gn(V(i * 3.7f, 0.5f, 0), sd + 52), on = step01(-0.18f, 0.22f, gn(c.p * V(1.4f, 0, 1.4f) + V(i * 7.0f, 0, 0), sd + 53 + i));
		litter = std::fmax(litter, on * bell(up - at_, 0.0034f) * step01(-0.10f, 0.25f, gn(c.p * V(64.0f, 0, 64.0f), sd + 57) + 0.5f * g)); froth = std::fmax(froth, on * bell(up - at_ - 0.0062f, 0.0030f) * (0.6f + 0.5f * mid));
	}
	float t = 0.032f * (1.0f + 0.55f * mid + 0.25f * g + 30.0f * clampf(h, -0.012f, 0.012f)) * mix(1.0f, 0.60f, std::fmax(low, wet)) * (1.0f - 0.50f * scarp) * (1.0f - 0.62f * litter) * (1.0f + 0.85f * froth);
	o.alb = V(1.12f, 1.0f, 0.80f) * t; o.rough = mix(mix(std::fmin(0.94f + 0.12f * mid, 1.0f), 0.76f, std::fmax(wash, 0.6f * wet)), 0.60f, low); o.damp = mix(0.08f, 0.45f, std::fmax(low, 0.75f * wet));      // 泥是黑的，亮全是反光：糙一点，不然朝着光那一头白成一片
	if (low + wash > 0) *wn = norm(mix(*wn, n, std::fmax(0.85f * low, 0.45f * wash)));
	c.dark = mix(0.35f, 1.0f, c.ao) * (1.0f - 0.25f * low);
	c.rain = low;
	return o;
}

// ---------------- 篾席 ----------------
// 竹篾一经一纬，压二挑二，隔一拃换一回方向，就是人字纹。q.x 绕着篷弯（米）、q.y 顺着船长；一根篾占 P.pu（a 向）、P.pv（l 向）宽，P.hol0、hol1 整张多大。
// q.z：正负是朝外还是朝里；10 上下是一根经的篾头，20 上下是一根纬的，30 是边
struct Weave { float h, edge, along, t, fibre; int id; bool warp, miss; };
static Weave weave(const Part& P, float a, float l, bool back, int only, int sd) {
	Weave w{};
	a += 0.0028f * gn(V(l * 3.1f, a * 1.3f, 0.5f), sd + 1); l += 0.0028f * gn(V(a * 3.1f, l * 1.3f, 7.5f), sd + 2);      // 手编的，没有一根是直的
	const float x = a / P.pu, y = l / P.pv; const int i = (int)std::floor(x), j = (int)std::floor(y); const float fx = x - i - 0.5f, fy = y - j - 0.5f;
	const int per = 11; int m = i % (2 * per); if (m < 0) m += 2 * per; const bool down = m >= per; const int ii = down ? 2 * per - 1 - m : m, ph = (ii + j) & 3;
	bool top = (ph < 2) != back;                                                  // 在上头的是不是经
	for (int turn = 0; turn < 2; turn++) {
		w.warp = only == 1 || (only == 0 && (turn ? !top : top)); w.id = w.warp ? i * 2 + 1 : j * 2;
		const float u = w.warp ? fx : fy, s = w.warp ? l : a, half_ = (0.455f + 0.035f * (rnd1(w.id, sd + 3) - 0.5f)) * (1.0f + 0.05f * gn(V(s * 21.0f, w.id * 3.7f, 0), sd + 4));
		w.edge = std::fabs(u + 0.05f * (rnd1(w.id, sd + 5) - 0.5f)) / half_; w.along = s; w.t = only ? 0.0f : (float)(ph & 1) + (w.warp ? fy : (down ? -fx : fx)) - 0.5f;
		w.fibre = 0.6f * gn(V(s * 9.0f, u * 9.0f + w.id * 5.1f, 0.5f), sd + 6) + 0.4f * gn(V(s * 21.0f, u * 22.0f + w.id * 5.1f, 2.5f), sd + 7);
		const float in = step01(1.02f, 0.88f, w.edge), split = step01(0.055f, 0.0f, std::fabs(u - 0.30f * gn(V(s * 2.0f, w.id * 1.9f, 0), sd + 8))) * step01(0.20f, 0.50f, gn(V(s * 4.5f, w.id * 7.7f, 0), sd + 9));      // 顺着篾劈开的一道
		w.h = mix(-0.0017f, 0.0011f * (1.0f - 0.85f * w.t * w.t) + 0.0006f * (1.0f - w.edge * w.edge) + 0.00016f * w.fibre - 0.0009f * split, in);
		w.miss = false;
		if (only || turn) break;
		if (gn(V(s * 5.3f, w.id * 4.3f, 0), sd + 10) + 0.35f * gn(V(s * 17.0f, w.id * 4.3f, 0), sd + 11) < 0.60f) break;      // 上头这根烂掉了一截，看见底下那根
		w.miss = true;
	}
	if (w.miss) w.h -= 0.0013f;
	return w;
}
static Paint mat_skin(const Part& P, Ctx& c, v3 q, v3 Ta, v3 Tl, v3* wn, float* disp) {
	const int sd = P.seed * 131 + 9700; Paint o; *disp = 0;
	const float code = std::fabs(q.z); const bool rim = code > 25.0f, back = q.z < 0; const int only = rim ? 0 : code > 15.0f ? 2 : code > 5.0f ? 1 : 0;
	const float ex = c.rain, up = c.n.y, big = fbm(V(q.x * 1.5f, q.y * 1.5f, 0.5f), 3, sd + 20), mid = fbm(V(q.x * 9.0f, q.y * 9.0f, 3.5f), 3, sd + 21);
	c.near = std::fmin(c.near, 0.2f); c.toend = 9.0f; c.H = 0.0f; c.puddle = 0;
	float rot = 0;                                                                // 洞边上、烂掉的边上：发黑、起毛
	for (int i = P.f0; i < P.f0 + P.nf; i++) if (FEATS[i].kind == F_BITE) { const Feat& f = FEATS[i]; rot = std::fmax(rot, step01(-0.75f, 0.10f, 1.0f - std::sqrt(sqr((q.x - f.s) / f.l) + sqr((q.y - f.u) / f.w)) + 0.30f * mid)); }
	if (only) rot = std::fmax(rot, 0.45f);
	auto H = [&](float a, float l) {
		float h = weave(P, a, l, back, only, sd).h;
		if (!only && !back) {                                                       // 两头镶的一道竹片，隔一拃拿麻绳绑一道
			for (int e = 0; e < 2; e++) if (P.flags & (1 << e)) { float d = e ? P.hol1 - l : l, in = step01(0.052f, 0.047f, d) * step01(0.003f, 0.008f, d); if (in <= 0) continue; float k = a / 0.115f + 0.3f * gn(V(a * 5.0f, e, 0), sd + 30), z = std::fabs(k - std::floor(k) - 0.5f) * 0.115f;
				h = mix(h, 0.0042f - 0.0016f * sqr((d - 0.0275f) / 0.024f) + 0.0004f * gn(V(a * 6.0f, d * 420.0f, e), sd + 31) + 0.0038f * std::sqrt(sat(1.0f - sqr(z / 0.0085f))) * (1.0f + 0.25f * std::sin(d * 900.0f + a * 500.0f)), in); }
		}
		return h;
	};
	const float e = 0.0009f;
	float h = 0, t, rough, damp = 0.22f + 0.10f * ex; v3 hue = V(1.06f, 1.0f, 0.88f); v3 n = c.n;
	if (rim) { t = 0.085f * (1.0f + 0.5f * gn(c.p * 260.0f, sd + 40)); rough = 0.95f; }
	else {
		h = H(q.x, q.y); const float ga = (H(q.x + e, q.y) - H(q.x - e, q.y)) / (2 * e), gl = (H(q.x, q.y + e) - H(q.x, q.y - e)) / (2 * e);
		n = norm(c.n - Ta * (ga / std::fmax(dot(Ta, Ta), 0.2f)) - Tl * (gl / std::fmax(dot(Tl, Tl), 0.2f)));
		const Weave w = weave(P, q.x, q.y, back, only, sd); const float each = rnd1(w.id, sd + 22) - 0.5f, crown = sat(1.0f - w.t * w.t) * step01(1.0f, 0.5f, w.edge), gap = step01(0.93f, 1.03f, w.edge);
		// 露出来的篾：晒灰了，一根一个深浅；朝天那面让雨泡着，深一点
		float raw = 0.235f * P.tone * (1.0f + 0.55f * each) * (1.0f + 0.22f * w.fibre) * (1.0f + 0.30f * big + 0.12f * mid) * mix(0.75f, 1.10f, ex) * mix(1.0f, 0.70f, step01(0.55f, 0.98f, up) * ex);
		// 刷过的黑桐油：缝里、背阴的里子还在，朝天的、凸着的先掉
		float keep = step01(-0.10f, 0.14f, 0.40f - 0.62f * ex * mix(0.6f, 1.0f, crown) + 1.15f * big + 0.45f * mid + 0.55f * each + (back ? 0.30f : 0.0f) + 0.30f * gap - 0.25f * step01(0.2f, 0.6f, w.fibre));
		t = mix(raw, 0.052f * (1.0f + 0.35f * each + 0.18f * w.fibre + 0.2f * mid), 0.92f * keep); rough = mix(0.92f - 0.05f * w.fibre, 0.78f + 0.08f * mid, keep);      // 再滑，斜着看过去就白得跟天一样亮了
		 hue = mix(hue, V(1.18f, 1.0f, 0.78f), keep);
		// 雨水顺着弯往下带的黑道子
		float lane = gn(V(q.y * 26.0f, q.x * 1.1f, 0.5f), sd + 23) + 0.6f * gn(V(q.y * 70.0f, q.x * 2.2f, 0.5f), sd + 24); t *= 1.0f - 0.52f * step01(0.06f, 0.50f, lane + 0.3f * big) * step01(0.99f, 0.72f, std::fabs(up));
		t *= (1.0f - 0.46f * gap) * (w.miss ? 0.62f : 1.0f); t *= mix(1.0f, 0.46f + 0.18f * w.fibre, rot * 0.85f); rough = mix(rough, 0.95f, 0.7f * rot);
		for (int k_ = 0; k_ < 2; k_++) if (!only && !back && (P.flags & (1 << k_))) { float d = k_ ? P.hol1 - q.y : q.y, in = step01(0.052f, 0.047f, d) * step01(0.003f, 0.008f, d), k = q.x / 0.115f + 0.3f * gn(V(q.x * 5.0f, k_, 0), sd + 30), z = std::fabs(k - std::floor(k) - 0.5f) * 0.115f, tie = step01(0.0092f, 0.0070f, z); t = mix(t, mix(0.17f * (1.0f + 0.3f * gn(V(q.x * 5.0f, d * 300.0f, k_), sd + 32) + 0.3f * mid), 0.24f, tie) * mix(0.6f, 1.0f, ex), in); }
		c.H = 0.0030f * gap + (w.miss ? 0.0025f : 0.0f);
	}
	t *= mix(0.50f, 1.0f, step01(0.05f, 0.55f, c.ao)) * (1.0f - 0.45f * step01(0.012f, 0.001f, c.near) * step01(-0.014f, -0.005f, c.near));      // 挨着架子的那一溜积着灰
	{ float spot, run = rust_at(P, c, &spot); (void)run; (void)spot; }
	if (c.stain > 0) { float z = sat(c.stain * (0.85f + 0.35f * mid)); t *= mix(1.0f, 0.34f, z); damp = mix(damp, 0.85f, 0.7f * z); rough = mix(rough, 0.76f, 0.7f * z); }
	t *= 1.0f - 0.35f * sat(c.ring); t = mix(t, 0.24f * (1.0f + 0.3f * mid), 0.50f * sat(c.scum)); rough = mix(rough, 0.95f, sat(c.scum));
	t *= mix(1.0f, 0.46f, c.band * (1.0f - 0.7f * sat(c.scum))); damp = mix(damp, 0.95f, c.band); rough = mix(rough, 0.76f, 0.8f * c.band * (1.0f - sat(c.scum)));
	{ float g = sat(c.slime); t = mix(t, 0.060f * (1.0f + 0.5f * mid), 0.85f * g); hue = mix(hue, V(0.98f, 1.03f, 0.70f), g); rough = mix(rough, 0.74f, g); damp = mix(damp, 0.80f, g); }
	const float ms = rim || back ? 0.0f : moss_at(P, c, c.p);
	if (ms > 0) { t = mix(t, 0.080f * (1.0f + 0.5f * gn(c.p * 85.0f, 832)), 0.85f * ms); hue = mix(hue, V(0.90f, 1.08f, 0.52f), ms); rough = mix(rough, 0.97f, ms); damp *= 1.0f - 0.5f * ms; }
	if (W.lift != 1.0f) t *= mix(W.lift, 1.0f + 0.15f * (W.lift - 1.0f), step01(-0.15f, 0.25f, dot(c.n, V(0.45f, 0.55f, -0.70f))));
	o.alb = hue * clampf(t, 0.008f, 0.60f); o.rough = clampf(rough, 0.05f, 1.0f); o.damp = sat(damp); *wn = n;
	c.dark = mix(0.30f, 1.0f, c.ao) * (1.0f - 0.45f * sat(-h / 0.0017f)); c.dark = 1.0f - (1.0f - c.dark) * (1.0f - W.airy);
	return o;
}
