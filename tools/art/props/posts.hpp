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
// 桩子朝右那一侧拿斧子削平过一面。逆光从右后头来，圆木头只有细细一线接得住光，削平了才有一条看得见的亮棱。
// 走到 from..to 这一段才有；keep 剩下几成粗；way 木头往上走是 1，往下走是 -1。一斧一斧的，斧痕的小台阶朝上
static void hewn(hit& h, const spine& S, float from, float to, float keep, int id, float way = 1.0f) {
	float s = h.t + h.L, r = S.r(s), on = step01(from, from + 0.16f, s) * step01(to, to - 0.16f, s); if (h.d > 0.05f || on < 0.01f) return;
	float a = 0.20f + 0.16f * gn(V(s * 1.1f, id * 3.1f, 0.5f), 881), e = -h.b * std::cos(a) - way * h.a * std::sin(a), u = s * way / 0.115f + 0.55f * gn(V(s * 5.0f, id * 1.7f, 2.5f), 882), f = u - std::floor(u);
	float cut = e - r * mix(1.12f, keep, on) - 0.0042f * f + 0.0022f * gn(V(s * 14.0f, (h.a + h.b) * 22.0f, id * 2.3f), 883); h.d = smax(h.d, cut * 0.85f, 0.0030f);
}
