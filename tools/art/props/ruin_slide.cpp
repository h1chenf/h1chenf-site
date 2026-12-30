// 石头滑道：采下来的大石头要放到坡底下去，人贴着石坎拿碎石垫出一道坡，横着埋一排圆木，上头顺着放两根粗木头当轨，石头拿绳子拽着慢慢往下溜。
// 最后这一块溜到半道绳子断了，一头撞断了轨，栽在那儿，再没人管。绳子还有几道缠在坡顶那块石头上，石头腰上让绳子勒出一道一道的沟。
// 影子：左头一块天然的石坎，顶上一个拴绳的石头疙瘩；一道长坡往右下去；坡腰上歪着一块方石头，前头翘起一截断轨。坡面朝右上，整条接得到光；圆木只露七八厘米，别露成台阶。
#include "core.hpp"
static const box BOX = {{-3.16f, -0.14f, -1.20f}, {2.86f, 2.66f, 1.62f}};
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
enum { BLOCK = 9851, HORN = 9852, SILL = 9853 };
#include "rubble.hpp"

// 坡：u 顺着往下走了几米，up 离坡面多高，z 朝镜头
static const float X0 = -1.98f, Y0 = 1.62f, DC = 0.92718f, DS = 0.37461f;                         // 坡顶在哪、坡多陡（二十二度）
static v3 ramp(float u, float up, float z) { return V(X0 + u * DC + up * DS, Y0 - u * DS + up * DC, z); }
static const float BU = 2.16f, BY = 0.452f, BZ = 0.02f;                                           // 方石头的正中
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed == BLOCK) {
		const float a = std::fabs(q.x) / s.r.x, b = std::fabs(q.y) / s.r.y, c = std::fabs(q.z) / s.r.z;      // 每面拿镐斜着剔过一遍
		const v3 f = c >= a && c >= b ? V(q.x, q.y, 1.3f) : (a >= b ? V(q.z, q.y, 5.1f) : V(q.x, q.z, 9.7f));
		const float w = (f.x * 0.36f + f.y * 0.93f) / 0.046f + 0.9f * gn(V(f.x * 3.0f, f.y * 3.0f, f.z), 751), k = w - std::floor(w);
		d += 0.0070f * std::pow(1.0f - std::fabs(2.0f * k - 1.0f), 1.5f) * step01(-0.45f, 0.20f, gn(V(std::floor(w) * 1.37f, (f.x * 0.93f - f.y * 0.36f) * 4.0f, f.z), 752)) + 0.010f * facets(u, 0.22f, 753);
		return smax(d, 0.026f - std::hypot(q.x + 0.150f + 0.010f * gn(u * 4.0f, 754), std::fmin(d + 0.012f, 0.0f)), 0.006f);      // 腰上凿一圈浅沟，勒绳子的
	}
	if (s.seed == HORN) {                                                                         // 拴绳的石头：绳子往坡底下拽，只在背着坡的那半边勒进去，一道一道的沟
		const float y = q.y + 0.02f, an = std::atan2(q.z, q.x), back = sat(0.35f - 0.65f * std::cos(an - 0.15f)), w = y / 0.047f + 0.30f * std::sin(an + 1.0f) + 0.25f * gn(V(std::cos(an), y * 6.0f, std::sin(an)), 756), k = w - std::floor(w), band = step01(0.17f, 0.06f, std::fabs(y));
		d += 0.045f * facets(u, 0.30f, 758) + back * band * 0.085f + 0.0135f * std::pow(std::sin(3.14159f * k), 2.0f) * step01(0.15f, 0.08f, std::fabs(y)) * (0.25f + 0.75f * back);
		return d;
	}
	if (s.seed >= SILL && s.seed < SILL + 6) return d + 0.030f * facets(u, 0.46f, 759) + 0.012f * facets(u, 0.17f, 760) + 0.022f * std::pow(std::fabs(gn(V(u.x * 0.7f, u.y * 6.0f, u.z * 0.7f + s.seed), 761)), 1.5f);      // 天然的石坎：大断面，一层一层
	return d;
}
static ash& boulder(v3 at, v3 r, int seed, float yaw, float pitch, float roll) {                    // 碎石坡里半埋着的大石头，有一两个平面
	auto j = [&](int k) { return rnd1(k, seed) - 0.5f; };
	ash& s = crag(at, r, {{V(0.10f * j(1), 1, 0.25f * j(2)), r.y * 0.90f}, {V(0.3f * j(3), 0.25f * j(4), 1), r.z * 0.88f}, {V(1, 0.35f * j(5), 0.4f * j(6)), r.x * 0.90f}, {V(-1, 0.35f * j(7), 0.4f * j(8)), r.x * 0.90f}, {V(0, -1, 0.1f), r.y}, {V(0, 0.1f, -1), r.z}}, seed, yaw, pitch, roll);
	s.wear = 0.016f + 0.016f * rnd1(9, seed); s.tone = 0.86f + 0.16f * rnd1(10, seed); s.grime = 0.45f; return s;
}
static void lay() {
	// 左头的石坎：前后两大块天然的，拴绳的疙瘩长在上头
	{ ash& s = crag(V(-2.46f, 0.74f, -0.20f), V(0.64f, 0.98f, 0.84f), {{V(0.06f, 1, 0.10f), 0.900f}, {V(1, 0.05f, 0.10f), 0.560f}, {V(-1, 0.12f, 0.05f), 0.560f}, {V(-0.30f, 0.10f, 1), 0.800f}, {V(0, 0, -1), 0.76f}, {V(0, -1, 0), 1.0f}, {V(-0.72f, 0.70f, 0.20f), 0.930f}, {V(-0.70f, 0.05f, 0.72f), 0.840f}}, SILL, 6.0f, 0.0f, 3.0f); s.wear = 0.030f; s.tone = 0.88f; s.grime = 0.55f; }
	{ ash& s = crag(V(-2.26f, 0.50f, 0.80f), V(0.66f, 0.78f, 0.60f), {{V(0.16f, 1, 0.34f), 0.640f}, {V(1, 0.10f, 0.35f), 0.560f}, {V(-1, 0.18f, 0.22f), 0.560f}, {V(-0.16f, 0.22f, 1), 0.500f}, {V(0, 0, -1), 0.60f}, {V(0, -1, 0), 0.8f}, {V(0.62f, 0.30f, 0.72f), 0.600f}, {V(-0.45f, 0.75f, 0.50f), 0.660f}}, SILL + 1, -8.0f, 0.0f, -4.0f); s.wear = 0.030f; s.tone = 0.94f; s.grime = 0.55f; }
	{ ash& s = crag(V(-2.44f, 1.860f, -0.14f), V(0.46f, 0.50f, 0.42f), {{V(0.50f, 1, 0.20f), 0.330f}, {V(-0.30f, 1, -0.15f), 0.400f}, {V(0, -1, 0), 0.50f}, {V(-0.10f, 0.35f, 1), 0.330f}, {V(1, 0.45f, 0.10f), 0.350f}, {V(-1, 0.18f, 0.2f), 0.380f}, {V(0.6f, 0.2f, 0.8f), 0.375f}}, HORN, 14.0f, 0.0f, 13.0f); s.wear = 0.034f; s.tone = 0.90f; s.grime = 0.3f; }
	// 坡前头：几块大的垫脚，碎的往上填，朝哪边歪的都有（排齐了就成了砌的墙）
	static const float F[][9] = {{-1.36f, 0.20f, 1.34f, 0.44f, 0.36f, 0.36f, 18.0f, 12.0f, -14.0f}, {-0.62f, 0.10f, 1.28f, 0.30f, 0.22f, 0.27f, 52.0f, -8.0f, 21.0f}, {-1.46f, 0.80f, 1.06f, 0.27f, 0.19f, 0.24f, -32.0f, 20.0f, 27.0f}, {-0.94f, 0.55f, 1.10f, 0.33f, 0.20f, 0.25f, 24.0f, -14.0f, -24.0f}, {0.18f, 0.16f, 1.12f, 0.34f, 0.24f, 0.26f, -22.0f, 10.0f, -19.0f},
		{0.78f, 0.05f, 1.06f, 0.20f, 0.15f, 0.21f, 70.0f, 0.0f, 12.0f}, {-0.32f, 0.44f, 1.00f, 0.19f, 0.13f, 0.17f, -48.0f, 16.0f, 30.0f}, {-1.18f, 1.10f, 0.88f, 0.17f, 0.12f, 0.15f, 35.0f, -20.0f, -16.0f}, {0.42f, 0.42f, 0.92f, 0.15f, 0.10f, 0.13f, 10.0f, 20.0f, 34.0f}, {-0.60f, 0.84f, 0.90f, 0.13f, 0.09f, 0.12f, 80.0f, 0.0f, -28.0f}, {-1.72f, 0.44f, 1.30f, 0.20f, 0.15f, 0.17f, -60.0f, 24.0f, 40.0f}, {1.24f, 0.03f, 0.98f, 0.15f, 0.10f, 0.14f, 20.0f, 0.0f, -14.0f}, {-0.16f, 0.72f, 0.86f, 0.11f, 0.08f, 0.10f, -20.0f, 12.0f, 18.0f}, {-1.02f, 0.18f, 1.48f, 0.17f, 0.13f, 0.15f, 40.0f, 0.0f, 24.0f}};
	for (int i = 0; i < 14; i++) { ash& s = lump(V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), 9930 + i, F[i][6], F[i][7], F[i][8]); s.tone = 0.84f + 0.18f * rnd1(i, 9929); s.grime = 0.45f; }
	{	// 溜到半道的方石头：头朝下栽着，歪出去十来度
		ash& s = crag(ramp(BU, BY, BZ), V(0.50f, 0.325f, 0.36f), {{V(1, 0.04f, 0.05f), 0.480f}, {V(-1, 0.05f, -0.06f), 0.485f}, {V(0.03f, 1, 0.05f), 0.315f}, {V(-0.03f, -1, 0), 0.318f}, {V(0.03f, 0.05f, 1), 0.345f}, {V(0, 0.04f, -1), 0.350f}, {V(0.62f, 0.74f, 0.20f), 0.500f}, {V(-0.60f, 0.10f, 0.78f), 0.520f}, {V(0.55f, -0.60f, 0.58f), 0.560f}}, BLOCK);
		s.wear = 0.007f; s.tone = 0.88f; s.grime = 0.45f; swing(s, s.at, 0, 0, -27.5f, V(0, 0, 0)); swing(s, s.at, 13.0f, 0, 0, V(0, 0, 0));
	}
	boulder(V(2.30f, 0.17f, 0.34f), V(0.30f, 0.22f, 0.25f), 9871, 26.0f, 6.0f, -17.0f).wear = 0.010f;      // 早先滚到坡底的一块
	for (int i = 0; i < 10; i++) { const float r = 0.040f + 0.060f * sqr(rnd1(i, 9881)); falling(V(1.30f + 1.25f * rnd1(i, 9882), 0.35f + 0.09f * i, 0.45f + 0.75f * rnd1(i, 9883)), V(r * 1.4f, r * 0.75f, r), 9890 + i, 360.0f * rnd1(i, 9884)); }
	for (int i = 0; i < 8; i++) { const float r = 0.040f + 0.050f * sqr(rnd1(i, 9901)); falling(V(-1.9f + 2.4f * rnd1(i, 9902), 0.35f + 0.09f * i, 1.28f + 0.20f * rnd1(i, 9903)), V(r * 1.4f, r * 0.75f, r), 9910 + i, 360.0f * rnd1(i, 9904)); }
#ifndef UNSETTLED
	#include "settled/ruin_slide.inc"
#endif
}
static float soil(v3 p) {                                                                         // 碎石和泥垫的坡
	static const float M[][5] = {{-1.20f, 0.70f, 1.30f, 0.72f, 0.075f}, {0.70f, 0.50f, 1.10f, 0.75f, 0.060f}, {2.10f, 0.20f, 0.70f, 0.62f, 0.040f}};
	const float g = p.y > 0.6f ? 9.0f : mound(p, M), h = Y0 - 0.052f - std::fmax(p.x - X0, 0.0f) * (DS / DC), low = h - p.y, bump = 0.034f * gn(p * 2.3f, 771) + 0.014f * gn(p * 7.0f, 772);
	float d = smax(-low * DC, (p.z - 0.78f - 0.40f * std::fmax(low, 0.0f) - 0.16f * low * low) * 0.86f, 0.10f); d = smax(d, (-p.z - 0.84f - 0.20f * std::fmax(low, 0.0f)) * 0.94f, 0.08f); d = smax(d, (-p.x - 1.86f - 0.30f * sat((0.75f - p.z) / 0.5f)) * 0.9f, 0.10f);
	return smin(g, d + bump, 0.09f);
}
// ---------------- 木头和绳子 ----------------
static const float PITH[2] = {0.006f, -0.004f};
static const float RINGW = 0.0085f, RELIEF = 0.0040f;
static const knot KNOT[] = {{0.90f, 70.0f, 0.026f}, {2.05f, 200.0f, 0.022f}, {5.80f, 100.0f, 0.026f}, {11.2f, 60.0f, 0.024f}};
static const split SPLIT[] = {{88.0f, 0.10f, 1.50f, 0.0100f, 0.050f, 1}, {95.0f, 1.70f, 2.60f, 0.0080f, 0.045f, 2}, {84.0f, 5.10f, 6.70f, 0.0100f, 0.050f, 3}, {92.0f, 10.2f, 12.2f, 0.0095f, 0.050f, 4}, {86.0f, 15.1f, 16.6f, 0.0085f, 0.045f, 5}};
static const float S[][4] = {{0.22f, -0.82f, 0.94f, 0.074f}, {0.74f, -0.80f, 1.04f, 0.080f}, {1.30f, -0.84f, 0.92f, 0.070f}, {1.80f, -0.78f, 1.00f, 0.078f}, {2.94f, -0.82f, 0.96f, 0.076f}, {3.46f, -0.80f, 0.86f, 0.070f}, {4.02f, -0.84f, 0.92f, 0.078f}};      // 横着埋的圆木：在坡的哪儿、从哪儿到哪儿、多粗
#include "poles.hpp"
static float ends(const tim& q) {                                                                   // 锯口压平了，不然像海绵
	if (q.t > 14.95f && q.t < 28.9f) { const int i = std::min(6, std::max(0, (int)((q.t - 14.95f) / 2.0f))); const float z = q.t - 15.0f - 2.0f * i; return z < 0.02f || z > S[i][2] - S[i][1] - 0.03f ? 0.85f : 0.0f; }
	return (q.t > 9.9f && q.t < 10.03f) || (q.t > 14.36f && q.t < 14.9f) || q.t < 0.03f || (q.t > 4.9f && q.t < 5.03f) ? 0.85f : 0.0f;
}
#define CALM(q) ends(q)
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o; const v3 O = V(0, 0, 0);
		auto log = [&](v3 a, v3 b, float ra, float rb, float t0, int torn, int seed, float bow) { o.push_back({a, b, ra, rb, 0.0f, t0, torn, seed, true, O, O, bow}); };
		// 两根轨。前头那根让石头撞断了：上半截的断茬压在石头底下，下半截的断头翘起来
		log(ramp(-0.16f, 0.080f, 0.385f), ramp(2.40f, 0.040f, 0.420f), 0.088f, 0.084f, 0.0f, 1, 401, 0.012f);
		log(ramp(4.36f, 0.050f, 0.470f), ramp(2.60f, 0.330f, 0.560f), 0.086f, 0.080f, 5.0f, 1, 402, 0.010f);
		log(ramp(-0.10f, 0.082f, -0.400f), ramp(4.30f, 0.070f, -0.430f), 0.090f, 0.080f, 10.0f, 0, 403, 0.022f);
		// 横着埋的圆木，头伸出来长短不一
		for (int i = 0; i < 7; i++) log(ramp(S[i][0] + 0.05f * (rnd1(i, 411) - 0.5f), -0.060f, S[i][1]), ramp(S[i][0] + 0.10f * (rnd1(i, 412) - 0.5f), -0.056f, S[i][2]), S[i][3], S[i][3] * 0.94f, 15.0f + 2.0f * i, 0, 420 + i, 0.006f);
		log(ramp(2.44f, -0.055f, -0.80f), ramp(2.36f, -0.075f, 0.18f), 0.076f, 0.072f, 29.0f, 1, 431, 0.006f);      // 石头底下那根压断了，前半截栽出来
		log(V(0.60f, 0.185f, 1.34f), V(0.30f, 0.330f, 0.80f), 0.072f, 0.070f, 31.0f, 1, 432, 0.006f);
		return o;
	}();
	return P;
}
#include "ropes.hpp"
static const v3 HC = V(-2.44f, 1.860f, -0.14f);
static float extra(v3 p, float d, tim* q) {
	{ const v3 e = p - V(X0, Y0, 0); const float up = e.x * DS + e.y * DC, u = e.x * DC - e.y * DS; if (u > -0.2f && u < 4.5f && std::fabs(std::fabs(p.z) - 0.41f) < 0.12f && up > 0.02f && up < 0.30f) d = smax(d, up - 0.143f - 0.010f * gn(V(u * 1.6f, 0.5f, p.z > 0 ? 1.0f : 7.0f), 781) - (p.z > 0 && u > 2.3f ? 9.0f : 0.0f), 0.010f); }      // 轨的上头让石头磨平了
	auto put_in = [&](float r, const tim& t) { if (r < d) { d = r; if (q) *q = t; } };
	static const ash HF = []() { ash f; aim(f, 14.0f, 0.0f, 13.0f); return f; }();
	const v3 c = HC + HF.ay * (-0.035f) + HF.ax * 0.030f;
	{ tim t{}; put_in(coil(p, c, HF.ay, V(1, 0, 0), 0.352f, 3.0f, 0.0175f, 41.0f, &t), t); }
	static const std::vector<v3> A = smooth({HC + V(0.36f, -0.10f, 0.16f), HC + V(0.44f, -0.19f, 0.18f), ramp(0.05f, 0.03f, 0.10f), ramp(0.34f, 0.045f, 0.16f), ramp(0.62f, 0.030f, 0.10f), ramp(0.92f, -0.015f, 0.14f), ramp(1.14f, -0.020f, 0.07f)}, 5);
	{ tim t{}; put_in(cord(A, p, 0.0175f, 0.16f, 44.0f, &t), t); }
	// 石头腰上那一圈：顺着方石头自己的截面走，从后头打个结，断头搭在坡上
	static const std::vector<v3> B = []() { ash f; aim(f, 0, 0, 0); f.at = ramp(BU, BY, BZ); swing(f, f.at, 0, 0, -27.5f, V(0, 0, 0)); swing(f, f.at, 13.0f, 0, 0, V(0, 0, 0)); const float Y = 0.322f, Z = 0.352f, g = 0.05f, x = -0.150f; std::vector<v3> k; static const float C[][2] = {{0, 1}, {0.55f, 1}, {1, 1}, {1, 0.4f}, {1, -0.4f}, {1, -1}, {0.4f, -1}, {-0.4f, -1}, {-1, -1}, {-1, -0.4f}, {-1, 0.4f}, {-1, 1}, {-0.55f, 1}, {0, 1}};
		for (const float* e : C) { const float m = std::fabs(e[0]) > 0.99f && std::fabs(e[1]) > 0.99f ? g * 0.5f : 0.0f; k.push_back(f.at + f.ax * x + f.ay * (e[1] * (Y - m)) + f.az * (e[0] * (Z - m))); } return smooth(k, 4); }();
	{ tim t{}; put_in(cord(B, p, 0.0175f, 0.0f, 48.0f, &t), t); }
	static const std::vector<v3> T = smooth({ramp(BU - 0.05f, BY + 0.335f, BZ + 0.02f), ramp(BU - 0.24f, BY + 0.345f, BZ + 0.05f), ramp(BU - 0.46f, BY + 0.24f, BZ + 0.10f), ramp(BU - 0.60f, 0.12f, BZ + 0.13f), ramp(BU - 0.76f, -0.005f, BZ + 0.07f), ramp(BU - 0.98f, -0.018f, BZ + 0.13f)}, 5);
	{ tim t{}; put_in(cord(T, p, 0.0175f, 0.14f, 54.0f, &t), t); }
	return d;
}
static float hemp(v3 p) { tim q; float d; which(p, &q, &d); return q.t > 40.0f ? 1.05f : 0.56f; }       // 麻绳比木头浅
static float damp_at(v3 p, const tim& q) { return q.t > 40.0f ? 0.30f : clampf(0.56f - 0.22f * step01(0.10f, 1.40f, p.y) + 0.10f * gn(p * 5.0f, 42), 0.25f, 0.60f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f || q.t > 40.0f ? d : cracks(d + 0.0050f * gullies(q), q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
#define WOODRUNS 0.45f
static const crack CRACK[] = {{norm(V(0.30f, 0.90f, 0.10f)), 0.95f, 0.030f, 0.9f, 541}};
static const seam SEAM[] = {{0.70f, 0.012f, 0.014f, 571}, {1.28f, 0.012f, 0.014f, 572}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define WOODTONE hemp(p)
#include "masonry_skin.hpp"
