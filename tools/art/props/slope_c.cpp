// 滑下来的坡（人身后，十六米宽、六米多高、九米深）：下了几天雨，半座山坡整个滑了。
// 左半边没动，平平整整一大片，一直高到坡顶；从坡顶当中往右，齐刷刷往下错开一道两米多高的土坎，坎脸朝右，背光打在上头，是整面坡上唯一亮的一条。
// 滑下去的那半边裂成三大块，一块比一块低，每块都往后仰着（顶上还是原来的坡面，歪了）；再往右、往下全碎了，土块有棱有角地挤成一堆，漫到坡脚外头。
// 涂黑了看：左边一道顺溜的坡顶，走到当中咔嚓掉下去，后头跟着三个歪着的豁牙，越来越矮。
// 原点在底边正中，埋 30 厘米；坡脚在 z 0，往后往上爬。
#include "core.hpp"
#define FLOOR_Y -0.30f
static const box BOX = {{-8.45f, -0.34f, -9.60f}, {8.45f, 7.30f, 1.35f}};
#include "cliff.hpp"
#include "scan.hpp"

static float line(const float (*n)[2], int m, float x) {        // 过这几个点的一条顺溜的弧
	int k = 0; while (k < m - 2 && x > n[k + 1][0]) k++; auto sl = [&](int i) { return i <= 0 || i >= m - 1 ? 0.0f : (n[i + 1][1] - n[i - 1][1]) / (n[i + 1][0] - n[i - 1][0]); };
	const float w = n[k + 1][0] - n[k][0], f = sat((x - n[k][0]) / w), a = sl(k) * w, b = sl(k + 1) * w, p = n[k][1], q = n[k + 1][1]; return p + f * (a + f * (3 * (q - p) - 2 * a - b + f * (2 * (p - q) + a + b)));
}
static float crest(float x) { static const float n[][2] = {{-9.0f, 0.9f}, {-7.6f, 2.5f}, {-5.6f, 4.35f}, {-3.0f, 5.75f}, {-0.4f, 6.55f}, {1.8f, 6.40f}, {4.0f, 5.35f}, {6.2f, 3.70f}, {9.0f, 0.9f}}; return line(n, 9, x) + 0.09f * gn(V(x * 0.8f, 0, 5), 31); }
static float whole(float x, float t) {                          // 没滑以前的坡
	const float u = sat((t + 0.7f) / 8.6f), s = mix(u * u * (3 - 2 * u), u, 0.50f);
	return mix(-0.16f, crest(x), s) + 0.22f * gn(V(x * 0.36f, 0, t * 0.42f), 33) * step01(0.0f, 2.0f, t) + 0.06f * gn(V(x * 1.2f, 0, t * 1.2f), 34) - 0.55f * std::fmax(t - 7.9f, 0.0f) - 0.4f * std::fmax(-0.3f - t, 0.0f);
}
// 离那道土坎多远：右边滑下去的是正的。坎从坡顶当中起，往下弯着走到左前头的坡脚
static float away(float x, float t) {
	static const float n[][2] = {{-1.4f, -4.1f}, {0.0f, -2.55f}, {1.6f, -1.30f}, {3.4f, -0.45f}, {5.4f, 0.15f}, {7.4f, 0.60f}, {9.6f, 0.95f}};
	const float wx = x + 0.26f * gn(V(x * 0.8f, 1, t * 0.8f), 41) + 0.11f * gn(V(x * 2.3f, 1, t * 2.3f), 42), wt = t + 0.26f * gn(V(x * 0.8f, 5, t * 0.8f), 43) + 0.11f * gn(V(x * 2.3f, 5, t * 2.3f), 44);
	return (wx - line(n, 7, wt)) * mix(0.72f, 0.95f, step01(0.0f, 5.0f, wt));
}
// 三大块：左边从多远起、左头掉下去多少、往右一米翘起来多少
static const float SLAB[][3] = { {0.0f, 2.35f, 0.40f}, {2.35f, 2.55f, 0.30f}, {4.15f, 2.65f, 0.34f}, {5.45f, 2.75f, 0.10f} };
static int which_slab(float s) { int k = 0; while (k < 3 && s > SLAB[k + 1][0]) k++; return k; }
static float slab_top(float x, float t, float s, int k) {      // 第 k 块的顶面（原来的坡面掉下去、仰过来）
	const float up = step01(0.3f, 5.2f, t), tilt = SLAB[k][2] * mix(0.35f, 1.0f, up), toe = 0.62f * bell(t - 0.75f, 1.05f) + 0.22f * bell(t - 2.3f, 0.8f);        // 底下反而拱起来：上头滑下来的全挤在坡脚
	return whole(x, t) - SLAB[k][1] * mix(0.10f, 1.0f, up) + tilt * (s - SLAB[k][0]) + toe + 0.10f * gn(V(x * 0.6f, k * 7.0f, t * 0.6f), 47);
}
static float slid(float x, float t) {
	const float s = away(x, t); if (s < 0) return whole(x, t);
	const int k = which_slab(s); float y = slab_top(x, t, s, k); const float cs = s + 0.16f * gn(V(x * 1.4f, 3, t * 1.4f), 48);      // 坎脚底下堆着刮下来的碎土
	y = std::fmax(y, slab_top(x, t, SLAB[k][0], k) + 0.55f * step01(1.0f, 4.0f, t) - 0.95f * (cs - SLAB[k][0]));
	y = std::fmin(y, whole(x, t) + 0.55f); return mix(-0.20f, y, step01(8.35f, 6.3f, x + 0.35f * gn(V(x * 0.9f, 2, t * 0.9f), 49)));        // 右头收到地上
}
#include "gully.hpp"
static float env(const char* n, float d) { const char* e = getenv(n); return e ? (float)atof(e) : d; }
static const ground& LAND() {
	static const ground g = gullied(-8.60f, 8.60f, -1.40f, 9.60f, 0.045f, (int)env("GS", 24), env("GC", 0.005f),
		[](float x, float t) { return slid(x, t) + 0.02f * fbm(V(x * 1.4f, 0, t * 1.4f), 4, 61); },
		[](float x, float y, float t) { const float s = away(x, t); return soilkind{1.0f + 0.5f * gn(V(x * 0.7f, 3, t * 0.7f), 63), env("GT", 3.6f) * (1.0f + 0.30f * gn(V(x * 1.0f, y * 1.0f, t * 1.0f), 69)), mix(0.25f, 0.03f, step01(-0.5f, 0.1f, s)), mix(1.8f, 0.7f, step01(-0.3f, 0.3f, s))}; },
		[](float x, float t) { return t < -1.10f; });
	return g;
}
// 碎土块：坎脚、块跟块的缝里、最右头和坡脚，大的在上，越往下越小
struct clod_ { float x, t, w, l, yaw, up, back, side; };
static std::vector<clod_> strew() {
	std::vector<clod_> o;
	for (int i = 0; i < 620 && o.size() < 190; i++) {
		auto R = [&](int q) { return rnd(hsh(i, q, 9, 61)); }; const float x = mix(-4.2f, 8.1f, R(0)), t = mix(-1.0f, 7.4f, R(1)), s = away(x, t); if (s < 0.05f) continue;
		const int k = which_slab(s); const float in = s - SLAB[k][0], heap = std::fmax(std::fmax(0.9f * step01(0.75f, 0.10f, in), step01(5.2f, 6.0f, s)), step01(1.9f, 0.4f, t)); if (R(2) > heap) continue;
		const float size = mix(0.12f, 0.46f, step01(0.5f, 5.0f, t)) * mix(0.45f, 1.25f, R(3) * R(3)); o.push_back({x, t, size, size * (0.55f + 0.4f * R(4)), 6.28f * R(5), size * (0.35f + 0.5f * R(6)), 0.75f * (R(7) - 0.35f), 0.9f * (R(8) - 0.5f)});
	}
	return o;
}
static const std::vector<clod_>& CLODS() { static const std::vector<clod_> c = strew(); return c; }
static float land(float x, float t) {
	const float y = LAND().at(x, t); float o = y;
	const float wx = x + 0.05f * gn(V(x * 2.6f, 8, t * 2.6f), 51), wt = t + 0.05f * gn(V(x * 2.6f, 9, t * 2.6f), 52);
	for (const clod_& c : CLODS()) {
		const float dx = wx - c.x, dt = wt - c.t; if (dx * dx + dt * dt > sqr(c.w + c.l)) continue; const float k = std::cos(c.yaw), s = std::sin(c.yaw), u = dx * k + dt * s, v = -dx * s + dt * k;
		const float cut = 0.86f * std::fabs(u) / c.w + 0.55f * std::fabs(v) / c.l, e = std::fmin(std::fmin(1 - std::fabs(u) / c.w, 1 - std::fabs(v) / c.l), 1.12f - cut) * std::fmin(c.w, c.l); if (e < 0) continue;      // 六个角的块
		const float at = LAND().at(c.x, c.t); o = std::fmax(o, std::fmin(at + c.up - c.back * v + c.side * u + 0.03f * gn(V(x * 3.0f, 3, t * 3.0f), 53), y - 0.05f + 3.2f * e));
	}
	return std::fmax(o, -0.15f);
}
static float base(v3 p) {
	const float t = -p.z, y = land(p.x, t); float d = (p.y - y) * 0.50f;
	d += 0.012f * fbm(p * 1.9f, 3, 77);
	return smax(smax(d, std::fabs(p.x) - 8.38f, 0.05f), -9.40f - p.z, 0.05f);
}
static float fresh(v3 p) { return 0.0f; }
static const earth& MAIN() { static const earth c{coat("excavated_soil_wall", 0.42f, 1.0f, 15.0f, 0.2f, 0.5f, 1.0f, 0.5f), coat("brown_mud_03", 0.30f, 1.0f, 25.0f, 0.3f, 0.1f, 1.0f, 0.5f), 0.50f, 0.85f}; return c; }
#include "dress.hpp"
extern "C" void prepare() {
	EDGE = 0.10f; SHUT = 0.06f; SLIM = 0.12f;
	quarry(BOX, {0.045f, 0.0175f, 2.4f, 420, 0.0022f, 0.080f, 2.2f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(0.10f, 0.70f, p.y) * mix(0.25f, 1.0f, step01(-0.4f, 0.2f, away(p.x, -p.z))); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("brown_mud_03", 0.08f, 0.7f, 70.0f, 0.4f, 0.9f, 0.6f, 0.4f); return c; }
static const float TONE = 1.7f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
static float under(v3 p) {                                    // 坎脸上看得见土层：最上头一条带草根的黑土，底下一截浅的，再往下
	const float t = -p.z; float top = LAND().at(p.x, t); for (int i = 1; i < 4; i++) top = std::fmax(top, std::fmax(LAND().at(p.x - 0.13f * i, t), LAND().at(p.x - 0.09f * i, t + 0.09f * i)));
	return std::fmax(top - p.y, 0.0f) + 0.045f;
}
static float wet_at(v3 p) { const float s = away(p.x, -p.z); return 0.55f * step01(0.0f, 0.3f, s) * step01(2.4f, 0.4f, p.y + 0.5f * gn(p * 0.8f, 411)); }        // 滑下来的那堆，底下是湿的
#define OWN_SKIN
#include "soil.hpp"
#include "kernels.hpp"
#include "peek.hpp"
