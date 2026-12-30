// 木条、树枝：圆的或带棱的，从 a 到 b。放在 goods.hpp 后头包。
#pragma once
// 直的：粗细从 ra 到 rb；rag 是那一头撕得多毛（米）
static hit stick(v3 q, v3 a, v3 b, float ra, float rb, int id, float tone = 1.0f, float rag_a = 0.0f, float rag_b = 0.0f) {
	hit h; h.id = id; h.tone = tone; h.deep = 0.32f;
	v3 ab = b - a, u = norm(ab), e = q - a; float L = len(ab), t = dot(e, u);
	v3 o = e - u * t; float r = len(o), rad = mix(ra, rb, sat(t / L));
	h.L = L * 0.5f; h.W = ra; h.t = t - h.L;
	if (r > rad + 0.06f || t < -0.06f || t > L + 0.06f) { h.d = std::fmax(r - rad, std::fmax(-t, t - L)) - 0.012f; return h; }
	v3 x = norm(cross(u, std::fabs(u.y) < 0.8f ? V(0, 1, 0) : V(1, 0, 0))), y = cross(x, u);
	h.a = dot(o, x); h.b = dot(o, y);
	float s = id * 3.3f, hew = 0.10f * ra * std::cos(5.0f * std::atan2(h.b, h.a) + s) + 0.10f * ra * gn(V(t * 9.0f, s, h.a * 40.0f), 731);        // 斧子削的，不是车出来的圆
	h.d = smax(r - rad + hew, std::fmax(-t - rag_a * (0.5f + gn(V(h.a * 90.0f, s, h.b * 90.0f), 732)), t - L + rag_b * (0.5f + gn(V(h.a * 90.0f, s + 4, h.b * 90.0f), 733))), rag_a + rag_b > 0 ? 0.0012f : 0.005f) * 0.9f;
	return h;
}
// 弯的树枝：过几个点，每个点多粗。节疤鼓出来，剥了皮；end = 两头磨圆多少（0 是锯平的）
struct limb {
	strand k; std::vector<float> r;      // k.q 是走法，r 是每一点多粗
	float big = 0;
};
static limb grow(const std::vector<v3>& p, const std::vector<float>& rad, int id, float tone = 1.0f, int sub = 6) {
	limb m; m.k = lay(p, 0.0f, id, tone, 0.0f, false, sub);
	int n = (int)p.size();
	for (size_t i = 0; i < m.k.q.size(); i++) { float u = i / (float)sub; int j = std::min((int)u, n - 2); m.r.push_back(mix(rad[j], rad[j + 1], sat(u - j))); m.big = std::fmax(m.big, m.r.back()); }
	return m;
}
static hit branch(v3 p, const limb& m, float knots = 1.0f) {
	const strand& k = m.k;
	hit h; h.id = k.id; h.tone = k.tone; h.deep = 0.40f; h.L = k.s.back() * 0.5f; h.W = 0.020f;
	float out = std::sqrt(off_box(p, k.lo, k.hi)) - m.big;
	if (out > 0.05f) { h.d = out; return h; }
	float best = 1e9f, tt = 0; int at = 0;
	for (const auto& b : k.pk) {
		if (std::sqrt(off_box(p, b.lo, b.hi)) - m.big > best) continue;
		for (int i = b.a; i < b.b; i++) {
			v3 ba = k.q[i + 1] - k.q[i], pa = p - k.q[i]; float t = sat(dot(pa, ba) / std::fmax(dot(ba, ba), 1e-12f)), d = len(pa - ba * t) - mix(m.r[i], m.r[i + 1], t);
			if (d < best) { best = d; at = i; tt = t; }
		}
	}
	v3 ba = k.q[at + 1] - k.q[at], e = p - k.q[at] - ba * tt, dir = norm(ba);
	v3 x = norm(cross(dir, std::fabs(dir.y) < 0.8f ? V(0, 1, 0) : V(1, 0, 0))), y = cross(dir, x);
	float t = k.s[at] + tt * (k.s[at + 1] - k.s[at]), r = mix(m.r[at], m.r[at + 1], tt), s = k.id * 3.3f, al = std::atan2(dot(e, y), dot(e, x));
	h.t = t - h.L; h.a = dot(e, x); h.b = dot(e, y);
	h.d = best + 0.09f * r * gn(V(t * 7.0f, s, al * 0.8f), 741) + 0.05f * r * gn(V(t * 23.0f, s, al * 1.6f), 742);
	for (int i = 0; i < 4; i++) {                                     // 掰掉枝杈留下的疙瘩
		if (rnd1(k.id * 5 + i, 743) > 0.62f * knots) continue;
		float ta = (0.12f + 0.76f * rnd1(k.id * 5 + i, 744)) * k.s.back(), aa = 6.2831853f * rnd1(k.id * 5 + i, 745), da = wrapped(al - aa) * r;
		h.d -= 0.42f * r * bell(std::sqrt(sqr(t - ta) + da * da), 0.75f * r + 0.004f);
	}
	h.d *= 0.85f;
	return h;
}
