// 晒坪上的木桩共用的几样：压脚的石头、绕在桩上的绳圈、撕断的茬口。放在 goods.hpp、rods.hpp 后头包。
#pragma once
struct rock_ { v3 c, r; float yaw, roll; int id; };
static hit stone(v3 p, const rock_& k) {
	hit h; h.mat = STONE; h.id = k.id; h.tone = 0.80f; v3 q = into(p - k.c, k.yaw, 0.06f * (k.id % 3 - 1), k.roll); float R = std::fmax(k.r.x, std::fmax(k.r.y, k.r.z)), far = len(q) - R * 1.5f; h.t = q.x; h.a = q.y; h.b = q.z;
	if (far > 0.05f) { h.d = far; return h; }
	v3 g = V(q.x / k.r.x, q.y / k.r.y, q.z / k.r.z); float d = -9.0f, m = std::fmin(k.r.x, std::fmin(k.r.y, k.r.z));
	for (int i = 0; i < 13; i++) { float a = 6.2831853f * rnd1(k.id * 31 + i, 871), y = 1.9f * rnd1(k.id * 31 + i, 872) - 0.95f, c = std::sqrt(1.0f - y * y); d = smax(d, g.x * c * std::cos(a) + g.y * y + g.z * c * std::sin(a) - (0.74f + 0.20f * rnd1(k.id * 31 + i, 873)), 0.045f); }
	h.d = d * m * 0.80f + 0.0050f * gn(p * 11.0f + V(k.id, 0, 0), 874); return h;
}
template <int N> static void footing(v3 p, hit& h, const rock_ (&P)[N], float high, float wide, int id) {      // 一圈压脚的石头，缝里积着泥
	float o = 9; for (const rock_& k : P) { put(h, stone(p, k)); o = std::fmin(o, std::sqrt(sqr((p.x - k.c.x) / k.r.x) + sqr((p.z - k.c.z) / k.r.z)) * std::fmin(k.r.x, k.r.z) - std::fmin(k.r.x, k.r.z)); }
	if (o < 0.10f) put(h, silt(p, std::fmax(o, -0.03f), high, wide, id));
}
struct spine { const limb* m; v3 at(float s) const { const strand& k = m->k; for (size_t i = 1; i < k.q.size(); i++) if (k.s[i] >= s) return mix(k.q[i - 1], k.q[i], sat((s - k.s[i - 1]) / std::fmax(k.s[i] - k.s[i - 1], 1e-6f))); return k.q.back(); } float r(float s) const { const strand& k = m->k; for (size_t i = 1; i < k.q.size(); i++) if (k.s[i] >= s) return mix(m->r[i - 1], m->r[i], sat((s - k.s[i - 1]) / std::fmax(k.s[i] - k.s[i - 1], 1e-6f))); return m->r.back(); } };
// 绕几圈：从走到 s 的地方起，每圈往上爬 pitch；from 第一圈从哪个方向进来（弧度），tail 收口以后往下耷拉的几个点（相对收口）
static strand coil(const spine& k, float s, float turns, float R, int id, float from, float pitch, float tone, std::vector<v3> tail = {}, float fray = 0.8f, float slack = 0.0f) {
	std::vector<v3> q; v3 u = norm(k.at(s + 0.05f) - k.at(s - 0.05f)), x = norm(cross(u, V(0, 0, 1))), z = cross(x, u); int n = (int)(turns * 12); if (x.x < 0) x = -x; if (z.z < 0) z = -z;
	for (int i = 0; i <= n; i++) { float a = i * 0.5235988f + from, e = i / 12.0f, w = s + (e - 0.5f * turns) * pitch + 0.004f * std::sin(a * 1.3f + id), r = k.r(w) + R * 0.86f + 0.0022f * std::sin(a * 2.0f + id) + slack * (0.5f - 0.5f * std::cos(a - from)); q.push_back(k.at(w) + x * (r * std::cos(a)) + z * (r * std::sin(a)) - u * (slack * 1.6f * (0.5f - 0.5f * std::cos(a - from)))); }
	v3 e = q.back(); for (v3 t : tail) q.push_back(e + t); return lay(q, R, id, tone, fray, false, 3);
}
