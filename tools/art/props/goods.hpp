// 家什共用的底子：一件东西由好几样料拼成（木板、铁、麻绳、陶、石头、布、苔、泥），每样料自己的皮和颜色都写在这儿。
// 用它的 .cpp：先包 core.hpp，写 BOX、CELL、LOW，再包这一份，然后写：
//   build(p, h)   这件东西怎么拼的：一块一块 put 进去，最近的那块赢
//   （CELL 是格子多密，LOW 是苔和潮气从地面往上爬多高，都是米）
//   soak(p)       另外哪儿是湿的（0 到 1），脚下不用写
//   stain(p, n, q, c)   这一件自己的脏法：锈往下淌的印子、釉到哪儿为止、掉了的铁皮留下的白印
// 现成的：board() 木板，strand 一根绳（lay 弯着走，route 拐着走，trefoil 打个结），nail() 钉头，cushion() 苔，silt() 脚下挤出来的泥，outline 剪一片铁皮。
#pragma once
#include "core.hpp"
#define keep keep_grid
#define recall recall_grid
#include "erode.hpp"
#undef keep
#undef recall
#include "drape.hpp"
#include "iron.hpp"
#include <initializer_list>

enum { WOOD, IRON, ROPE, CLAY, STONE, CLOTH, MOSS, WATER, BRASS, MUD };

struct hit {
	float d = 9.0f;                      // 离这块料的面多远
	int mat = WOOD, id = 0;              // 哪样料、哪一块（每块的纹理靠它岔开）
	float t = 0, a = 0, b = 0;           // 在这块料里的位置：木头是顺长、横宽、厚；绳是顺着、绕着；别的是左右、上下、前后
	float L = 1, W = 1;                  // 半长、半宽
	float worn = 0;                      // 人磨的：1 最光
	float tone = 1;                      // 整块深浅乘几
	float wet = 0;                       // 这块料自己另外湿几成
	float deep = 1;                      // 木纹冲得多深：1 是箱子、凳子这种见过些年头的，2 是烂木头
};
static inline void put(hit& h, const hit& q) { if (q.d < h.d) h = q; }
static inline void cut(hit& h, float d, float k) { h.d = smax(h.d, -d, k); }                 // 挖掉一块（d 是离挖掉那块多远，里头是负的）

static void build(v3 p, hit& h);
static float soak(v3 p);
static void stain(v3 p, v3 n, const hit& q, Paint& c);

// ---------------- 木板 ----------------

struct plank {
	v3 c, r;                             // 正中在哪，半长半高半厚（板子自己的坐标：x 顺着长）
	float yaw, pitch, roll;              // 怎么转（弧度）
	int id;
	bool flat = true;                    // 宽的那面是 x-z（躺着的板）；false = 宽的那面是 x-y（立着的板）
	float round = 0.006f;                // 棱磨圆多少
	float bow = 0.0f;                    // 弯：正中拱起来多少米
	float cup = 0.0f;                    // 翘：两边卷多少米
	float rough = 1.0f;                  // 斧子劈的坑洼，1 是平常
	float tone = 1.0f;
};
static inline hit board(v3 p, const plank& k) {
	hit h;
	v3 q = into(p - k.c, k.yaw, k.pitch, k.roll);
	float far = std::fmax(std::fmax(std::fabs(q.x) - k.r.x, std::fabs(q.y) - k.r.y), std::fabs(q.z) - k.r.z);
	h.id = k.id; h.tone = k.tone; h.L = k.r.x;
	if (far > 0.07f) { h.d = far - 0.02f; return h; }
	float s = k.id * 5.13f, u = q.x / k.r.x;
	if (k.flat) q.y -= k.bow * (1.0f - u * u) + k.cup * sqr(q.z / k.r.z); else q.z -= k.bow * (1.0f - u * u) + k.cup * sqr(q.y / k.r.y);
	h.t = q.x;
	if (k.flat) { h.a = q.z; h.b = q.y; h.W = k.r.z; } else { h.a = q.y; h.b = q.z; h.W = k.r.y; }
	float R = k.rough;                                              // 手劈的：宽窄厚薄不匀，棱一段圆一段利
	v3 r = k.r + V(0.0f, 0.0030f * R * gn(V(q.x * 3.1f, s, 1.5f), 701), 0.0030f * R * gn(V(q.x * 2.7f, s, 8.5f), 702));
	float kr = clampf(k.round * (1.0f + 1.1f * gn(V(q.x * 6.0f, s, q.y * 9.0f + q.z * 9.0f), 703)), 0.0015f, std::min(r.y, r.z) * 0.9f);
	h.d = brick(q, r, kr) + 0.0022f * R * gn(V(q.x * 5.0f + s, q.y * 14.0f, q.z * 14.0f), 704);
	if (h.d < 0.012f && h.d > -0.02f) {                              // 磕碰：只在棱上，一口一口的
		float e = brick(q, r - V(0.007f, 0.007f, 0.007f), 0.0f);          // 离棱近不近：缩一圈的方块外头，角上最远
		h.d += 0.0060f * R * step01(0.0015f, 0.0045f, e - 0.007f) * step01(0.05f, 0.30f, gn(V(q.x * 13.0f + s, q.y * 22.0f, q.z * 22.0f), 705)) + 0.0005f * R * chips(V(q.x * 0.55f + s, q.y, q.z), 0.085f, 706);
	}
	return h;
}

// ---------------- 绳 ----------------

struct strand {                          // 一根绳：一串点。八段一捆，先看捆离得远不远，省得每次从头量到尾
	std::vector<v3> q;
	std::vector<float> s;
	float r = 0.012f, tone = 1.0f, fray = 0.0f;       // 多粗（半径），深浅，末端散开几成
	int id = 0;
	struct pack { v3 lo, hi; int a, b; };
	std::vector<pack> pk;
	v3 lo{}, hi{};
	strand& finish() {
		int n = (int)q.size();
		s.assign(n, 0.0f);
		for (int i = 1; i < n; i++) s[i] = s[i - 1] + len(q[i] - q[i - 1]);
		pk.clear();
		for (int i = 0; i < n - 1; i += 8) {
			pack k; k.a = i; k.b = std::min(i + 8, n - 1); k.lo = k.hi = q[i];
			for (int j = i + 1; j <= k.b; j++) { k.lo = V(std::fmin(k.lo.x, q[j].x), std::fmin(k.lo.y, q[j].y), std::fmin(k.lo.z, q[j].z)); k.hi = V(std::fmax(k.hi.x, q[j].x), std::fmax(k.hi.y, q[j].y), std::fmax(k.hi.z, q[j].z)); }
			pk.push_back(k);
			if (!i) { lo = k.lo; hi = k.hi; }
			lo = V(std::fmin(lo.x, k.lo.x), std::fmin(lo.y, k.lo.y), std::fmin(lo.z, k.lo.z)); hi = V(std::fmax(hi.x, k.hi.x), std::fmax(hi.y, k.hi.y), std::fmax(hi.z, k.hi.z));
		}
		return *this;
	}
};
static inline v3 bend(v3 a, v3 b, v3 c, v3 d, float t) {       // 过 b、c 两点的弯线
	return (b * 2.0f + (c - a) * t + (a * 2.0f - b * 5.0f + c * 4.0f - d) * (t * t) + (b * 3.0f - a - c * 3.0f + d) * (t * t * t)) * 0.5f;
}
static strand lay(const std::vector<v3>& p, float r, int id, float tone = 1.0f, float fray = 0.0f, bool closed = false, int sub = 7) {
	strand k;
	k.r = r; k.id = id; k.tone = tone; k.fray = fray;
	int n = (int)p.size();
	auto at = [&](int i) { return closed ? p[((i % n) + n) % n] : (i < 0 ? p[0] * 2.0f - p[1] : (i >= n ? p[n - 1] * 2.0f - p[n - 2] : p[i])); };
	for (int i = 0; i < (closed ? n : n - 1); i++) for (int j = 0; j < sub; j++) k.q.push_back(bend(at(i - 1), at(i), at(i + 1), at(i + 2), j / (float)sub));
	k.q.push_back(closed ? p[0] : p[n - 1]);
	return k.finish();
}
// 绷紧的绳：两点之间拉直，拐角揉圆 R；wob 是走得不直多少
static strand route(const std::vector<v3>& c, float R, float r, int id, bool closed, float wob = 0.0f, float tone = 1.0f, float fray = 0.0f) {
	strand k; k.r = r; k.id = id; k.tone = tone; k.fray = fray;
	int n = (int)c.size();
	auto at = [&](int i) { return c[((i % n) + n) % n]; };
	auto line = [&](v3 a, v3 b) { int m = std::max(1, (int)(len(b - a) / 0.030f)); for (int j = 0; j < m; j++) k.q.push_back(mix(a, b, j / (float)m)); };
	v3 last = closed ? V(0, 0, 0) : c[0]; bool has = !closed; v3 first{};
	for (int i = closed ? 0 : 1; i < (closed ? n : n - 1); i++) {
		v3 p = at(i), u = norm(at(i - 1) - p), w = norm(at(i + 1) - p);
		float m = std::min(R, 0.45f * std::min(len(at(i - 1) - p), len(at(i + 1) - p)));
		v3 a = p + u * m, b = p + w * m;
		if (has) line(last, a); else first = a;
		for (int j = 0; j < 6; j++) { float t = j / 6.0f; k.q.push_back(a * sqr(1 - t) + p * (2 * t * (1 - t)) + b * (t * t)); }
		last = b; has = true;
	}
	if (closed) { line(last, first); k.q.push_back(first); } else { line(last, c[n - 1]); k.q.push_back(c[n - 1]); }
	if (wob > 0) {
		float s = 0; v3 was = k.q[0];
		for (v3& q : k.q) { s += len(q - was); was = q; q = q + V(gn(V(s * 3.1f, id * 7.7f, 0.5f), 721), 0.5f * gn(V(s * 3.7f, id * 7.7f, 3.5f), 722), gn(V(s * 3.4f, id * 7.7f, 6.5f), 723)) * wob; }
		if (closed) k.q.back() = k.q.front();
	}
	return k.finish();
}
// 一个打紧的结（三叶结的绕法）：c 正中，n 结面朝哪边，up 结面上的上；big 结的半径，flat 前后压扁几成
static strand trefoil(v3 c, v3 n, v3 up, float big, float r, int id, float tone = 1.0f, float flat = 0.55f, float spin = 0.0f) {
	n = norm(n); v3 u = norm(up - n * dot(up, n)), x = cross(u, n);
	strand k; k.r = r; k.id = id; k.tone = tone;
	for (int i = 0; i <= 56; i++) {
		float t = i / 56.0f * 6.2831853f, a = std::sin(t) + 2.0f * std::sin(2 * t), b = std::cos(t) - 2.0f * std::cos(2 * t), z = -std::sin(3 * t);
		float ca = std::cos(spin), sa = std::sin(spin), g = 1.0f + 0.14f * gn(V(t * 0.9f, id * 3.1f, 0.5f), 724);
		k.q.push_back(c + x * ((a * ca - b * sa) * big * g / 3.0f) + u * ((a * sa + b * ca) * big * g / 3.0f) + n * (z * big * flat));
	}
	k.q.back() = k.q.front();
	return k.finish();
}
static inline float off_box(v3 p, v3 lo, v3 hi) {                  // 离一个方盒子多远（平方）
	v3 e = V(std::fmax(std::fmax(lo.x - p.x, p.x - hi.x), 0.0f), std::fmax(std::fmax(lo.y - p.y, p.y - hi.y), 0.0f), std::fmax(std::fmax(lo.z - p.z, p.z - hi.z), 0.0f));
	return dot(e, e);
}
static inline float rope_far(v3 p, const strand& k) {            // 至少离多远（量捆的盒子）
	float m = off_box(p, k.lo, k.hi);
	if (m > sqr(0.05f + k.r)) return std::sqrt(m) - k.r;
	m = 1e9f;
	for (const auto& b : k.pk) m = std::fmin(m, off_box(p, b.lo, b.hi));
	return std::sqrt(m) - k.r;
}
static inline hit rope(v3 p, const strand& k) {
	hit h;
	h.mat = ROPE; h.id = k.id; h.tone = k.tone; h.L = k.s.back(); h.W = k.r;
	float out = rope_far(p, k);
	if (out > 0.05f) { h.d = out; return h; }
	float best = 1e9f, tt = 0; int at = 0;
	for (int round = 0; round < 2; round++) for (const auto& b : k.pk) {
		float m = off_box(p, b.lo, b.hi);
		if (round == 0 ? m > sqr(std::fmax(out + k.r, 0.0f)) + 1e-9f : m >= best) continue;            // 头一遍先量最近的那捆，第二遍捡漏
		for (int i = b.a; i < b.b; i++) {
			v3 ba = k.q[i + 1] - k.q[i], pa = p - k.q[i];
			float l2 = dot(ba, ba), t = l2 > 1e-12f ? sat(dot(pa, ba) / l2) : 0.0f;
			v3 g = pa - ba * t;
			float d = dot(g, g);
			if (d < best) { best = d; at = i; tt = t; }
		}
	}
	v3 ba = k.q[at + 1] - k.q[at], e = p - k.q[at] - ba * tt, dir = norm(ba);
	v3 x = norm(cross(dir, std::fabs(dir.y) < 0.8f ? V(0, 1, 0) : V(1, 0, 0))), y = cross(dir, x);
	h.t = k.s[at] + tt * (k.s[at + 1] - k.s[at]);
	h.a = std::atan2(dot(e, y), dot(e, x));
	float r = k.r * (1.0f + 0.10f * gn(V(h.t * 21.0f, k.id * 3.3f, 0.5f), 711));
	float away = std::sqrt(best);
	h.d = away - r;
	float left = h.L - h.t, bush = 0.050f * std::fmin(k.fray, 1.2f);
	if (k.fray > 0 && left < bush) {                                // 绳头松开：一股一股散着，越往梢越开
		float u = 1.0f - left / bush, d = 9.0f;
		v3 tip = k.q[at + 1];
		float past = dot(p - tip, dir), side = away;
		if (left < 1e-4f && past > 0) side = std::sqrt(std::fmax(best - past * past, 0.0f)); else past = 0;
		for (int j = 0; j < 7; j++) {
			float ang = j * 0.8976f + 0.9f * u * (rnd1(k.id * 7 + j, 713) - 0.5f) * 2.0f, out_ = k.r * (j ? 0.62f + u * (0.15f + 1.05f * rnd1(k.id * 7 + j, 714)) : 0.0f), rr = k.r * (0.40f - 0.10f * u), more = 0.018f * (rnd1(k.id * 7 + j, 715) - 0.55f);
			float c = std::sqrt(std::fmax(side * side + out_ * out_ - 2 * side * out_ * std::cos(h.a - ang), 0.0f));
			d = std::fmin(d, std::sqrt(c * c + sqr(std::fmax(past - std::fmax(more, 0.0f), 0.0f))) - rr);
		}
		h.d = mix(h.d, d, step01(0.0f, 0.25f, u));
	}
	return h;
}

// ---------------- 铁 ----------------

static inline hit iron(float d, v3 q, int id, float worn = 0.0f, float tone = 1.0f) {
	hit h; h.mat = IRON; h.id = id; h.d = d; h.t = q.x; h.a = q.y; h.b = q.z; h.tone = tone; h.worn = worn;
	return h;
}
static inline hit nail(v3 p, v3 c, v3 n, float r, int id) {     // 钉头：扁的，敲歪了一点
	v3 q = p - c;
	float l = len(q);
	if (l > 0.06f) return iron(l - r * 1.3f, q, id);
	n = norm(n + V(0.22f * (rnd1(id, 731) - 0.5f), 0.22f * (rnd1(id, 732) - 0.5f), 0.22f * (rnd1(id, 733) - 0.5f)));
	float h = dot(q, n), s = len(q - n * h);
	return iron(smax(s - r * (1.0f + 0.14f * gn(q * 90.0f + V(id, 0, 0), 734)), std::fabs(h) - r * 0.46f * (1.0f - 0.45f * sqr(sat(s / r))), 0.0022f), q, id);
}
struct outline {                         // 剪一片铁皮：一圈点，量平面上离边多远（里头是负的）
	std::vector<v3> q;                   // 只用 x、y
	float at(float x, float y) const {
		float best = 1e9f; bool in = false; int n = (int)q.size();
		for (int i = 0, j = n - 1; i < n; j = i++) {
			float ex = q[j].x - q[i].x, ey = q[j].y - q[i].y, wx = x - q[i].x, wy = y - q[i].y, t = sat((wx * ex + wy * ey) / std::fmax(ex * ex + ey * ey, 1e-12f));
			best = std::fmin(best, sqr(wx - ex * t) + sqr(wy - ey * t));
			if ((q[i].y > y) != (q[j].y > y) && x < (q[j].x - q[i].x) * (y - q[i].y) / (q[j].y - q[i].y) + q[i].x) in = !in;
		}
		return in ? -std::sqrt(best) : std::sqrt(best);
	}
};

// ---------------- 苔、泥 ----------------

static inline float wrapped(float a) { while (a > 3.14159265f) a -= 6.2831853f; while (a < -3.14159265f) a += 6.2831853f; return a; }     // 角度收到正负半圈里

static inline hit cushion(float d, v3 p, int id) { hit h; h.mat = MOSS; h.id = id; h.d = d; h.t = p.x; h.a = p.y; h.b = p.z; return h; }
// 脚下挤出来的一圈泥：away 是水平方向离这件东西的脚多远，tall 贴着它的地方多高，wide 摊开多宽
static inline hit silt(v3 p, float away, float tall, float wide, int id) {
	hit h; h.mat = MUD; h.id = id; h.t = p.x; h.a = p.y; h.b = p.z;
	float w = wide * (1.0f + 0.55f * gn(V(p.x * 5.0f, id, p.z * 5.0f), 746)), u = sat(1.0f - std::fmax(away, -0.03f) / w);
	float top = tall * (1.0f + 0.40f * gn(V(p.x * 9.0f, id, p.z * 9.0f), 747)) * u * u + 0.007f * u * gn(V(p.x * 24.0f, id, p.z * 24.0f), 748) - 0.020f * sqr(1.0f - u) - 0.004f;
	h.d = (p.y - top) * 0.80f;
	if (away > w + 0.03f) h.d = std::fmax(h.d, 0.02f);
	return h;
}

// ---------------- 布（先用 drape.hpp 落好） ----------------

static inline hit cloth(v3 p, const woven& w, int id, float tone = 1.0f) {
	hit h; h.mat = CLOTH; h.id = id; h.tone = tone;
	h.d = w.at(p, &h.t, &h.a);
	return h;
}
// 算好的形状存起来，布也一起存：大形没改就不用再落一遍
extern "C" int keep(const char* path) {
	if (!keep_grid(path)) return 0;
	FILE* f = std::fopen(path, "ab"); if (!f) return 0;
	int has = !CLOTH_.T.empty(); std::fwrite(&has, 4, 1, f);
	bool ok = !has || CLOTH_.put_in(f); std::fclose(f); return ok;
}
extern "C" int recall(const char* path) {
	FILE* f = std::fopen(path, "rb"); if (!f) return 0;
	size_t ok = std::fread(&G.o, sizeof(v3), 1, f) + std::fread(&G.h, sizeof(float), 1, f) + std::fread(&G.nx, sizeof(int), 3, f);
	if (ok != 5) { std::fclose(f); return 0; }
	G.a.resize((size_t)G.nx * G.ny * G.nz);
	bool good = std::fread(G.a.data(), sizeof(float), G.a.size(), f) == G.a.size();
	int has = 0; good = good && std::fread(&has, 4, 1, f) == 1 && (!has || CLOTH_.take_out(f));
	std::fclose(f); return good;
}

static float base(v3 p) { hit h; build(p, h); return h.d; }
static void cast(float slack = 1.6f, bool whole = true) {      // 每件的 prepare() 就叫它一句
	WHOLE = whole;
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, slack);
	keep_big(G);
}
// ==== 往下只管细处和颜色 ====
static bool EXACT = false;                                      // 建网格的时候照原来的形状算，棱才利；淋雨、量缝里多暗查格子就够，快得多（goods_end.hpp 里开关）
static inline bool near_skin(float d) { return d < 3.0f * G.h && d > -3.0f * G.h; }
static float body(v3 p) { float d = G.at(p); return EXACT && near_skin(d) ? base(p) : d; }

// ---------------- 木头的纹 ----------------
// 锯开的板子：树芯在板子外头，宽的那面上年轮拉成一道道长拱
static float ring_of(const hit& q, float* kn, float* rim) {
	float s = q.id * 3.71f, side = rnd1(q.id, 903) < 0.5f ? -1.0f : 1.0f;
	float a = q.a - 0.07f * (rnd1(q.id, 901) - 0.5f) - 0.018f * gn(V(q.t * 1.4f, s, 0.3f), 501);
	float b = q.b - side * (0.040f + 0.080f * rnd1(q.id, 902)) - 0.10f * (rnd1(q.id, 904) - 0.5f) * q.t - 0.018f * gn(V(q.t * 1.2f, s, 7.3f), 502);
	float r = std::sqrt(a * a + b * b);
	r += 0.007f * gn(V(q.a * 8.0f, q.t * 1.0f + s, q.b * 8.0f), 503) + 0.0022f * gn(V(q.a * 24.0f, q.t * 2.8f + s, q.b * 24.0f), 504);
	*kn = *rim = 0;
	for (int i = 0; i < 2; i++) {
		if (rnd1(q.id, 910 + i) < (q.W < 0.036f ? 0.90f : 0.40f)) continue;                 // 窄料是挑过的，少有节
		float tk = (rnd1(q.id, 920 + i) * 1.6f - 0.8f) * q.L, ak = (rnd1(q.id, 930 + i) - 0.5f) * 1.3f * q.W, size = 0.007f + 0.009f * rnd1(q.id, 940 + i);
		float d = std::sqrt(sqr(q.a - ak) + sqr((q.t - tk) * 0.70f));
		if (d > size * 5.0f) continue;
		r = mix(r, d * 0.85f, step01(size * 1.1f, size * 0.5f, d));
		r += size * 0.80f * bell(d - size * 0.9f, size * 1.2f) * step01(size * 0.5f, size * 1.1f, d);
		*kn = std::fmax(*kn, step01(size * 1.05f, size * 0.80f, d)); *rim = std::fmax(*rim, bell(d - size, size * 0.16f));
	}
	return r;
}
static inline float hard_of(float r, float w) { float f = r / w; f -= std::floor(f); return std::pow(f, 2.1f) * step01(1.0f, 0.94f, f); }
static const float RINGW = 0.0165f;
// 裂：两头往里撕的几道，面上一两道长的。返回 0 到 1
static float checks(const hit& q) {
	float c = 0;
	for (int e = 0; e < 2; e++) for (int j = 0; j < 3; j++) {
		int k = 950 + e * 10 + j;
		if (rnd1(q.id, k) < 0.30f) continue;
		float in = q.L - (e ? q.t : -q.t), reach = std::min(0.05f + 0.24f * sqr(rnd1(q.id, k + 100)), q.L * 0.9f);
		if (in > reach || in < -0.02f) continue;
		float at = (rnd1(q.id, k + 200) - 0.5f) * 1.6f * q.W + 0.010f * gn(V(q.t * 7.0f, q.id * 2.3f, j), 961) + 0.0016f * gn(V(q.t * 38.0f, q.id * 2.3f, j), 962);
		float open = (0.0012f + 0.0030f * rnd1(q.id, k + 300)) * (1.0f - std::fmax(in, 0.0f) / reach);
		c = std::fmax(c, step01(open + 0.0011f, open * 0.35f, std::fabs(q.a - at)));
	}
	for (int j = 0; j < 2; j++) {
		if (rnd1(q.id, 980 + j) < 0.45f) continue;
		float t0 = (rnd1(q.id, 982 + j) * 1.3f - 0.65f) * q.L, half = (0.18f + 0.30f * rnd1(q.id, 984 + j)) * q.L, u = (q.t - t0) / half;
		if (std::fabs(u) > 1) continue;
		float at = (rnd1(q.id, 986 + j) - 0.5f) * 1.4f * q.W + 0.012f * gn(V(q.t * 4.0f, q.id * 2.9f, j + 5), 963) + 0.0018f * gn(V(q.t * 30.0f, q.id * 2.9f, j + 5), 964);
		float open = 0.0024f * std::sqrt(1 - u * u) * (0.6f + 0.8f * rnd1(q.id, 988 + j));
		c = std::fmax(c, step01(open + 0.0010f, open * 0.3f, std::fabs(q.a - at)));
	}
	return c;
}
static float wood_in(const hit& q) {                             // 往里凹多少米
	float s = q.id * 3.71f, kn, rim, r = ring_of(q, &kn, &rim), calm = 1.0f - 0.90f * q.worn;
	float wear = (0.50f + 0.50f * step01(-0.25f, 0.35f, gn(V(q.a * 6.0f, q.t * 1.6f + s, q.b * 6.0f), 521))) * calm;
	float R = 0.0019f * q.deep * wear * mix(1.0f, 0.35f, kn), d = R * (1.0f - hard_of(r, RINGW)) + 0.30f * R * (1.0f - hard_of(r + 0.0013f, RINGW * 0.31f));
	d += -0.0014f * kn * calm + 0.0024f * rim * mix(0.4f, 1.0f, calm);
	d += (0.0007f * gn(V(q.a * 170.0f, q.t * 5.0f + s, q.b * 170.0f), 523) + 0.0006f * gn(V(q.a * 330.0f, q.t * 12.0f + s, q.b * 330.0f), 524)) * calm * std::fmin(q.deep + 0.2f, 1.0f);
	float hair = std::fabs(gn(V(q.a * 56.0f, q.t * 1.7f + s, q.b * 56.0f), 525));
	d += 0.0020f * q.deep * calm * step01(0.050f, 0.0f, hair) * step01(-0.05f, 0.25f, gn(V(q.a * 9.0f, q.t * 2.6f + s, q.b * 9.0f), 526));
	d += 0.0080f * std::fmin(q.deep, 1.0f) * checks(q);
	cell w = worley(V(q.a * 42.0f, q.t * 30.0f + s, q.b * 42.0f), 527);
	d += 0.0045f * std::fmin(q.deep, 1.0f) * calm * step01(0.15f, 0.08f, w.f1) * (rnd(w.id) < 0.30f ? 1.0f : 0.0f) * step01(0.15f, 0.35f, gn(V(q.a * 4.0f, q.t * 2.2f + s, q.b * 4.0f), 528));
	return d;
}
static inline float lay_of(float around, float along, float r) {   // 三股拧成的：股和股之间是沟
	return std::pow(std::fabs(std::cos(around * 1.5f + along * 3.14159265f / (r * 1.75f))), 0.55f);
}

// 粗布：横竖的线粗细不匀，隔一段鼓一个线结；补丁和针脚各件自己写 stitched()
static inline float weave(const hit& q) {
	float a = gn(V(q.t * 70.0f, q.a * 330.0f, 0.5f), 771), b = gn(V(q.t * 330.0f, q.a * 70.0f, 4.5f), 772), slub = std::fmax(gn(V(q.t * 45.0f, q.a * 260.0f, 8.5f), 773) - 0.25f, 0.0f);
	return std::fmin(q.deep, 1.0f) * (0.00050f * a + 0.00050f * b - 0.0012f * slub);                    // 上过油的布纱眼糊住了，把 deep 写小
}
static float stitched(const hit& q);
#ifndef SEWN
static float stitched(const hit& q) { (void)q; return 0.0f; }
#endif

static inline float low_of(v3 p) { return step01(LOW, LOW * 0.05f, p.y + LOW * 0.45f * gn(p * 6.0f, 171)); }     // 脚下那一圈，1 在地上
static float moss_on(v3 p, v3 n, int mat) {                      // 薄薄一层苔：脚下。铁和绳上不长
	if (mat == IRON || mat == ROPE || mat == WATER || mat == BRASS || mat == CLOTH || mat == MUD) return 0.0f;
	return step01(LOW * 0.60f, 0.0f, p.y + LOW * 0.40f * gn(p * 7.0f, 173)) * step01(-0.5f, 0.2f, n.y + 0.9f * gn(p * 11.0f, 175));
}
static inline float moss_up(v3 p) { cell t = worley(p * 74.0f, 181); return step01(0.75f, 0.1f, t.f1) * (0.6f + 0.6f * gn(p * 16.0f, 183)); }     // 苔一簇一簇的高低

// 一件自己独有的料（藤条、渔网……）：包这一份之前先 #define OWNED，料号写 OWN，另写 own_in（往里凹多少米）、own_tone（颜色、多糙、多湿）
#ifdef OWNED
enum { OWN = 20 };
static float own_in(v3 p, const hit& q);
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp);
#endif

// 陶器一圈圈的盘痕、流釉都绕着它自己的轴走。横躺着的缸在包这一份之前 #define CLAY_AXIS，再写一个 clay_at：把世界里的点换成立着的时候在哪儿
#ifdef CLAY_AXIS
static v3 clay_at(v3 p, const hit& q);
#else
static inline v3 clay_at(v3 p, const hit& q) { (void)q; return p; }
#endif

static float skin(v3 p) {
	float d = G.at(p);
	if (!near_skin(d) && (d > 0.022f || d < -0.022f)) return d;
	hit q; build(p, q); d = q.d;
	if (d > 0.022f || d < -0.022f) return d;
	switch (q.mat) {
	case WOOD: d += wood_in(q); break;
	case IRON: d += iron_in(p, q.worn); break;
	case BRASS: d += (0.0005f * chips(p, 0.020f, 755) + 0.0004f * step01(0.30f, 0.5f, gn(p * 80.0f, 756))) * (1.0f - q.worn); break;
	case ROPE: d += 0.30f * q.W * (1.0f - lay_of(q.a, q.t, q.W)) - 0.08f * q.W + 0.0006f * gn(V(q.a * 9.0f + q.t * 480.0f, q.t * 60.0f, 0.5f), 51) + 0.0005f * gn(p * 420.0f, 52) - 0.0010f * step01(0.52f, 0.62f, gn(p * 160.0f, 53)); break;
	case CLAY: {                                                    // 一圈一圈盘出来又抹平的：手指印，小气孔
		v3 p_ = clay_at(p, q); v3 p = p_; float y = p.y + 0.004f * gn(p * 4.0f, 761);
		d += 0.0011f * std::sin(y * 6.2831853f / 0.027f + 1.5f * gn(p * 3.0f, 762)) * (0.35f + 0.65f * step01(-0.2f, 0.4f, gn(p * 3.7f, 763)));
		d += 0.0012f * gn(p * V(14, 40, 14), 764) + 0.0005f * gn(p * 120.0f, 765);
		cell w = worley(p * 60.0f, 766); d += 0.0018f * step01(0.20f, 0.10f, w.f1) * (rnd(w.id) < 0.22f ? 1.0f : 0.0f);
		d += 0.0009f * step01(0.10f, 0.16f, gn(p * 9.0f, 767)) * step01(0.0f, 0.2f, gn(p * 40.0f, 768));            // 皮一片片剥
		break; }
	case STONE: {
		float chip = step01(-0.05f, 0.20f, gn(p * 5.2f + V(0, 6, 2), 135));
		d -= chip * (0.0060f * chips(p * V(1.0f, 1.3f, 1.0f), 0.055f, 137) + 0.0028f * chips(p, 0.022f, 139));
		d += 0.0045f * step01(0.35f, 0.62f, fbm(p * 30.0f, 2, 127, 0.45f)) + 0.0014f * fbm(p * 46.0f, 4, 161, 0.68f) + 0.0005f * gn(p * 230.0f, 167);
		break; }
	case CLOTH: d += weave(q) + stitched(q); break;
#ifdef OWNED
	case OWN: d += own_in(p, q); break;
#endif
	case MOSS: d += 0.0020f - 0.0052f * moss_up(p); return d;
	case MUD: d += 0.0024f * gn(p * 60.0f, 801) + 0.0009f * gn(p * 170.0f, 802) - 0.0026f * step01(0.30f, 0.12f, worley(p * 85.0f, 803).f1) * (rnd(worley(p * 85.0f, 803).id) < 0.16f ? 1.0f : 0.0f); return d;
	default: return d;
	}
	float m = moss_on(p, V(0, 0.6f, 0), q.mat);
	if (m > 0.01f) d = mix(d, q.d - 0.0020f - 0.0040f * moss_up(p), m * 0.85f);
	return d;
}

static inline v3 moss_tone(v3 p, float edge, float cave) { return V(0.095f, 0.120f, 0.060f) * ((1.0f + 0.8f * gn(p * 75.0f, 227) + 0.8f * edge) * mix(1.0f, 0.32f, cave)); }
static inline v3 mud_tone(v3 p, float edge, float cave) { return V(0.135f, 0.112f, 0.086f) * ((1.0f + 0.35f * gn(p * 40.0f, 804) + 0.30f * gn(p * 150.0f, 805) + 0.5f * edge) * mix(1.0f, 0.35f, cave)); }

static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c;
	hit q; build(p, q);
	float low = low_of(p), wet = std::fmax(std::fmax(low, soak(p)), q.wet), hang = gn(V(p.x * 34.0f, p.y * 1.9f, p.z * 34.0f), 221);
	float run = step01(0.55f, 1.4f, flow * (1.0f + 0.9f * hang)) * step01(0.85f, 0.4f, n.y);
	v3 a = V(0.3f, 0.3f, 0.3f);
	float rough = 0.8f, damp = 0.3f, s = q.id * 3.71f;
	switch (q.mat) {
	case WOOD: {
		float kn, rim, r = ring_of(q, &kn, &rim), h = hard_of(r, RINGW), h2 = hard_of(r + 0.0013f, RINGW * 0.31f);
		float t = 0.50f * (0.52f + 0.58f * h + 0.18f * h2) * (1.0f + 0.22f * gn(V(q.a * 150.0f, q.t * 4.0f + s, q.b * 150.0f), 531) + 0.32f * fbm(V(q.a * 5.0f, q.t * 1.1f + s, q.b * 5.0f), 3, 532));
		t *= (0.80f + 0.40f * rnd1(q.id, 991)) * q.tone;                                                                   // 一块板一个深浅
		t = mix(t, 0.40f * (1.0f + 0.25f * h + 0.20f * fbm(V(q.a * 6.0f, q.t * 2.0f + s, q.b * 6.0f), 3, 533)), 0.75f * q.worn);   // 人磨的地方：纹淡、发亮
		cave = step01(0.12f, 0.80f, cave);                               // 只认真的缝：削得不平的那点浅坑不算
		t *= (1.0f + 0.60f * edge) * mix(1.0f, 0.18f, cave);
		a = mix(V(0.97f, 1.0f, 1.03f), V(1.14f, 1.0f, 0.82f), step01(-0.1f, 0.4f, gn(V(q.a * 4.0f, q.t * 1.7f + s, q.b * 4.0f), 533)) * 0.7f) * t;
		a = mix(a, a * 0.45f, kn * 0.8f + 0.5f * rim);
		a = mix(a, a * 0.20f, checks(q) * std::fmin(1.0f, 1.25f * q.deep));
		float comb = gn(V(q.a * 60.0f, q.t * 1.8f + s, q.b * 60.0f), 534) + 0.6f * gn(V(q.a * 16.0f, q.t * 1.2f + s, q.b * 16.0f), 535);
		// 朝天的面淋透了：深，滑一阵涩一阵；立着的、背雨的面还干着，灰白
		float up = step01(0.25f, 0.85f, n.y + 0.20f * comb), w = sat(step01(0.30f, 0.72f, wet * (1.0f + 0.9f * comb)));
		a = a * mix(1.0f, 0.44f + 0.10f * comb, up);
		// 雨水顺着纹往下洇的印子，淡，一道一道
		a = a * (1.0f - 0.26f * step01(0.10f, 0.55f, gn(V(p.x * 30.0f, p.y * 1.6f, p.z * 30.0f), 536) + 0.35f * comb) * step01(0.6f, 0.1f, std::fabs(n.y)));
		a = mix(a, V(0.088f, 0.084f, 0.075f) * (0.75f + 0.8f * h + 0.9f * edge) * mix(1.0f, 0.4f, cave), 0.86f * w);
		a = a * mix(1.0f, 0.62f, run);
		rough = mix(mix(0.86f, 0.52f, q.worn), 0.66f, w); rough = mix(rough, 0.60f + 0.22f * comb + 0.12f * h, 0.8f * up);
		damp = 0.25f + 0.65f * w + 0.4f * sat(flow) + 0.3f * cave - 0.3f * edge + 0.35f * up;
		break; }
	case IRON: c = iron_paint(p, edge, cave, flow, wet, q.worn, q.tone); a = c.alb; rough = c.rough; damp = c.damp; break;
	case BRASS: {
		float dull = step01(-0.15f, 0.30f, gn(p * 9.0f, 785) + 0.5f * gn(p * 33.0f, 786) + 0.7f * cave) * (1.0f - q.worn);
		a = mix(V(0.55f, 0.40f, 0.17f), V(0.16f, 0.13f, 0.075f), dull) * q.tone * (1.0f + 0.5f * edge) * mix(1.0f, 0.4f, cave);
		rough = mix(0.30f, 0.62f, dull); damp = 0.15f;
		break; }
	case ROPE: {
		float l = lay_of(q.a, q.t, q.W), w = std::fmax(wet, 0.35f * sat(flow));
		float t = 0.365f * q.tone * (0.46f + 0.56f * l) * (1.0f + 0.22f * gn(V(q.a * 9.0f + q.t * 480.0f, q.t * 60.0f, 0.5f), 51) + 0.24f * gn(p * 24.0f, 54)) * mix(1.0f, 0.45f, cave) * mix(1.0f, 0.50f, w);
		a = V(1.05f, 1.0f, 0.88f) * t;
		rough = 0.92f; damp = 0.25f + 0.5f * w;
		break; }
	case CLAY: {
		v3 p_ = clay_at(p, q); v3 p = p_; float t = 0.300f * q.tone * (1.0f + 0.22f * fbm(p * 5.0f, 3, 791) + 0.16f * gn(p * V(9, 60, 9), 792) + 0.10f * gn(p * 130.0f, 793));
		cell w = worley(p * 60.0f, 766); t *= 1.0f - 0.45f * step01(0.24f, 0.10f, w.f1) * (rnd(w.id) < 0.22f ? 1.0f : 0.0f);
		float peel = step01(0.10f, 0.16f, gn(p * 9.0f, 767)) * step01(0.0f, 0.2f, gn(p * 40.0f, 768));
		t *= 1.0f + 0.30f * peel;
		a = V(1.06f, 1.0f, 0.90f) * (t * (1.0f + 0.55f * edge) * mix(1.0f, 0.25f, cave));
		float k = step01(0.35f, 0.75f, wet + 0.25f * hang);
		a = mix(a, V(0.075f, 0.076f, 0.070f) * (1.0f + 0.5f * edge), 0.80f * k);
		a = a * mix(1.0f, 0.60f, run);
		rough = mix(0.62f, 0.40f, k) + 0.14f * peel; damp = 0.30f + 0.6f * k + 0.4f * sat(flow);
		break; }
	case STONE: {
		float t = 0.46f * q.tone * (1.0f + 0.24f * fbm(p * 3.4f, 3, 201) + 0.22f * fbm(p * 19.0f, 4, 203, 0.62f) + 0.12f * gn(p * 120.0f, 205));
		a = V(1.0f, 1.0f, 0.97f) * (t * (1.0f + 0.45f * edge) * mix(1.0f, 0.30f, cave));
		float rag = fbm(p * V(30.0f, 12.0f, 30.0f), 3, 224, 0.6f), top = step01(0.45f, 0.85f, n.y + 0.35f * rag) * 0.55f;
		a = mix(a, V(0.150f, 0.152f, 0.140f) * (1.0f + 0.5f * edge + 0.35f * rag), std::fmax(top, 0.85f * std::fmax(step01(0.35f, 0.75f, wet + 0.25f * hang), 0.7f * run)));
		rough = mix(0.82f, 0.60f, wet); damp = 0.22f + 0.7f * sat(flow) + 0.4f * wet - 0.4f * edge;
		break; }
	case CLOTH: {
		float yarn = 0.5f * gn(V(q.t * 70.0f, q.a * 330.0f, 0.5f), 771) + 0.5f * gn(V(q.t * 330.0f, q.a * 70.0f, 4.5f), 772);
		float t = 0.56f * q.tone * mix(0.42f, 1.06f, std::sqrt(sat(ao))) * (1.0f + 0.18f * fbm(V(q.t * 7.0f, q.a * 7.0f, q.id), 3, 795) + 0.30f * yarn + 0.10f * gn(V(q.t * 6.0f, q.a * 60.0f, 0.5f), 797));
		float w = sat(std::fmax(step01(0.25f, 0.70f, wet + 0.25f * gn(p * 24.0f, 798)), 0.8f * step01(0.45f, 1.3f, flow)));
		a = V(1.03f, 1.0f, 0.93f) * (t * (1.0f + 0.30f * edge) * mix(1.0f, 0.30f, cave) * mix(1.0f, 0.42f, w));
		rough = mix(0.95f, 0.72f, w); damp = 0.20f + 0.6f * w;
		break; }
#ifdef OWNED
	case OWN: own_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); break;
#endif
	case MOSS: c.alb = moss_tone(p, edge, cave) * (0.75f + 0.5f * sat(n.y)); c.rough = 0.97f; c.damp = 0.25f; return c;
	case MUD: c.alb = mud_tone(p, edge, cave); c.rough = 0.74f - 0.14f * step01(0.10f, 0.45f, gn(p * 21.0f, 806)); c.damp = 0.42f; return c;      // 别太滑：逆光里一圈泥反成白边，抢脚下的影子
	default: c.alb = V(0.030f, 0.031f, 0.032f); c.rough = 0.05f; c.damp = 1.0f; return c;                                  // 水
	}
	if (q.mat != IRON && q.mat != BRASS) a = mix(a, mud_tone(p, edge, cave), 0.50f * low * step01(-0.2f, 0.3f, gn(p * 13.0f, 226)));      // 溅上来的泥
	c.alb = a; c.rough = rough; c.damp = damp;
	stain(p, n, q, c);
	float m = moss_on(p, n, q.mat);
	a = mix(c.alb, moss_tone(p, edge, cave), m);
	c.alb = V(clampf(a.x, 0.010f, 0.72f), clampf(a.y, 0.010f, 0.72f), clampf(a.z, 0.010f, 0.72f));
	c.rough = clampf(mix(c.rough, 0.97f, m), 0.05f, 1.0f);
	c.damp = sat(c.damp) * mix(1.0f, 0.5f, m);
	return c;
}
