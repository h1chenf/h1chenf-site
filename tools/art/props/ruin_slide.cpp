// 石头滑道：采下来的大石头要放到坡底下去，人贴着山坡拿碎石垫出一道坡，横着绑上圆木，上头顺着放两根粗木头当轨，石头拿绳子拽着慢慢往下溜。
// 最后这一块溜到半道绳子断了，栽在那儿，把前头那根轨压断了，再没人管。后来雨水把右边垫的碎石掏走，轨和圆木就悬在半空，只剩几处撑着：一副顶木、一摞石头、一块垫石。
// 影子：左头是山坡，往左往上一直长出画外去，不收口（收了口就像一只趴着的大兽驮着石头）；坡从当中断开，右边下半截是空的，轨底下一格一格透着天，越往右越矮；坡腰上歪着一块方石头，前头翘起一截断轨。
#include "core.hpp"
static const box BOX = {{-3.34f, -0.14f, -1.22f}, {2.86f, 3.10f, 1.70f}};
#ifndef CELL
#define CELL 0.0095f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define EXTRA
#define ROUND
#ifndef WASH
#define WASH 0.14f
#endif
#define NICKS 60
enum { BLOCK = 9851, SILL = 9853, PROP = 9861 };
#include "rubble.hpp"

// 坡：u 顺着往下走了几米，up 离坡面多高，z 朝镜头
static const float X0 = -1.98f, Y0 = 1.80f, DC = 0.92718f, DS = 0.37461f;                         // 坡顶在哪、坡多陡（二十二度）
static v3 ramp(float u, float up, float z) { return V(X0 + u * DC + up * DS, Y0 - u * DS + up * DC, z); }
static const float BU = 2.20f, BY = 0.440f, BZ = 0.03f;                                           // 方石头的正中
// 山坡肩膀上那个斜面：放绳子的人站在上头，绳子从这儿搭过去，年年拽，勒出一道一道的沟。P 面上一点，N 朝哪边，T 绳子往哪边走，A 横着
static const v3 SP = V(-2.67f, 2.167f, 0.15f), SN = V(0.622f, 0.602f, 0.501f), ST = V(0.672f, -0.738f, 0.054f), SA = V(0.401f, 0.303f, -0.861f);
static const float WORN[5][3] = {{-0.225f, 0.034f, 0.020f}, {-0.125f, 0.052f, 0.023f}, {-0.030f, 0.042f, 0.021f}, {0.070f, 0.048f, 0.022f}, {0.165f, 0.030f, 0.019f}};      // 横着在哪、多深、多宽
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed == BLOCK) {
		const float a = std::fabs(q.x) / s.r.x, b = std::fabs(q.y) / s.r.y, c = std::fabs(q.z) / s.r.z;      // 每面拿镐斜着剔过一遍
		const v3 f = c >= a && c >= b ? V(q.x, q.y, 1.3f) : (a >= b ? V(q.z, q.y, 5.1f) : V(q.x, q.z, 9.7f));
		const float w = (f.x * 0.36f + f.y * 0.93f) / 0.046f + 0.9f * gn(V(f.x * 3.0f, f.y * 3.0f, f.z), 751), k = w - std::floor(w);
		d += 0.0070f * std::pow(1.0f - std::fabs(2.0f * k - 1.0f), 1.5f) * step01(-0.45f, 0.20f, gn(V(std::floor(w) * 1.37f, (f.x * 0.93f - f.y * 0.36f) * 4.0f, f.z), 752)) + 0.010f * facets(u, 0.22f, 753);
		return smax(d, 0.026f - std::hypot(q.x + 0.150f + 0.010f * gn(u * 4.0f, 754), std::fmin(d + 0.012f, 0.0f)), 0.006f);      // 腰上凿一圈浅沟，勒绳子的
	}
	if (s.seed >= SILL && s.seed < SILL + 6) {                                                    // 天然的石坡：大断面，一层一层
		const float bare = d;
		d += 0.030f * facets(u, 0.46f, 759) + 0.012f * facets(u, 0.17f, 760) + 0.022f * std::pow(std::fabs(gn(V(u.x * 0.7f, u.y * 6.0f, u.z * 0.7f + s.seed), 761)), 1.5f);
		const v3 w0 = s.at + s.ax * q.x + s.ay * q.y + s.az * q.z;
		if (s.seed == SILL || s.seed == SILL + 1) d = smax(d, -w0.x - 3.24f + 0.050f * facets(u, 0.40f, 762) + 0.014f * facets(u, 0.13f, 763), 0.015f);      // 左边齐着断开：顶上还在往上长，不收口
		if (s.seed == SILL) {                                                                     // 五道绳沟，越往下越往当中收；沟边上让绳子磨平了
			const v3 e = w0 - SP; const float t = dot(e, ST), c = dot(e, SA) / (1.0f - 0.45f * t) + 0.008f * gn(V(t * 2.6f, 0.5f, 0.5f), 756), near = step01(0.24f, 0.10f, std::fabs(dot(e, SN))), deep = mix(0.35f, 1.0f, step01(-0.55f, 0.10f, t));
			const float worn = near * step01(0.34f, 0.22f, std::fabs(c + 0.03f)) * step01(-0.75f, -0.35f, t); d = mix(d, bare + 0.010f * facets(u, 0.46f, 759), 0.75f * worn);
			if (near > 0) for (const float* w : WORN) d += near * w[1] * deep * std::exp(-sqr((c - w[0]) / w[2]));
		}
		return d;
	}
	if (s.seed >= PROP && s.seed < PROP + 6) return d + 0.012f * facets(u, 0.20f, 757) + 0.005f * chips(u, 0.07f, 758);
	return d;
}
static ash& boulder(v3 at, v3 r, int seed, float yaw, float pitch, float roll) {                    // 碎石坡里半埋着的大石头，有一两个平面
	auto j = [&](int k) { return rnd1(k, seed) - 0.5f; };
	ash& s = crag(at, r, {{V(0.10f * j(1), 1, 0.25f * j(2)), r.y * 0.90f}, {V(0.3f * j(3), 0.25f * j(4), 1), r.z * 0.88f}, {V(1, 0.35f * j(5), 0.4f * j(6)), r.x * 0.90f}, {V(-1, 0.35f * j(7), 0.4f * j(8)), r.x * 0.90f}, {V(0, -1, 0.1f), r.y}, {V(0, 0.1f, -1), r.z}}, seed, yaw, pitch, roll);
	s.wear = 0.016f + 0.016f * rnd1(9, seed); s.tone = 0.86f + 0.16f * rnd1(10, seed); s.grime = 0.45f; return s;
}
static void lay() {
	// 左头的山坡：后头一大块一直往左往上长，左边齐着断开（摆的时候再接别的石头，或者伸到画外头去）；前头一块矮的；坡底下、断口边上各埋着一块
	{ ash& s = crag(V(-2.72f, 1.28f, -0.22f), V(1.30f, 1.95f, 0.88f), {{V(-1, 0, 0), 1.25f}, {V(0.622f, 0.602f, 0.501f), 0.750f}, {V(0.735f, 0.678f, 0.0f), 0.873f}, {V(0.50f, 0.86f, 0.08f), 1.290f}, {V(1, 0.10f, 0.15f), 0.620f}, {V(-0.12f, 0.16f, 1), 0.800f}, {V(0.55f, 0.05f, 0.83f), 0.760f}, {V(0, 0, -1), 0.82f}, {V(0, -1, 0), 1.5f}}, SILL); s.wear = 0.026f; s.tone = 0.90f; s.grime = 0.45f; }
	{ ash& s = crag(V(-2.70f, 0.70f, 0.72f), V(1.10f, 1.00f, 0.56f), {{V(0.30f, 1, 0.30f), 0.690f}, {V(-1, 0, 0), 1.05f}, {V(1, 0.20f, 0.35f), 0.520f}, {V(-0.12f, 0.24f, 1), 0.480f}, {V(0.60f, 0.10f, 0.80f), 0.560f}, {V(0, 0, -1), 0.55f}, {V(0, -1, 0), 0.9f}}, SILL + 1); s.wear = 0.030f; s.tone = 0.94f; s.grime = 0.55f; }
	{ ash& s = crag(V(-1.80f, 0.66f, 0.56f), V(0.52f, 0.86f, 0.58f), {{V(0.38f, 1, 0.20f), 0.760f}, {V(-1, 0.1f, 0), 0.50f}, {V(1, 0.24f, 0.30f), 0.420f}, {V(0.10f, 0.26f, 1), 0.500f}, {V(-0.5f, 0.2f, 0.8f), 0.500f}, {V(0, 0, -1), 0.55f}, {V(0, -1, 0), 0.9f}}, SILL + 2, 10.0f); s.wear = 0.030f; s.tone = 0.88f; s.grime = 0.45f; }
	{ ash& s = crag(V(-1.20f, 0.44f, 0.26f), V(0.48f, 0.64f, 0.62f), {{V(0.40f, 1, 0.12f), 0.520f}, {V(1, 0.30f, 0.16f), 0.440f}, {V(-1, 0, 0), 0.48f}, {V(0.16f, 0.24f, 1), 0.540f}, {V(0.68f, 0.15f, 0.70f), 0.540f}, {V(0, 0, -1), 0.60f}, {V(0, -1, 0), 0.6f}}, SILL + 3, -8.0f); s.wear = 0.026f; s.tone = 0.86f; s.grime = 0.45f; }
	{ ash& s = crag(V(-2.24f, 1.50f, -0.42f), V(0.36f, 0.62f, 0.60f), {{V(0.50f, 1, 0.10f), 0.500f}, {V(1, 0.22f, 0.10f), 0.320f}, {V(-1, 0, 0), 0.35f}, {V(0.05f, 0.30f, 1), 0.520f}, {V(0, 0, -1), 0.55f}, {V(0, -1, 0), 0.6f}, {V(0.62f, 0.62f, -0.4f), 0.52f}}, SILL + 4, -6.0f); s.wear = 0.026f; s.tone = 0.92f; s.grime = 0.45f; }
	// 坡前头和断口上露出来的：几块大的垫脚，碎的往上填，朝哪边歪的都有（排齐了就成了砌的墙）
	static const float F[][9] = {{-1.36f, 0.24f, 1.42f, 0.44f, 0.36f, 0.36f, 18.0f, 12.0f, -14.0f}, {-0.92f, 0.12f, 1.26f, 0.30f, 0.22f, 0.27f, 52.0f, -8.0f, 21.0f}, {-1.46f, 1.02f, 1.08f, 0.27f, 0.19f, 0.24f, -32.0f, 20.0f, 27.0f}, {-1.20f, 0.74f, 1.08f, 0.31f, 0.20f, 0.25f, 24.0f, -14.0f, -24.0f}, {-0.84f, 0.66f, 0.66f, 0.25f, 0.17f, 0.21f, -20.0f, 10.0f, -30.0f},
		{-0.76f, 0.28f, -0.34f, 0.28f, 0.20f, 0.24f, 40.0f, 0.0f, -18.0f}, {-0.95f, 0.98f, 0.10f, 0.19f, 0.12f, 0.17f, 10.0f, 15.0f, -25.0f}, {-0.62f, 0.13f, 0.72f, 0.25f, 0.18f, 0.21f, 64.0f, 8.0f, -10.0f}, {-1.44f, 1.36f, 0.88f, 0.17f, 0.12f, 0.15f, 35.0f, -20.0f, -16.0f}, {-1.76f, 0.40f, 1.36f, 0.20f, 0.15f, 0.17f, -60.0f, 24.0f, 40.0f}, {-1.10f, 0.20f, 1.52f, 0.17f, 0.13f, 0.15f, 40.0f, 0.0f, 24.0f}, {-1.04f, 1.06f, 0.86f, 0.13f, 0.09f, 0.12f, 80.0f, 0.0f, -28.0f}, {-0.88f, 0.68f, -0.40f, 0.20f, 0.13f, 0.17f, -35.0f, 0.0f, -22.0f}, {-0.50f, 0.06f, 0.18f, 0.20f, 0.13f, 0.18f, 12.0f, 0.0f, 14.0f}};
	for (int i = 0; i < 14; i++) { ash& s = lump(V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), 9930 + i, F[i][6], F[i][7], F[i][8]); s.tone = 0.84f + 0.18f * rnd1(i, 9929); s.grime = 0.45f; }
	// 没让水冲走的垫石：一块大的上头垫一片，往右一块，坡脚一块长的
	auto prop = [](v3 at, v3 r, int seed, float yaw, float pitch, float roll) { ash& s = crag(at, r, {{V(0.10f, 1, -0.05f), r.y * 0.95f}, {V(1, 0.12f, 0.10f), r.x * 0.93f}, {V(-1, 0.06f, 0.16f), r.x * 0.94f}, {V(0.08f, 0.10f, 1), r.z * 0.92f}, {V(0.05f, 0, -1), r.z}, {V(0, -1, 0), r.y}, {V(0.62f, 0.20f, 0.72f), 0.80f * std::hypot(r.x, r.z)}, {V(-0.62f, 0.30f, 0.65f), 0.86f * std::hypot(r.x, r.z)}}, seed, yaw, pitch, roll); s.wear = 0.008f; s.tone = 0.86f + 0.12f * rnd1(1, seed); s.grime = 0.45f; };
	prop(V(0.86f, 0.195f, 0.02f), V(0.220f, 0.255f, 0.50f), PROP, 8.0f, 0.0f, 3.0f);
	prop(V(0.870f, 0.474f, 0.03f), V(0.165f, 0.048f, 0.40f), PROP + 1, -9.0f, 0.0f, -14.0f);
	prop(V(1.52f, 0.100f, -0.02f), V(0.200f, 0.165f, 0.54f), PROP + 3, -7.0f, 0.0f, -10.0f);
	prop(V(2.12f, 0.030f, 0.04f), V(0.270f, 0.115f, 0.66f), PROP + 4, 9.0f, 0.0f, 4.0f);
	{	// 溜到半道的方石头：头朝下栽着，歪出去十来度
		ash& s = crag(ramp(BU, BY, BZ), V(0.50f, 0.325f, 0.36f), {{V(1, 0.04f, 0.05f), 0.480f}, {V(-1, 0.05f, -0.06f), 0.485f}, {V(0.03f, 1, 0.05f), 0.315f}, {V(-0.03f, -1, 0), 0.318f}, {V(0.03f, 0.05f, 1), 0.345f}, {V(0, 0.04f, -1), 0.350f}, {V(0.62f, 0.74f, 0.20f), 0.500f}, {V(-0.60f, 0.10f, 0.78f), 0.520f}, {V(0.55f, -0.60f, 0.58f), 0.560f}}, BLOCK);
		s.wear = 0.007f; s.tone = 0.88f; s.grime = 0.45f; swing(s, s.at, 0, 0, -29.0f, V(0, 0, 0)); swing(s, s.at, 13.0f, 6.0f, 0, V(0, 0, 0));
	}
	boulder(V(2.52f, 0.12f, 0.62f), V(0.23f, 0.18f, 0.20f), 9871, 26.0f, 6.0f, -17.0f).wear = 0.010f;      // 早先滚到坡底的一块
	for (int i = 0; i < 10; i++) { const float r = 0.040f + 0.060f * sqr(rnd1(i, 9881)); falling(V(1.30f + 1.25f * rnd1(i, 9882), 0.35f + 0.09f * i, 0.85f + 0.55f * rnd1(i, 9883)), V(r * 1.4f, r * 0.75f, r), 9890 + i, 360.0f * rnd1(i, 9884)).wear = 0.005f; }
	for (int i = 0; i < 8; i++) { const float r = 0.040f + 0.050f * sqr(rnd1(i, 9901)); falling(V(-1.0f + 2.2f * rnd1(i, 9902), 0.35f + 0.09f * i, 1.10f + 0.40f * rnd1(i, 9903)), V(r * 1.4f, r * 0.75f, r), 9910 + i, 360.0f * rnd1(i, 9904)).wear = 0.005f; }
#ifndef UNSETTLED
	#include "settled/ruin_slide.inc"
#endif
}
static float soil(v3 p) {                                                                         // 碎石和泥垫的坡，到 x = -0.95 断开，断口往右下斜着淌下去；再往右只剩地上薄薄一层
	static const float M[][5] = {{-1.30f, 0.80f, 1.20f, 0.76f, 0.075f}, {0.50f, 0.45f, 1.30f, 0.85f, 0.035f}, {2.10f, 0.20f, 0.72f, 0.66f, 0.040f}};
	const float g = p.y > 0.6f ? 9.0f : mound(p, M), h = Y0 - 0.052f - std::fmax(p.x - X0, 0.0f) * (DS / DC), low = h - p.y, bump = 0.034f * gn(p * 2.3f, 771) + 0.014f * gn(p * 7.0f, 772);
	float d = smax(-low * DC, (p.z - 0.78f + 0.42f * step01(-1.75f, -2.15f, p.x) - 0.40f * std::fmax(low, 0.0f) - 0.16f * low * low) * 0.86f, 0.10f); d = smax(d, (-p.z - 0.84f - 0.20f * std::fmax(low, 0.0f)) * 0.94f, 0.08f); d = smax(d, (-p.x - 3.06f) * 0.9f, 0.06f);
	const float w = sat(low / 1.15f); d = smax(d, (p.x + 1.02f - 0.16f * w - 0.36f * w * w * w + 0.09f * gn(V(1.5f, p.y * 2.4f, p.z * 1.9f), 773)) * 0.86f, 0.06f);
	return smin(g, d + bump, 0.09f);
}
// ---------------- 木头和绳子 ----------------
static const float PITH[2] = {0.006f, -0.004f};
static const float RINGW = 0.0085f, RELIEF = 0.0040f;
static const knot KNOT[] = {{0.90f, 70.0f, 0.026f}, {2.05f, 200.0f, 0.022f}, {5.80f, 100.0f, 0.026f}, {11.2f, 60.0f, 0.024f}};
static const split SPLIT[] = {{88.0f, 0.10f, 1.50f, 0.0100f, 0.050f, 1}, {95.0f, 1.70f, 2.60f, 0.0080f, 0.045f, 2}, {84.0f, 5.10f, 6.70f, 0.0100f, 0.050f, 3}, {92.0f, 10.2f, 12.2f, 0.0095f, 0.050f, 4}, {86.0f, 15.1f, 16.6f, 0.0085f, 0.045f, 5}};
static const float S[][5] = {{0.22f, -0.82f, 0.94f, 0.074f, -0.060f}, {0.74f, -0.80f, 1.04f, 0.080f, -0.060f}, {1.22f, -0.84f, 0.92f, 0.070f, -0.062f}, {1.74f, -0.78f, 0.98f, 0.078f, -0.078f}, {2.24f, -0.74f, 0.84f, 0.080f, -0.080f}, {2.68f, -0.80f, 0.66f, 0.066f, -0.074f}, {3.06f, -0.78f, 0.66f, 0.074f, -0.080f}, {3.74f, -0.82f, 0.68f, 0.072f, -0.080f}, {4.28f, -0.70f, 0.74f, 0.070f, -0.074f}};      // 横着的圆木：在坡的哪儿、从哪儿到哪儿、多粗、正中低多少
static const int MANY = 9;
#include "poles.hpp"
static float ends(const tim& q) {                                                                   // 锯口压平了，不然像海绵
	if (q.t > 14.95f && q.t < 32.9f) { const int i = std::min(MANY - 1, std::max(0, (int)((q.t - 14.95f) / 2.0f))); const float z = q.t - 15.0f - 2.0f * i; return z < 0.02f || z > S[i][2] - S[i][1] - 0.03f ? 0.85f : 0.0f; }
	return (q.t > 9.9f && q.t < 10.03f) || (q.t > 14.46f && q.t < 14.9f) || q.t < 0.03f || (q.t > 4.9f && q.t < 5.03f) || (q.t > 34.9f && q.t < 35.03f) || (q.t > 37.4f && q.t < 37.53f) || (q.t > 39.9f && q.t < 40.03f) ? 0.85f : 0.0f;
}
#define CALM(q) ends(q)
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o; const v3 O = V(0, 0, 0);
		auto log = [&](v3 a, v3 b, float ra, float rb, float t0, int torn, int seed, float bow) { o.push_back({a, b, ra, rb, 0.0f, t0, torn, seed, true, O, O, bow}); };
		// 两根轨。前头那根让石头压断了：上半截的断茬塌在石头底下，下半截让垫石一别，断头翘起来
		log(ramp(-0.16f, 0.080f, 0.385f), ramp(2.56f, -0.010f, 0.420f), 0.088f, 0.084f, 0.0f, 1, 401, 0.012f);
		log(ramp(4.44f, 0.060f, 0.470f), ramp(2.78f, 0.340f, 0.570f), 0.086f, 0.080f, 5.0f, 1, 402, 0.010f);
		log(ramp(-0.10f, 0.082f, -0.400f), ramp(4.46f, 0.072f, -0.430f), 0.090f, 0.080f, 10.0f, 0, 403, 0.022f);
		for (int i = 0; i < MANY; i++) log(ramp(S[i][0] + 0.05f * (rnd1(i, 411) - 0.5f), S[i][4], S[i][1]), ramp(S[i][0] + 0.09f * (rnd1(i, 412) - 0.5f), S[i][4] + 0.004f, S[i][2]), S[i][3], S[i][3] * 0.94f, 15.0f + 2.0f * i, 0, 420 + i, 0.006f);
		// 顶木：石头底下那副，前后各一根，上头往一块儿靠
		log(V(-0.04f, -0.10f, 0.58f), ramp(2.20f, -0.140f, 0.44f), 0.070f, 0.062f, 35.0f, 0, 441, 0.014f);
		log(V(0.36f, -0.10f, -0.52f), ramp(2.28f, -0.140f, -0.42f), 0.066f, 0.060f, 37.5f, 0, 442, 0.012f);
		// 掉下来的一根圆木，滚在前头
		log(V(0.12f, 0.055f, 1.36f), V(1.28f, 0.060f, 1.02f), 0.070f, 0.066f, 40.0f, 1, 443, 0.008f);
		return o;
	}();
	return P;
}
#include "ropes.hpp"
static std::vector<v3> knot_over(float u, float z, float up, float low, float a, float r1, float r2, float by) {      // 轨和圆木十字绑的一圈：从轨上头斜着绕到圆木底下
	const v3 d = V(DC, -DS, 0) * std::cos(a) + V(0, 0, std::sin(a)), n = V(DS, DC, 0), c = V(DC, -DS, 0) * -std::sin(a) + V(0, 0, std::cos(a)); const v3 o = ramp(u, 0, z) + c * by; const float w = std::fmax(r1 / std::fabs(std::sin(a)), r2 / std::fabs(std::cos(a))), g = 0.010f; std::vector<v3> k;
	static const float C[][2] = {{0, 1}, {0.62f, 0.86f}, {1, 0.30f}, {1, -0.30f}, {0.62f, -0.86f}, {0, -1}, {-0.62f, -0.86f}, {-1, -0.30f}, {-1, 0.30f}, {-0.62f, 0.86f}, {0, 1}};
	const float hi = up + r1 + g, lo = low - r2 - g, m = 0.5f * (hi + lo), h = 0.5f * (hi - lo);
	for (const float* e : C) k.push_back(o + d * (e[0] * (w * 0.86f + g)) + n * (m + e[1] * h)); return smooth(k, 3);
}
static float extra(v3 p, float d, tim* q) {
	const v3 e = p - V(X0, Y0, 0); const float up = e.x * DS + e.y * DC, u = e.x * DC - e.y * DS;
	if (u > -0.2f && u < 4.5f && std::fabs(std::fabs(p.z) - 0.41f) < 0.12f && up > 0.02f && up < 0.30f) d = smax(d, up - 0.143f - 0.010f * gn(V(u * 1.6f, 0.5f, p.z > 0 ? 1.0f : 7.0f), 781) - (p.z > 0 && u > 2.3f ? 9.0f : 0.0f), 0.010f);      // 轨的上头让石头磨平了
	auto put_in = [&](float r, const tim& t) { if (r < d) { d = r; if (q) *q = t; } };
	// 搭在山坡肩膀上的那根绳：从坡后头翻过来，躺在沟里，过了轨，断头挂在坡前头
	static const std::vector<v3> A = []() {
		auto onto = [](float x, float z) { float y = 3.4f; for (int i = 0; i < 400; i++) { const float k = pile_d(V(x, y, z)); if (k < 0.013f) break; y -= std::fmax(0.5f * k, 0.003f); } return V(x, y, z); };      // 从上往下落，落到石头上为止
		std::vector<v3> k; static const float W[][2] = {{-3.12f, -0.66f}, {-3.09f, -0.44f}, {-3.05f, -0.22f}, {-3.01f, -0.04f}};
		for (const float* w : W) k.push_back(onto(w[0], w[1]));
		k[0] = k[0] + V(-0.02f, -0.10f, -0.06f);
		for (int i = 0; i < 9; i++) { const float t = -0.30f + 0.095f * i; k.push_back(SP + ST * t + SA * (-0.125f * (1.0f - 0.45f * t)) + SN * (0.027f - 0.052f * mix(0.35f, 1.0f, step01(-0.55f, 0.10f, t)))); }      // 躺在第二道沟里
		for (v3 e : {ramp(-0.10f, 0.120f, 0.255f), ramp(0.09f, 0.176f, 0.345f), ramp(0.27f, 0.186f, 0.395f), ramp(0.36f, 0.115f, 0.500f), ramp(0.40f, -0.05f, 0.600f), ramp(0.39f, -0.24f, 0.74f), ramp(0.42f, -0.42f, 0.88f)}) k.push_back(e);
		return smooth(k, 4); }();
	{ tim t{}; put_in(cord(A, p, 0.0175f, 0.16f, 62.0f, &t), t); }
	// 十字绑的麻绳：露在外头的那几个交叉
	static const float X[][3] = {{1.74f, 0.402f, 0.036f}, {2.24f, 0.413f, 0.012f}};
	for (int i = 0; i < 2; i++) { const v3 c = ramp(X[i][0], 0, X[i][1]); if (dot(p - c, p - c) > 0.16f) continue;
		static const std::vector<v3> K[2][6] = {{knot_over(1.74f, 0.402f, 0.036f, -0.078f, 0.80f, 0.088f, 0.078f, -0.024f), knot_over(1.74f, 0.402f, 0.036f, -0.078f, 0.80f, 0.088f, 0.078f, 0.000f), knot_over(1.74f, 0.402f, 0.036f, -0.078f, 0.80f, 0.088f, 0.078f, 0.024f), knot_over(1.74f, 0.402f, 0.036f, -0.078f, -0.80f, 0.088f, 0.078f, -0.024f), knot_over(1.74f, 0.402f, 0.036f, -0.078f, -0.80f, 0.088f, 0.078f, 0.000f), knot_over(1.74f, 0.402f, 0.036f, -0.078f, -0.80f, 0.088f, 0.078f, 0.024f)}, {knot_over(2.24f, 0.413f, 0.012f, -0.080f, 0.80f, 0.086f, 0.080f, -0.024f), knot_over(2.24f, 0.413f, 0.012f, -0.080f, 0.80f, 0.086f, 0.080f, 0.000f), knot_over(2.24f, 0.413f, 0.012f, -0.080f, 0.80f, 0.086f, 0.080f, 0.024f), knot_over(2.24f, 0.413f, 0.012f, -0.080f, -0.80f, 0.086f, 0.080f, -0.024f), knot_over(2.24f, 0.413f, 0.012f, -0.080f, -0.80f, 0.086f, 0.080f, 0.000f), knot_over(2.24f, 0.413f, 0.012f, -0.080f, -0.80f, 0.086f, 0.080f, 0.024f)}};
		for (int j = 0; j < 6; j++) { tim t{}; const float r = cord(K[i][j], p, 0.0120f, 0.0f, 80.0f + 2.0f * (6 * i + j), &t); put_in(r, t); }
	}
	// 石头腰上那一圈：顺着方石头自己的截面走，从后头打个结，断头搭在坡上
	static const std::vector<v3> B = []() { ash f; aim(f, 0, 0, 0); f.at = ramp(BU, BY, BZ); swing(f, f.at, 0, 0, -29.0f, V(0, 0, 0)); swing(f, f.at, 13.0f, 6.0f, 0, V(0, 0, 0)); const float Y = 0.322f, Z = 0.352f, g = 0.05f, x = -0.150f; std::vector<v3> k; static const float C[][2] = {{0, 1}, {0.55f, 1}, {1, 1}, {1, 0.4f}, {1, -0.4f}, {1, -1}, {0.4f, -1}, {-0.4f, -1}, {-1, -1}, {-1, -0.4f}, {-1, 0.4f}, {-1, 1}, {-0.55f, 1}, {0, 1}};
		for (const float* e : C) { const float m = std::fabs(e[0]) > 0.99f && std::fabs(e[1]) > 0.99f ? g * 0.5f : 0.0f; k.push_back(f.at + f.ax * x + f.ay * (e[1] * (Y - m)) + f.az * (e[0] * (Z - m))); } return smooth(k, 4); }();
	{ tim t{}; put_in(cord(B, p, 0.0175f, 0.0f, 70.0f, &t), t); }
	static const std::vector<v3> T = smooth({ramp(BU - 0.05f, BY + 0.335f, BZ + 0.02f), ramp(BU - 0.24f, BY + 0.345f, BZ + 0.05f), ramp(BU - 0.46f, BY + 0.24f, BZ + 0.10f), ramp(BU - 0.60f, 0.12f, BZ + 0.13f), ramp(BU - 0.76f, -0.005f, BZ + 0.07f), ramp(BU - 0.98f, -0.018f, BZ + 0.13f)}, 5);
	{ tim t{}; put_in(cord(T, p, 0.0175f, 0.14f, 76.0f, &t), t); }
	return d;
}
static float hemp(v3 p) { tim q; float d; which(p, &q, &d); return q.t > 60.0f ? 1.05f : 0.56f; }       // 麻绳比木头浅
static float damp_at(v3 p, const tim& q) { return q.t > 60.0f ? 0.30f : clampf(0.44f - 0.14f * step01(0.10f, 1.00f, p.y) + 0.07f * gn(p * 5.0f, 42), 0.25f, 0.50f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f || q.t > 60.0f ? d : cracks(d + 0.0050f * gullies(q), q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
#define WOODRUNS 0.45f
static const crack CRACK[] = {{norm(V(0.30f, 0.90f, 0.10f)), 0.95f, 0.030f, 0.9f, 541}};
static const seam SEAM[] = {{0.70f, 0.012f, 0.014f, 571}, {1.28f, 0.012f, 0.014f, 572}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define WOODTONE hemp(p)
#include "masonry_skin.hpp"
