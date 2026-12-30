// 弯层崖头（吊桥的右岸，四米宽、八米高）：石层整个给挤弯了，从右上头平着过来，到断口这边一路往下栽，一层套一层，像一叠压弯的纸。
// 硬的两道厚层顶出来；软的一道烂进去，是一条弯下去的黑带子，越往左下越宽。当中那道厚的从半腰往下整片滑掉了，露出里头一大面素的弯面。朝沟的断口是一刀往右下退的斜线。
// 原点在路中线、走路的面上，左边 x = -2 是断口，上沿往外探 10 到 20 厘米，正好接上桥的头一块板。桥桩压在崖沿后头 0.3 到 2.2 米，那一截台面是平的。
#include "core.hpp"
#define FLOOR_Y -8.60f
static const box BOX = {{-2.86f, -8.60f, -2.60f}, {2.66f, -0.44f, 3.05f}};
#include "cliff.hpp"
#define SIDE_U 0.45f
#include "scan.hpp"

// 弯的中心在右下头很远：r 是离中心多远（第几层），t 是沿着层走了多远
static const float CX = 2.6f, CY = -8.4f, R0 = 6.4f;
static inline void bent(v3 p, float& r, float& t) { const float x = (p.x - CX) + 0.06f * p.z, y = (p.y - CY) + 0.05f * p.z; r = std::sqrt(x * x * 0.86f + y * y) + 0.05f * gn(p * 0.6f, 71) + 0.015f * gn(p * 2.7f, 72); t = std::atan2(x, y) * R0; }
// 一层一层，从外往里：里头到多远、断口在哪儿（x）、断口往哪边歪、前脸 z
struct course { float r, x, lean, z; };
static const course C_[] = { {7.42f, -2.17f, -0.10f, 1.70f}, {7.06f, -1.92f, -0.20f, 1.24f}, {5.72f, -2.20f, -0.26f, 1.60f}, {5.30f, -1.70f, 0.0f, 1.10f}, {3.90f, -2.62f, 0.16f, 1.78f}, {3.62f, -2.05f, 0.0f, 1.36f}, {0.0f, -2.92f, 0.20f, 1.92f} };
static const plane RIGHT = thru(V(0.93f, 0.03f, 0.36f), V(1.60f, -2.0f, 1.62f));
static float ends(v3 p) { return std::fmax(out(p, RIGHT) + 0.40f * (notches(p.y + 0.7f, 1.45f, 225) - 0.4f), p.x - 2.12f - 0.34f * notches(p.y, 1.25f, 235)); }
static float courses(v3 z) {
	float r, t; bent(z, r, t); float d = 9, hi = 12.0f;
	for (const course& c : C_) {
		const int k = (int)(c.r * 10); const float w = 0.05f * gn(V(t * 0.7f, z.z * 0.8f, c.r), 311), s = r + 20.0f, a = notches(s, 0.38f, 320 + k) - 0.5f;
		const float left = (c.x - z.x - c.lean * (r - 0.5f * (c.r + std::fmin(hi, 8.2f))) - 0.20f * z.z * step01(0.6f, 1.8f, z.z) + 0.14f * a + 0.10f * (notches(z.z + 9.0f, 0.8f, 330 + k) - 0.5f)) * 0.92f;
		const float front = z.z - c.z + 0.05f * z.x + 0.035f * (z.y + 2.5f) - 0.20f * (notches(t + 40.0f + 0.4f * r, 1.75f, 340 + k) - 0.5f) - 0.05f * a;
		d = std::fmin(d, smax(smax(r - hi - 0.05f, c.r + w - r, 0.02f), smax(left, front, 0.025f), 0.025f)); hi = c.r;
	}
	return d;
}
static float broken(v3 p) {
	float r, t; bent(p, r, t); float g = 9; for (const course& c : C_) g = std::fmin(g, std::hypot(std::fabs(r - c.r) * 0.8f, std::fmax(p.x - c.x - 0.35f, 0.0f)) + 0.05f);
	g = std::fmin(g, std::fabs(ends(p)) + 0.12f);
	return sat(0.75f * step01(0.62f, 0.08f, g) + 0.4f * step01(0.24f, 0.44f, gn(p * V(0.6f, 0.8f, 0.6f) + V(3, 0, 1), 95)));
}
static const shards S = shatter(V(0, -4.4f, 0.0f), V(4.2f, 6.4f, 4.0f), norm(V(0.62f, 0.78f, 0.05f)), 7, {V(3.8f, 2.6f, 2.0f), V(0.42f, 0.30f, 0.34f), 0.035f, 4.0f, 0.12f, 0.12f}, 567, broken);
// 朝沟的那条边：不许一探一缩，涂黑了是一张侧脸（额头、鼻子、嘴缝、下巴）。整条边是一刀往右下退的斜线，每一层只差几厘米；缩得深的地方里头有整的石头顶着
static float edge_(float y) { const float u = -0.5f - y; return -2.20f + 0.155f * std::fmin(std::fmax(u, 0.0f), 5.2f) - 0.10f * std::fmax(u - 5.2f, 0.0f); }
// 最外头那一层，从半腰往下滑掉了：里头剩一大面素的弯面
static const plane TIP = thru(V(-0.74f, -0.67f, 0.05f), V(-2.02f, -1.66f, 0.5f));                                        // 最上头那层的尖角掰掉，不然影子像鸟嘴
static float form(v3 z) {
	float r, t; bent(z, r, t); float d = courses(z);
	const float cut = 0.90f * (t + 4.85f - 0.30f * (r - 6.4f) + 0.24f * (notches(z.z + 9.0f, 0.7f, 351) - 0.5f) + 0.28f * (notches(r + 9.0f, 0.46f, 353) - 0.5f));       // 垂直着石层断开的，断头是方的、厚的
	d = smax(d, -smax(smax(cut, 5.34f - r, 0.02f), r - 7.44f, 0.02f), 0.03f);
	d = smax(d, std::fmin(out(z, TIP) + 0.18f * (notches(z.z + 9.0f, 0.8f, 357) - 0.5f), r - 7.30f), 0.03f);
	const float e = edge_(z.y);
	d = std::fmin(d, smax((e + 0.035f + 0.025f * gn(z * 1.3f, 361) - z.x) * 0.97f, z.z - 1.02f - 0.10f * gn(z * 0.9f, 367), 0.03f));
	d = smax(d, (e - z.x) * 0.97f + 0.065f * (notches(r + 9.0f, 0.62f, 363) - 0.5f) + 0.045f * gn(V(z.y * 0.8f, 4, z.z * 0.4f), 369) + 0.040f * chips(z, 0.45f, 365), 0.02f);
	return smax(d, ends(z), 0.03f);
}
static float base(v3 p) {
	const v3 w = warped(p, 2.1f, 0.07f, 1);
	const float gone = 0.34f * sat(1.5f * notches(p.x + 60.0f + 0.12f * gn(p * 1.3f, 12), 0.90f, 347) - 0.55f);
	const float top = p.y - SHELF - 0.018f * gn(p * V(1.6f, 0, 1.6f), 9) + 0.12f * step01(1.62f, 2.4f, p.z) + gone * step01(1.62f, 1.76f, p.z + 0.05f * gn(p * 2.3f, 13));
	float d = cracked(w, S, form) + 0.07f * chips(p * V(0.8f, 0.8f, 1.0f), 1.25f, 21) + 0.04f * fbm(p * 0.62f, 2, 77);
	d = smax(d, top, 0.035f);
	return d;
}
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) {                       // 真崖的层理也跟着弯
	float r, t; bent(p, r, t); const float a = r < 3.76f ? -0.42f : t / R0, c = std::cos(a), s = std::sin(a); n = V(c * n.x - s * n.y, s * n.x + c * n.y, n.z);
	if (r < 3.76f) { const float e = -0.42f, u = std::cos(e), v = std::sin(e); return V(u * p.x - v * p.y, v * p.x + u * p.y, p.z); }                     // 最里头那一团离中心太近，跟着弯会拧成一把丝：只歪着，不弯
	return V(t, r - 7.8f - 0.6f, p.z);
}
static float fresh(v3 p) { return 0; }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }
#define LULL_ALL
#define LULL(p) V(mix(0.35f, 1.0f, step01(-1.0f, -1.9f, (p).y)), step01(-0.72f, -1.15f, (p).y), 1)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", -4.4f, V(82.0f, 5.4f, 0), V(79.5f, 5.0f, 0), V(83.0f, 5.5f, 0), 5.0f, 0.0f, 1.10f, 0.75f, 0.20f); return c; }
extern "C" void prepare() {
	SHUT = 0.13f; EDGE = 0.7f; SLIM = 0.16f;
	hew(BOX, {0.028f, 0.0105f, 2.6f, 500, 0.0011f, 0.100f, 1.5f}, base, [](v3 p, v3 n) {
		return (n.y > -0.25f ? 1.0f : 0.0f) * step01(1.30f, 1.70f, std::fmax(p.z, -p.x) + 4.0f * step01(-0.75f, -1.6f, p.y)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 35.0f, 0.3f, 1.7f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return std::fmax(SHELF - p.y, 0.0f); }
static float wetfoot(v3) { return 0.0f; }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
