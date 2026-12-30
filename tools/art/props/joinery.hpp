// 吊桥、栈道、梯子、栏杆共用的底子：一根一根的木料、三股拧的麻绳。
// 一件东西是几十根料拼的。每根料单独一份数（多长多宽、怎么弯、两头怎么断、哪儿有节疤、哪儿让绳子勒出沟），由 joinery.py 填好送进来；
// 形状和皮都在这根料自己的坐标里算：t 顺着长，a 横着（宽），b 横着（厚，朝上），所以几十块板块块不一样，也不费格子。
// 木头的皮和颜色照 timber.hpp（场景资产师的老木头）的数，改成一根一根能给不同的；端面的年轮和放射裂、脚踩亮的、绳子勒的、钉子是这儿加的。
#pragma once
#include "core.hpp"
#include <vector>

// 全是小数，Python 那边按这个次序排一行（joinery.py 的 FIELDS）
struct Timber {
	v3 O, T, A, B;                                           // t = 0 那头的正中在哪、顺着长朝哪、宽朝哪、厚朝哪（右手的）
	float L, ha, hb, sa, sb, edge, kind, seed;               // 多长、半宽、半厚、那一头是这一头的几成（宽、厚）、棱揉圆多少、0 板 1 圆木 2 劈开的半圆木（上头平）3 砍方的圆木 4 石头
	float bowa, bowb, wava, wavb, twist, cup, wane, facet;   // 中间拱出去多少（两向）、扭来扭去多少（两向）、那一头比这一头拧了多少弧度、板面翘多少、边上起伏多少、斧子印多深
	float pitha, pithb, ringw, relief;                       // 树芯偏在哪、一圈年轮多宽、硬的比软的高多少
	float e0, e1, x0, x1, la0, la1, lb0, lb1;                // 两头：0 锯平 1 斧子砍的 2 烂圆了 3 撕断的 4 榫 5 削尖的桩；多长（烂进去、茬多长、榫多长、尖多长）；端面顺着宽、厚各斜多少
	float rot, tone, moss, soak, soak0, soak0l, soak1, soak1l;   // 整根烂了几成、颜色深浅、长不长苔、整根多湿、两头湿到多深
	float calm, warm, fine, flare;                           // 整根磨得多光、偏暖几成、细纹多强、t = 0 那头带着树根张开几成（圆木用）
	float f0, fn;                                            // 细节从第几条到第几条
};
struct Feat { float k[10]; };
enum { KNOT = 1, SPLIT, HOLE, GROOVE, CHOP, BITE, NAIL, SHINE, HOUSE, STAIN, SLICE };
static float HAIR = 0;                                       // 出网格的时候，窄过这么多的干裂不刻进形里（减面会减成一坨烂的），只留给贴图
static std::vector<Timber> WOOD;
static std::vector<Feat> FEAT;

// ---------------- 摆到哪儿：一根料自己的坐标和外头的坐标 ----------------

static inline void bend(const Timber& w, float t, float& a, float& b, float& tw) {        // 芯子在 t 那儿偏了多少、拧了多少
	float u = t / w.L, h = 4.0f * u * (1.0f - u), N = t + w.seed * 3.77f;
	a = w.bowa * h + w.wava * gn(V(N * 1.15f, 0.5f, 3.5f), 701);
	b = w.bowb * h + w.wavb * gn(V(N * 1.05f, 7.5f, 1.5f), 702);
	tw = w.twist * (u - 0.5f);
}
static inline tim enter(const Timber& w, v3 p) {
	v3 e = p - w.O;
	tim q{dot(e, w.T), dot(e, w.A), dot(e, w.B)};
	float a, b, tw; bend(w, clampf(q.t, 0.0f, w.L), a, b, tw);
	q.a -= a; q.b -= b;
	float c = std::cos(tw), s = std::sin(tw);
	return {q.t, c * q.a + s * q.b, -s * q.a + c * q.b};
}
static inline v3 leave(const Timber& w, const tim& q) {
	float a, b, tw; bend(w, clampf(q.t, 0.0f, w.L), a, b, tw);
	float c = std::cos(tw), s = std::sin(tw);
	return w.O + w.T * q.t + w.A * (c * q.a - s * q.b + a) + w.B * (s * q.a + c * q.b + b);
}
static inline v3 leave_dir(const Timber& w, const tim& at, v3 n) {                         // 朝向：n = (t, a, b)
	float a0, b0, tw, a1, b1, t1; float t = clampf(at.t, 0.0f, w.L);
	bend(w, std::fmax(t - 0.02f, 0.0f), a0, b0, t1); bend(w, std::fmin(t + 0.02f, w.L), a1, b1, t1); bend(w, t, a0 = a0, b0 = b0, tw);
	float sa = 0, sb = 0; { float x0, y0, x1, y1, z; bend(w, std::fmax(t - 0.02f, 0.0f), x0, y0, z); bend(w, std::fmin(t + 0.02f, w.L), x1, y1, z); float l = std::fmin(t + 0.02f, w.L) - std::fmax(t - 0.02f, 0.0f); sa = (x1 - x0) / l; sb = (y1 - y0) / l; }
	float c = std::cos(tw), s = std::sin(tw), na = c * n.y - s * n.z, nb = s * n.y + c * n.z;
	return norm(w.T * (n.x - sa * na - sb * nb) + w.A * na + w.B * nb);
}

// ---------------- 大形 ----------------

static float barbs(float a, float b, float big, float tall, float ha, int s) {              // 撕断的茬：断口整个是斜的，刺有宽有窄，多数短，少数几根长；薄板上的刺是扁的
	float wa = a / big + 0.55f * gn(V(a * 21.0f, 0.5f, b * 9.0f + s), s + 1) + 0.25f * gn(V(a * 55.0f, 3.5f, b * 30.0f + s), s + 4), wb = b / (big * 0.55f) + 0.40f * gn(V(a * 24.0f, 5.5f, b * 24.0f), s + 2);
	cell c = worley(V(wa, 0.5f, wb), s, 0.95f);
	float h = rnd(c.id); h = h * h * mix(0.4f, 1.0f, h);
	float slope = 0.42f * gn(V(a * 7.0f, 0.5f, s * 0.37f), s + 3) + (rnd(hsh(s, 5, 9, 1)) - 0.5f) * 0.75f * a / ha;
	return tall * (slope + 1.05f * h - 0.32f - (0.42f + 0.75f * h) * c.f1);
}
static inline float around(const Timber& w, float ang, const tim& q, float* lat) {        // 朝 ang 那边走出去多远，横着偏多少
	float c = std::cos(ang * 0.01745329f), s = std::sin(ang * 0.01745329f);
	*lat = -q.a * s + q.b * c;
	return q.a * c + q.b * s;
}
static inline float slice_at(const Timber& w, const float* k, const tim& q) {              // 斜着劈的那个面：大于 0 的是劈掉的
	float lat, o = around(w, k[1], q, &lat), c = std::fabs(std::cos(k[1] * 0.01745329f)), s = std::fabs(std::sin(k[1] * 0.01745329f));
	float rim = std::fmin(w.ha / std::fmax(c, 0.02f), w.hb / std::fmax(s, 0.02f));
	return q.t - k[2] - k[4] * lat - k[3] * (rim - o);
}
static float section(const Timber& w, const tim& q, float N, float u) {
	float ha = w.ha * mix(1.0f, w.sa, u), hb = w.hb * mix(1.0f, w.sb, u);
	int kind = (int)w.kind;
	if (kind == 0) {                                                                     // 板：两条边各走各的，树皮底下的边是斜的
		float s = q.a > 0 ? 1.0f : -1.0f, v = q.b > 0 ? 1.0f : -1.0f;
		ha += w.wane * (0.75f * gn(V(N * 1.7f, s * 3.1f, 0.5f), 601) + 0.45f * gn(V(N * 4.9f, s * 3.1f, 2.5f), 602));
		ha -= w.wane * 0.55f * sat(q.b / hb) * step01(-0.2f, 0.4f, gn(V(N * 0.7f, s * 5.1f, 6.5f), 608));
		hb += 0.16f * w.wane * (gn(V(N * 1.9f, v * 2.3f, 4.5f), 603) + 0.8f * gn(V(N * 3.1f, q.a * 8.0f, v * 2.3f + 8.0f), 604));
		return smax(std::fabs(q.a) - ha, std::fabs(q.b) - hb, w.edge);
	}
	float th = std::atan2(q.b, q.a), c = std::cos(th), s = std::sin(th);
	float r = ha * (1.0f + w.wane * (0.62f * gn(V(c * 1.1f, N * 0.9f, s * 1.1f), 605) + 0.38f * gn(V(c * 2.4f, N * 2.3f, s * 2.4f), 606)));
	if (w.flare > 0) { float x = std::exp(-std::fmax(q.t, 0.0f) / 0.17f); r += ha * w.flare * x * (0.35f + 1.5f * sqr(sat(0.5f + 0.9f * gn(V(c * 1.7f, 0.5f, s * 1.7f), 610 + (int)w.seed)))); }
	float d = std::sqrt(q.a * q.a + sqr(q.b * ha / hb)) - r;
	if (kind == 2) d = smax(d, q.b - 0.30f * hb - 0.10f * hb * gn(V(N * 1.4f, q.a * 5.0f, 0.5f), 607), w.edge);
	if (kind == 3) {
		float k = 0.80f, x = 0.05f * ha * gn(V(N * 2.1f, 0.5f, 0.5f), 609);
		d = smax(d, smax(std::fabs(q.a) - ha * k - x, std::fabs(q.b) - hb * k + x, w.edge), w.edge);
	}
	return d;
}
static float finish_end(const Timber& w, const tim& q, int far, float d, float ha, float hb) {    // 两头
	float kind = far ? w.e1 : w.e0, x = far ? w.x1 : w.x0, out = far ? q.t - w.L : -q.t;
	out += (far ? w.la1 : w.la0) * q.a + (far ? w.lb1 : w.lb0) * q.b;
	float sd = w.seed * 2.0f + far + 0.37f;
	if (out < -std::fmax(x * 1.6f, 0.05f) - 0.02f) return d;
	switch ((int)kind) {
	case 0: return smax(d, out + 0.0034f * gn(V(q.a * 15.0f, q.b * 15.0f, sd), 611) + 0.0012f * gn(V(q.a * 9.0f, q.b * 90.0f, sd), 612), 0.007f);
	case 1: return smax(d, (out + x * facets(V(q.a, q.b, sd * 0.31f), std::fmax(ha, hb) * 0.9f, 613) + 0.25f * x * chips(V(q.a, q.b, sd), 0.03f, 614)) * 0.80f, 0.006f);
	case 2: {
		float e = 0.62f * (sqr(q.a / ha) + sqr(q.b / hb)) - 0.35f + 1.15f * fbm(V(q.a * 13.0f, q.b * 13.0f, sd), 3, 615, 0.6f);
		return smax(d, (out + x * e) * 0.62f, 0.012f);
	}
	case 3: return smax(d, (out - barbs(q.a, q.b, 0.026f + 0.10f * ha * 0.3f, x, ha, (int)(w.seed * 7) + 616 + far)) * 0.30f, 0.003f);
	case 4: {
		float tongue = std::fmax(std::fabs(q.a) - ha * 0.50f, std::fabs(q.b) - hb * 0.42f);
		return smax(d, std::fmin(out, std::fmax(tongue, out - x - 0.010f * gn(V(q.a * 30.0f, q.b * 30.0f, sd), 617))), 0.005f);
	}
	case 5: {                                                                             // 削尖的：四五刀砍出来的斜面
		float f = std::fmax(std::fmax(q.a * 0.9f + q.b * 0.35f, -q.a * 0.8f + q.b * 0.5f), std::fmax(q.a * 0.25f - q.b * 0.95f, -q.a * 0.6f - q.b * 0.75f)) / ha;
		return smax(d, (out + x * (f - 0.12f)) / std::sqrt(1.0f + sqr(x / ha)), 0.004f);
	}
	}
	return smax(d, out, 0.004f);
}
// 压脚的石头、凿出来的石眼：石灰岩，一层一层的，断面是平的；颜色和细处照 limestone.hpp 的数，缩到巴掌大到半米
static inline v3 rock_at(const Timber& w, const tim& q) { return V(q.t - w.L * 0.5f, q.b, q.a) + V(w.seed * 1.9f, w.seed * 0.7f, 0); }
static inline float rock_bed(const Timber& w, v3 p) { return p.y + 0.16f * p.x - 0.10f * p.z + 0.010f * gn(p * 5.0f, 731); }
// 天生的：从崖上崩下来的一块。上下是层面，四周是裂开的竖面；两三条断口还是利的，别的棱叫雨磨圆了；顶上缺一层，露出一级台阶；软的层往里缩，硬的层挑出来，叫雨冲出几道竖沟
static float rock_fallen(const Timber& w, const tim& q, int sd) {
	v3 p = V(q.t - w.L * 0.5f, q.b, q.a), h = V(w.L * 0.5f, w.hb, w.ha), g = rock_at(w, q);
	const float m = std::fmin(h.x, std::fmin(h.y, h.z)), ed = std::fmin(w.edge, 0.15f * m);                    // 越小的石头棱越利，不然像面包
	v3 z = p + V(gn(g * 5.0f, 761), 0.5f * gn(g * 5.0f, 762), gn(g * 5.0f, 763)) * (0.05f * m);                  // 面不是死平的
	const bool road = w.rot > 0;                                                              // 当路面踩的（rot = 1）：顶上是平的，不缺层、不掉角
	const float lie = road ? 0.10f : 1.0f;
	v3 nt = norm(V(0.62f * lie * (rnd1(1, sd) - 0.5f), 1.0f, 0.50f * lie * (rnd1(2, sd) - 0.5f))), nb = norm(V(0.5f * (rnd1(3, sd) - 0.5f), -1.0f, 0.5f * (rnd1(4, sd) - 0.5f)));
	float top = dot(nt, z) - h.y * (road ? 0.96f : 0.88f), r = smax(top, dot(nb, z) - h.y * 0.90f, ed);
	const int K = 5 + (rnd1(5, sd) > 0.55f); float turn = 6.2832f * rnd1(6, sd);
	float m1 = top, m2 = -9.0f;                                                          // 最外头的两个面：差得少就是在大棱边上
	auto pass = [&](float d) { if (d > m1) { m2 = m1; m1 = d; } else if (d > m2) m2 = d; };
	for (int i = 0; i < K; i++) {
		float a = turn + (i + 0.62f * (rnd1(i, sd + 7) - 0.5f)) * 6.2832f / K, x = 1.75f;
		v3 n = norm(V(std::cos(a), 0.66f * (rnd1(i, sd + 8) - 0.42f), std::sin(a)));
		float s0 = std::pow(std::pow(std::fabs(n.x * h.x), x) + std::pow(std::fabs(n.z * h.z), x), 1.0f / x) * (0.86f + 0.16f * rnd1(i, sd + 9)), d = dot(n, z) - s0;
		bool sharp = i == 0 || i == 2 || rnd1(i, sd + 10) < 0.22f;
		if (sharp) d += 0.040f * m * chips(g * V(1.0f, 0.75f, 1.0f), 0.55f * m + 0.04f, 765 + i) + 0.010f * m * chips(g, 0.16f * m + 0.02f, 768);      // 崩口：几片大的斜面接着，浅浅的
		else {
			float wall = step01(0.75f, 0.35f, std::fabs(n.y));
			d += wall * 0.060f * m * gn(V(g.x * 2.2f / m, g.y * 0.30f / m, g.z * 2.2f / m), 767);                              // 雨冲的竖沟
		}
		pass(d);
		r = smax(r, d, sharp ? 0.0045f : ed * (0.7f + 0.9f * rnd1(i, sd + 11)));
	}
	const float rim = m1 - m2;
	for (int i = road; i < 2; i++) {                                                       // 磕掉的角：一个上头的，一个随便哪儿
		float a = turn + 6.2832f * (0.19f + 0.47f * i + 0.12f * rnd1(i, sd + 12));
		v3 n = norm(V(std::cos(a), i ? 0.9f * rnd1(5, sd + 12) - 0.2f : 0.8f, std::sin(a)));
		float s0 = std::fabs(n.x) * h.x * 0.80f + std::fabs(n.y) * h.y * 0.86f + std::fabs(n.z) * h.z * 0.80f;
		r = smax(r, dot(n, z) - s0 * (0.70f + 0.13f * rnd1(i, sd + 13)) + 0.050f * m * chips(g, 0.42f * m + 0.03f, 770 + i), 0.0045f);
	}
	const float th = h.y * (0.22f + 0.24f * rnd1(8, sd));
	if (!road) {                                                                           // 顶上缺的那一层：断口齐齐的一级
		float a = turn + 6.2832f * rnd1(7, sd);
		v3 n = norm(V(std::cos(a), 0.10f, std::sin(a)));
		float side = dot(n, z) - (std::fabs(n.x) * h.x + std::fabs(n.z) * h.z) * (0.62f * rnd1(9, sd) - 0.16f) + 0.05f * m * gn(g * 11.0f, 771) + 0.04f * m * chips(g, 0.07f, 772);
		r = smax(r, std::fmin(top + th + 0.012f * gn(g * 9.0f, 773), side), 0.004f);
	}
	auto slip = [&](float x, float wide, int salt) { float u = x / wide + 0.35f * gn(g * (0.9f / m), salt + 1); float i = std::floor(u), f = u - i, e = 0.022f / wide; return mix(rnd1((int)i, salt), rnd1((int)i + 1, salt), step01(1.0f - e, 1.0f, f)) - 0.5f; };      // 竖着的裂口把层错开：一条缝走不了多远就断
	const float yb = rock_bed(w, g) + 3.0f * rnd1(10, sd) + 0.52f * m * slip(g.x + 0.45f * g.z + 0.20f * g.y, 0.95f * m, sd + 31) + 0.20f * m * slip(g.z - 0.40f * g.x - 0.25f * g.y, 1.30f * m, sd + 33), far = step01(0.015f, 0.07f, -top) * (road ? 1.0f : step01(0.015f, 0.06f, std::fabs(top + th)));      // 岩层：大的一档两三层，小的一档再细分，每层自己伸出来多少；顶上那两级是层面，平的，不动
	r -= far * m * (0.080f * strata(yb, g, 0.80f * m + 0.015f, sd + 14, 0.9f * m) + 0.022f * step01(0.0f, 0.35f, gn(g * (1.6f / m) + V(4, 0, 0), 777)) * strata(yb + 0.31f, g, 0.24f * m + 0.012f, sd + 15, 0.6f * m));
	r += far * m * (0.050f * chips(g * V(1.0f, 0.85f, 1.0f), 0.50f * m + 0.02f, 778) + 0.022f * chips(g * V(0.85f, 1.15f, 0.85f), 0.19f * m + 0.012f, 779));      // 敲开、崩开的斜面：一块石头是一片片斜面拼起来的，不是一道道横纹
	{                                                                                      // 节理切出来的块：棱边上掉了两三成，口子是方的
		float b = blocks(V(g.x + 0.2f * g.z, yb, g.z - 0.2f * g.x), V(0.95f, 0.62f, 0.95f) * (m + 0.03f), sd + 16);
		r += 0.13f * m * step01(0.27f, 0.20f, b) * step01(0.42f * m, 0.02f * m, rim + 0.08f * m * gn(g * (2.0f / m), 776));
	}
	r += 0.05f * m * gn(g * (0.55f / m), 733);
	{ v3 e = V(std::fabs(z.x) / h.x, std::fabs(z.y) / h.y, std::fabs(z.z) / h.z); float l = std::pow(std::pow(e.x, 5.0f) + std::pow(e.y, 5.0f) + std::pow(e.z, 5.0f), 0.2f); r = smax(r, (l - 1.09f) * m * 0.9f, 0.012f); }      // 两个面碰出来的尖角别伸出框外
	return r + 0.008f * chips(g * V(0.9f, 1.4f, 0.9f), 0.10f, 739) * step01(0.0f, 0.35f, gn(g * 3.0f + V(0, 9, 0), 753));
}
static float rock_body(const Timber& w, const tim& q) {
	int sd = 900 + (int)(w.seed * 13.0f);
	v3 p = V(q.t - w.L * 0.5f, q.b, q.a), h = V(w.L * 0.5f, w.hb, w.ha);
	v3 o = V(std::fabs(p.x) - 1.2f * h.x, std::fabs(p.y) - 1.2f * h.y, std::fabs(p.z) - 1.2f * h.z);
	float m0 = std::fmax(o.x, std::fmax(o.y, o.z));
	if (m0 > 0.05f) return m0;
	if (!(w.relief > 0)) return rock_fallen(w, q, sd);
	float r = -1e9f;
	const int M = 11;
	for (int i = 0; i < M; i++) {                                                         // 十一个断面围一块，外加上下两个层面：石灰岩顺着层裂
		float y = 1.0f - 2.0f * (i + 0.5f) / M, a = i * 2.39996f + 1.4f * rnd1(i, sd), c = std::sqrt(std::fmax(1.0f - y * y, 0.0f));
		v3 n = norm(V(c * std::cos(a), 0.8f * y + 0.30f * (rnd1(i, sd + 1) - 0.5f), c * std::sin(a)));
		float x = 1.7f - 0.6f * w.wane, s = std::pow(std::pow(std::fabs(n.x * h.x), x) + std::pow(std::fabs(n.y * h.y), x) + std::pow(std::fabs(n.z * h.z), x), 1.0f / x);
		float d = dot(n, p) - s * (0.72f + 0.24f * rnd1(i, sd + 2));
		r = i ? smax(r, d, w.edge * (0.5f + rnd1(i, sd + 3))) : d;
	}
	for (int i = 0; i < 2; i++) {
		v3 n = norm(V(0.30f * (rnd1(i, sd + 4) - 0.5f), i ? -1.0f : 1.0f, 0.30f * (rnd1(i, sd + 5) - 0.5f)));
		r = smax(r, dot(n, p) - h.y * (0.74f + 0.22f * rnd1(i, sd + 6)), w.edge);
	}
	v3 g = rock_at(w, q);
	float y = rock_bed(w, g) * 21.0f, m = std::fmin(h.x, std::fmin(h.y, h.z));
	float k = 2.0f + 5.0f * w.wane;                                                       // 断面没围住的那一边，拿个壳兜着：wane = 0 是椭圆的，1 是方墩子
	{ v3 e = V(std::fabs(p.x) / h.x, std::fabs(p.y) / h.y, std::fabs(p.z) / h.z); float l = std::pow(std::pow(e.x, k) + std::pow(e.y, k) + std::pow(e.z, k), 1.0f / k); r = smax(r, (l - 1.08f) * std::fmin(h.x, std::fmin(h.y, h.z)) * 0.9f, w.edge); }
	r += 0.085f * m * gn(g * (0.55f / m), 733) + 0.055f * m * gn(V(0.5f, y, 0.5f), 735) * step01(-0.3f, 0.3f, gn(g * 4.0f, 737));      // 大处不平；软的层往里缩
	r += w.relief > 0 ? w.facet * chips(g, 0.075f, 739) : w.facet * chips(g * V(0.8f, 1.5f, 0.8f), 0.12f, 739) * step01(-0.10f, 0.30f, gn(g * 3.0f + V(0, 9, 0), 753));      // 凿过的满是凿痕；天生的只一片一片崩过
	return r;
}
static float timber(const Timber& w, tim q) {
	float u = sat(q.t / w.L), N = q.t + w.seed * 3.77f, ha = w.ha * mix(1.0f, w.sa, u), hb = w.hb * mix(1.0f, w.sb, u);
	if (w.cup != 0.0f) q.b -= w.cup * (sqr(q.a / ha) - 0.33f);
	bool stone = (int)w.kind == 4;
	float d = stone ? rock_body(w, q) : section(w, q, N, u);
	if (d > 0.08f) return std::fmax(d, std::fmax(-q.t, q.t - w.L) - 0.15f);
	if (stone) goto cuts;
	if (w.facet > 0) d += w.facet * chips(V(N * 0.50f, q.a, q.b), 0.085f, 621);
	if (w.rot > 0) d += w.rot * (0.020f * sat(0.15f + fbm(V(N * 2.6f, q.a * 9.0f, q.b * 9.0f), 3, 623, 0.6f)) + 0.012f * step01(0.15f, 0.45f, gn(V(N * 1.3f, q.a * 4.0f, q.b * 4.0f), 624)));
	if ((int)w.kind) {                                                                    // 圆木身上雨水冲出来的长沟
		float bnd = 0.022f * gn(V(N * 1.7f, 2.5f, 0), 541); v3 g = V((q.a + bnd) * 17.0f, N * 0.75f, (q.b - bnd) * 17.0f);
		float x = std::fabs(gn(g, 542) + 0.35f * gn(g * V(2.1f, 2.6f, 2.1f), 543));
		d += 0.0075f * w.fine * step01(0.17f, 0.0f, x) * mix(0.30f, 1.0f, step01(-0.30f, 0.30f, gn(V(q.a * 3.0f, N * 1.3f, q.b * 3.0f), 544)));
	}
	cuts:
	const Feat* f = FEAT.data() + (int)w.f0;
	for (int i = 0; i < (int)w.fn; i++) {
		const float* k = f[i].k; float lat;
		switch ((int)k[0]) {
		case HOLE: {                                                                      // 轴（0 穿厚 1 穿宽）、t、横着、半长、半宽（圆的只看半长）、圆不圆
			float e = q.t - k[2], c = (k[1] > 0.5f ? q.b : q.a) - k[3];
			float h = k[6] > 0.5f ? std::sqrt(e * e + c * c) - k[4] : std::fmax(std::fabs(e) - k[4], std::fabs(c) - k[5]);
			if (stone) {                                                                      // 石头上凿的：四边不齐；k[7] = 从前头（-a）往里凿多深，到底就停
				h = (k[6] > 0.5f ? h : smax(std::fabs(e + 0.06f * c) - k[4], std::fabs(c - 0.05f * e) - k[5], 0.035f)) + 0.011f * gn(V(e * 13.0f, c * 13.0f, q.a * 9.0f + w.seed), 745) + 0.006f * facets(V(e, c, q.a), 0.05f, 747);
				if (k[7] > 0) h = std::fmax(h, q.a + w.ha - k[7]);
				d = smax(d, -h, 0.022f); break;
			}
			d = smax(d, -h, 0.004f); break; }
		case GROOVE: {                                                                    // 绳子勒的：哪一面（朝哪边的度数，-1 = 一圈）、t、半宽、多深、斜多少
			float o = around(w, k[1] < 0 ? 90.0f : k[1], q, &lat), m = k[1] < 0 ? 1.0f : step01(0.0f, 0.45f * std::fmin(ha, hb), o);
			d += k[4] * bell(q.t - k[2] - k[5] * lat, k[3]) * m; break; }
		case HOUSE: {                                                                     // 开的槽：哪一面、t、半长、多深、斜多少
			float o = around(w, k[1], q, &lat), rim = std::fabs(std::cos(k[1] * 0.01745329f)) * ha + std::fabs(std::sin(k[1] * 0.01745329f)) * hb;
			d = smax(d, -std::fmax(std::fabs(q.t - k[2] - k[5] * lat) - k[3], rim - k[4] - o), 0.006f); break; }
		case CHOP: {                                                                      // 砍出来的脚窝：朝哪边、踩的面在哪、多深、往上多高收完、踩的面往外低多少
			float o = around(w, k[1], q, &lat), in = ha - k[3], sl = k[3] / k[4];
			float lip = q.t - k[2] + k[5] * (o - in) + 0.010f * bell(lat, ha * 0.45f) - 0.004f * gn(V(o * 30.0f, lat * 30.0f, k[2] * 9.0f), 631);
			float back = (o - in - (q.t - k[2]) * sl + 0.006f * facets(V(o, lat, q.t), 0.06f, 632)) / std::sqrt(1.0f + sl * sl);
			d = smax(d, smin(lip, back, 0.010f), 0.010f); break; }
		case SLICE: {                                                                     // 头上斜着劈掉的一片：从哪一面、面上从哪儿开始劈、每深一米往前走几米、横着斜多少
			float u = slice_at(w, k, q);
			d = smax(d, (u + 0.012f * facets(V(q.a, q.b, q.t), 0.10f, 635) + 0.004f * chips(V(q.a, q.b, q.t), 0.03f, 636)) / std::sqrt(1.0f + sqr(k[3]) + sqr(k[4])), 0.005f); break; }
		case BITE: {                                                                      // 缺了一口：朝哪边、t、半长、多深、横着多宽、乱数
			float o = around(w, k[1], q, &lat), rim = std::fmin(ha / std::fmax(std::fabs(std::cos(k[1] * 0.01745329f)), 0.02f), hb / std::fmax(std::fabs(std::sin(k[1] * 0.01745329f)), 0.02f));
			float e = std::sqrt(sqr((q.t - k[2]) / k[3]) + sqr(std::fmin(o - rim, 0.0f) / k[4]) + sqr(lat / k[5]));
			e += 0.20f * gn(V(N * 4.0f, q.a * 13.0f, q.b * 13.0f), 633 + (int)k[6]);
			float in = HAIR > 0 ? 0.0f : step01(0.95f, 0.70f, e) * 0.10f * gn(V(N * 8.0f, q.a * 60.0f, q.b * 60.0f), 634 + (int)k[6]);      // 细的毛茬只长在缺口里头，不然口子边上一圈碎点
			d = smax(d, (1.0f - e - in) * k[4] * 0.6f, 0.004f); break; }
		default: break;
		}
	}
	if (stone) return d;
	d = finish_end(w, q, 0, d, w.ha, w.hb);
	d = finish_end(w, q, 1, d, w.ha * w.sa, w.hb * w.sb);
	for (int i = 0; i < (int)w.fn; i++) {                                                 // 干裂的长缝：朝哪边、从哪到哪、多宽、多深、乱数。从头上裂进来的，t0 写到头外面去
		const float* k = f[i].k;
		if ((int)k[0] != SPLIT || q.t < k[2] || q.t > k[3] || k[4] < HAIR) continue;
		float lat, o = around(w, k[1], q, &lat);
		if (o < 0) continue;
		float open = std::pow(std::fmax(std::sin(3.14159265f * (q.t - k[2]) / (k[3] - k[2])), 0.0f), 0.65f);
		lat += 0.014f * gn(V(N * 1.9f, 0.5f, k[6]), 511) + 0.0045f * gn(V(N * 8.0f, 0.5f, k[6]), 512) + 0.0012f * gn(V(N * 33.0f, 0.5f, k[6]), 513);
		float wide = k[4] * open * sat(1.0f + d / (k[5] * open + 0.001f));
		d = smax(d, wide - std::fabs(lat), 0.0025f);
	}
	return d;
}

// ---------------- 皮 ----------------

static float ring_r(const Timber& w, const tim& q, float N) {                              // 到树芯多远
	float a = q.a - w.pitha - 0.018f * gn(V(N * 1.1f, 1.5f, 0), 501), b = q.b - w.pithb - 0.018f * gn(V(N * 1.1f, 7.5f, 0), 502), r = std::sqrt(a * a + b * b);
	r += 0.012f * gn(V(q.a * 6.0f, N * 0.9f, q.b * 6.0f), 503) + 0.0035f * gn(V(q.a * 19.0f, N * 2.4f, q.b * 19.0f), 504);
	const Feat* f = FEAT.data() + (int)w.f0;
	for (int i = 0; i < (int)w.fn; i++) {
		const float* k = f[i].k; float lat;
		if ((int)k[0] != KNOT) continue;
		float o = around(w, k[2], q, &lat);
		if (o < 0) continue;
		float d = std::sqrt(lat * lat + sqr((q.t - k[1] - o * 0.25f) * 0.72f));
		r = mix(r, d * 0.85f + 0.004f, step01(k[3] * 1.1f, k[3] * 0.5f, d));
		r += k[3] * 0.75f * bell(d - k[3] * 0.9f, k[3] * 1.1f) * step01(k[3] * 0.5f, k[3] * 1.1f, d);
	}
	return r;
}
// 节疤：圈不圆也不闭合，里头一圈一圈，从芯子往外炸开两三道
static float knots(const Timber& w, const tim& q, float* rim, float* star, float* coil, float* swell) {
	float s = 0; *rim = *star = *swell = 0; *coil = 0.5f;
	const Feat* f = FEAT.data() + (int)w.f0;
	for (int i = 0; i < (int)w.fn; i++) {
		const float* k = f[i].k; float lat;
		if ((int)k[0] != KNOT) continue;
		float o = around(w, k[2], q, &lat);
		if (o < 0) continue;
		float e = (q.t - k[1] - o * 0.25f) * 0.72f, l = std::sqrt(lat * lat + e * e) + 1e-6f;
		if (l > k[3] * 2.6f) continue;
		float x = lat / l, y = e / l, sd = k[1] * 7.3f + w.seed * 1.9f;
		float d = l / (k[3] * (1.0f + 0.16f * gn(V(x * 1.3f, y * 1.3f, sd), 661) + 0.07f * gn(V(x * 4.0f, y * 4.0f, sd), 662)));
		float in = step01(1.03f, 0.88f, d);
		if (in >= s) *coil = 0.5f + 0.5f * std::cos(6.2832f * l / 0.0042f + 1.6f * gn(V(x * 2.0f, y * 2.0f, sd + 3.0f), 664));
		s = std::fmax(s, in);
		*rim = std::fmax(*rim, bell(d - 1.0f, 0.12f) * mix(0.12f, 1.0f, step01(-0.22f, 0.22f, gn(V(x * 1.25f, y * 1.25f, sd + 5.0f), 663))));
		*swell = std::fmax(*swell, bell(d - 1.30f, 0.45f));
		for (int j = 0; j < 3; j++) {                                                     // 有的只裂一道，有的两三道，长短不齐，夹角也不匀
			float r0 = 0.5f + 0.5f * std::sin(sd * 37.0f + 11.3f * (float)j), r1 = 0.5f + 0.5f * std::sin(sd * 53.0f + 7.1f * (float)j), far = mix(0.45f, 1.04f, r1);
			if (j > 0 && r0 < (j == 1 ? 0.30f : 0.62f)) continue;
			float a = sd * 2.7f + 2.1f * (float)j + 1.7f * (r0 - 0.5f), c = std::cos(a), z = std::sin(a);
			float along = x * c + y * z, off = std::fabs(-x * z + y * c) * d, wide = mix(0.075f, 0.14f, r1) * step01(far, far * 0.05f, d);
			if (along > 0) *star = std::fmax(*star, step01(wide, wide * 0.35f, off + 0.035f * gn(V(l * 260.0f, sd, (float)j), 666)) * step01(far, far * 0.8f, d));
		}
		{ float pit = mix(0.10f, 0.42f, sqr(0.5f + 0.5f * std::sin(sd * 71.0f))); *star = std::fmax(*star, step01(pit, pit * 0.5f, d)); }      // 芯子烂没烂空
	}
	return s;
}
static tim round_knots(const Timber& w, tim q) {                                          // 顺着长的丝碰上节疤，从两边绕过去
	const Feat* f = FEAT.data() + (int)w.f0; float da = 0, db = 0;
	for (int i = 0; i < (int)w.fn; i++) {
		const float* k = f[i].k; float lat;
		if ((int)k[0] != KNOT) continue;
		float o = around(w, k[2], q, &lat);
		if (o < 0) continue;
		float R = k[3] * 1.15f, e = (q.t - k[1] - o * 0.25f) / (2.5f * R), push = R * R * std::exp(-e * e), l0 = std::sqrt(std::fmax(lat * lat - push, 0.0f));
		float go = (lat < 0 ? -l0 : l0) - lat, a = k[2] * 0.01745329f;
		da -= go * std::sin(a); db += go * std::cos(a);
	}
	q.a += da; q.b += db;
	return q;
}
static inline float hard(float r, float w) { float f = r / w; f -= std::floor(f); return std::pow(f, 2.1f) * step01(1.0f, 0.94f, f); }
static float polish(const Timber& w, const tim& q) {                                       // 磨光的地方：整根的，加上脚踩、手摸、绳子蹭的几处
	float s = w.calm;
	const Feat* f = FEAT.data() + (int)w.f0;
	for (int i = 0; i < (int)w.fn; i++) {
		const float* k = f[i].k; float lat;
		if ((int)k[0] == SHINE) {                                                         // 朝哪边、t、半长、几成、横着多宽
			float o = around(w, k[1], q, &lat);
			s = std::fmax(s, k[4] * bell(q.t - k[2], k[3]) * bell(lat, k[5]) * step01(-0.01f, 0.01f, o) * (0.80f + 0.5f * gn(V((q.t + w.seed) * 6.0f, q.a * 9.0f, q.b * 9.0f), 641)));
		} else if ((int)k[0] == CHOP) {
			float o = around(w, k[1], q, &lat);
			s = std::fmax(s, 0.95f * step01(0.030f, 0.004f, std::fabs(q.t - k[2])) * step01(w.ha - k[3] - 0.01f, w.ha - k[3] * 0.4f, o));
		}
	}
	return sat(s);
}
static inline float at_end(const Timber& w, const tim& q) {                                // 端面上：1，往里走三厘米就是 0。断茬不算
	float a = (w.e0 < 2.5f || w.e0 == 4.0f) ? q.t + w.la0 * -q.a + w.lb0 * -q.b : 9.0f, b = (w.e1 < 2.5f || w.e1 == 4.0f) ? w.L - q.t - w.la1 * q.a - w.lb1 * q.b : 9.0f;
	float x0 = w.e0 == 2.0f ? w.x0 : 0.0f, x1 = w.e1 == 2.0f ? w.x1 : 0.0f;
	float s = std::fmax(step01(x0 + 0.012f, x0 * 0.6f + 0.002f, a), step01(x1 + 0.012f, x1 * 0.6f + 0.002f, b));
	const Feat* f = FEAT.data() + (int)w.f0;
	for (int i = 0; i < (int)w.fn; i++) if ((int)f[i].k[0] == SLICE) s = std::fmax(s, 0.75f * step01(-0.030f, -0.006f, slice_at(w, f[i].k, q) / std::sqrt(1.0f + sqr(f[i].k[3]))));
	return s;
}
struct Grain { float r, h, h2, kn, rim, calm, end, ray, star, coil, swell; };                                 // 一点上的木纹：到芯子多远、硬不硬、节疤、磨光几成、是不是端面、放射的裂
static Grain read_grain(const Timber& w, const tim& q, float N) {
	Grain g; g.r = ring_r(w, q, N); g.kn = knots(w, q, &g.rim, &g.star, &g.coil, &g.swell); g.calm = polish(w, q); g.end = at_end(w, q);
	float rh = hard(g.r, w.ringw), rh2 = hard(g.r + 0.0013f, w.ringw * 0.29f);
	if ((int)w.kind) {                                                                    // 没锯过的圆枝干面上看不见年轮，只有顺着长的丝
		float k = (1.1f / w.ringw) * (1.0f + 0.75f * gn(V(q.a * 5.0f, N * 0.8f, q.b * 5.0f), 591));
		tim z = round_knots(w, q);
		float s1 = sat(0.55f + 0.75f * gn(V(z.a * k, N * 1.3f, z.b * k), 551)), s2 = sat(0.55f + 0.75f * gn(V(z.a * k * 3.1f, N * 2.6f, z.b * k * 3.1f), 552));
		rh = mix(s1, hard(g.r, w.ringw * 0.62f), g.end); rh2 = mix(s2, rh2, g.end);
	}
	g.h = rh; g.h2 = rh2; g.ray = 0;
	if (g.end > 0) {                                                                      // 端面的放射裂：从芯子往外，外头宽
		float a = q.a - w.pitha, b = q.b - w.pithb, l = std::sqrt(a * a + b * b) + 1e-5f, sd = w.seed * 1.7f + (q.t > w.L * 0.5f ? 5.0f : 0.0f);
		float x = std::fabs(gn(V(a / l * 5.5f, b / l * 5.5f, sd), 643) + 0.22f * gn(V(a * 60.0f, b * 60.0f, sd), 644));
		float y = std::fabs(gn(V(a / l * 17.0f, b / l * 17.0f, sd + 3.0f), 645));
		g.ray = g.end * std::fmax(step01(0.050f, 0.004f, x), 0.6f * step01(0.08f, 0.0f, y)) * step01(0.012f, 0.035f, l);
	}
	return g;
}
static float nail_at(const Timber& w, const tim& q, float* bump) {                          // 钉子：哪一面、t、横着、多大、冒出来多少
	float s = 0; *bump = 0;
	const Feat* f = FEAT.data() + (int)w.f0;
	for (int i = 0; i < (int)w.fn; i++) {
		const float* k = f[i].k; float lat;
		if ((int)k[0] != NAIL) continue;
		float o = around(w, k[1], q, &lat);
		if (o < 0) continue;
		float e = q.t - k[2], c = lat - k[3], an = 0.6f + k[2] * 7.0f;
		float x = std::fabs(e * std::cos(an) + c * std::sin(an)), y = std::fabs(-e * std::sin(an) + c * std::cos(an));
		float m = std::pow(std::pow(x, 4.0f) + std::pow(y, 4.0f), 0.25f) / k[4];                 // 方头，打得有点圆
		s = std::fmax(s, step01(1.06f, 0.94f, m)); *bump = std::fmax(*bump, k[5] * step01(1.10f, 0.75f, m) * (1.0f - 0.35f * m * m) - 0.004f * bell(m - 1.25f, 0.22f));
	}
	return s;
}
static float rock_leaf(const Timber& w, v3 p) { float y = rock_bed(w, p) + 0.004f * gn(p * 13.0f, 185); return 0.55f * gn(V(0.3f, y * 34.0f, 0.7f), 187) + 0.45f * gn(V(2.3f, y * 95.0f, 4.7f), 189); }
// 石头上的线：顺着层走的缝合线（一条两条，锯齿样，里头是黑泥）；斜着的一道节理裂缝，走一段断一段
static void rock_lines(const Timber& w, v3 p, float* seam_, float* crack_) {               // 层面缝、节理缝：少、断断续续、粗细不匀，不许围成一格一格的砖
	int sd = 950 + (int)(w.seed * 13.0f);
	float y = (rock_bed(w, p) + 0.0120f * gn(p * V(9.0f, 0.5f, 9.0f), 781) + 0.0050f * std::fabs(gn(V(p.x * 62.0f, 0.5f, p.z * 62.0f), 783))) / 0.185f + rnd1(1, sd), k = std::floor(y + 0.5f);
	float on = step01(0.02f, 0.30f, gn(p * 2.6f + V(0, 0, k * 3.0f), 785)), fat = 0.0016f + 0.0046f * step01(-0.1f, 0.5f, gn(p * 9.0f + V(k, 0, 0), 786));
	*seam_ = bell((y - k) * 0.185f, fat) * (rnd1((int)k, sd + 2) < 0.62f ? 1.0f : 0.0f) * on;
	*crack_ = 0;
	{                                                                                      // 斜着走的一道，跟层面不成直角
		float a = 6.2832f * rnd1(0, sd + 3); v3 n = norm(V(std::cos(a), 0.9f * (rnd1(0, sd + 4) - 0.5f) + (rnd1(1, sd + 4) < 0.5f ? -0.45f : 0.45f), std::sin(a)));
		float x = (dot(n, p) + 0.045f * gn(p * 4.0f, 787) + 0.012f * gn(p * 17.0f, 789)) / 0.55f + rnd1(0, sd + 5), h = std::floor(x + 0.5f);
		*crack_ = step01(0.05f, 0.30f, gn(p * 2.3f + V(h * 5.0f, 0, 0), 791)) * bell((x - h) * 0.55f, 0.0014f + 0.0042f * step01(0.0f, 0.4f, gn(p * 10.0f, 793))) * (rnd1((int)h, sd + 6) < 0.7f ? 1.0f : 0.0f);
	}
}
static float rock_lichen(v3 p, v3 n, float* rim) {                                         // 灰白的地衣，一小块一小块，边上一圈深
	cell li = worley(p * 13.0f + V(gn(p * 34.0f, 211), gn(p * 34.0f, 212), gn(p * 34.0f, 213)) * 0.30f, 215);
	float r = 0.14f + 0.34f * sqr(rnd(li.id)), q = li.f1 / r, on = step01(-0.05f, 0.25f, gn(p * 2.3f + V(0, 3, 0), 217)) * step01(-0.45f, 0.05f, n.y) * (rnd(mixh(li.id + 3)) < 0.62f ? 1.0f : 0.0f);
	*rim = on * bell(q - 1.0f, 0.12f);
	return on * step01(1.02f, 0.86f, q);
}
static float stone_skin(const Timber& w, const tim& q, float d) {
	v3 p = rock_at(w, q);
	float seam_, crack_; rock_lines(w, p, &seam_, &crack_);
	d += (w.relief > 0 ? 0.5f : 1.0f) * (0.0034f * seam_ + 0.0085f * crack_);
	d -= (w.relief > 0 ? 0.0026f : 0.0005f) * rock_leaf(w, p) * step01(-0.35f, 0.25f, gn(p * 3.1f, 119));                // 薄层
	cell sc = worley(p * V(19, 13, 19), 107);
	d += 0.0036f * step01(0.70f, 0.05f, sc.f1) * step01(-0.10f, 0.25f, gn(p * 2.7f, 109));      // 水窝
	const float rough = w.relief > 0 ? 1.0f : 1.5f;                                          // 天生的石头糙，坑深
	float where = (w.relief > 0 ? 0.78f : 0.92f) * step01(-0.16f, 0.26f, gn(p * 2.4f + V(5, 0, 0), 113) + 0.30f * gn(V(0.7f, rock_bed(w, p) * 14.0f, 0.2f), 115));
	v3 g = p + V(gn(p * 26.0f, 121), 0.6f * gn(p * 26.0f, 122), gn(p * 26.0f, 123)) * 0.016f;
	d += rough * 0.0045f * step01(mix(0.62f, 0.24f, where), mix(0.80f, 0.44f, where), fbm(g * V(25.0f, 17.0f, 25.0f), 2, 127, 0.45f));                  // 蚀坑
	d += rough * 0.0032f * step01(mix(0.46f, 0.10f, where), mix(0.60f, 0.28f, where), fbm(g * V(66.0f, 52.0f, 66.0f), 2, 129, 0.5f));
	float chip = step01(0.10f, 0.22f, gn(p * 4.2f + V(0, 6, 2), 135));
	d -= (w.relief > 0 ? 1.0f : 1.35f) * chip * (0.0060f * chips(p * V(1.0f, 1.3f, 1.0f), 0.055f, 137) + 0.0032f * chips(p, 0.022f, 139));                              // 崩掉的小片
	if (w.relief > 0) {                                                                     // 钎子凿的印：一道一道斜的
		float x = (0.80f * p.x + 0.60f * p.y + 0.012f * gn(p * 7.0f, 741)) * 31.0f, f = x - std::floor(x);
		d += w.relief * std::pow(std::fabs(std::sin(3.14159265f * f)), 0.6f) * step01(-0.25f, 0.20f, gn(p * 6.0f, 743));
	}
	return d + (w.relief > 0 ? 0.0022f : 0.0032f) * fbm(p * 44.0f, 4, 161, 0.68f) + 0.0006f * gn(p * 230.0f, 167);
}
static Paint stone_paint(const Timber& w, const tim& q, v3 at, v3 n, float cave, float edge) {
	Paint c; v3 p = rock_at(w, q);
	bool cut = w.relief > 0;
	float lay = ((cut ? 0.13f : 0.05f) * gn(V(1.7f, rock_bed(w, p) * 9.0f, 0.3f), 191) + (cut ? 0.12f : 0.02f) * rock_leaf(w, p)) * step01(0.92f, 0.70f, std::fabs(n.y));
	float t = (cut ? 0.52f : 0.45f) * w.tone * (1.0f + lay + (cut ? 0.24f : 0.36f) * fbm(p * 3.4f, 3, 201) + 0.20f * fbm(p * 19.0f, 4, 203, 0.62f) + 0.12f * gn(p * 120.0f, 205));
	v3 a = mix(V(0.965f, 1.0f, 1.03f), V(1.06f, 1.0f, 0.90f), step01(-0.1f, 0.4f, gn(p * 2.2f, 209)) * 0.6f) * t;
	float rim, li = rock_lichen(p, n, &rim), seam_, crack_; rock_lines(w, p, &seam_, &crack_);
	if (cut) { li *= 0.4f; rim *= 0.4f; seam_ *= 0.5f; crack_ *= 0.5f; }
	a = mix(mix(a, V(0.66f, 0.67f, 0.61f) * (1 + 0.30f * gn(p * 90.0f, 219)), 0.55f * li), V(0.20f, 0.205f, 0.19f), 0.45f * rim);
	a = a * (1.0f + 0.45f * edge) * mix(1.0f, 0.30f, cave);
	a = mix(a, V(0.070f, 0.066f, 0.060f), std::fmax((cut ? 0.55f : 0.40f) * seam_, 0.62f * crack_));
	// 顶上常年淋雨发黑，黑的往下挂，一缕长一缕短；再有几道墨一样的水痕。都照外头的上下走，跟石头怎么躺没关系
	float ex = std::fabs(w.T.y) * w.L * 0.5f + std::fabs(w.B.y) * w.hb + std::fabs(w.A.y) * w.ha, up = (at.y - w.O.y - w.T.y * w.L * 0.5f) / std::fmax(ex, 0.05f);
	v3 e = at + V(w.seed * 3.1f, 0, w.seed * 1.3f);
	float hang = gn(V(e.x * 21.0f, e.y * 1.7f, e.z * 21.0f), 221), rag = fbm(p * V(30.0f, 12.0f, 30.0f), 3, 224, 0.6f), wall = step01(0.80f, 0.45f, std::fabs(n.y));
	float cap = cut ? step01(0.15f, 0.60f, 0.55f * n.y + 0.30f * gn(p * 5.0f, 221) + 0.25f * rag) : step01(0.26f, 0.66f, 0.62f * step01(0.05f, 1.0f, up) + 0.24f * hang + 0.20f * rag + 0.26f * std::fmax(n.y, 0.0f));
	if (!cut) cap *= mix(1.0f, 0.10f + 0.80f * step01(0.02f, 0.30f, gn(p * 3.6f + V(3, 0, 1), 230) + 0.35f * rag), step01(0.60f, 0.86f, n.y));      // 平顶叫雨洗得干净，只留几块黑
	a = mix(a, V(0.140f, 0.143f, 0.132f) * (1.0f + 0.55f * edge + 0.35f * rag) * mix(1.0f, 0.45f, cave), (cut ? 0.80f : 0.86f) * cap);
	v3 e2 = e + V(gn(e * V(9, 4, 9), 227), 0, gn(e * V(9, 4, 9), 228)) * 0.035f;
	float ink = step01(0.20f, 0.46f, gn(V(e2.x * 7.5f, e2.y * 0.8f, e2.z * 7.5f), 226) + 0.16f * hang + 0.12f * rag) * wall * step01(-0.95f, 0.10f, up + 0.5f * hang) * (cut ? 0.4f : 1.0f);
	a = mix(a, V(0.105f, 0.108f, 0.098f) * (1.0f + 0.35f * edge + 0.25f * rag) * mix(1.0f, 0.5f, cave), 0.82f * ink);
	float mud = step01(-0.05f, -0.85f, q.b / w.hb + 0.35f * gn(p * 6.0f, 225)) * w.soak;                                                                     // 底下是泥
	a = mix(a, V(0.110f, 0.098f, 0.080f) * (1.0f + 0.5f * edge) * mix(1.0f, 0.4f, cave), 0.85f * mud);
	float m = w.moss * step01(0.30f, 0.75f, n.y) * step01(0.05f, 0.35f, gn(p * 5.0f, 171) + 0.2f * gn(p * 16.0f, 173)) * 0.85f;
	a = mix(a, V(0.090f, 0.115f, 0.058f) * (1.0f + 0.8f * gn(p * 75.0f, 227) + 0.5f * edge) * mix(1.0f, 0.35f, cave), m);
	const Feat* f = FEAT.data() + (int)w.f0;
	for (int i = 0; i < (int)w.fn; i++) {                                                // 石眼里头越深越黑；眼下头淌下来一道黑
		const float* k = f[i].k; if ((int)k[0] != HOLE) continue;
		float e = std::fabs(q.t - k[2]) - k[4], o = q.b - k[3], in = std::fmax(e, std::fabs(o) - (k[6] > 0.5f ? k[4] : k[5]));
		a = a * mix(1.0f, 0.05f, step01(0.012f, -0.010f, in) * step01(-w.ha + 0.015f, -w.ha + 0.065f, q.a));
		float run = step01(0.02f, -0.03f, e + 0.03f * gn(p * V(26.0f, 3.0f, 26.0f), 749)) * step01(0.0f, 0.02f, -o - k[5]) * step01(0.30f, 0.02f, -o - k[5]);
		a = mix(a, V(0.075f, 0.074f, 0.066f), 0.75f * run * step01(-0.35f, 0.25f, gn(p * V(40.0f, 4.0f, 40.0f), 751)));
	}
	c.alb = V(clampf(a.x, 0.012f, 0.78f), clampf(a.y, 0.012f, 0.78f), clampf(a.z, 0.012f, 0.78f));
	c.rough = mix(mix(mix(0.84f, 0.70f, cap), 0.55f, ink), 0.97f, m); c.damp = sat(0.25f + 0.35f * mud + 0.30f * ink + 0.35f * cave - 0.45f * edge + 0.10f * gn(p * 8.0f, 229)) * mix(1.0f, 0.55f, m);
	return c;
}
static float timber_skin(const Timber& w, const tim& q) {
	float d = timber(w, q);
	if (d > 0.03f || d < -0.05f) return d;
	if ((int)w.kind == 4) return stone_skin(w, q, d);
	float N = q.t + w.seed * 3.77f;
	Grain g = read_grain(w, q, N);
	float quiet = 1.0f - 0.80f * g.calm, wear = (0.55f + 0.45f * step01(-0.25f, 0.35f, gn(V(q.a * 5.0f, N * 1.3f, q.b * 5.0f), 521))) * quiet * w.fine;
	float R = w.relief * wear * mix(1.0f, 0.35f, g.kn) * mix(1.0f, 0.80f, g.end);
	d += R * (1.0f - g.h) + 0.30f * R * (1.0f - g.h2);
	d -= (0.0034f * g.kn + 0.0030f * g.swell) * quiet; d += (0.0050f * g.rim + 0.0065f * g.star + 0.0011f * g.kn * (1.0f - g.coil)) * quiet;
	d += quiet * (0.0011f * gn(V(q.a * 170.0f, N * 5.0f, q.b * 170.0f), 523) + 0.0009f * gn(V(q.a * 330.0f, N * 12.0f, q.b * 330.0f), 524)) * (1.0f - g.end);
	float hair = std::fabs(gn(V(q.a * 52.0f, N * 1.5f, q.b * 52.0f), 525));
	d += 0.0042f * quiet * w.fine * (1.0f - g.end) * step01(0.055f, 0.0f, hair) * step01(-0.05f, 0.25f, gn(V(q.a * 9.0f, N * 2.6f, q.b * 9.0f), 526));
	cell h = worley(V(q.a * 42.0f, N * 30.0f, q.b * 42.0f), 527);
	d += 0.0060f * step01(0.17f, 0.09f, h.f1) * (rnd(h.id) < 0.16f ? 1.0f : 0.0f) * step01(0.15f, 0.35f, gn(V(q.a * 4.0f, N * 2.2f, q.b * 4.0f), 528)) * step01(0.05f, 0.30f, w.rot);      // 虫眼：只在朽了的料上，零星几个；密了远看是一片碎点
	d += 0.0065f * g.ray + g.end * 0.0012f * gn(V(q.a * 140.0f, N * 30.0f, q.b * 140.0f), 529);
	float bump, nl = nail_at(w, q, &bump);
	(void)nl; d -= bump;
	return d;
}
static Paint timber_paint(const Timber& w, const tim& q, v3 p, v3 n, float ao, float cave, float edge) {      // p、n 是外头的位置和朝向
	if ((int)w.kind == 4) return stone_paint(w, q, p, n, cave, edge);
	Paint c;
	float N = q.t + w.seed * 3.77f, u = sat(q.t / w.L);
	Grain g = read_grain(w, q, N);
	float t = 0.52f * w.tone * (0.50f + 0.60f * g.h + 0.18f * g.h2) * (1.0f + 0.22f * gn(V(q.a * 150.0f, N * 4.0f, q.b * 150.0f), 531) + 0.30f * fbm(V(q.a * 5.0f, N * 1.1f, q.b * 5.0f), 3, 532));
	t *= (1.0f + 0.60f * edge) * mix(1.0f, 0.18f, cave);
	v3 a = mix(V(0.97f, 1.0f, 1.03f), V(1.14f, 1.0f, 0.82f), sat(w.warm + step01(-0.1f, 0.4f, gn(V(q.a * 4.0f, N * 1.7f, q.b * 4.0f), 533)) * 0.7f)) * t;
	a = mix(a, a * (0.40f + 0.26f * g.coil), g.kn * 0.85f); a = a * mix(1.0f, 0.34f, 0.8f * g.rim) * mix(1.0f, 0.22f, g.star) * (1.0f + 0.10f * g.swell * (1.0f - g.kn));
	a = a * mix(1.0f, 0.74f, g.end) * mix(1.0f, 0.16f, g.ray);                                 // 端面吃水，深一档；放射裂里是黑的
	a = mix(a, V(0.40f, 0.385f, 0.345f) * w.tone * (0.82f + 0.30f * g.h2 + 0.25f * fbm(V(q.a * 14.0f, N * 2.4f, q.b * 14.0f), 2, 651)), 0.62f * g.calm * (1.0f - cave));   // 磨光的地方：颜色匀、浅
	// 潮气：从两头往里洇，边上一缕一缕的
	float comb = gn(V(q.a * 60.0f, N * 1.8f, q.b * 60.0f), 534) + 0.6f * gn(V(q.a * 16.0f, N * 1.2f, q.b * 16.0f), 535);
	float wet = std::fmax(w.soak, std::fmax(w.soak0 * step01(w.soak0l, w.soak0l * 0.1f, q.t), w.soak1 * step01(w.soak1l, w.soak1l * 0.1f, w.L - q.t)));
	float run = 0;                                                                        // 钉子、绳扣底下淌下来的黑
	const Feat* f = FEAT.data() + (int)w.f0;
	for (int i = 0; i < (int)w.fn; i++) {
		const float* k = f[i].k; float lat;
		if ((int)k[0] == STAIN) {                                                         // 朝哪边、t 从哪、到哪、横着在哪、多宽、几成
			float o = around(w, k[1], q, &lat), x = sat((q.t - k[2]) / (k[3] - k[2]));
			if (o < 0 || (q.t - k[2]) * (k[3] - k[2]) < 0) continue;
			run = std::fmax(run, k[6] * step01(1.05f, 0.40f, std::fabs(lat - k[4] - 0.010f * gn(V(N * 3.0f, 0.5f, k[2]), 652)) / k[5] + 0.45f * comb + 0.9f * sqr(x)) * step01(-0.01f, 0.01f, std::fabs(q.t - k[2])));
		} else if ((int)k[0] == GROOVE) {
			run = std::fmax(run, 0.55f * bell(q.t - k[2], k[3] * 1.5f));
		} else if ((int)k[0] == HOLE) run = std::fmax(run, 0.7f * bell(std::fmax(std::fabs(q.t - k[2]) - k[4], 0.0f), 0.018f) * bell(std::fmax(std::fabs((k[1] > 0.5f ? q.b : q.a) - k[3]) - (k[6] > 0.5f ? k[4] : k[5]), 0.0f), 0.014f));
	}
	float soak = sat(step01(0.30f, 0.72f, std::fmax(wet, run) + 0.30f * comb));
	a = mix(a, V(0.088f, 0.084f, 0.075f) * (0.75f + 0.8f * g.h + 0.9f * edge) * mix(1.0f, 0.4f, cave), 0.88f * soak);
	// 朝天的面、裂缝里头长苔
	float m = w.moss * step01(0.35f, 0.80f, n.y) * step01(0.0f, 0.30f, gn(p * 6.0f, 536) + 0.25f * soak) * 0.85f * (1.0f - 0.9f * g.calm);
	a = mix(a, V(0.085f, 0.110f, 0.052f) * (1.0f + 0.8f * gn(p * 80.0f, 537)) * mix(1.0f, 0.4f, cave), m);
	c.rough = mix(mix(mix(0.86f, 0.52f, g.calm), 0.66f, soak), 0.96f, m);
	c.damp = sat(0.25f + 0.65f * soak + 0.20f * g.calm + 0.3f * cave - 0.3f * edge) * mix(1.0f, 0.55f, m);
	float bump, nl = nail_at(w, q, &bump);
	if (nl > 0) { a = mix(a, V(0.036f, 0.034f, 0.032f) * (1.0f + 0.6f * gn(p * 260.0f, 653)), nl); c.rough = mix(c.rough, 0.48f, nl); c.damp = mix(c.damp, 0.35f, nl); }
	c.alb = V(clampf(a.x, 0.015f, 0.7f), clampf(a.y, 0.015f, 0.7f), clampf(a.z, 0.015f, 0.7f));
	(void)u; (void)ao;
	return c;
}

// ---------------- 麻绳：三股拧成，每股里是一根根纱；纱差不多顺着绳子走，股是斜的 ----------------

static inline float gnp(v3 p, int px, int py, int s) {                                      // 横着、竖着都能接上的噪声（x 每 px 格、y 每 py 格一个循环）
	float fx = std::floor(p.x), fy = std::floor(p.y), fz = std::floor(p.z);
	int ix = (int)fx, iy = (int)fy, iz = (int)fz;
	auto w = [](int i, int n) { i %= n; return i < 0 ? i + n : i; };
	int x0 = w(ix, px), x1 = w(ix + 1, px), y0 = w(iy, py), y1 = w(iy + 1, py);
	float x = p.x - fx, y = p.y - fy, z = p.z - fz;
	float u = x * x * x * (x * (x * 6 - 15) + 10), v = y * y * y * (y * (y * 6 - 15) + 10), t = z * z * z * (z * (z * 6 - 15) + 10);
	auto pl = [&](int k, float zz) {
		return mix(mix(grad(hsh(x0, y0, k, s), x, y, zz), grad(hsh(x1, y0, k, s), x - 1, y, zz), u), mix(grad(hsh(x0, y1, k, s), x, y - 1, zz), grad(hsh(x1, y1, k, s), x - 1, y - 1, zz), u), v);
	};
	return mix(pl(iz, z), pl(iz + 1, z - 1), t);
}
struct Cord { float R, P, lays, yarns, seed, old, dirt, tone, kind; };                        // 半径、贴图横着是几米（一个循环）、这一段里一股绕几圈、一圈多少根纱、乱数、起毛几成、脏几成、深浅、0 麻绳 1 老藤 2 铁
struct Lay { float h, deep, crest, yarn, tuft; };                                            // 高低（米）、沟多深（0 到 1）、股背上几成、纱的花、起毛
static Lay laid(float turn, float x, const Cord& c) {                                        // turn、x 都是 0 到 1
	Lay o;
	int sd = (int)c.seed, L3 = (int)c.lays * 3, L = std::max(1, (int)(c.P / 0.10f));
	float slack = 0.16f * gnp(V(x * L, turn * 2.0f, 0.5f), L, 2, 811 + sd) + 0.05f * gnp(V(x * L * 4, turn * 3.0f, 2.5f), L * 4, 3, 812 + sd);   // 拧得松紧不匀
	float f = 3.0f * turn + L3 * x + slack;
	float fl = std::floor(f); int k = (((int)fl) % 3 + 3) % 3;
	float ph = (f - fl - 0.5f) * 2.0943951f, sn = std::sin(ph), cs = std::cos(ph);
	float fat = 1.0f + 0.05f * (rnd1(k, 813 + sd) - 0.5f) + 0.05f * gnp(V(x * L * 2, k * 1.0f + 0.5f, 7.5f), L * 2, 3, 814 + sd);
	float rr = (0.536f * cs + std::sqrt(std::fmax(0.2153f - sqr(0.536f * sn), 0.0f))) * fat;        // 三个圆挤在一起，外头露出来的那一段
	float deep = std::fmax(1.0f - rr, 0.0f);
	float pinch = 0.80f + 0.45f * gnp(V(x * L * 2, turn * 3.0f, 17.5f), L * 2, 3, 824 + sd);                // 有的地方两股挤得紧，有的地方松开一道黑
	o.deep = 0.26f * step01(0.02f, 0.42f, deep) + 0.74f * step01(0.38f, 0.74f, deep * pinch);
	o.crest = step01(0.12f, 0.0f, deep);
	// 纱：顺着绳子走，跟股反着歪一点
	float wig = 0.55f * gnp(V(x * L * 6, turn * 5.0f, 3.5f), L * 6, 5, 815 + sd) + 0.20f * gnp(V(x * L * 22, turn * 11.0f, 1.5f), L * 22, 11, 816 + sd);
	float y = turn * c.yarns - std::floor(c.lays * 1.6f) * x + wig;
	float yf = std::floor(y); int yi = (((int)yf) % (int)c.yarns + (int)c.yarns) % (int)c.yarns;
	float yb = std::pow(std::fabs(std::sin(3.14159265f * (y - yf))), 0.62f), tone = rnd(hsh(yi, k, 3, 817 + sd));
	float fib = gnp(V(x * std::floor(c.P * 70.0f), turn * std::floor(c.R * 7000.0f), 0.5f), (int)(c.P * 70.0f), (int)(c.R * 7000.0f), 818 + sd);
	// 毛：细细的、乱走的纤维，压在外头
	float hx = x * std::floor(c.P * 34.0f), hy = turn * std::floor(c.R * 620.0f);
	float hr = std::fabs(gnp(V(hx + 1.3f * gnp(V(x * L * 9, turn * 4.0f, 5.5f), L * 9, 4, 819 + sd), hy, 9.5f), (int)(c.P * 34.0f), (int)(c.R * 620.0f), 820 + sd));
	float where = step01(-0.10f, 0.40f, gnp(V(x * L * 1.0f, turn * 2.0f, 11.5f), L, 2, 821 + sd) + 0.35f * c.old);
	o.tuft = step01(0.050f, 0.0f, hr) * where;
	o.yarn = 0.72f + 0.46f * (tone - 0.5f) + 0.50f * (yb - 0.6f) + 0.16f * fib + 0.10f * o.crest;
	o.h = c.R * (-0.74f * deep / (1.0f + 0.9f * deep) + 0.050f * (yb - 1.0f) + 0.020f * (tone - 0.5f)) + 0.00035f * fib + 0.0011f * o.tuft - c.R * 0.05f * where * (1.0f - o.crest);
	return o;
}
static Paint laid_paint(const Lay& l, float turn, float x, const Cord& c, float* ao) {
	Paint p;
	int sd = (int)c.seed, L = std::max(1, (int)(c.P / 0.22f));
	float dirt = step01(-0.25f, 0.45f, gnp(V(x * L, turn * 1.0f, 13.5f), L, 1, 822 + sd) + 0.35f * gnp(V(x * L * 5, turn * 3.0f, 15.5f), L * 5, 3, 823 + sd) + (c.dirt - 0.5f) * 0.9f);
	float t = 0.40f * c.tone * mix(1.05f, 0.15f, l.deep) * l.yarn / 0.72f;
	t = mix(t, t * 0.42f + 0.010f, dirt * (0.55f + 0.45f * l.deep));                          // 雨水、手汗、泥，一段深一段浅
	t = t * (1.0f + 0.55f * l.tuft);
	p.alb = V(1.05f, 1.0f, 0.88f) * clampf(t, 0.012f, 0.6f);
	p.rough = mix(0.94f, 0.72f, 0.6f * dirt); p.damp = sat(0.22f + 0.50f * dirt + 0.25f * l.deep - 0.25f * l.tuft);
	*ao = mix(1.0f, 0.25f, l.deep);
	return p;
}

// ---------------- 老藤：皮上一道道长棱，隔一截一个节，有叶子掉了留的疤；皮掉了的地方露出浅的芯子 ----------------

struct Vine { float h, crack, peel, node, scar, fib; };
static Vine vine(float turn, float x, const Cord& c) {
	Vine o;
	int sd = (int)c.seed + 860, L = std::max(1, (int)(c.P / 0.10f)), K = 7, A = std::max(1, (int)(c.P * 2.4f)), B = std::max(1, (int)(c.P * 8.0f)), N = std::max(1, (int)(c.P / 0.42f));
	float a = turn + 2.0f * x + 0.05f * gnp(V(x * L, turn * 2.0f, 0.5f), L, 2, sd);           // 棱顺着藤慢慢拧
	float n1 = gnp(V(x * A, a * K, 0.5f), A, K, sd + 1), n2 = gnp(V(x * B, a * K * 3, 3.5f), B, K * 3, sd + 2), n3 = gnp(V(x * B * 3, a * K * 7, 5.5f), B * 3, K * 7, sd + 3);
	o.crack = step01(0.085f, 0.0f, std::fabs(n1 + 0.45f * n2)) * step01(-0.35f, 0.15f, gnp(V(x * A, turn * 2.0f, 8.5f), A, 2, sd + 4));
	o.peel = step01(0.10f, 0.20f, gnp(V(x * std::max(1, (int)(c.P * 1.7f)), a * 3.0f, 9.5f), std::max(1, (int)(c.P * 1.7f)), 3, sd + 5) + 0.22f * n2 + 0.10f * n3 + 0.16f * (c.old - 0.5f));
	o.node = o.scar = 0;
	for (int k = 0; k < N; k++) {
		float xk = (k + 0.5f + 0.7f * (rnd1(k, sd + 6) - 0.5f)) / N, d = x - xk; d -= std::floor(d + 0.5f); d *= c.P;
		if (std::fabs(d) > 0.08f) continue;
		o.node = std::fmax(o.node, bell(d + 0.006f * n1, 0.020f) * (0.55f + 0.6f * rnd1(k, sd + 7)));
		float e = turn - rnd1(k, sd + 8); e -= std::floor(e + 0.5f); e *= 6.2831853f * c.R;
		o.scar = std::fmax(o.scar, step01(1.15f, 0.75f, std::sqrt(sqr((d - 0.010f) / 0.013f) + sqr(e / (0.62f * c.R)))));
	}
	o.fib = n3;
	o.h = c.R * (0.11f * n1 + 0.06f * n2 - 0.15f * o.crack * (1.0f - 0.6f * o.peel) + 0.17f * o.node - 0.055f * o.peel - 0.10f * o.scar) + 0.0009f * n3;
	return o;
}
static Paint vine_paint(const Vine& l, float turn, float x, const Cord& c, float* ao) {
	Paint p; int sd = (int)c.seed + 860, L = std::max(1, (int)(c.P / 0.25f));
	float dirt = step01(-0.2f, 0.4f, gnp(V(x * L, turn * 2.0f, 13.5f), L, 2, sd + 9) + (c.dirt - 0.5f) * 0.8f);
	float t = 0.21f * c.tone * (1.0f + 0.55f * l.fib + 0.35f * l.node);
	v3 a = V(1.03f, 1.0f, 0.90f) * t;
	a = mix(a, V(0.43f, 0.40f, 0.34f) * c.tone * (1.0f + 0.45f * l.fib), 0.85f * l.peel);      // 掉了皮的芯子
	a = a * mix(1.0f, 0.22f, l.crack * (1.0f - 0.5f * l.peel)) * mix(1.0f, 0.40f, l.scar) * mix(1.0f, 0.62f, dirt);
	p.alb = V(clampf(a.x, 0.012f, 0.6f), clampf(a.y, 0.012f, 0.6f), clampf(a.z, 0.012f, 0.6f));
	p.rough = mix(mix(0.90f, 0.62f, l.peel), 0.70f, 0.5f * dirt); p.damp = sat(0.22f + 0.45f * dirt + 0.25f * l.crack);
	*ao = mix(1.0f, 0.35f, l.crack * (1.0f - 0.5f * l.peel));
	return p;
}

// ---------------- 铁：灰度 0.035，糙 0.45（灯和家什的数）；锻打的面不平，锈的地方糙 ----------------

static float iron_h(float turn, float x, const Cord& c, float* rust) {
	int sd = (int)c.seed + 890, L = std::max(1, (int)(c.P / 0.035f)), M = std::max(1, (int)(c.P / 0.012f));
	float n = gnp(V(x * L, turn * 4.0f, 0.5f), L, 4, sd), m = gnp(V(x * M, turn * 9.0f, 2.5f), M, 9, sd + 1);
	*rust = step01(-0.05f, 0.35f, gnp(V(x * L, turn * 3.0f, 6.5f), L, 3, sd + 2) + 0.5f * m + 0.4f * (c.old - 0.5f));
	return 0.0011f * n + 0.0006f * m * (0.4f + *rust);
}
static Paint iron_paint(float rust, float turn, float x, const Cord& c, float* ao) {
	Paint p; int sd = (int)c.seed + 890, M = std::max(1, (int)(c.P / 0.008f));
	float m = gnp(V(x * M, turn * 11.0f, 4.5f), M, 11, sd + 3), t = 0.035f * c.tone * (1.0f + 0.30f * m);
	p.alb = mix(V(1, 1, 1) * t, V(0.060f, 0.046f, 0.036f) * (1.0f + 0.5f * m), 0.75f * rust);
	p.rough = mix(0.45f, 0.78f, rust); p.damp = 0.35f; *ao = 1.0f; (void)turn;
	return p;
}
