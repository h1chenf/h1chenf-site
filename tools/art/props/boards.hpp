// 一块一块拼起来的木头东西（船、码头、木桩）：每块板、每根木头各有一条中线，在自己摊直了的坐标里问形状和木纹，再弯到该在的地方。
// 坐标：s 顺着长（米，从头上量起），u 横着，v 是厚的那一向（+v 是正面）。中线上每隔两厘米多一个点，点上记着三个方向和那儿多宽多厚。
// 形状和细处分两层：base 是网格建得出来的（边上磨圆、磕掉的角、咬掉的缺口、断头），detail 只进贴图（年轮、干裂、钉眼、绳纹）。
#pragma once
#include "core.hpp"

enum { BOARD = 0, LOG = 1, HALF = 2, ROPE = 3, IRON = 4, SHEET = 5, TROUGH = 6, ROCK = 7, MAT = 8 };      // TROUGH 挖空的木头，ROCK 一块石头，MAT 篾席（mats.py）；IRON 的 mat = 1 是皮条
enum { E_SAWN = 0, E_SNAP = 1, E_ROT = 2, E_AXE = 3, E_HID = 4 };
enum { F_NAIL = 0, F_PLUG = 1, F_KNOT = 2, F_SPLIT = 3, F_BITE = 4, F_GROOVE = 5, F_RUST = 6, F_WORN = 7, F_HOLE = 8, F_PATCH = 9 };

struct Node { float s; v3 c, t, a, b; float e0, e1, hb; };                       // 中线上一点：在哪、顺长、横、厚，左右各多宽，半厚
struct Feat { int kind; float s, u, side, l, w, d; int seed; };                  // 钉子、节疤、裂口、缺口……在哪、多长多宽多深
struct End { int kind; float slu, slv, deep, big, bev; int seed; float hollow; };   // 一头怎么断的：斜多少、茬多高、一根茬多粗、棱磨掉多少、心里烂多深
struct Part {
	int kind, n0, nn, f0, nf, seed, flags, mat;
	float L, round, chip, cup, pu, pv, ring, relief;
	float age, tone, oil, crack, wander, adze, soak, putty;
	End e[2];
	v3 lo, hi; float rag, twist, hol0, hol1;                                       // TROUGH：两头各留多长不挖；ROCK：方还是圆、切掉多少
};
// flags：1 = 上头那条边（+u）跟别的板对缝，2 = 下头那条边（-u）对缝，4 = 这一件一直泡着，8 = 刚换上的新板
struct Water { v3 n; float d, now, scum, slime, wob, tide, stain; };              // 一道水线：面朝哪、多高；now = 1 现在的水面，0 是从前的；tide 是水面上头常年湿着的一截有多高，stain 是发黑的水渍爬到多高
struct World { int nw; float floor_y, lift, moss, airy; int seed; v3 rain; float pad; Water w[4]; };      // lift 背着光的木头本色乘几，airy 缝里的暗松掉几成

static const Part* PARTS; static const Node* NODES; static const Feat* FEATS; static int NPART; static World W;

static inline float bump01(float x) { x = 1.0f - x * x; return x > 0 ? x : 0.0f; }

// 中线上 s 处的那一点（两头往外直着延出去）
static inline Node at(const Part& P, float s) {
	const Node* n = NODES + P.n0;
	float x = s / P.L * (P.nn - 1);
	int i = (int)clampf(std::floor(x), 0, P.nn - 2);
	float f = clampf(x - i, 0.0f, 1.0f), over = s - clampf(s, 0.0f, P.L);
	const Node &a = n[i], &b = n[i + 1];
	Node r;
	r.s = s; r.t = mix(a.t, b.t, f); r.a = mix(a.a, b.a, f); r.b = mix(a.b, b.b, f);
	r.c = mix(a.c, b.c, f) + r.t * over;
	r.e0 = mix(a.e0, b.e0, f); r.e1 = mix(a.e1, b.e1, f); r.hb = mix(a.hb, b.hb, f);
	return r;
}
static inline v3 world(const Node& q, float u, float v) { return q.c + q.a * u + q.b * v; }

// 世界里一点在这根木头的哪儿
static inline v3 local(const Part& P, v3 p) {
	const Node* n = NODES + P.n0;
	int k = std::max(1, P.nn / 24), best = 0;
	float bd = 1e9f;
	for (int i = 0; i < P.nn; i += k) { v3 e = p - n[i].c; float d = dot(e, e); if (d < bd) { bd = d; best = i; } }
	int lo = std::max(0, best - k), hi = std::min(P.nn - 1, best + k);
	for (int i = lo; i <= hi; i++) { v3 e = p - n[i].c; float d = dot(e, e); if (d < bd) { bd = d; best = i; } }
	float s = n[best].s + dot(p - n[best].c, n[best].t);
	Node q = at(P, s);
	for (int r = 0; r < 2; r++) { s += dot(p - q.c, q.t); q = at(P, s); }
	v3 e = p - q.c;
	return V(s, dot(e, q.a), dot(e, q.b));
}

// ---------------- 断面 ----------------

struct Sec { float e0, e1, hb, cup, bev[4]; };                                   // 四个角的次序：右上、左上、左下、右下
static Sec section(const Part& P, const Node& q, float s) {
	Sec r;
	int sd = P.seed * 131;
	r.e1 = q.e1 + P.wander * (gn(V(s * 1.6f, 1.3f, 0), sd + 1) + 0.4f * gn(V(s * 5.3f, 2.7f, 0), sd + 2));
	r.e0 = q.e0 + P.wander * (gn(V(s * 1.6f, 5.9f, 0), sd + 3) + 0.4f * gn(V(s * 5.3f, 8.1f, 0), sd + 4));
	r.hb = q.hb * (1.0f + 0.06f * gn(V(s * 1.2f, 11.0f, 0), sd + 5));
	r.cup = P.cup * (1.0f + 0.5f * gn(V(s * 0.8f, 4.0f, 0), sd + 6));
	if (P.rag > 0) {                                                             // 边上一路烂过去：有的地方多，有的地方少
		float a = fbm(V(s * 2.6f, 3.1f, 0), 3, sd + 7, 0.6f), b = fbm(V(s * 2.6f, 9.7f, 0), 3, sd + 8, 0.6f);
		r.e1 -= P.rag * step01(-0.10f, 0.45f, a) * (1.0f + 0.35f * gn(V(s * 21.0f, 1.0f, 0), sd + 9));
		r.e0 -= P.rag * step01(-0.10f, 0.45f, b) * (1.0f + 0.35f * gn(V(s * 21.0f, 2.0f, 0), sd + 10));
	}
	for (int i = P.f0; i < P.f0 + P.nf; i++) {
		const Feat& f = FEATS[i];
		if (f.kind == F_BITE) {
			float x = (s - f.s) / f.l;
			if (std::fabs(x) >= 1) continue;
			float h = f.d * std::pow(bump01(x), 0.6f) * (1.0f + 0.30f * gn(V(s * 24.0f, 0.5f, 0), f.seed) + 0.25f * gn(V(s * 60.0f, 0.5f, 0), f.seed + 1));
			if (f.side > 0) r.e1 -= h; else r.e0 -= h;
		} else if (f.kind == F_GROOVE) {                                         // 绳子勒出来的一圈
			float x = (s - f.s) / f.w, h = f.d * std::exp(-x * x) ;
			r.e0 -= h; r.e1 -= h; r.hb -= h;
		}
	}
	float least = 0.004f - std::min(r.e0, r.e1);
	if (least > 0 && r.e0 + r.e1 < 0.008f) { float m = (r.e1 - r.e0) * 0.5f; r.e1 = m + 0.004f; r.e0 = 0.004f - m; }
	r.hb = std::fmax(r.hb, 0.003f);
	for (int k = 0; k < 4; k++) {
		float n1 = gn(V(s * 2.3f, k * 7.7f, 0), sd + 11), n2 = gn(V(s * 7.5f, k * 3.1f, 0), sd + 12), n3 = gn(V(s * 26.0f, k * 5.3f, 0), sd + 13);
		float b = P.round * (1.0f + 0.7f * n1 + 0.3f * n2);
		b += P.chip * (0.75f * sqr(step01(0.05f, 0.60f, n1 + 0.45f * n2)) + 0.65f * step01(0.22f, 0.40f, n2) * (0.75f + 0.8f * n3));
		r.bev[k] = clampf(b, 0.0012f, std::min(r.hb * 0.9f, (r.e0 + r.e1) * 0.42f));
	}
	return r;
}
// 圆木头那一点该有多粗
static inline float radius(const Part& P, const Node& q, float s, float cu, float cv) {
	int sd = P.seed * 131;
	float R = q.e1 + P.wander * (gn(V(cu * 1.1f, s * 1.0f, cv * 1.1f), sd + 21) + 0.55f * gn(V(cu * 2.4f, s * 2.6f, cv * 2.4f), sd + 22));
	for (int i = P.f0; i < P.f0 + P.nf; i++) {
		const Feat& f = FEATS[i];
		if (f.kind == F_GROOVE) { float x = (s - f.s) / f.w; R -= f.d * std::exp(-x * x) * (1.0f + 0.35f * (cu * std::cos(f.u) + cv * std::sin(f.u))); }
		else if (f.kind == F_BITE && P.kind != TROUGH) {                           // 啃掉一块：朝 f.u 那一边
			float x = (s - f.s) / f.l, c = cu * std::cos(f.u) + cv * std::sin(f.u);
			if (std::fabs(x) < 1 && c > 0) R -= f.d * std::pow(bump01(x), 1.25f) * step01(0.0f, 0.8f, c) * (1.0f + 0.3f * gn(V(s * 22.0f, cu * 3.0f, cv * 3.0f), f.seed));
		} else if (f.kind == F_KNOT) {                                             // 砍掉的枝杈：鼓一个包
			float x = (s - f.s) / (f.w * 1.7f), c = cu * std::cos(f.u) + cv * std::sin(f.u), y = std::acos(clampf(c, -1, 1)) * q.e1 / (f.w * 1.4f);
			R += f.d * std::exp(-(x * x + y * y));
		}
	}
	return std::fmax(R, 0.004f);
}

// 挖空的木头：口沿这儿烂低了多少。side：正 = +u 那边的口沿，负 = −u 那边
static float gnaw(const Part& P, float s, int side) {
	float h = 0;
	for (int i = P.f0; i < P.f0 + P.nf; i++) {
		const Feat& f = FEATS[i];
		if (f.kind != F_BITE || f.side * side < 0) continue;
		float x = (s - f.s) / f.l;
		if (std::fabs(x) < 1) h = std::fmax(h, f.d * std::pow(bump01(x), 0.55f) * (1.0f + 0.32f * gn(V(s * 19.0f, 0.5f, 0), f.seed) + 0.22f * gn(V(s * 55.0f, 0.5f, 0), f.seed + 1)));
	}
	return h;
}
// 挖空的木头肚子里那个坑：负的在坑里
static float cavity(const Part& P, const Node& q, float s, float u, float v) {
	const int sd = P.seed * 131;
	float R = q.e1, rim = q.hb, w = std::sqrt(std::fmax(R * R - rim * rim, 1e-6f));
	float f = std::fmin(step01(P.hol0, P.hol0 + 0.30f, s), step01(P.hol1, P.hol1 + 0.30f, P.L - s));
	float a = (w - P.cup) * (0.45f + 0.55f * std::sqrt(f)) * (1.0f + 0.05f * gn(V(s * 2.3f, 0.7f, 0), sd + 31)), b = (rim + R - P.cup * 1.35f) * std::pow(f, 0.60f) * (1.0f + 0.06f * gn(V(s * 1.9f, 4.7f, 0), sd + 32));
	if (b < 0.003f) return 0.05f;
	float x = std::fabs(u) / a, y = std::fmax(rim + 0.015f - v, 0.0f) / (b + 0.015f);
	return (std::pow(std::pow(x, 2.6f) + std::pow(y, 2.6f), 1 / 2.6f) - 1) * std::fmin(a, b);
}
// 一块石头：先是个磨圆的方块，随便切掉几刀，再坑坑洼洼
static float rock(const Part& P, const Node& q, float s, float u, float v) {
	const int sd = P.seed * 131 + 700;
	const float hx = P.L * 0.5f, hy = q.e1, hz = q.hb, m = std::min({hx, hy, hz}), p = P.hol0, pp = p / (p - 1);
	v3 x = V(s - hx, u, v);
	float e = std::pow(std::pow(std::fabs(x.x) / hx, p) + std::pow(std::fabs(x.y) / hy, p) + std::pow(std::fabs(x.z) / hz, p), 1 / p);
	float l = std::sqrt(dot(x, x)), d = e > 1e-3f ? l * (1 - 1 / e) : -m;
	for (int i = 0; i < 13; i++) {
		float z = 1 - 2 * (i + 0.5f) / 13, g = i * 2.39996f + 1.1f * rnd1(i, sd), c = std::sqrt(1 - z * z);
		v3 n = norm(V(z / hx, c * std::cos(g) / hy, c * std::sin(g) / hz));
		float sup = std::pow(std::pow(std::fabs(n.x) * hx, pp) + std::pow(std::fabs(n.y) * hy, pp) + std::pow(std::fabs(n.z) * hz, pp), 1 / pp);
		d = smax(d, dot(n, x) - sup * (1 - P.hol1 * (0.20f + 0.80f * rnd1(i, sd + 1))), 0.003f + P.cup * m);
	}
	d += m * (0.08f * gn(x * (1.3f / m), sd + 2) + 0.040f * gn(x * (3.6f / m), sd + 3)) + 0.0045f * gn(x * 17.0f, sd + 4) + step01(0.15f, 0.06f, P.cup) * 0.10f * m * facets(x, 1.1f * m, sd + 5);
	for (int i = P.f0; i < P.f0 + P.nf; i++) { const Feat& f = FEATS[i]; if (f.kind == F_GROOVE) { float y = (s - f.s) / f.w; d += f.d * std::exp(-y * y); } }
	return d;
}

// ---------------- 两头 ----------------

// 这一头比原来短多少（米），看横着走到哪儿
static float end_off(const Part& P, int w, float u, float v, float R) {
	const End& e = P.e[w];
	float d = e.slu * u + e.slv * v;
	if (e.kind == E_SAWN) d += 0.0012f * gn(V(u * 40.0f, v * 40.0f, 0), e.seed) + e.deep * (0.45f + 0.80f * fbm(V(u * 13.0f, v * 13.0f, 2.5f), 2, e.seed + 9));
	else if (e.kind == E_SNAP && P.kind == BOARD) {                               // 板子折断：几条长舌头，舌头和舌头之间顺着木纹裂进去，头上再毛一毛
		float x = (u + 0.55f * v + 0.004f * gn(V(u * 60.0f, v * 90.0f, 0), e.seed + 1)) / e.big, d1 = 9, d2 = 9; int k1 = 0;
		for (int j = (int)std::floor(x) - 2; j <= (int)std::floor(x) + 2; j++) {
			float c = j + 0.5f + 0.75f * (rnd1(j, e.seed) - 0.5f), q = std::fabs(x - c) / (0.55f + 0.9f * rnd1(j, e.seed + 1));
			if (q < d1) { d2 = d1; d1 = q; k1 = j; } else if (q < d2) d2 = q;
		}
		float h = rnd1(k1, e.seed + 2), half_ = v > (rnd1(k1, e.seed + 3) - 0.5f) * 1.2f * 0.016f ? 0.0f : 0.30f * rnd1(k1, e.seed + 4);
		float lean = 0.5f + 0.5f * gn(V(u / (e.big * 4.5f), 0.7f, 0), e.seed + 5) * 1.5f;                                   // 大体朝哪边斜
		d += e.deep * clampf(0.52f * h + 0.42f * lean + half_ + 0.34f * std::pow(sat(d1 / 0.8f), 1.5f), 0.0f, 1.35f);
		d += e.deep * 0.40f * bell(d2 - d1, 0.16f) * (0.3f + rnd1(k1, e.seed + 6)) + 0.010f * std::fabs(gn(V(u * 170.0f, v * 110.0f, 0), e.seed + 7)) * (1.0f - 0.85f * sat(e.bev / 0.008f));
	} else if (e.kind == E_SNAP) {                                                   // 圆木头折断：一丛长刺，粗细不一；断的地方大体有一道斜口
		float bu = e.big, bv = e.big * 0.8f;
		cell c = worley(V(u / bu + 0.35f * gn(V(u * 30.0f, v * 30.0f, 0), e.seed + 1), v / bv + 0.35f * gn(V(u * 30.0f, v * 30.0f, 5), e.seed + 2), 0.5f), e.seed, 0.8f);
		float big = 0.5f + 0.8f * gn(V(u / (bu * 3.1f), v / (bv * 5.0f), 2.5f), e.seed + 3);
		d += e.deep * clampf(big * 0.75f + 0.55f * (rnd(c.id) - 0.3f) + 0.55f * c.f1 * c.f1, 0.0f, 1.25f);
	} else if (e.kind == E_ROT) {
		float q = R > 0 ? std::sqrt(u * u + v * v) / R : 0.0f;
		d += e.deep * (0.45f + 0.75f * fbm(V(u / e.big, v / e.big, 1.5f), 3, e.seed, 0.55f) + 0.20f * gn(V(u / (e.big * 0.22f), v / (e.big * 0.22f), 3.5f), e.seed + 4));
		d += e.hollow * step01(0.86f, 0.30f, q + 0.16f * gn(V(u * 18.0f, v * 18.0f, 0), e.seed + 5));
		if (R > 0) d += e.deep * 0.55f * step01(0.70f, 1.05f, q);
	} else if (e.kind == E_AXE) {                                                  // 两三斧子砍的：几个斜面
		float a = (rnd1(e.seed, 3) - 0.5f) * 1.2f, m = -1e9f;
		for (int i = 0; i < 3; i++) { float g = a + i * 2.1f + 0.5f * rnd1(e.seed + i, 5); m = std::fmax(m, (u * std::cos(g) + v * std::sin(g)) * e.big + 0.004f * i); }
		d += std::fmax(m, 0.0f) + 0.0020f * gn(V(u * 60.0f, v * 60.0f, 0), e.seed + 1);
	}
	return d;
}

// ---------------- 形状 ----------------

static float base(const Part& P, float s, float u, float v, float* corner = nullptr, float* toend = nullptr) {
	Node q = at(P, clampf(s, 0.0f, P.L));
	float d, R = 0;
	if (corner) *corner = 0;
	if (P.kind == ROCK) { if (toend) *toend = 1e9f; return rock(P, q, s, u, v); }
	if (P.kind == BOARD || P.kind == IRON) {
		Sec r = section(P, q, s);
		float w = u > 0 ? r.e1 : r.e0;
		v -= r.cup * (1.0f - sqr(clampf(u / std::fmax(w, 0.01f), -1.2f, 1.2f)));
		float du = u > 0 ? u - r.e1 : -u - r.e0, dv = std::fabs(v) - r.hb;
		int k = v > 0 ? (u > 0 ? 0 : 1) : (u > 0 ? 3 : 2);
		float b = r.bev[k];
		d = smax(smax(du, dv, 0.0016f), (du + dv + b) * 0.70710678f, b * 0.5f);
		if (corner) *corner = sat(1.0f + (du + dv + b) * 0.7071f / 0.010f);
		R = 0;
	} else {
		float l = std::sqrt(u * u + v * v), cu = l > 1e-5f ? u / l : 1.0f, cv = l > 1e-5f ? v / l : 0.0f;
		R = radius(P, q, s, cu, cv);
		d = l - R;
		if (P.kind == HALF || P.kind == TROUGH) {
			int sd = P.seed * 131;
			float n1 = gn(V(s * 2.3f, u > 0 ? 3.0f : 9.0f, 0), sd + 11), n2 = gn(V(s * 7.5f, u > 0 ? 1.0f : 5.0f, 0), sd + 12);
			float b = clampf(P.round * (1.0f + 0.7f * n1) + P.chip * (0.8f * sqr(step01(0.05f, 0.6f, n1 + 0.45f * n2)) + 0.6f * step01(0.22f, 0.40f, n2)), 0.002f, 0.05f);
			float dv = v - q.hb - P.wander * 0.7f * gn(V(s * 1.7f, u * 3.0f, 0), sd + 23);
			if (P.kind == TROUGH && P.nf) dv += gnaw(P, s, u > 0 ? 1 : -1);
			if (corner) *corner = sat(1.0f + (d + dv + b * 0.8f) * 0.7071f / 0.010f);
			d = smax(smax(d, dv, 0.002f), (d + dv + b * 0.8f) * 0.72f, b * 0.5f);
			if (P.kind == TROUGH) {
				float in = -cavity(P, q, s, u, v);
				if (corner) *corner = std::fmax(*corner, sat(1.0f + (in + dv + b * 0.6f) * 0.7071f / 0.010f));
				d = smax(smax(d, in, 0.003f), (in + dv + b * 0.6f) * 0.72f, b * 0.4f);
			}
		}
	}
	float te = 1e9f;
	for (int w = 0; w < 2; w++) {
		const End& e = P.e[w];
		float x = w ? P.L - s : s;                                                    // 离这一头多远
		if (e.kind == E_HID) { d = std::fmax(d, -x); continue; }
		if (x > e.deep * 1.4f + e.hollow + (toend ? 0.42f : 0.10f) + std::fabs(e.slu) * 0.2f + e.big * (e.kind == E_AXE ? 0.12f : 0.0f)) { te = std::fmin(te, x - e.deep); continue; }
		float de = end_off(P, w, u, v, R) - x;
		te = std::fmin(te, -de);
		float b = e.bev;
		if (e.kind == E_SNAP) d = smax(d, de, 0.0012f + e.bev);
		else if (b > 0.0055f) { float x1 = d + b, y1 = de + b; d = std::fmin(std::fmax(x1, y1), 0.0f) + std::sqrt(sqr(std::fmax(x1, 0.0f)) + sqr(std::fmax(y1, 0.0f))) - b; }      // 烂圆了的头
		else d = smax(smax(d, de, 0.0016f), (d + de + b) * 0.70710678f, b * 0.5f + 0.0005f);
		if (corner) *corner = std::fmax(*corner, e.kind == E_SNAP ? 0.0f : sat(1.0f + (d + de + b) * 0.7071f / 0.010f) * 0.8f);
	}
	if (toend) *toend = te;
	return d;
}

// ---------------- 细处 ----------------

struct Mark { float h, h2, crack, knot, rim, plug, nail, hole, groove, fibre, endgrain, flat, worn, patch, strand, hewn, rings; };

// 干裂：顺着木纹的梭形长口子，两头尖；一格一格地撒，每条长短宽窄都不一样。lat 横着走到哪儿（米）
static float checks(float s, float lat, int sd, float dens, float len_, float gap, float wide) {
	float best = 0, y = lat / gap;
	int j0 = (int)std::floor(y);
	for (int j = j0 - 1; j <= j0 + 1; j++) {
		float off = rnd1(j, sd) * len_, x = (s + off) / len_;
		int i0 = (int)std::floor(x), i1 = x - i0 > 0.5f ? i0 + 1 : i0 - 1;
		for (int k = 0; k < 2; k++) {
			int i = k ? i1 : i0;
			uint32_t h = hsh(i, j, 7, sd);
			if (rnd(h) > dens) continue;
			float r1 = rnd(mixh(h + 1)), r2 = rnd(mixh(h + 2)), r3 = rnd(mixh(h + 3));
			float cs = (i + 0.5f + 0.5f * (r1 - 0.5f)) * len_ - off, hl = len_ * (0.14f + 0.46f * r2 * r2), t = (s - cs) / hl;
			if (std::fabs(t) >= 1) continue;
			float cl = (j + 0.5f + 0.6f * (r3 - 0.5f)) * gap + gap * (0.35f * gn(V(s * 2.4f, j * 3.7f, 0), sd + 3) + 0.10f * gn(V(s * 13.0f, j * 3.7f, 0), sd + 4));
			float w = wide * (0.35f + 1.0f * r2) * std::pow(1.0f - t * t, 0.8f);
			best = std::fmax(best, step01(1.0f, 0.30f, std::fabs(lat - cl) / w) * (0.45f + 0.55f * (1.0f - t * t)));
		}
	}
	return best;
}

// 返回往里凹多少（米）。ex = 淋着多少雨（0 躲在底下，1 露天），wear 是泡着的地方磨平了多少
static float detail(const Part& P, float s, float u, float v, float ex, float smooth, Mark* m) {
	int sd = P.seed * 131 + 5000;
	float H = 0;
	Mark k{};
	if (P.kind == ROPE) {                                                         // 三股拧的麻绳，股里头还有细丝往反方向拧
		float R = P.pu > 0 ? P.pu : 0.012f, a = std::atan2(v, u), g = s * 6.2831853f / (R * 6.4f), best = 1e9f, ang = 0;
		for (int i = 0; i < 3; i++) {
			float c = g + i * 2.0943951f, x = u - std::cos(c) * R * 0.47f, y = v - std::sin(c) * R * 0.47f, l = std::sqrt(x * x + y * y);
			if (l < best) { best = l; ang = std::atan2(y, x) - c; }
		}
		(void)a;
		float d = best - R * 0.55f, l = std::sqrt(u * u + v * v) - R;
		H = clampf(d - l, -0.2f * R, 0.7f * R);
		k.strand = sat(H / (0.45f * R));
		float y = 0.5f + 0.5f * std::sin(ang * 5.0f + s * 6.2831853f / (R * 2.6f));
		H += R * 0.055f * (1 - y) + R * 0.05f * gn(V(ang * 6.0f, s * 160.0f, 0), sd);
		k.fibre = y * 2 - 1; k.h = 0.5f;
		if (m) *m = k;
		return H;
	}
	if (P.kind == IRON && P.mat == 1) {                                            // 皮条：两边各一趟针脚，弯过棱的地方横着裂，面上一层细粒
		Node q = at(P, clampf(s, 0.0f, P.L)); v3 g = V(s, u, v);
		cell c = worley(g * 210.0f, sd + 1); float in = std::fmin(q.e1 - u, u + q.e0), side = step01(0.0030f, 0.0012f, std::fabs(std::fabs(v) - q.hb));
		float st = s / 0.0105f + 0.3f * gn(V(s * 14.0f, u > 0, 0), sd + 2), z = st - std::floor(st), row = bell(in - 0.0062f, 0.0011f) * step01(0.0f, 0.16f, z) * step01(0.80f, 0.64f, z) * (rnd1((int)std::floor(st), sd + (u > 0)) < 0.86f ? 1.0f : 0.0f);
		float cross_ = std::fabs(gn(V(s * 62.0f, u * 9.0f, v * 9.0f), sd + 3)), bent = 0.35f + 0.65f * step01(-0.1f, 0.35f, gn(V(s * 7.0f, 0.5f, 0), sd + 4));
		k.crack = bent * step01(0.10f, 0.0f, cross_) * step01(-0.3f, 0.2f, gn(V(s * 30.0f, u * 40.0f, 0), sd + 5)); k.nail = side * row; k.h = gn(g * 26.0f, sd + 6); k.fibre = gn(V(s * 40.0f, u * 300.0f, v * 300.0f), sd + 7); k.groove = side * bell(in - 0.0062f, 0.0022f);
		H = 0.0002f * step01(0.20f, 0.02f, c.f2 - c.f1) + 0.0013f * k.crack + 0.0007f * k.groove - 0.0011f * k.nail + 0.0006f * k.h;
		if (m) *m = k;
		return H;
	}
	if (P.kind == IRON) {                                                         // 锈铁：一片一片起皮
		float a = fbm(V(s, u, v) * 60.0f, 3, sd), b = worley(V(s, u, v) * 95.0f, sd + 9).f1;
		k.h = a; k.fibre = gn(V(s, u, v) * 220.0f, sd + 3);
		H = 0.0009f * (0.5f - a) + 0.0011f * step01(0.35f, 0.10f, b) * step01(0.0f, 0.4f, a);
		if (m) *m = k;
		return H;
	}
	if (P.kind == ROCK) {                                                         // 薄薄的岩层、成群的蚀坑；凿过的地方有一道道凿痕（adze）
		v3 x = V(s, u, v);
		float y = v + 0.22f * u + 0.10f * s, beds = 0.55f * gn(V(0.3f, y * 38.0f, 0.7f), sd) + 0.45f * gn(V(2.3f, y * 105.0f, 4.7f), sd + 1), where = step01(-0.05f, 0.35f, gn(x * 4.0f, sd + 3));
		cell c = worley(x * 26.0f, sd + 2);
		H = 0.0014f * (0.5f - 0.5f * beds) + 0.0050f * where * step01(0.42f, 0.10f, c.f1) + 0.0032f * step01(0.10f, 0.45f, fbm(x * 52.0f, 2, sd + 4)) * mix(0.35f, 1.0f, where) + 0.0008f * gn(x * 210.0f, sd + 5);
		k.hewn = 0;
		if (P.adze > 0) {                                                             // 一行一行凿过去的，一行五六厘米宽；行跟行斜得不一样，一凿深一凿浅，好些地方早磨平了
			float row = (u + 0.8f * v) * 18.0f + 0.9f * gn(V(s * 4.0f, u * 3.0f, 0.3f), sd + 7), r = std::floor(row), e = row - r;
			uint32_t a = hsh((int)r, 11, 3, sd + 8);
			float w = s * (44.0f + 30.0f * rnd(a)) + (e - 0.5f) * (rnd(mixh(a + 1)) * 2.6f - 1.3f) + 1.1f * gn(x * 8.0f, sd + 10) + 9.0f * rnd(mixh(a + 2)), n = std::floor(w), z = w - n;
			float on = step01(-0.10f, 0.30f, gn(x * 5.5f, sd + 11)) * (0.15f + 0.85f * rnd(hsh((int)n, (int)r, 5, sd + 9))) * step01(0.0f, 0.22f, std::fmin(e, 1 - e)), dig = step01(0.0f, 0.30f, z) * step01(1.0f, 0.42f, z);
			k.hewn = on * dig; H += P.adze * on * dig;
		}
		k.h = 0.5f + 0.5f * beds; k.h2 = where; k.fibre = gn(x * 170.0f, sd + 6);
		if (m) *m = k;
		return H * mix(1.0f, 0.45f, smooth);
	}
	Node q = at(P, clampf(s, 0.0f, P.L));
	bool log_ = P.kind != BOARD;
	float R = log_ ? q.e1 : 0, l = std::sqrt(u * u + v * v);
	float flat = P.kind == BOARD ? 1.0f : P.kind == HALF || P.kind == TROUGH ? step01(0.022f, 0.006f, q.hb - v) : 0.0f;
	if (P.kind == TROUGH) flat = std::fmax(flat, step01(0.020f, 0.008f, cavity(P, q, s, u, v)));                       // 挖开的里子也看得见年轮
	const float inner = P.kind == TROUGH ? step01(0.016f, 0.006f, cavity(P, q, s, u, v)) : 1.0f;                  // 锯开的面看得见年轮，圆的外皮看不见
	float x0 = s, x1 = P.L - s, nearest = std::min(x0 - P.e[0].deep * (P.e[0].kind != E_SAWN), x1 - P.e[1].deep * (P.e[1].kind != E_SAWN));
	float endg = step01(0.020f, 0.004f, nearest);
	if (P.e[x0 < x1 ? 0 : 1].kind == E_SNAP) endg *= 0.25f;
	// 木纹让节疤挤开
	float su = u, kn = 0, rim = 0;
	for (int i = P.f0; i < P.f0 + P.nf; i++) {
		const Feat& f = FEATS[i];
		if (f.kind != F_KNOT || std::fabs(s - f.s) > f.w * 9.0f) continue;
		float ds = s - f.s, dl;
		if (P.kind == HALF && (flat >= 0.5f) != (std::fabs(f.u) < 0.13f)) continue;              // 对半劈的：平面上按米记，圆皮上按角度记
		if (log_ && flat < 0.5f) { float a = std::atan2(v, u) - f.u; a -= 6.2831853f * std::floor(a / 6.2831853f + 0.5f); dl = a * R; } else dl = u - f.u;
		float g = f.w * 1.25f * std::exp(-sqr(ds / (f.w * 3.0f))) * std::exp(-std::fabs(dl) / (f.w * 2.6f)) * clampf(dl / (f.w * 0.5f), -1.0f, 1.0f);
		su -= g;
		float r = std::sqrt(sqr(ds * 0.58f) + dl * dl) + f.w * (0.26f * gn(V(ds * 0.7f / f.w, dl / f.w, 0), f.seed) + 0.12f * gn(V(ds * 2.4f / f.w, dl * 2.4f / f.w, 0), f.seed + 1));
		kn = std::fmax(kn, step01(f.w * 1.10f, f.w * 0.72f, r)); rim = std::fmax(rim, 0.75f * bell(r - f.w * 0.98f, f.w * 0.20f) * step01(-0.5f, 0.3f, gn(V(ds / f.w, dl / f.w, 3.0f), f.seed + 2)));
	}
	float drift = 0.016f * gn(V(s * 0.55f, 1.5f, 0), sd + 1);
	float a = su - P.pu - drift, b = v - P.pv - 0.012f * gn(V(s * 0.55f, 7.5f, 0), sd + 2) - (P.kind == BOARD ? P.twist * (s - 0.5f * P.L) : 0.0f);      // 板的 twist：斜着下的锯，一头深一头浅，板面上就是一层套一层的尖拱
	float r = std::sqrt(a * a + b * b) + 0.010f * gn(V(su * 5.0f, s * 0.8f, v * 5.0f), sd + 3) + 0.0022f * gn(V(su * 21.0f, s * 2.6f, v * 21.0f), sd + 4);
	if (kn > 0) r = mix(r, l * 0.2f + kn * 0.03f, kn);
	float f = r / P.ring; f += 0.45f * gn(V(f * 0.6f, 3.3f, 0), sd + 5);
	auto hard = [](float x) { x -= std::floor(x); return std::pow(x, 1.9f) * step01(1.0f, 0.90f, x); };
	float h_ring = hard(f), h2_ring = hard(f * 3.0f + 0.4f);
	// 圆的外皮：只有顺着长的丝，绕着木头略微斜着走
	float tw = P.twist * s, cu = l > 1e-5f ? (u * std::cos(tw) - v * std::sin(tw)) / l : 1, cv = l > 1e-5f ? (u * std::sin(tw) + v * std::cos(tw)) / l : 0;
	float h_bark = 0.5f, h2_bark = 0.5f;
	if (log_) {
		h_bark = sat(0.55f + 0.85f * gn(V(cu * R * 62.0f, s * 1.1f, cv * R * 62.0f), sd + 41));
		h2_bark = sat(0.55f + 0.85f * gn(V(cu * R * 150.0f, s * 2.6f, cv * R * 150.0f), sd + 42));
	}
	float useR = std::fmax(flat, endg);
	k.h = mix(h_bark, h_ring, useR); k.h2 = mix(h2_bark, h2_ring, useR); k.knot = kn; k.rim = rim; k.endgrain = endg; k.flat = flat; k.rings = useR;
	float wear = mix(0.45f, 1.0f, ex) * (0.55f + 0.45f * step01(-0.25f, 0.35f, gn(V(su * 5.0f, s * 1.3f, v * 5.0f), sd + 6))) * mix(1.0f, 0.35f, smooth);
	H += P.relief * wear * (1.0f - 0.6f * kn) * ((1.0f - k.h) + 0.28f * (1.0f - k.h2));
	H -= 0.0022f * kn; H += 0.0030f * rim;
	// 顺着长的缓沟和细丝
	float lu = log_ ? cu * R : su, lv = log_ ? cv * R : v;
	H += 0.0016f * wear * gn(V(lu * 21.0f, s * 0.9f, lv * 21.0f), sd + 7);
	k.fibre = 0.6f * gn(V(lu * 165.0f, s * 5.0f, lv * 165.0f), sd + 8) + 0.4f * gn(V(lu * 330.0f, s * 11.0f, lv * 330.0f), sd + 9);
	H += 0.00085f * mix(0.4f, 1.0f, wear) * k.fibre;
	if (P.age > 0) {
		float fz = P.age * step01(0.13f, 0.0f, nearest + 0.05f * gn(V(lu * 30.0f, 0.5f, lv * 30.0f), sd + 14));
		H += fz * (0.0019f * gn(V(lu * 120.0f, s * 3.0f, lv * 120.0f), sd + 15) + 0.0011f * k.fibre);
		H += P.age * endg * (0.0034f * (1.0f - k.h) + 0.0022f * gn(V(u * 190.0f, v * 190.0f, 0.5f), sd + 16) + 0.0020f * gn(V(u * 70.0f, v * 70.0f, 0.5f), sd + 17));
		// 泡软了的皮一条一条揭掉：浅浅一层，边是毛的
		float pl = gn(V(lu * 16.0f, s * 0.65f, lv * 16.0f), sd + 18) + 0.45f * gn(V(lu * 58.0f, s * 1.7f, lv * 58.0f), sd + 19) + 0.25f * k.fibre;
		k.hewn = std::fmax(k.hewn, 0.0f); k.strand = P.age * step01(0.16f, 0.24f, pl) * (1.0f - endg);
		H += 0.0016f * k.strand;
	}
	// 斧子、锛子留下的浅窝
	if (P.adze > 0 && inner > 0) {
		float w = s * 11.0f + 0.9f * gn(V(s * 2.0f, u * 7.0f, v * 7.0f), sd + 10), z = w - std::floor(w);
		k.hewn = 4.0f * z * (1 - z);
		if (P.kind == TROUGH) {                                                      // 肚子是锛子一下一下掏出来的：一窝挨一窝
			cell c = worley(V(s * 13.0f, u * 19.0f, v * 19.0f), sd + 12, 0.7f); k.hewn = 1 - sat(c.f1 * 1.2f);
			H += inner * P.adze * 1.6f * (1.0f - c.f1 * c.f1 * 1.5f);
		} else
		H += P.adze * (1.0f - k.hewn) * (0.6f + 0.6f * rnd1((int)std::floor(w), sd));
	}
	// 干裂：板面上按横的走，圆木头按角度走
	float ck = 0;
	if (P.crack > 0) {
		float lat = log_ && flat < 0.5f ? std::atan2(cv, cu) * R : su + drift * 0.6f;
		if (!log_ && std::fabs(v) < q.hb * 0.80f && std::min(q.e1 - u, u + q.e0) < 0.012f) lat = v + 3.0f;                   // 板的侧边
		float more = P.crack * (0.55f + 0.45f * ex) * (1.0f + 0.9f * step01(0.35f, 0.02f, nearest)) * step01(-0.55f, 0.30f, gn(V(s * 0.9f, lat * 7.0f, 1.5f), sd + 11));
		float c1 = checks(s, lat, sd + 60, 0.34f * more, 0.62f, 0.030f, 0.0021f), c2 = checks(s, lat, sd + 70, 0.50f * more, 0.21f, 0.0115f, 0.0010f);
		H += 0.0075f * c1 + 0.0030f * c2;
		ck = std::fmax(c1, 0.75f * c2);
	}
	for (int i = P.f0; i < P.f0 + P.nf; i++) {
		const Feat& e = FEATS[i];
		if (e.kind == F_SPLIT) {
			float t = (s - e.s) / e.l;
			if (t <= -1 || t >= 1) continue;
			float open = std::pow(e.side == 0 ? 1 - t * t : e.side > 0 ? sat((1 + t) * 0.5f) : sat((1 - t) * 0.5f), 0.7f);           // side：0 两头尖，正 = 往尾上越来越宽，负 = 往头上
			float c = (log_ ? 0.0f : e.u) + 0.010f * gn(V(s * 2.2f, 0.5f, 0), e.seed) + 0.0035f * gn(V(s * 9.0f, 0.5f, 0), e.seed + 1) + 0.0010f * gn(V(s * 40.0f, 0.5f, 0), e.seed + 2);
			float y;
			if (log_ && flat < 0.5f) { float g = std::atan2(v, u) - e.u; g -= 6.2831853f * std::floor(g / 6.2831853f + 0.5f); y = g * R - c; } else y = u - (log_ ? e.u : 0) - c;
			float w = e.w * open + 0.0004f, z = step01(1.0f, 0.45f, std::fabs(y) / w);
			H += e.d * z * open; ck = std::fmax(ck, z);
			H -= 0.0012f * bell(std::fabs(y) - w * 1.5f, w * 0.8f) * open;                                       // 口子两边翘起来一点
		} else if (e.kind == F_NAIL || e.kind == F_HOLE || e.kind == F_PLUG) {
			if (std::fabs(s - e.s) > 0.05f) continue;
			if (!log_ && e.side * v < 0) continue;
			float ds = s - e.s, dl;
			if (log_ && flat < 0.5f) { float g = std::atan2(v, u) - e.u; g -= 6.2831853f * std::floor(g / 6.2831853f + 0.5f); dl = g * R; } else { if (log_ && flat < 0.5f) continue; dl = u - e.u; }
			if (std::fabs(dl) > 0.05f) continue;
			if (e.kind == F_PLUG) {                                                   // 铲钉眼：凿子斜着铲几下的小槽，上宽下窄，钉子打进去再拿桐油灰抹平。一个一个歪的、长短不一样，边上顺着木纹撕掉几丝，灰掉了半边
				const float th = 0.62f * (rnd1(1, e.seed) - 0.5f), ct = std::cos(th), sn = std::sin(th), L_ = e.l * (0.80f + 0.55f * rnd1(2, e.seed)), y = (dl * ct + ds * sn) / L_, xs = ds * ct - dl * sn;
				const float tear = gn(V(dl * 520.0f, xs > 0 ? 1.5f : 7.5f, 0), e.seed + 2), rag = 1.0f + 0.30f * gn(V(dl * 95.0f, xs > 0 ? 0.5f : 3.5f, 0), e.seed) + 0.55f * std::fmax(tear, 0.0f);
				const float wide = e.w * mix(0.86f, 0.34f + 0.30f * rnd1(3, e.seed), step01(-1.0f, 1.0f, y)) * rag, top = 1.0f + 0.22f * gn(V(ds * 260.0f, 2.5f, 0), e.seed + 3);
				const float x = std::pow(std::pow(std::fabs(xs) / wide, 2.6f) + std::pow(std::fabs(y) / top, 2.6f), 1.0f / 2.6f), in = step01(1.06f, 0.86f, x), lip = bell(x - 1.04f, 0.10f);
				const float c = gn(V(dl * 150.0f, ds * 150.0f, 0), e.seed + 5), left = e.d > 0 ? step01(0.02f, 0.16f, 0.62f * gn(V(dl * 58.0f, ds * 58.0f, 0), e.seed + 6) + 0.45f * c + 0.55f * (rnd1(4, e.seed) - 0.18f)) : 0.0f;      // 灰还剩哪几块
				H += in * (left * (0.0010f + 0.0007f * c) + (1.0f - left) * 0.0062f * (0.62f + 0.38f * y)) + left * lip * 0.0010f;
				k.plug = std::fmax(k.plug, in * left); k.hole = std::fmax(k.hole, in * (1.0f - left));
			} else {
				float x = std::sqrt(ds * ds + dl * dl) / e.w + 0.12f * gn(V(ds * 220.0f, dl * 220.0f, 0), e.seed);
				if (e.kind == F_HOLE) { float in = step01(1.05f, 0.75f, x); H += in * 0.0080f; k.hole = std::fmax(k.hole, in); }
				else { float in = step01(1.08f, 0.94f, x); H += -in * e.d * (1.0f - 0.35f * x * x) + 0.0016f * bell(x - 1.16f, 0.16f); k.nail = std::fmax(k.nail, in); }
			}
		} else if (e.kind == F_WORN) {                                               // 常踩、常磨的一片：平、亮
			float x = (s - e.s) / e.l, y = (u - e.u) / e.w;
			k.worn = std::fmax(k.worn, e.d * std::exp(-(x * x + y * y)));
		} else if (e.kind == F_GROOVE) k.groove = std::fmax(k.groove, bell(s - e.s, e.w * 1.1f));
	}
	k.crack = ck;
	H *= 1.0f - 0.45f * k.worn;
	if (m) *m = k;
	return H;
}
