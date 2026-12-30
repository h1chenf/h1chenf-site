// 断梁：两米三长，中间斜着劈开、往上拱了四度多，有人用浅灰的粗麻绳绑了七道，打了结，剩两截绳头拖着。
// 左头是榫，右头烂成一丛茬；上沿有个架椽子的缺口。躺在地上，两头着地。
#include "core.hpp"
static const box BOX = {{-1.24f, -0.03f, -0.24f}, {1.24f, 0.36f, 0.34f}};
#include "erode.hpp"

static const float PITH[2] = {-0.045f, 0.030f};
static const float RINGW = 0.021f, RELIEF = 0.0060f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
static const knot KNOT[] = {{-0.72f, 70.0f, 0.020f}, {0.38f, 112.0f, 0.024f}, {0.92f, 60.0f, 0.017f}, {0.08f, 95.0f, 0.015f}};
static const split SPLIT[] = {
	{ 84.0f, -0.98f, -0.10f, 0.0090f, 0.070f, 1},
	{ 98.0f,  0.10f,  1.20f, 0.0100f, 0.075f, 2},
	{ 20.0f,  0.30f,  1.25f, 0.0080f, 0.060f, 3},
	{-10.0f, -0.90f, -0.30f, 0.0070f, 0.060f, 4},
	{200.0f, -0.60f,  0.90f, 0.0080f, 0.060f, 5},
};
#include "timber.hpp"

static const float MID = -0.20f, UP = 0.146f;                                       // 断口在哪儿、那里的芯子多高
static tim half_of(v3 p, bool left) {                                               // 左半截、右半截各自的位置
	float r = left ? 0.047f : -0.034f, x = p.x - MID, y = p.y - UP + (left ? 0.0f : 0.010f), z = p.z + (left ? 0.018f : -0.014f) * x;
	return {x * std::cos(r) + y * std::sin(r) + MID, -x * std::sin(r) + y * std::cos(r), z + 0.006f * std::sin(p.x * 2.2f)};
}
static float cut(const tim& q) {                                                    // 斜劈开的那道面，正的归右半
	float jag = spikes(q.a, q.b, 0.034f, 0.13f, 7) + 0.05f;
	return q.t - (MID + 2.3f * q.a + 0.4f * q.b + jag);
}
static float stick(const tim& q) {
	float w = 0.100f + 0.0035f * gn(V(q.t * 4.5f, q.a * 3.0f, q.b * 3.0f), 1), th = std::atan2(q.b, q.a);
	float rot = step01(0.72f, 1.30f, q.t);
	w *= 1.0f - 0.20f * rot * (0.8f + 0.8f * gn(V(std::cos(th) * 2.5f, q.t * 2.0f, std::sin(th) * 2.5f), 3));
	float d = smax(std::fabs(q.a) - w, std::fabs(q.b) - w * 0.80f, 0.026f);
	d = smax(d, std::sqrt(q.a * q.a + sqr(q.b * 1.22f)) - w * 1.30f, 0.012f);
	d += 0.0042f * chips(V(q.t * 0.55f, q.a, q.b), 0.090f, 5);
	// 左头的榫：两肩砍平，中间留一条舌头，舌头上一个钉眼
	float tongue = std::fmax(std::fabs(q.a + 0.006f) - 0.058f, std::fabs(q.b) - 0.026f);
	d = smax(d, std::fmin(-(q.t + 0.985f), std::fmax(tongue, -(q.t + 1.170f + 0.012f * gn(V(0, q.a * 30.0f, q.b * 30.0f), 21)))), 0.005f);
	d = smax(d, 0.011f - std::sqrt(sqr(q.t + 1.085f) + sqr(q.a + 0.004f)), 0.002f);
	// 上沿架椽子的缺口
	d = smax(d, -std::fmax(std::fabs(q.t - 0.56f - 0.10f * q.b) - 0.058f, 0.052f - q.a), 0.005f);
	d += 0.0095f * gullies({q.t + 5.0f, q.a, q.b});
	// 右头烂断的茬
	d = smax(d, (q.t - 1.20f - spikes(q.a, q.b, 0.034f, 0.20f, 9) + 0.9f * q.a) * 0.30f, 0.003f);
	return cracks(d, q);
}

// ---------------- 麻绳 ----------------
static const float RR = 0.0118f;                                                    // 绳子半径
static const int TURNS = 7;
static float wrap(v3 p, float* around, float* along) {                              // 绕在梁上的那几道
	float y = p.y - UP, z = p.z, ha = 0.101f, hb = 0.081f, rc = 0.030f;
	float qa = std::fabs(y) - ha + rc, qb = std::fabs(z) - hb + rc;
	float h = std::hypot(std::fmax(qa, 0.0f), std::fmax(qb, 0.0f)) + std::fmin(std::fmax(qa, qb), 0.0f) - rc;
	float th = std::atan2(z, y) / 6.2831853f + 0.5f, best = 9.0f;                      // 0 到 1，从背面底下绕一圈
	for (int i = -1; i <= TURNS; i++) {
		float n = i + th;
		if (n < 0.15f || n > TURNS + 0.10f) continue;
		float x = MID - 0.092f + 0.0232f * n + 0.0035f * gn(V(n * 2.3f, 0.5f, 0.5f), 31) + 0.0060f * std::sin(th * 6.2831853f + 0.6f);
		float lay = RR - 0.0015f + 0.0045f * step01(0.35f, 0.6f, gn(V(n * 1.3f, 4.5f, 0.5f), 32));
		float u = h - lay, v = p.x - x, d = std::sqrt(u * u + v * v);
		if (d < best) { best = d; if (around) *around = std::atan2(v, u); if (along) *along = n * 0.62f; }
	}
	return best - RR;
}
static const v3 TIE[] = {                                                           // 结：压过来、穿回去，两截绳头
	{-0.265f, 0.236f, 0.072f}, {-0.215f, 0.262f, 0.098f}, {-0.165f, 0.250f, 0.116f}, {-0.140f, 0.216f, 0.112f}, {-0.170f, 0.196f, 0.120f}, {-0.212f, 0.214f, 0.126f}, {-0.222f, 0.246f, 0.112f},
	{-0.180f, 0.262f, 0.104f}, {-0.110f, 0.246f, 0.104f}, {-0.062f, 0.190f, 0.106f}, {-0.040f, 0.120f, 0.108f}, {-0.030f, 0.052f, 0.118f}, {0.004f, 0.014f, 0.160f}, {0.066f, 0.010f, 0.196f}, {0.120f, 0.011f, 0.190f}};
static const v3 TAIL[] = {{-0.265f, 0.236f, 0.072f}, {-0.232f, 0.216f, 0.112f}, {-0.226f, 0.168f, 0.118f}, {-0.246f, 0.122f, 0.114f}, {-0.262f, 0.090f, 0.112f}};
static float line(v3 p, const v3* a, int n, float* around, float* along) {
	float best = 9.0f, s = 0;
	for (int i = 0; i + 1 < n; i++) {
		v3 ba = a[i + 1] - a[i], pa = p - a[i];
		float l = len(ba), t = sat(dot(pa, ba) / (l * l));
		v3 e = pa - ba * t;
		float fray = i + 2 == n ? 1.0f + 0.35f * step01(0.4f, 1.0f, t) : 1.0f, d = len(e) / fray;
		if (d < best) {
			best = d;
			v3 k = ba * (1.0f / l), x = norm(cross(k, std::fabs(k.y) < 0.8f ? V(0, 1, 0) : V(1, 0, 0))), y = cross(k, x);
			if (around) *around = std::atan2(dot(e, y), dot(e, x));
			if (along) *along = s + t * l;
		}
		s += l;
	}
	return best - RR;
}
static float rope(v3 p, float* around, float* along) {
	if (p.x < -0.42f || p.x > 0.22f) return 0.05f;
	float a0 = 0, s0 = 0, a1 = 0, s1 = 0, a2 = 0, s2 = 0, d0 = wrap(p, &a0, &s0), d1 = line(p, TIE, 15, &a1, &s1), d2 = line(p, TAIL, 5, &a2, &s2);
	if (d2 < d1) { d1 = d2; a1 = a2; s1 = s2; }
	if (around) *around = d0 < d1 ? a0 : a1;
	if (along) *along = d0 < d1 ? s0 : s1;
	return smin(d0, d1, 0.003f);
}
// 三股拧成的：股和股之间是沟，每一股里还有一丝一丝的纤维
static float lay_of(float around, float along) { float f = around * 1.5f + along * 3.14159265f / 0.020f; return std::pow(std::fabs(std::cos(f)), 0.55f); }

static float wood(v3 p, bool* left) {
	tim l = half_of(p, true), r = half_of(p, false);
	float a = 9.0f, b = 9.0f;
	if (p.x < 0.35f) a = smax(stick(l), (cut(l) + 0.007f) * 0.26f, 0.003f);
	if (p.x > -0.75f) b = smax(stick(r), -(cut(r) - 0.007f) * 0.26f, 0.003f);
	if (left) *left = a < b;
	return std::fmin(a, b);
}
static tim frame(v3 p) { bool l = p.x < MID; if (p.x > -0.75f && p.x < 0.35f) wood(p, &l); return half_of(p, l); }
static float base(v3 p) { return std::fmin(wood(p, nullptr), rope(p, nullptr, nullptr)); }
static float damp_at(v3 p, const tim& q) {
	float low = step01(0.085f, 0.0f, p.y + 0.02f * gn(p * 5.0f, 41)), brk = 0.8f * step01(0.10f, 0.02f, std::fabs(cut(q)));
	return std::fmax(std::fmax(low, brk), 0.9f * std::fmax(step01(0.95f, 1.18f, q.t), step01(-1.02f, -1.10f, q.t)));
}

extern "C" void prepare() {
	fill(G, BOX.lo, BOX.hi, 0.0028f, [](v3 p) { return base(p); }, 1.8f);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static bool is_rope(v3 p, float* around, float* along) { return rope(p, around, along) < 0.0035f; }
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	float a = 0, s = 0;
	if (is_rope(p, &a, &s)) {
		float l = lay_of(a, s);
		return d + 0.0036f * (1.0f - l) - 0.0010f + 0.0007f * gn(V(a * 9.0f + s * 480.0f, s * 60.0f, 0.5f), 51) + 0.0006f * gn(p * 420.0f, 52) - 0.0011f * step01(0.52f, 0.62f, gn(p * V(160, 160, 160), 53));
	}
	return wood_skin(p, d);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	(void)ao;
	float a = 0, s = 0;
	if (is_rope(p, &a, &s)) {                                                          // 麻绳：浅灰的，沟里黑，底下那半圈湿
		float l = lay_of(a, s), wet = step01(0.09f, 0.01f, p.y), t = 0.315f * (0.46f + 0.56f * l) * (1.0f + 0.22f * gn(V(a * 9.0f + s * 480.0f, s * 60.0f, 0.5f), 51) + 0.20f * gn(p * 24.0f, 54)) * mix(1.0f, 0.45f, cave) * mix(1.0f, 0.50f, wet);
		Paint c; c.alb = V(1.05f, 1.0f, 0.88f) * t; c.rough = 0.92f; c.damp = 0.25f + 0.5f * wet;
		return c;
	}
	return wood_paint(p, n, flow, cave, edge);
}
#include "kernels.hpp"
