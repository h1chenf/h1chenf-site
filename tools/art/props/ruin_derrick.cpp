// 倒了的人字架：采石场吊石头用的，两根六米多的长木头，头上绑在一起，叉开脚立着。左边那只脚齐根撕断了，整架往右倒，砸在它正要吊的那块石头上；
// 一只脚还戳在泥里，另一只脚连着断茬翘在半空。头上的滑轮掉在地上，绳子从头上松松地搭下来，另一头还捆着石头。
// 影子靠三样：左宽右尖、斜着穿过去的一个长三角，看得穿；几根横档歪的歪、掉的掉（齐了就是一架梯子）；底下一块方石头歪着顶住它。
// 别让它立着，立着像绞架；底下什么也不吊。
#include "core.hpp"
static const box BOX = {{-3.95f, -0.14f, -1.25f}, {3.95f, 3.02f, 1.45f}};
#ifndef CELL
#define CELL 0.0100f
#endif
#include "erode.hpp"
#define WOODY
#define EXTRA
#ifndef WASH
#define WASH 0.12f
#endif
#define NICKS 40
#include "rubble.hpp"

static const v3 FA = {-3.02f, 0.04f, 0.66f}, FB = {-2.42f, 1.60f, -0.46f}, HA = {3.42f, 2.44f, -0.02f}, HB = {3.30f, 2.20f, 0.10f};      // 两根长木头：前头那只脚、翘着的那只脚；两个头
static void lay() {
	// 正要吊的那块石头：四面劈方了，还没凿平，让架子砸得往左歪
	{ ash& s = crag(V(1.02f, 0.68f, 0.10f), V(0.60f, 0.72f, 0.50f), {{V(0.03f, 1, 0.02f), 0.660f}, {V(1, 0.05f, 0.03f), 0.560f}, {V(-1, 0.03f, 0.05f), 0.575f}, {V(0.02f, 0.04f, 1), 0.470f}, {V(0, 0, -1), 0.480f}, {V(0, -1, 0), 0.700f}}, 9401, 21.0f, -4.0f, 13.0f); s.tone = 0.86f; s.old = 0.4f; snap(s, V(-0.62f, 0.78f, 0.25f), 0.60f, 1.0f); }
	crag(V(1.55f, 0.10f, 0.46f), V(0.24f, 0.16f, 0.20f), {{V(0.2f, 1, 0.1f), 0.14f}, {V(0, -1, 0), 0.14f}}, 9402, 30.0f, 0.0f, -10.0f);      // 石头底下垫的
	// 断了的那只脚：坑里塞着的石头，让架子连根撬翻出来
	auto rock = [](float x, float y, float z, float r, int seed, float yaw, float roll) { crag(V(x, y, z), V(r * 1.3f, r * 0.8f, r), {{V(0.1f, 1, 0.1f), r * 0.68f}, {V(0, -1, 0), r * 0.70f}}, seed, yaw, 0.0f, roll); };
	rock(-3.30f, 0.09f, -0.22f, 0.20f, 9411, 20.0f, -8.0f); rock(-2.98f, 0.12f, -0.70f, 0.21f, 9412, 70.0f, 12.0f); rock(-3.62f, 0.10f, -0.62f, 0.17f, 9413, 120.0f, 5.0f); rock(-2.66f, 0.07f, 0.90f, 0.18f, 9414, -30.0f, -14.0f);
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.75f * sqr(rnd1(i, seed))); freed(crag(V(mix(x0, x1, rnd1(i, seed + 1)), 0.20f + 0.06f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.25f + 0.4f * rnd1(i, seed + 3)), r * (0.62f + 0.25f * rnd1(i, seed + 4)), r), {{V(0.1f, 1, 0), r * 0.6f}, {V(0, -1, 0.1f), r * 0.6f}}, seed + 10 + i, 360.0f * rnd1(i, seed + 5))); } };
	drop(8, -0.10f, 0.42f, 0.30f, 0.95f, 0.125f, 9420); drop(4, -3.60f, -3.10f, 0.15f, 0.60f, 0.100f, 9440);
#ifndef UNSETTLED
	#include "settled/ruin_derrick.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{1.05f, 0.15f, 0.95f, 0.85f, 0.080f}, {-3.10f, -0.45f, 0.75f, 0.65f, 0.130f}, {-3.05f, 0.62f, 0.55f, 0.50f, 0.100f}, {2.55f, 0.45f, 0.60f, 0.50f, 0.030f}};
	return mound(p, M);
}
// ---------------- 木头 ----------------
static const float PITH[2] = {0.008f, -0.006f};
static const float RINGW = 0.0105f, RELIEF = 0.0044f;
static const knot KNOT[] = {{1.10f, 60.0f, 0.040f}, {2.60f, 200.0f, 0.046f}, {4.10f, 100.0f, 0.036f}, {11.0f, 80.0f, 0.040f}, {13.2f, 240.0f, 0.042f}, {15.0f, 150.0f, 0.034f}};
static const split SPLIT[] = {{ 70.0f, 0.60f, 2.80f, 0.0100f, 0.090f, 1}, {200.0f, 2.40f, 5.20f, 0.0085f, 0.080f, 2}, {110.0f, 10.0f, 12.6f, 0.0100f, 0.085f, 3}, {250.0f, 12.4f, 15.2f, 0.0080f, 0.070f, 4}};
#include "poles.hpp"
#include "ropes.hpp"
static v3 onA(float t) { return mix(FA, HA, t); }
static v3 onB(float t) { return mix(FB, HB, t); }
static const float RUNG[][5] = {{0.085f, 0.115f, 0.072f, 0.20f, 0.22f}, {0.300f, 0.270f, 0.064f, 0.16f, 0.24f}, {0.660f, 0.690f, 0.050f, 0.22f, 0.15f}};      // 横档：在两根上的几成处、半径、两头各探出去多少
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o; const v3 no = V(0, 0, 0);
		o.push_back({FA, HA, 0.135f, 0.088f, 0.0f, 0.0f, 0, 9451, true, no, no, 0.055f});
		o.push_back({FB, HB, 0.128f, 0.086f, 0.0f, 9.6f, 2, 9452, true, no, no, 0.060f});                 // 脚上撕断了
		int i = 0;
		for (auto& r : RUNG) { const v3 a = onA(r[0]), b = onB(r[1]), t = norm(b - a), n = norm(cross(t, V(1, 0, 0))) * (0.115f + r[2]); o.push_back({a - t * r[3] + n, b + t * r[4] + n, r[2], r[2] * 0.86f, 0.0f, 20.0f + 2.2f * i, 0, 9460 + i, true, no, no, 0.012f}); i++; }
		// 当中一根只剩上头还绑着，下头那个扣烂了，耷拉下来
		{ const v3 b = onB(0.485f) + V(0.02f, 0.03f, 0.20f); o.push_back({b + V(-0.10f, 0.24f, -0.02f), b + V(0.34f, -1.22f, 0.12f), 0.058f, 0.052f, 0.0f, 28.0f, 0, 9470, true, no, no, 0.014f}); }
		o.push_back({V(-3.24f, -0.12f, -0.58f), V(-3.06f, 0.62f, -0.52f), 0.132f, 0.126f, 0.0f, 32.0f, 1, 9471, true, no, no, 0.004f});      // 断在坑里的那截脚
		return o;
	}();
	return P;
}
// 滑轮：一块厚木头掏了槽，当中一个轮子；歪在地上
static float pulley(v3 p, tim* q) {
	static const v3 C = V(2.02f, 0.150f, 0.62f), Z = norm(V(0.30f, 0.62f, 0.72f)), X = norm(V(0.92f, 0.10f, 0.0f) - Z * dot(V(0.92f, 0.10f, 0.0f), Z)), Y = cross(Z, X);
	const v3 e = p - C; const float x = dot(e, X), y = dot(e, Y), z = dot(e, Z), far0 = len(e) - 0.32f; if (far0 > 0.1f) return far0;
	if (q) *q = {36.0f + x, y, z};
	float shell = smax(smax(std::hypot(x / 0.215f, y / 0.135f) - 1.0f, -9.0f, 0.01f) * 0.13f, std::fabs(z) - 0.074f, 0.014f) + 0.003f * chips(p, 0.05f, 782);
	shell = smax(shell, -smax(std::fabs(z) - 0.024f, std::hypot(x, y) - 0.30f, 0.004f), 0.004f);
	const float r = std::hypot(x, y), wheel = smax(std::fabs(z) - 0.019f, r - 0.098f + 0.016f * step01(0.012f, 0.0f, std::fabs(z)), 0.004f), pin = smax(r - 0.018f, std::fabs(z) - 0.094f, 0.004f);
	return std::fmin(std::fmin(shell, wheel), pin);
}
static float extra(v3 p, float d, tim* q) {
	auto take = [&](float r, const tim& t) { if (r < d) { d = r; if (q) *q = t; } };
	{ tim t{}; const float r = pulley(p, &t); take(r, t); }
	static const v3 TA = norm(HA - FA), TB = norm(HB - FB);
	// 头上那一大把扣：两根一起缠着
	{ static const v3 c = mix(onA(0.925f), onB(0.915f), 0.5f), ax = norm(TA + TB), fr = norm(V(0, 0, 1) - ax * ax.z);
	  if (len(p - c) < 0.6f) { tim t{}; const float r = coil(p, c - ax * 0.02f, ax, fr, 0.178f, 8.0f, 0.0165f, 40.0f, &t); take(r, t); tim s{}; const float w = coil(p, c + ax * 0.03f, ax * -1.0f, fr, 0.206f, 4.0f, 0.0165f, 50.0f, &s); take(w, s); } }
	// 横档上的十字扣
	{ int i = 0; for (auto& g : RUNG) { const v3 a = onA(g[0]), b = onB(g[1]), t = norm(b - a), n = norm(cross(t, V(1, 0, 0)));
		const float ra = mix(0.135f, 0.088f, g[0]), rb = mix(0.128f, 0.086f, g[1]);
		if (len(p - a) < 0.5f) { const hitch h = tied(a, TA, a + n * (0.115f + g[2]), t, ra, g[2], 3); tim s{}; const float r = tie(h, p, 0.0125f, 56.0f + 4.0f * i, &s); take(r, s); }
		if (len(p - b) < 0.5f) { const hitch h = tied(b, TB, b + n * (0.115f + g[2]), t, rb, g[2], 3); tim s{}; const float r = tie(h, p, 0.0125f, 70.0f + 4.0f * i, &s); take(r, s); }
		i++; } }
	// 从头上松松搭下来的绳子，穿着滑轮，再在地上绕回去
	{ static const std::vector<v3> C1 = smooth({onA(0.915f) + V(0.0f, -0.16f, 0.10f), V(2.84f, 1.55f, 0.22f), V(2.52f, 0.92f, 0.36f), V(2.16f, 0.62f, 0.48f), V(1.84f, 0.70f, 0.58f), V(1.62f, 0.86f, 0.52f), V(1.545f, 0.93f, 0.34f), V(1.520f, 0.96f, 0.05f), V(1.480f, 0.97f, -0.24f)});
	  tim t{}; const float r = cord(C1, p, 0.0175f, 0.0f, 90.0f, &t); take(r, t); }
	{ static const std::vector<v3> C2 = smooth({V(1.46f, 0.90f, 0.66f), V(1.05f, 0.88f, 0.70f), V(0.66f, 0.78f, 0.80f), V(0.42f, 0.72f, 0.74f)});      // 石头腰上还勒着的那一圈，前头这半截
	  tim t{}; const float r = cord(C2, p, 0.0175f, 0.10f, 96.0f, &t); take(r, t); }
	{ static const std::vector<v3> C3 = smooth({V(2.02f, 0.165f, 0.64f), V(2.26f, 0.060f, 0.72f), V(2.52f, 0.020f, 0.62f), V(2.80f, 0.020f, 0.74f), V(2.96f, 0.020f, 1.00f), V(2.72f, 0.020f, 1.12f)});      // 穿着滑轮的那半截断绳
	  tim t{}; const float r = cord(C3, p, 0.0175f, 0.14f, 102.0f, &t); take(r, t); }
	return d;
}
static float damp_at(v3 p, const tim&) { return clampf(step01(0.36f, 0.03f, p.y + 0.07f * gn(p * 3.5f, 41)), 0.34f, 0.63f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); if (d > 0.05f || q.t > 39.0f) return d; return cracks(d + 0.0050f * gullies({q.t, q.a * 1.4f, q.b * 1.4f}), q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.62f, 0.10f, 0.70f)), 0.40f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.62f, 0.012f, 0.014f, 371}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float hemp(v3 p) { return frame(p).t > 39.0f ? 1.60f : 0.56f; }
#define WOODTONE hemp(p)
#include "masonry_skin.hpp"
