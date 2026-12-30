// 一大堆细线（渔网、一束打满结的绳）：切成一小段一小段，按格子记着，量的时候只看附近的，几千段也不慢。
// 用法：tangle t; t.add(一根 strand); …; t.b.push_back({两头, 粗, 走到哪, 号}); t.index();  然后 build() 里 put(h, t.at(p));
#pragma once
#include "goods.hpp"

struct tangle {
	struct bit { v3 a, b; float r, s; int id; };
	std::vector<bit> b; std::vector<std::vector<int>> in; v3 o{}; float h = 0.05f; int nx = 0, ny = 0, nz = 0;
	void add(const strand& k) { for (size_t i = 0; i + 1 < k.q.size(); i++) b.push_back({k.q[i], k.q[i + 1], k.r, k.s[i], k.id}); }
	void index(float see = 0.030f) {
		o = BOX.lo - V(see, see, see); v3 e = BOX.hi - o + V(see, see, see); nx = (int)(e.x / h) + 1; ny = (int)(e.y / h) + 1; nz = (int)(e.z / h) + 1; in.assign((size_t)nx * ny * nz, {});
		for (int m = 0; m < (int)b.size(); m++) { const bit& t = b[m]; float w = see + t.r; auto lo = [&](float a, float c, float z) { return std::max(0, (int)std::floor((std::fmin(a, c) - w - z) / h)); }; auto hi = [&](float a, float c, float z, int q) { return std::min(q - 1, (int)std::floor((std::fmax(a, c) + w - z) / h)); };
			for (int k = lo(t.a.z, t.b.z, o.z); k <= hi(t.a.z, t.b.z, o.z, nz); k++) for (int j = lo(t.a.y, t.b.y, o.y); j <= hi(t.a.y, t.b.y, o.y, ny); j++) for (int i = lo(t.a.x, t.b.x, o.x); i <= hi(t.a.x, t.b.x, o.x, nx); i++) in[((size_t)k * ny + j) * nx + i].push_back(m); }
	}
	hit at(v3 p, float see = 0.030f) const {
		hit q; q.mat = ROPE; q.d = see; v3 e = (p - o) * (1.0f / h); int i = (int)std::floor(e.x), j = (int)std::floor(e.y), k = (int)std::floor(e.z); if (i < 0 || j < 0 || k < 0 || i >= nx || j >= ny || k >= nz) return q;
		int best = -1; float bt = 0; for (int m : in[((size_t)k * ny + j) * nx + i]) { const bit& t = b[m]; v3 ba = t.b - t.a, pa = p - t.a; float l2 = dot(ba, ba), u = l2 > 1e-12f ? sat(dot(pa, ba) / l2) : 0.0f, d = len(pa - ba * u) - t.r; if (d < q.d) { q.d = d; best = m; bt = u; } }
		if (best < 0) return q;
		const bit& t = b[best]; v3 ba = t.b - t.a, w = p - t.a - ba * bt, dir = norm(ba), x = norm(cross(dir, std::fabs(dir.y) < 0.8f ? V(0, 1, 0) : V(1, 0, 0))), y = cross(dir, x);
		q.id = t.id; q.W = t.r; q.t = t.s + bt * len(ba); q.a = std::atan2(dot(w, y), dot(w, x)); q.tone = 0.92f + 0.10f * rnd1(t.id, 734); q.L = 1; return q;
	}
};
