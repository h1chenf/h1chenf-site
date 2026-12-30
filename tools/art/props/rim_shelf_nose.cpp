// 水边·薄石檐，往外伸一截的那块：当中一条石舌头伸到水里去，三层石头一层比一层低、一层比一层长，断头各歪各的；走到头隔一道水还有一块，只露个顶。
// 水从两边把它底下掏空了，前半截裂开沉下去一点。两边的檐子短。后头那级石层长长一条，当中断开一道口，右边那截沉了。
// 接口跟 rim_shelf 一样。人踩的面是 y = 0，水面在 -0.60，底下做到 -1.0，插在水里。
#include "core.hpp"
static const box BOX = {{-2.24f, -1.06f, -1.30f}, {2.24f, 0.50f, 4.90f}};
#define LIPS \
	{-2.40f, -1.34f, 1.48f, 0.000f, 0.030f, -0.20f, 0.20f, 31}, \
	{ 0.98f,  1.52f, 1.22f, 0.000f, 0.010f,  0.24f, 0.22f, 32}, \
	{ 1.545f, 2.40f, 1.50f, 0.030f, 0.080f,  0.16f, 0.18f, 33},
#define FALLS \
	{{-1.30f, -0.640f, 1.78f}, {0.24f, 0.085f, 0.16f},  0.36f,  0.18f,  0.18f, 41, 0.012f}, \
	{{ 1.12f, -0.610f, 1.90f}, {0.19f, 0.095f, 0.14f}, -0.50f, -0.16f,  0.22f, 42, 0.010f}, \
	{{ 1.36f, -0.660f, 2.26f}, {0.12f, 0.060f, 0.10f},  0.80f,  0.20f, -0.10f, 43, 0.010f}, \
	{{-0.86f, -0.590f, 3.02f}, {0.15f, 0.080f, 0.12f},  0.20f,  0.14f,  0.20f, 44, 0.010f}, \
	{{-1.66f,  0.105f, -0.90f}, {0.12f, 0.060f, 0.09f},  0.60f,  0.10f,  0.18f, 45, 0.010f},
#define OFF 58.3f
#define SCAN_X 6.8f
#define SCAN_Y 1.9f
#define HARD(p) std::fmax(bell(p.x + 0.35f + 0.06f * gn(p * 2.0f, 69), 0.42f), 0.8f * bell(p.x - 1.24f, 0.16f))
#define LEDGE(x) (0.30f * bell(x + 0.35f, 0.70f))
#define TIERS 0.088f, 0.285f
#define UPPER(x) (0.9f * step01(1.12f, 1.40f, x) + 0.9f * step01(-1.60f, -1.82f, x) + 0.9f * step01(-0.40f, -0.30f, x) * step01(0.12f, 0.00f, x))          // 上头那级长长一条，当中断开一道口
#define TILT(x) (x > -0.2f ? -0.050f - 0.050f * (x + 0.2f) : 0.0f)          // 断口右边那截沉下去一点
#define CRACKS {norm(V(0.90f, 0.05f, 0.36f)), 0.30f, 0.03f, 0.8f, 341}, {norm(V(0.30f, 0.10f, 0.94f)), 2.86f, 0.05f, 0.7f, 351}, {norm(V(0.88f, 0.0f, -0.42f)), -0.90f, 0.06f, 0.6f, 361}
#include "cave.hpp"
#define OWN_ROCK
#include "rim_shelf.hpp"
// 舌头：u 顺着往外、v 横着；一层一层的顶多高、多厚、探到多远、半宽、往哪边错
struct tongue { float y, thick, u, w, c, lean, tip; int s; };
static const tongue TG[] = {
	{-0.006f, 0.150f, 1.98f, 0.92f,  0.02f, 0.10f,  0.000f, 1},
	{-0.150f, 0.200f, 2.74f, 0.80f,  0.12f, -0.30f, 0.010f, 2},
	{-0.340f, 0.170f, 3.36f, 0.70f, -0.10f, 0.42f, -0.030f, 3},
	{-0.490f, 0.300f, 4.06f, 0.46f,  0.10f, -0.20f, 0.045f, 4},
};
static const v3 AXIS = V(-0.30f, 0.0f, 1.0f);                                          // 从哪儿伸出去
static inline float along(v3 p) { return 0.9701f * (p.z - AXIS.z) + 0.2425f * (p.x - AXIS.x) + 1.0f; }
static inline float across(v3 p) { return 0.9701f * (p.x - AXIS.x) - 0.2425f * (p.z - AXIS.z); }
static float own_rock(v3 p) {
	if (p.z < 0.80f) return 9.0f;
	const v3 q = p + V(gn(p * 1.7f, 61), 0.3f * gn(p * 1.7f + V(9, 0, 0), 62), gn(p * 1.7f + V(0, 9, 0), 63)) * 0.05f;
	const float u = along(q), v = across(q); float d = 9.0f;
	for (const tongue& t : TG) {
		const float sunk = u > 2.86f && t.s > 2 ? 0.030f + 0.030f * (u - 2.86f) : 0.0f;                    // 过了那道横缝，前半截沉下去一点
		const float top = t.y + t.tip * v - sunk + 1.4f * skinny(p.x, p.z) + (t.s > 1 ? 0.8f * peel(p.x + 3.0f * t.s, p.z) : peel(p.x, p.z)), under = top - p.y;
		const float st = strata(p.y + 0.02f * q.x, q, 0.060f, 430 + t.s, 0.5f), fc = facets(q * V(1, 0.7f, 1), 0.32f, 440 + t.s), chip_ = 0.018f * facets(q, 0.10f, 450 + t.s);
		const float wide = t.w * (1.0f - 0.16f * sat((u - 1.6f) / 1.6f)) + 0.10f * gn(V(u * 1.5f, 0.3f, 2.0f * t.s), 455);
		const float front = u - t.u - t.lean * v - 0.12f * gn(V(v * 1.8f, 0.2f, 2.0f * t.s), 456) - 0.075f * fc - 0.045f * st + chip_, side = std::fabs(v - t.c) - wide - 0.060f * fc - 0.040f * st + chip_;
		d = std::fmin(d, smax(smax(front, side, 0.020f) * 0.90f, smax(-under * 0.95f, (under - t.thick - 0.02f * gn(V(q.x * 2.0f, 0.6f, q.z * 2.0f), 67)) * 0.85f, 0.012f), 0.016f));
	}
	// 底下托着的：水掏进去一圈，越靠水面越细
	const float neck = 0.17f + 0.10f * bell(p.y + 0.56f, 0.12f) + 0.05f * gn(p * V(1.6f, 3.0f, 1.6f), 457), foot = smax(u - 3.62f + neck, std::fabs(v) - 0.66f + neck, 0.05f) - 0.05f * facets(q, 0.28f, 458) - 0.055f * strata(p.y + 0.02f * q.x, q, 0.075f, 460, 0.6f);
	d = std::fmin(d, smax(foot * 0.85f, p.y + 0.20f, 0.02f));
	// 隔一道水，还有一块
	const v3 w = into(p - V(0.66f, -0.70f, 4.50f), 0.55f, 0.08f, 0.10f);
	d = std::fmin(d, smax(brick(w, V(0.34f, 0.150f, 0.24f), 0.02f) - 0.05f * facets(w, 0.26f, 459), std::fabs(w.x + 0.5f * w.z) - 0.30f, 0.02f));
	return std::fmax(d, 0.86f - p.z);
}
static bool own_turn(v3& p, v3& n) { return false; }
