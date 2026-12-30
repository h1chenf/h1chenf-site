// 从当中沤断的大梁：一根一尺见方的大梁横在洼地上，两头各搭着一点东西。雨水顺着梁往当中最低的地方流，年年月月地沤，当中先烂透，撑不住自己，塌了下去。
// 断的地方不是折断的：木头里头胶住丝的那层东西烂没了，剩下一把一把的木丝，还连着两头，软塌塌搭在泥里；丝和丝中间漏下来的是烂成小方块的渣。
// 影子：左头一截短的翘得高，右头一截长的翘得低，当中矮下去，乱蓬蓬一团。两头别一样高一样长，像鸟张着翅膀；断处别长刺，那是压折的（zc_timber_kink）。
// 木丝要宽窄悬殊、一把一把挨着走，顺着重量往下坠，绷着的绷着、松的搭在泥上；一根根一样细、各弯各的，是面条、是须子。
#include "core.hpp"
static const box BOX = {{-1.84f, -0.12f, -0.70f}, {1.96f, 1.04f, 0.78f}};
#include "erode.hpp"

static const float PITH[2] = {0.040f, -0.030f};
static const float RINGW = 0.0180f, RELIEF = 0.0060f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
static const float LEFT = 1.360f, LONG = 3.080f;                                            // 左头 t = 0，断在 LEFT，右头 LONG
static const knot KNOT[] = {{0.46f, 62.0f, 0.036f}, {2.30f, 120.0f, 0.030f}, {2.74f, 20.0f, 0.026f}};
static const split SPLIT[] = {{74.0f, -0.10f, 1.05f, 0.0110f, 0.090f, 1}, {118.0f, 0.10f, 0.90f, 0.0070f, 0.050f, 2}, {82.0f, 1.90f, 3.40f, 0.0120f, 0.100f, 3}, {40.0f, 2.10f, 3.00f, 0.0065f, 0.045f, 4}, {150.0f, 2.40f, 3.40f, 0.0075f, 0.050f, 5}, {8.0f, 0.15f, 0.95f, 0.0060f, 0.040f, 6}};
#define RINGVARY 0.8f
#include "timber.hpp"

static const float HA = 0.168f, HB = 0.182f;
// 两截各自的走法：断处的正中在哪，往哪边去，绕自己歪多少（都往镜头这边歪一点，看得见朝天的那面）
struct arm { v3 at; float yaw, up, roll; };
static const arm AL = {{-0.430f, 0.150f, 0.100f}, 0.150f, -0.470f, 0.36f}, AR = {{ 0.150f, 0.120f, 0.040f}, 0.130f, 0.190f, 0.27f};
static v3 T_[2], A_[2], B_[2];
static void setup() {
	for (int i = 0; i < 2; i++) {
		const arm& k = i ? AR : AL;
		v3 t = V(std::cos(k.up) * std::cos(k.yaw), std::sin(k.up), std::cos(k.up) * std::sin(k.yaw)), s = norm(cross(t, V(0, 1, 0))), n = cross(s, t);      // s 朝镜头，n 朝上
		T_[i] = t; A_[i] = n * std::cos(k.roll) + s * std::sin(k.roll); B_[i] = s * std::cos(k.roll) - n * std::sin(k.roll);
	}
}
static inline v3 spot(int i, float t, float a, float b) { const arm& k = i ? AR : AL; return k.at + T_[i] * (t - LEFT) + A_[i] * a + B_[i] * b; }
static float beam_d(v3 p, int i, tim* at) {
	v3 e = p - (i ? AR : AL).at; float t = dot(e, T_[i]) + LEFT, a = dot(e, A_[i]), b = dot(e, B_[i]);
	*at = {t, a, b};
	float far = std::fmax(std::fmax(std::fabs(a) - HA, std::fabs(b) - HB), i ? std::fmax(t - LONG, LEFT - t) : std::fmax(-t, t - LEFT));
	if (far > 0.14f) return far - 0.04f;
	float in = i ? t - LEFT : LEFT - t;                                                      // 离断处多远
	// 往断处走，外头一层一层烂没了：朝天的那面烂得最多，朝下的那面兜着
	float gone = std::exp(-in / 0.30f), up = HA * (1.0f - 0.80f * gone), dn = HA * (1.0f - 0.25f * gone), w = HB * (1.0f - 0.42f * gone);
	up += 0.030f * gone * gn(V(t * 9.0f, b * 12.0f, i + 0.5f), 11); w += 0.022f * gone * gn(V(t * 8.0f, a * 11.0f, i + 3.5f), 12);
	float ha = a > 0 ? up : dn; ha *= 1.0f + 0.045f * gn(V(t * 1.9f, b * 5.0f, a > 0 ? 0.5f : 4.5f), 13); w *= 1.0f + 0.040f * gn(V(t * 1.8f, a * 5.0f, b > 0 ? 0.5f : 4.5f), 14);
	float d = smax(std::fabs(a) - ha, std::fabs(b) - w, 0.012f);
	d = smax(d, 0.70f * std::fabs(a) + 0.72f * std::fabs(b) - 0.70f * ha - 0.72f * w + 0.026f + 0.022f * gn(V(t * 2.6f, a > 0 ? 1.5f : 5.5f, b > 0 ? 2.5f : 7.5f), 15), 0.010f);
	d += 0.0070f * chips(V(t * 0.45f, a, b), 0.110f, 5) + 0.0095f * gullies({t, a, b});
	// 快断的地方，丝和丝已经分开了：顺着纹一道一道的深沟
	if (gone > 0.12f) { cell c = worley(V(a * 26.0f, t * 1.6f, b * 26.0f), 16); d += 0.030f * sat((gone - 0.12f) * 1.6f) * step01(0.30f, 0.55f, c.f1); }
	d = cracks(d, {t, a, b});
	if (i) d = smax(d, t - LONG + 0.05f * a - 0.04f * b + 0.20f * sqr(std::sqrt(a * a + b * b)) + 0.010f * gn(V(a * 13.0f, b * 13.0f, 0.5f), 17) + 0.006f * std::fabs(gn(V(a * 44.0f, b * 44.0f, 0.5f), 18)), 0.006f);
	else {                                                                                   // 左头：早先就烂掉一个角，斜着没了
		float o = -t + 0.30f * sat(a * 3.4f + 0.10f) * sat(0.9f - b * 2.0f) + 0.025f * gn(V(a * 11.0f, b * 11.0f, 0.5f), 17) + 0.05f * facets(V(a, b, t), 0.10f, 19);
		d = smax(d, o * 0.8f, 0.006f);
	}
	// 断头：长短不齐，一条一条往外伸
	return smax(d, (-in + 0.02f - spikes(a, b * 1.3f, 0.050f, 0.26f, 21 + i) - 0.4f * spikes(a, b * 1.3f, 0.020f, 0.14f, 31 + i)) * 0.34f, 0.004f);
}
// 木丝：一条一条的扁片，宽的一掌，窄的一指。从左截的断头出来，顺着自己的分量往下坠，搭过泥，接进右截；有的早断了，半道垂下去趴在泥上
static const int NS = 84, SEG = 12, TIED = 50;                                        // 头 50 条连着梁，后头的是掉在泥上的一堆
struct strand { v3 c[SEG + 1], w[SEG + 1], n[SEG + 1], mid; float half, h, far, t0, len, a, b; bool l, r; };
static std::vector<strand> ST;
static float mud_y(v3 p);
static inline float mud_d(v3 p) { return (p.y - mud_y(p)) * 0.76f; }
static float strand_d(v3 p, const strand& s, int id, float best, tim* at);
static void weave() {
	ST.clear();
	for (int i = 0; i < NS; i++) {
		auto k = [&](int j) { return rnd1(j, i * 37 + 9103); };
		strand s; float g = k(1) * 6.2832f, r = std::sqrt(k(2));
		s.a = -0.040f + 0.105f * r * std::sin(g); s.b = 0.135f * r * std::cos(g);                 // 从断面的哪儿出来的
		bool wide = i < 13; s.half = wide ? mix(0.030f, 0.055f, k(3)) : i < 34 ? mix(0.015f, 0.026f, k(3)) : mix(0.0085f, 0.012f, k(3)); s.h = wide ? mix(0.010f, 0.016f, k(4)) : mix(0.0070f, 0.0105f, k(4));
		float kind = k(5); s.l = kind < 0.80f; s.r = kind < 0.52f || kind >= 0.80f;                  // 一半两头连着，剩下的断了，一头挂着
		float la = LEFT - mix(0.06f, 0.34f, k(6)), rb = LEFT + mix(0.06f, 0.34f, k(7));
		v3 P0 = spot(0, la, s.a, s.b), P3 = spot(1, rb, s.a * 0.9f + 0.02f * (k(8) - 0.5f), s.b + 0.04f * (k(9) - 0.5f)), D0 = T_[0], D3 = T_[1] * -1.0f;
		float slack = 0.03f + 0.17f * k(10) * k(10);
		if (!s.r) { float x = mix(0.02f, 0.30f, k(11)) - 0.33f; P3 = V(x + 0.18f, 0, 0.14f + s.b * 1.5f + 0.34f * (k(12) - 0.35f)); P3.y = mud_y(P3) + s.h; D3 = norm(V(-0.9f, 0.10f, -0.4f * (k(12) - 0.35f))); }
		if (!s.l) { float x = mix(-0.40f, -0.02f, k(11)); P0 = V(x, 0, 0.10f + s.b * 1.5f + 0.34f * (k(12) - 0.35f)); P0.y = mud_y(P0) + s.h; D0 = norm(V(0.9f, 0.10f, 0.4f * (k(12) - 0.35f))); }
		float reach = len(P3 - P0); v3 P1 = P0 + D0 * (0.42f * reach), P2 = P3 + D3 * (0.42f * reach);
		v3 side = B_[0] * std::cos(g) - A_[0] * std::sin(g); float turn = 1.6f * (k(13) - 0.5f);
		for (int j = 0; j <= SEG; j++) {
			float u = (float)j / SEG, v = 1 - u; v3 c = P0 * (v * v * v) + P1 * (3 * v * v * u) + P2 * (3 * v * u * u) + P3 * (u * u * u);
			c.y -= slack * 4.0f * u * v; c = c + V(gn(V(u * 3.0f, i + 0.5f, 0.5f), 41), 0.5f * gn(V(u * 3.0f, i + 0.5f, 3.5f), 42), gn(V(u * 3.0f, i + 0.5f, 6.5f), 43)) * (0.045f * std::sin(3.14159f * u));
			float low = mud_y(c) + s.h * 0.4f + 0.055f * k(14) * std::sin(3.14159f * u); if (c.y < low) c.y = low;                // 搭在泥上，不穿进去
			s.c[j] = c;
		}
		if (i >= TIED) {                                                                       // 散的：短的、厚的，横七竖八，大多还顺着梁的方向
			s.l = s.r = false; float big = k(16) * k(16); s.half = mix(0.014f, 0.046f, big); s.h = mix(0.008f, 0.019f, big); float L = mix(0.14f, 0.24f, k(17)) + 0.22f * big, ya = 0.15f + 1.3f * (k(18) - 0.5f) * (0.4f + k(19)), pi = (i % 6 == 0 ? 1.3f : 0.34f) * (k(20) - 0.5f);
			v3 dir = V(std::cos(pi) * std::cos(ya), std::sin(pi), std::cos(pi) * std::sin(ya)), at = V(-0.140f + 0.46f * (k(21) + k(22) - 1.0f), 0, 0.120f + 0.34f * (k(23) + k(24) - 0.80f)); at.y = mud_y(at) + 0.020f + 0.120f * k(25) * std::exp(-sqr((at.x + 0.14f) / 0.26f) - sqr((at.z - 0.10f) / 0.22f));
			side = norm(cross(dir, V(0, 1, 0)) + V(0, 0.5f * (k(26) - 0.5f), 0)); turn = 0.6f * (k(13) - 0.5f);
			for (int j = 0; j <= SEG; j++) { float u = (float)j / SEG - 0.5f; v3 c = at + dir * (L * u) - V(0, 0.05f * L * 4.0f * u * u, 0); float low = mud_y(c) + 0.3f * s.h; if (c.y < low) c.y = low; s.c[j] = c; }
			for (int go = 0; go < 60; go++) {                                                     // 落到碰着东西为止，别悬在半空
				float m = 9; tim q; for (int j = 0; j <= SEG; j++) { v3 c = s.c[j]; m = std::min({m, mud_d(c), beam_d(c, 0, &q), beam_d(c, 1, &q)}); for (int o = 0; o < (int)ST.size(); o++) if (len(c - ST[o].mid) - ST[o].far < m) m = std::fmin(m, strand_d(c, ST[o], o, m, &q)); }
				m -= 0.8f * s.h; if (m < 0.002f) break; for (int j = 0; j <= SEG; j++) s.c[j].y -= 0.8f * m;
			}
		}
		s.len = 0; s.mid = V(0, 0, 0);
		for (int j = 0; j <= SEG; j++) {
			v3 t = norm(s.c[std::min(j + 1, SEG)] - s.c[std::max(j - 1, 0)]); float u = (float)j / SEG, f = turn * (u - 0.3f);
			v3 w = norm(side - t * dot(side, t)), n = cross(t, w); s.w[j] = w * std::cos(f) + n * std::sin(f); s.n[j] = cross(t, s.w[j]);
			if (j) s.len += len(s.c[j] - s.c[j - 1]);
			s.mid = s.mid + s.c[j] * (1.0f / (SEG + 1));
		}
		s.far = 0; for (int j = 0; j <= SEG; j++) s.far = std::fmax(s.far, len(s.c[j] - s.mid)); s.far += s.half + s.h; s.t0 = la;
		ST.push_back(s);
	}
}
static float strand_d(v3 p, const strand& s, int id, float best, tim* at) {
	float d = 9;
	for (int j = 0; j < SEG; j++) {
		v3 a = s.c[j], ab = s.c[j + 1] - a, e = p - a; float L = dot(ab, ab), u = dot(e, ab) / L, uc = sat(u); v3 q = e - ab * uc;
		float r = len(q); if (r - s.half - s.h > std::fmin(best, d)) continue;
		v3 w = s.w[j] * (1 - uc) + s.w[j + 1] * uc, n = s.n[j] * (1 - uc) + s.n[j + 1] * uc;
		float t = s.len * (j + uc) / SEG, f = (j + uc) / SEG, x = dot(q, w), y = dot(q, n);
		float half = s.half * (1.0f + 0.30f * gn(V(t * 7.0f, id + 0.5f, 0.5f), 44)), h = s.h * (1.0f + 0.25f * gn(V(t * 9.0f, id + 0.5f, 4.5f), 45));
		float tip = std::fmin(s.l ? 1.0f : f / 0.35f, s.r ? 1.0f : (1 - f) / 0.35f); half *= std::fmin(1.0f, (id >= TIED ? 0.62f : 0.30f) + 0.70f * std::fmax(tip, 0.0f));      // 断了的那头越来越窄
		x += 0.25f * half * gn(V(t * 5.0f, id + 7.5f, 0.5f), 46);
		y += 0.30f * h * gn(V(t * 6.0f, x * 60.0f, id + 2.5f), 49);
		float k = smax(std::fabs(x) - half, std::fabs(y) - h, 0.0018f);
		if (s.half > 0.028f) k = smax(k, 0.0045f - std::fabs(x - 0.30f * half * std::sin(id * 2.1f) - 0.004f * gn(V(t * 11.0f, id + 1.5f, 0.5f), 47)), 0.002f) ;          // 宽的那几条自己也劈着
		if (uc <= 0 || uc >= 1) k = std::fmax(k, std::fabs(dot(q, ab)) / std::sqrt(L));
		if (!s.l || !s.r) {                                                                  // 断头是撕开的：一条长一条短
			int bin = (int)std::floor((x / half + 1.2f) * (s.half > 0.024f ? 2.6f : 1.3f)); float a1 = 0.075f * rnd(mixh(bin * 31 + id * 977 + 5)), a2 = 0.075f * rnd(mixh(bin * 37 + id * 991 + 9)), g = 0.012f * gn(V(x * 130.0f, y * 130.0f, id + 0.5f), 50);
			if (!s.l) k = smax(k, (a1 + g - t) * 0.45f, 0.0015f);
			if (!s.r) k = smax(k, (t - s.len + a2 + g) * 0.45f, 0.0015f);
		}
		if (k < d) { d = k; *at = {s.t0 + t, s.a + y, s.b + x}; }
	}
	return d;
}
// 漏下来的渣：烂成小方块的木头，趴在断处底下
struct crumb { v3 at, r; float y, p, o; };
static std::vector<crumb> CR;
static float crumbs(v3 p, int* who) {
	float d = 9; if (p.y > 0.30f) return p.y - 0.20f;
	for (int i = 0; i < (int)CR.size(); i++) {
		const crumb& c = CR[i]; float far = len(p - c.at) - 1.8f * c.r.x; if (far > std::fmin(d, 0.06f)) { d = std::fmin(d, far + 0.02f); continue; }
		v3 g = into(p - c.at, c.y, c.p, c.o); float k = brick(g, c.r, 0.003f) + 0.20f * c.r.y * facets(g + V(i * 1.3f, 0, 0), c.r.x, 48);
		if (k < d) { d = k; *who = i; }
	}
	return d;
}
// 垫着的石头：左头底下一块，矮矮的，一角扎在泥里
static const v3 REST = {-1.080f, 0.130f, -0.030f};
static const plane P[] = {side(0.36f, 1.0f, 0.10f, 0.215f), side(-0.52f, 0.80f, 0.24f, 0.300f), side(1.0f, 0.55f, 0.20f, 0.330f), side(-1.0f, 0.34f, -0.10f, 0.400f), side(0.16f, 0.46f, 1.0f, 0.300f), side(0.0f, 0.20f, -1.0f, 0.340f), side(0.74f, 0.34f, 0.60f, 0.330f), side(-0.62f, 0.30f, 0.74f, 0.400f), side(0.0f, -1.0f, 0.0f, 0.260f)};
static float rocks(v3 p) {
	v3 q = into(p - REST, 0.30f, 0.0f, 0.10f); if (len(q) > 0.80f) return len(q) - 0.55f;
	v3 w = q + V(gn(q * 3.0f, 51), gn(q * 3.0f, 52), gn(q * 3.0f, 53)) * 0.024f;
	return hull(w, P, 9, 0.012f) + 0.022f * facets(q, 0.24f, 54) + 0.0060f * facets(q, 0.09f, 55) - 0.010f * strata(q.y + 0.25f * q.x + 1.0f, q, 0.085f, 56, 0.5f);
}
struct place { v3 p; tim q; int k; float d; };                                              // k：0 左截，1 右截，2 木丝，3 渣
static const place& where(v3 p) {
	static thread_local place o{{1e9f, 0, 0}, {0, 0, 0}, 0, 0};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	o.p = p; o.d = 9; tim q;
	for (int i = 0; i < 2; i++) { float d = beam_d(p, i, &q); if (d < o.d) { o.d = d; o.k = i; o.q = q; } }
	for (int i = 0; i < (int)ST.size(); i++) { const strand& s = ST[i]; if (len(p - s.mid) - s.far > o.d) continue; float d = strand_d(p, s, i, o.d, &q); if (d < o.d) { o.d = d; o.k = 2; o.q = q; } }
	int c = 0; float d = crumbs(p, &c); if (d < o.d) { o.d = d; o.k = 3; if (c < (int)CR.size()) { v3 g = into(p - CR[c].at, CR[c].y, CR[c].p, CR[c].o); o.q = {LEFT + g.x, 0.06f + g.y, 0.05f * (c % 5) + g.z}; } }
	return o;
}
static tim frame(v3 p) { return where(p).q; }
// 泥：断处底下拱着一片，丝就搭在上头；右截的外头压着一道土坎；石头脚下一圈
static float mud_y(v3 p) {
	auto hill = [&](float x, float z, float rx, float rz) { float a = (p.x - x) / rx, b = (p.z - z) / rz; return std::exp(-a * a - b * b); };
	float y = 0.075f * hill(-0.120f, 0.100f, 0.460f, 0.340f) + 0.225f * hill(1.000f, -0.060f, 0.280f, 0.360f) + 0.080f * hill(-1.080f, -0.020f, 0.340f, 0.420f) + 0.045f * hill(0.520f, 0.120f, 0.340f, 0.260f);
	y *= 1.0f + 0.45f * gn(p * V(2.8f, 0, 2.8f), 191);
	float r = std::sqrt(sqr((p.x - 0.06f) / 1.56f) + sqr((p.z - 0.04f) / 0.62f)) + 0.11f * gn(p * V(2.4f, 0, 2.4f), 192);
	y += 0.012f * gn(p * V(7.0f, 0, 7.0f), 193) + 0.005f * gn(p * V(20.0f, 0, 20.0f), 194) - 0.012f - 0.10f * step01(0.72f, 1.02f, r);
	return y > 0.006f ? y : 0.006f + 4.0f * (y - 0.006f);
}
static float ground_d(v3 p) { return smin(rocks(p), mud_d(p), 0.014f); }
static float base(v3 p) { return std::fmin(where(p).d, ground_d(p)); }
static bool is_wood(v3 p) { return where(p).d < ground_d(p); }
static bool is_mud(v3 p) { return p.y < 0.36f && mud_d(p) < rocks(p); }
extern "C" void ready() {
	setup(); weave(); CR.clear();
	for (int i = 0; i < 18; i++) {
		auto k = [&](int j) { return rnd1(j, i * 53 + 7001); }; float big = i < 5 ? mix(0.024f, 0.036f, k(1)) : mix(0.012f, 0.019f, k(1));
		v3 at = V(-0.13f + 0.46f * (k(2) - 0.5f), 0, 0.24f + 0.40f * (k(3) - 0.35f)); at.y = mud_y(at) + 0.35f * big;
		CR.push_back({at, V(big, big * mix(0.55f, 0.80f, k(4)), big * mix(0.70f, 1.0f, k(5))), 6.28f * k(6), 0.7f * (k(7) - 0.5f), 0.7f * (k(8) - 0.5f)});
	}
}
static float damp_at(v3 p, const tim& q) {
	const place& o = where(p); if (o.k == 3) return 0.80f; if (o.k == 2) return 0.45f;
	float in = std::fabs(q.t - LEFT), low = step01(0.20f, 0.02f, p.y - std::fmax(mud_y(p), 0.0f) + 0.05f * gn(p * 5.0f, 81));
	return std::fmax(0.70f * low, 0.90f * step01(0.62f, 0.16f, in + 0.10f * gn(V(q.a * 9.0f, q.t * 3.0f, q.b * 9.0f), 82)));
}
static float raw(v3 p, const tim& q) { const place& o = where(p); return o.k == 2 ? 0.62f : o.k == 3 ? 0.2f : 0.45f * step01(0.16f, 0.02f, std::fabs(q.t - LEFT)); }
static v3 along(v3 p) { return T_[where(p).k == 1 ? 1 : 0]; }
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0038f, base, 2.5f);
	knock(G, 240, 0.007f, 0.026f, 12, [](v3 p, v3 n) { const place& o = where(p); return is_wood(p) && o.k < 2 && std::fabs(o.q.t - LEFT) > 0.30f ? step01(-0.06f, 0.05f, p.y) * (n.y > -0.4f ? 1.0f : 0.4f) : 0.0f; }, false, 1.0f, along);
	knock(G, 90, 0.010f, 0.045f, 13, [](v3 p, v3 n) { return !is_wood(p) && rocks(p) < 0.012f && p.y > 0.0f && n.y > -0.6f ? 1.0f : 0.0f; });
	soften(G, 1, 0.30f, [](v3) { return 1.0f; });
	keep_big(G, 0.004f);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { v3 q = into(p - REST, 0.30f, 0.0f, 0.10f); return 1.0f + q.y + 0.25f * q.x; }
static float fresh(v3) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.86f, 0.10f, 0.50f)), -0.850f, 0.050f, 0.45f, 141}};
static const seam SEAM[] = {{9.0f, 0.012f, 0.013f, 171}};
static const float LOW = 0.100f;
#define FOOT(p) ((p).y - mud_y(p))
static const inkline INK[] = {{1, -1.120f, 0.030f, 0.320f, 0.100f, 1}};
static float crown(v3 p) { return 0.4f; }
static float sore(v3 p) { return 0.40f; }
static const float FILM = 0.6f;
static const float PITS = 0.60f;
#define DENT 0.25f
#define WETROUGH 0.55f
#define MUD_WET 0.22f
#define MUD_SLICK 0.66f
#define OWN_SKIN
#include "limestone.hpp"
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return is_wood(p) ? wood_skin(p, d) : is_mud(p) ? mud_skin(p, d) : rock_skin(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return is_wood(p) ? wood_paint(p, n, flow, cave, edge) : is_mud(p) ? mud_paint(p, n, flow, cave, edge) : rock_paint(p, n, flow, ao, cave, edge); }
#include "kernels.hpp"
