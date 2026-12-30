// 细绳、叶子、铁丝：比格子还细的东西，走格子出网格会断成一截一截的。这儿让它们单独扫成一根根三棱、四棱的管子（叶子是压扁的），面数正好花在看得见的弯上。
// 用法：在 goods.hpp 后头包这一份；要扫的东西 wisp 一根根放进 THIN（粗的那截照旧走格子）；build() 里细的部分写 if (!NO_THIN) put(…)；
//       sets/ 里这一件写 thick=True。烘贴图照旧按形状函数来，绳股、叶脉都在。
#pragma once
#include "goods.hpp"
#define THIN_PARTS

struct wisp { std::vector<v3> p; std::vector<float> r; int sides = 4; bool cutoff = true; v3 axis = V(0, 0, 0); float flat = 0.0f; };       // 走法、每点多粗、几棱、梢头是断的还是尖的；叶子另给横着的方向和厚薄（flat = 厚的一半）
static std::vector<wisp> THIN;
static bool NO_THIN = false;
// 走直的地方少留点：离原来的线不超过 off
static std::vector<int> few(const std::vector<v3>& p, float off, const std::vector<uint8_t>* must = nullptr) {
	std::vector<uint8_t> on(p.size(), 0); std::vector<std::pair<int, int>> go; if (p.size() < 2) return {};
	on[0] = on.back() = 1; int last = 0; if (must) { for (int i = 1; i < (int)p.size(); i++) if ((*must)[i] || i + 1 == (int)p.size()) { on[i] = 1; go.push_back({last, i}); last = i; } } else go.push_back({0, (int)p.size() - 1});
	while (!go.empty()) { auto [a, b] = go.back(); go.pop_back(); if (b - a < 2) continue; v3 d = p[b] - p[a]; float l2 = std::fmax(dot(d, d), 1e-12f), far = 0; int at = -1; for (int i = a + 1; i < b; i++) { v3 e = p[i] - p[a]; float g = len(e - d * sat(dot(e, d) / l2)); if (g > far) { far = g; at = i; } } if (far > off) { on[at] = 1; go.push_back({a, at}); go.push_back({at, b}); } }
	std::vector<int> k; for (int i = 0; i < (int)p.size(); i++) if (on[i]) k.push_back(i); return k;
}
static wisp thread(const strand& s, float off = 0.0025f, int sides = 4) { wisp w; w.sides = sides; for (int i : few(s.q, off)) { w.p.push_back(s.q[i]); w.r.push_back(s.r); } return w; }

// 给 lib.py 的 sweep()：一行一个点：第几根、哪种（3 = 照着几棱来）、断没断、几棱、位置 3、粗、走了多远、横轴 3
extern "C" int tubes(float* out, int cap) {
	int n = 0;
	for (int t = 0; t < (int)THIN.size(); t++) {
		const wisp& w = THIN[t]; float s = 0; v3 x = w.axis;
		for (size_t i = 0; i < w.p.size(); i++, n++) {
			v3 d = norm(w.p[std::min(i + 1, w.p.size() - 1)] - w.p[i ? i - 1 : 0]); if (i) s += len(w.p[i] - w.p[i - 1]); if (dot(x, x) < 0.5f) x = std::fabs(d.y) < 0.8f ? V(0, 1, 0) : V(1, 0, 0); x = x - d * dot(x, d); if (dot(x, x) < 1e-6f) x = cross(d, V(0.3f, 0.5f, 0.8f)); x = norm(x);
			if (!out || n >= cap) continue;
			float* o = out + n * 12; o[0] = (float)t; o[1] = 3; o[2] = w.cutoff; o[3] = (float)w.sides; o[4] = w.p[i].x; o[5] = w.p[i].y; o[6] = w.p[i].z; o[7] = w.r[i]; o[8] = s; o[9] = x.x; o[10] = x.y; o[11] = x.z;
		}
	}
	return n;
}
extern "C" void around(int n, const float* in, float* out) { for (int i = 0; i < n; i++) { const float* q = in + i * 4; const wisp& w = THIN[(int)q[0]]; out[i] = w.flat > 0 ? mix(w.flat, q[3], sqr(std::cos(q[2]))) : q[3]; } }

// 打了结的绳：结上鼓一圈，别处照直走。at = 结在绳子哪儿（从头量，米），big = 结的半径
static wisp knotted(const strand& s, const std::vector<float>& at, const std::vector<float>& big, float off = 0.0030f, int sides = 5) {
	wisp w; w.sides = sides; std::vector<std::pair<float, float>> k; for (int i : few(s.q, off)) { bool in = false; for (size_t j = 0; j < at.size(); j++) in = in || std::fabs(s.s[i] - at[j]) < big[j] * 1.5f; if (!in) k.push_back({s.s[i], s.r}); }
	for (size_t j = 0; j < at.size(); j++) for (float g : {-1.15f, -0.52f, 0.52f, 1.15f}) k.push_back({at[j] + g * big[j], std::fabs(g) > 1 ? s.r * 1.05f : big[j]});
	std::sort(k.begin(), k.end()); size_t i = 0; for (auto& e : k) { if (e.first < 0 || e.first > s.s.back()) continue; while (i + 2 < s.s.size() && s.s[i + 1] < e.first) i++; w.p.push_back(mix(s.q[i], s.q[i + 1], sat((e.first - s.s[i]) / std::fmax(s.s[i + 1] - s.s[i], 1e-6f)))); w.r.push_back(e.second); }
	return w;
}
// cast() 会把不连着的小块当渣子扔掉，草、细绳头也跟着没了。细的多的件 prepare() 里改叫这一句：粗的照旧去渣子，细的原样留在格子里
static void cast_thin(float slack = 1.6f, bool whole = true, float share = 0.0005f, size_t least = 600) {      // share、least：多小的零碎才算渣子
	WHOLE = whole; field all, raw;
	NO_THIN = false; fill(all, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, slack);
	NO_THIN = true; fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, slack); NO_THIN = false; raw = G; keep_big(G, share, least);
	for (size_t i = 0; i < G.a.size(); i++) if (all.a[i] < raw.a[i] - 1e-5f) G.a[i] = std::fmin(G.a[i], all.a[i]);
}
