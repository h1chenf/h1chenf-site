// 盛水的家什共用的几样：木板箍的桶、转出来的敞口家什（锅、碗、石臼、缸底）、一碗水。放在 case.hpp、posts.hpp 后头包。
#pragma once
// 木板箍的桶：轴顺着自己的 y，底在 0。r0 底半径、r1 口半径、belly 当中鼓出多少；open = 敞口（里头是空的），不然两头都堵着；tall(片号) 每片多出来多高
struct cask { seat at; float r0, r1, belly, H, th; int n, id; bool open; std::vector<float> hoop; std::vector<std::pair<int, float>> tall; };
static float cask_r(const cask& k, float y) { float t = sat(y / k.H); return mix(k.r0, k.r1, t) + k.belly * 4.0f * t * (1.0f - t); }
static void casked(v3 p, hit& h, const cask& k) {
	v3 q = in_(p, k.at); float top = k.H + 0.02f; for (auto& e : k.tall) top = std::fmax(top, k.H + e.second); float R1 = std::fmax(k.r0, k.r1) + k.belly, rho = std::sqrt(q.x * q.x + q.z * q.z), far = std::fmax(rho - R1, std::fmax(-q.y, q.y - top)); if (far > 0.05f) { h.d = std::fmin(h.d, far); return; }
	float th = std::atan2(q.z, q.x), u = (th / 6.2831853f + 1.0f) * k.n, R = cask_r(k, q.y), w = 6.2831853f * R / k.n, best = 9.0f; int at = (int)std::floor(u); hit c; c.d = 9.0f;
	for (int o = -1; o <= 1; o++) {                                          // 挨着的三片都量，高出来的把手、断了的那片边上才干净
		int i = ((at + o) % k.n + k.n) % k.n; float s = (u - (at + o) - 0.5f) * w, tl = k.H + 0.006f * (rnd1(i + k.id, 792) - 0.5f), e = 0; for (auto& g : k.tall) if (g.first == i) { e = g.second; tl = k.H + e; }
		if (e < 0) tl += 0.35f * s + 0.012f * gn(V(s * 90.0f, k.id, rho * 90.0f), 798);
		float wall = std::fabs(rho - R - 0.003f * (rnd1(i + k.id, 793) - 0.5f)) - k.th, d = smax(wall, std::fmax(q.y - tl, -q.y), e < 0 ? 0.0012f : 0.004f); d = smax(d, std::fabs(s) - 0.5f * w + 0.0010f, 0.003f);
		if (e > 0.03f) { float up = q.y - k.H; d = smax(d, std::sqrt(sqr(s) + sqr(std::fmax(q.y - tl + 0.036f, 0.0f))) - mix(0.5f * w, 0.036f, step01(-0.02f, 0.03f, up)), 0.004f); d = smax(d, 0.0150f - std::sqrt(sqr(s) + sqr(q.y - tl + 0.040f)), 0.004f); }
		if (d < best) { best = d; c.id = k.id + i; c.t = q.y - 0.5f * k.H; c.a = s; c.b = rho - R; c.L = 0.5f * k.H; c.W = 0.5f * w; c.deep = 0.5f; }
	}
	c.d = best * 0.85f; put(h, c);
	hit b; b.id = k.id + k.n + 1; b.t = q.x; b.a = q.z; b.b = q.y; b.L = R1; b.W = R1; b.d = smax(std::fabs(q.y - 0.028f) - 0.010f, rho - R, 0.002f); put(h, b); if (!k.open) { b.id++; b.b = q.y - k.H; b.d = smax(std::fabs(q.y - k.H + 0.028f) - 0.010f, rho - R, 0.002f); put(h, b); }
	for (size_t j = 0; j < k.hoop.size(); j++) { float y = k.hoop[j]; put(h, iron(smax(std::fabs(rho - cask_r(k, q.y) - k.th - 0.0028f) - 0.0028f, std::fabs(q.y - y) - 0.0115f, 0.002f), V(th * R, q.y - y, rho), k.id + k.n + 4 + (int)j, 0.05f)); }
}
// 转出来的敞口家什（锅、碗、石臼、缸底）：q 是壁当中那条线，从轴心到口沿（x 离轴多远，y 多高）；th 壁厚一半
struct turned { std::vector<v3> q; float th; };
static turned spin(const std::vector<v3>& p, float th) { turned t; t.th = th; strand s = lay(p, 0.01f, 0, 1.0f, 0.0f, false, 6); t.q = s.q; return t; }
static float turned_at(const turned& k, float rho, float y) { float b = 1e9f; for (size_t i = 1; i < k.q.size(); i++) { float ex = k.q[i].x - k.q[i - 1].x, ey = k.q[i].y - k.q[i - 1].y, wx = rho - k.q[i - 1].x, wy = y - k.q[i - 1].y, t = sat((wx * ex + wy * ey) / std::fmax(ex * ex + ey * ey, 1e-12f)); b = std::fmin(b, sqr(wx - ex * t) + sqr(wy - ey * t)); } return std::sqrt(b) - k.th; }
static float turned_r(const turned& k, float y) { if (y <= k.q[0].y) return -1.0f; for (size_t i = 1; i < k.q.size(); i++) if (k.q[i].y >= y) return mix(k.q[i - 1].x, k.q[i].x, sat((y - k.q[i - 1].y) / std::fmax(k.q[i].y - k.q[i - 1].y, 1e-6f))); return k.q.back().x; }      // 这么高的地方里头多宽
static hit water(v3 p, float inside, float level) { hit w; w.mat = WATER; w.id = 9; w.t = p.x; w.a = p.y; w.b = p.z; w.d = std::fmax(p.y - level, inside); return w; }
// 盛水的家什里头，水面往上那几道水碱：干一回落一道。y 传世界里的高低（家什歪着，水是平的），c、s 是绕到哪儿的余弦、正弦
static float scale_(float y, float level, float c, float s, int seed, float gap = 0.015f, int n = 4) {
	float m = 0; for (int i = 0; i < n; i++) m = std::fmax(m, bell(y - level - 0.005f - gap * (i + 0.35f * rnd1(seed + i, 841)) - 0.0024f * gn(V(c * 3.0f, i + seed, s * 3.0f), 842), 0.0015f + 0.0022f * rnd1(seed + i, 843)) * (0.30f + 0.70f * step01(-0.2f, 0.4f, gn(V(c * 9.0f, y * 40.0f, s * 9.0f + i), 844))));
	return sat(m);
}
