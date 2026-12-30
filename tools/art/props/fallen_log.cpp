// 烂空的倒木：躺了几十年，底下陷在泥里，芯子烂成一条洞，右头朝镜头这边斜着，敞着一个圆口，看得进去；
// 当中偏左塌下去一个窟窿。上头长了苔，肩膀上趴着一层层的硬蘑菇，朝天的面接着光，是这件上最亮的几块。
#include "quick.hpp"
static const box BOX = {{-1.92f, -0.20f, -1.30f}, {1.90f, 1.16f, 1.45f}};
#include "grow.hpp"
static int LOG; static v3 FRONT;                                    // 横着的一根；它的正前方（跟木头垂直、朝镜头）
struct conk { v3 c, o, t; float a, b, th, tip; int seed; };        // 一朵硬蘑菇：长在哪儿、朝哪边伸、横着的方向、半边宽、伸出来多长、多厚、往下耷拉多少
static std::vector<conk> CONK;
static int plant(int sd) {
	LOG = thread({{-1.62f, 0.400f, -0.84f, 0.235f}, {-1.12f, 0.345f, -0.60f, 0.270f}, {-0.62f, 0.235f, -0.33f, 0.290f}, {-0.08f, 0.130f, -0.09f, 0.310f}, {0.46f, 0.215f, 0.24f, 0.330f}, {0.96f, 0.345f, 0.50f, 0.355f}, {1.34f, 0.420f, 0.70f, 0.390f}, {1.62f, 0.455f, 0.85f, 0.430f}}, 611, {0.018f, 0.12f, false, 0.0f, 0.22f, 0, 0.55f});
	const strand& q = T[LOG]; FRONT = norm(cross(q.k[3], V(0, 1, 0))); if (FRONT.z < 0) FRONT = FRONT * -1.0f;
	// 顶上一截断枝、背后一截
	int a = thread({{-0.78f, 0.40f, -0.43f, 0.120f}, {-0.89f, 0.64f, -0.45f, 0.095f}, {-0.99f, 0.86f, -0.44f, 0.083f}, {-1.12f, 1.04f, -0.42f, 0.074f}}, 612, {0.016f, 0.40f, true, 0.0f, 0.8f}); T[a].tear = 0.7f; fray(a, 4, 1.5f, 613);
	SCAR.push_back({{0.52f, 0.34f, 0.57f}, {-0.45f, 0.20f, 0.87f}, {0.88f, 0.03f, 0.47f}, 0.052f, 1.6f, 0.018f, 0.060f});
	// 硬蘑菇：右头口沿上三朵，前头两丛
	struct at { float f, up, a, b, th, tip; int seed; bool end; }; const at A[] = {      // 走到几成、多高（0 正前、90 正上）、半边宽、伸多长、多厚、耷拉多少、长在口沿上的
		{0.850f, 52, 0.205f, 0.185f, 0.060f, 0.10f, 1, false}, {0.780f, 34, 0.150f, 0.155f, 0.048f, 0.14f, 2, false}, {0.905f, 28, 0.110f, 0.125f, 0.038f, 0.10f, 3, false}, {0.735f, 60, 0.095f, 0.090f, 0.032f, 0.12f, 4, false}, {0.840f, 12, 0.085f, 0.110f, 0.030f, 0.10f, 5, false},
		{0.215f, 50, 0.145f, 0.140f, 0.044f, 0.16f, 6, false}, {0.262f, 62, 0.080f, 0.075f, 0.028f, 0.10f, 7, false}, {0.180f, 28, 0.070f, 0.080f, 0.024f, 0.10f, 8, false}, {1.0f, 128, 0.105f, 0.105f, 0.036f, 0.10f, 9, true}, {1.0f, 158, 0.070f, 0.075f, 0.026f, 0.10f, 10, true}};
	for (const at& e : A) {
		float r; v3 k, c = along(T[LOG], e.end ? 0.985f : e.f, &r, &k); const float u = e.up * 0.01745329f; const v3 n = FRONT * std::cos(u) + V(0, 1, 0) * std::sin(u), o = e.end ? norm(k + n * 0.3f) : norm(FRONT + k * (0.5f * (rnd1(e.seed, 620) - 0.35f)));
		CONK.push_back({c + n * (r * (e.end ? 0.84f : 0.96f)) + (e.end ? k * -0.10f : V(0, 0, 0)), o, norm(cross(V(0, 1, 0), o)), e.a, e.b, e.th, e.tip, e.seed});
	}
	(void)sd; return (int)T.size();
}
static const int PLANTED = plant(1);
static inline float rot_wall(float th, float s, float mouth) {      // 壳多厚，里头那面一条条鼓着筋；口沿上匀一些
	float c = std::cos(th), e = std::sin(th); return 0.088f * (1.0f + mix(0.75f, 0.35f, mouth) * gn(V(c * 3.0f, s * 0.8f, e * 3.0f), 971) + mix(0.55f, 0.35f, mouth) * gn(V(c * 8.0f, s * 1.2f, e * 8.0f), 972));
}
static float hollow(v3 p, float s, float a, float b, float r, float d, float& end) {
	if (d > 0.4f) return d;
	const strand& q = T[LOG]; const v3 N = q.n[3], B = cross(q.k[3], N); const float up = N.y * a + B.y * b, fr = dot(N, FRONT) * a + dot(B, FRONT) * b, th = std::atan2(up, fr), deg = th * 57.29578f, L = q.s.back(), d0 = d, c = std::cos(th), e = std::sin(th);      // 0 朝镜头，90 朝上，180 朝后
	const cell k1 = worley(V(c * 3.4f, 0.4f, e * 3.4f), 973, 0.95f), k2 = worley(V(c * 10.0f, 1.4f, e * 10.0f), 974, 0.95f); const float rag = 0.13f * sqr(rnd(k1.id)) + 0.06f * k1.f1 + 0.05f * rnd(k2.id) + 0.03f * k2.f1;      // 两头的茬：一片一片，长短错开
	const float in = sat(1.0f + d0 / (0.86f * r)), front = 0.5f + 0.5f * std::cos((deg - 20.0f) * 0.01745329f);      // 右头：前头那面短一点，才看得进去
	const float right = L - 0.03f - 0.16f * front * front - rag - 0.10f * (1.0f - in), left = 0.10f + 0.9f * rag + 0.22f * sat(e);
	d = smax(d, (s - right) * 0.40f, 0.016f); d = smax(d, (left - s) * 0.40f, 0.016f); end = std::fmin(end, std::fmax(std::fmin(right - s, s - left), 0.0f) + 0.02f);
	const float w = std::max(rot_wall(th, s, step01(L - 0.7f, L - 0.2f, s)), 0.040f) * 0.86f; d = smax(d, -(d0 + w), 0.016f);
	{                                                               // 当中塌下去的窟窿：顺着木纹长，边上一条一条的
		float x = (s - 1.90f) / 0.56f, y = std::remainder(deg - 88.0f, 360.0f) / 84.0f, g = 0.34f * gn(V(s * 2.6f, deg * 0.022f, 0.3f), 975) + 0.22f * gn(V(s * 5.0f, deg * 0.11f, 0.8f), 976);
		if (std::fabs(x) < 1.5f && std::fabs(y) < 1.6f) { float o = 1.0f + g - std::sqrt(x * x + y * y); d = smax(d, o * 0.16f, 0.018f); if (o > -0.22f) end = std::fmin(end, 0.10f); }
	}
	if (-d0 > 0.42f * w) end = std::fmin(end, 0.08f);
	return d;
}
#define TRIM(t, p, a, b, r, d, end) ((t) == LOG ? hollow(p, h.s, a, b, r, d, end) : (d))
#define EXTRA
#define OTHER
#define MOSS(p, up) (0.85f * (up) + 0.55f * step01(0.30f, 0.0f, (p).y) + 0.40f * step01(0.4f, -0.9f, (p).x) - 0.92f)
#include "deadwood.hpp"
const hide HIDE = {0.036f, 0.34f, 0.020f, 0.008f, 0.45f, 0.9f};      // 老皮是一长条一长条的沟和棱，顺着木头走；块短了看着像石头垒的
// 一朵硬蘑菇：半圆的一片，贴木头那边厚、沿上薄而圆，沿是波浪的；顶上一圈一圈
struct bit { float d = 9, rho = 0, y = 0; int i = -1; };
static bit fungus(v3 p) {
	bit m;
	for (int i = 0; i < (int)CONK.size(); i++) {
		const conk& q = CONK[i]; const v3 e = p - q.c; if (dot(e, e) > sqr(1.6f * q.a + 0.05f)) continue;
		const float x = dot(e, q.t), z = dot(e, q.o) + 0.25f * q.b, ang = std::atan2(x / q.a, z / q.b), R = 1.0f + 0.16f * gn(V(ang * 1.7f, q.seed * 3.7f, 0.2f), 981) + 0.07f * gn(V(ang * 5.0f, q.seed * 1.9f, 0.7f), 982), rho = std::sqrt(sqr(x / q.a) + sqr(z / (1.25f * q.b))) / R;
		const float t = std::max(q.th * (1.0f - 0.72f * std::pow(sat(rho), 1.4f)), 0.010f), y = e.y + q.tip * q.b * rho * rho - 0.10f * q.th - 0.10f * q.th * std::sin(rho * 15.0f + 0.9f * gn(V(x * 14.0f, z * 14.0f, q.seed), 983)) * step01(0.2f, 0.5f, rho);
		const float up = y - 0.40f * t, dn = -y - 0.60f * t - 0.25f * q.th * (1.0f - sat(rho)), d = smax(smax(up, dn, 0.010f), (rho - 1.0f) * std::fmin(q.a, q.b) * 0.8f, 0.012f) * 0.85f;
		if (d < m.d) { m.d = d; m.rho = rho; m.y = y; m.i = i; }
	}
	return m;
}
static float extra(v3 p, float d, spot* h, bool) {
	if (h->t == LOG && !h->mat && std::fabs(h->end - 0.08f) < 1e-4f) h->burn = 0.85f;      // 里头那面烂成一方一方的，湿的、黑的
	bit m = fungus(p); if (m.i < 0 || m.d > 0.06f) return d;
	if (m.d < d) h->mat = 3;
	return smin(d, m.d, 0.006f);
}
static float other_skin(v3 p, const spot&, float d) { return d + 0.0010f * gn(p * 90.0f, 984) + 0.0007f * gn(p * 220.0f, 985); }
static Paint other_paint(v3 p, v3 n, const spot&, float cave, float edge) {
	const bit m = fungus(p); const float top = step01(-0.10f, 0.25f, n.y), z = m.rho + 0.05f * gn(p * 30.0f, 986) + 0.03f * gn(p * 80.0f, 987), band = 0.5f + 0.5f * std::sin(z * 19.0f + m.i * 1.7f);
	float up = mix(0.150f, 0.400f, band * (0.55f + 0.45f * z)) * (1.0f + 0.35f * gn(p * 60.0f, 988)); up = mix(up, 0.600f, step01(0.84f, 0.95f, z));      // 顶上深一圈浅一圈，沿是白的
	const float t = mix(0.44f * (1.0f + 0.2f * gn(p * 120.0f, 989)), up, top) * mix(1.0f, 0.45f, cave) * (1.0f + 0.4f * edge) * mix(0.75f, 1.0f, step01(0.0f, 0.12f, p.y));
	return {V(1.06f, 1.0f, 0.88f) * t, mix(0.92f, 0.62f, top * (1.0f - step01(0.80f, 0.95f, z))), mix(0.25f, 0.45f, top)};
}
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.mat || T[h.t].role == 3) return -1.0f;
	if (h.t == LOG && h.end < 0.17f) return -1.0f;
	return (h.t == LOG ? std::fmin(0.20f, 2.2f * (h.end < 9.0f ? h.end - 0.17f : 0.5f)) : 0.1f) + 0.95f * gn(q * V(1.7f, 2.6f, 1.7f), 721) + 0.22f * gn(q * 9.0f, 722);
}
static const bool HASHED = (SOIL = {{-1.30f, -0.68f, 0.52f, 0.42f, 0.15f}, {-0.35f, -0.20f, 0.60f, 0.46f, 0.09f}, {0.55f, 0.32f, 0.58f, 0.44f, 0.08f}, {1.24f, 0.70f, 0.48f, 0.42f, 0.10f}}, hash_all(BOX), true);
