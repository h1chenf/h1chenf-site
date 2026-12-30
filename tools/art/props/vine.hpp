// 藤的样子，几件藤都用这一份（写在 grow.hpp 前头）：四五缕拧在一起，像拧过的湿麻，不是圆的；隔一截鼓一个节，节偏在一边。
// 皮是一长条一长条的，边上翘着。跟 vine_hang.cpp 里写的是同一套数，那件先做的，没回头改它。
#pragma once
#define KNEE(q, s) (0.13f + 1.9f * (q).r[0] + 0.03f * std::sin((q).seed * 2.1f))                 // 隔多远一个节：粗的隔得远
struct strand; static float knees(const strand& q, float s, float u, float v, float r);
#define FLESH(q, s, x, u, v, r) knees(q, s, u, v, r)
#define FLESH_TOP 1.5f
#include "grow.hpp"
static float node_at(const strand& q, float s, int& i) { float g = KNEE(q, s); i = (int)std::lround(s / g); return s - (i + 0.30f * (rnd1(i, q.seed + 921) - 0.5f)) * g; }      // 离最近的节多远
static float knees(const strand& q, float s, float u, float v, float r) {
	int i; float e = node_at(q, s, i), w = 0.95f * r + 0.007f, a = 2.399f * i + q.seed, side = 0.5f + 0.5f * (u * std::cos(a) + v * std::sin(a)), big = step01(0.009f, 0.024f, r);
	float th = std::atan2(v, u) - (q.twist * s + q.seed * 0.731f), z = q.seed * 1.37f;
	float lob = std::fabs(std::cos(2.5f * th + 0.7f * gn(V(s * 2.1f, z, 0.4f), 923))), fat = 0.65f + 1.3f * gn(V(std::cos(th) * 1.2f, s * 0.9f + z, std::sin(th) * 1.2f), 924);
	return 0.97f + big * 0.24f * fat * (std::sqrt(lob) - 0.74f) + (0.13f + 0.24f * side * side) * std::exp(-sqr(e / w) * (e > 0 ? 1.25f : 0.75f));      // 节底下慢慢鼓起来，过了节收回去
}
// 短须：从节上出来，朝 to 那边扎一两厘米到五六厘米（爬墙的吸根、缠柱子的抓根）
static void holdfast(int t, float f0, float f1, float every, v3 to, float longest, float r, int seed) {
	const strand q = T[t]; dice d(seed); const float L = q.s.back(); int n = 0;
	for (float at = f0 * L + d(0.0f, every); at < f1 * L; at += every * d(0.5f, 1.6f), n++) {
		int i; const float e = node_at(q, at, i); const float s = clampf(at - 0.7f * e, 0.02f, L - 0.02f); float R; v3 k, p = along(q, s / L, &R, &k);      // 往节上靠
		v3 o = norm(cross(k, to)) * (d() < 0.5f ? -1.0f : 1.0f), out = norm(o * d(0.35f, 1.0f) + to * d(0.4f, 1.0f) + k * d(-0.5f, 0.5f)); const float l = longest * d(0.35f, 1.0f);
		strand w; w.seed = seed * 31 + n; w.kind = 2; w.role = 2; w.from = t; w.born = s; w.root = R; w.till = -1; const v3 b = d.ball() * (0.22f * l);
		w.p = {p + out * (0.35f * R), p + out * (R + 0.45f * l) + b, p + norm(out + to * 0.5f) * (R + l)}; w.r = {r * 1.15f, r, r * 0.9f}; finish(w); T.push_back(w);
	}
}
// 绕着一根横着的杆子（顺着 x，正中在 y、z）：从 x0 走到 x1，角度从 a0 到 a1（0 = 前头，90 = 顶上，180 = 背后，270 = 底下），离芯子 R
static void wrap(std::vector<pin>& c, float x0, float x1, float a0, float a1, float R, float r, float y, float z = 0) {
	const int n = std::max(2, (int)std::lround(std::fabs(a1 - a0) / 45.0f));
	for (int i = 0; i <= n; i++) { const float f = i / (float)n, a = mix(a0, a1, f) * 0.01745329f, g = R * (1.0f + 0.05f * std::sin(5.0f * f + r * 90.0f)); c.push_back({mix(x0, x1, f), y + g * std::sin(a), z + g * std::cos(a), r}); }
}
static void add(std::vector<pin>& a, std::initializer_list<pin> b) { a.insert(a.end(), b); }
