// 枯灰岗的坡（人身后，十六米宽、六米多高、九米深）：一整面惨白的灰土，左头低、右头高，一道长长的缓弧，什么也不长。
// 只有一道雨水冲出来的沟，从坡脚当中偏右往上裂，一根主干分成枝，枝再分成梢，窄窄的，沟壁是立着的：惨白的坡上像印着一棵黑的枯树，树冠往左歪。沟口摊着冲下来的灰和土块。
// 这是整面坡上唯一的东西，七成是空的，越看越空。沟窄、壁陡、坡面素，才是人跟前的坡；满坡是沟就成了缩小的大山（那一版放大了，是 far_c）。
// 原点在底边正中，埋 30 厘米；坡脚在 z 0，往后往上爬。
#include "core.hpp"
#define FLOOR_Y -0.30f
static const box BOX = {{-8.45f, -0.34f, -9.60f}, {8.45f, 6.95f, 1.05f}};
#include "cliff.hpp"
#include "scan.hpp"

static float line(const float (*n)[2], int m, float x) {        // 过这几个点的一条顺溜的弧（不在每个点上停一下，不然天际线一节一节的像毛虫）
	int k = 0; while (k < m - 2 && x > n[k + 1][0]) k++; auto sl = [&](int i) { return i <= 0 || i >= m - 1 ? 0.0f : (n[i + 1][1] - n[i - 1][1]) / (n[i + 1][0] - n[i - 1][0]); };
	const float w = n[k + 1][0] - n[k][0], f = sat((x - n[k][0]) / w), a = sl(k) * w, b = sl(k + 1) * w, p = n[k][1], q = n[k + 1][1]; return p + f * (a + f * (3 * (q - p) - 2 * a - b + f * (2 * (p - q) + a + b)));
}
static float crest(float x) { static const float n[][2] = {{-9.0f, 0.3f}, {-7.0f, 1.25f}, {-4.4f, 2.75f}, {-1.4f, 4.35f}, {1.6f, 5.55f}, {4.4f, 6.30f}, {6.2f, 5.95f}, {7.6f, 4.50f}, {9.0f, 1.9f}}; return line(n, 9, x) + 0.07f * gn(V(x * 0.7f, 0, 5), 31); }
static float slump(float x, float t) {                          // 右肩上滑下去一小块：上头一道弯弯的土坎，底下鼓出来一摊
	const float dx = x - 5.05f + 0.25f * gn(V(x * 1.3f, 0, t * 1.3f), 37), dt = t - 3.55f + 0.20f * gn(V(x * 1.3f, 4, t * 1.3f), 38), r = std::hypot(dx / 1.35f, dt / 1.75f); if (r > 1.6f) return 0;
	return -0.52f * step01(1.0f, 0.90f, r) * step01(-1.45f, 1.15f, dt) + 0.24f * step01(1.0f, 0.3f, std::hypot(dx / 1.25f, (dt + 1.75f) / 0.75f));
}
static float whole(float x, float t) {                          // 坡面：脚下缓缓地起，半腰最陡，顶上收圆
	const float u = sat((t + 0.7f) / 8.6f), s = mix(u * u * (3 - 2 * u), u, 0.40f);
	return mix(-0.14f, crest(x), s) + 0.20f * gn(V(x * 0.28f, 0, t * 0.33f), 33) * step01(0.0f, 2.0f, t) + 0.055f * gn(V(x * 1.1f, 0, t * 1.1f), 34) + slump(x, t) - 0.55f * std::fmax(t - 7.9f, 0.0f) - 0.35f * std::fmax(-0.3f - t, 0.0f);
}
// 沟：一根主干从坡脚往上，分枝，枝再分梢，窄窄的，壁是立着的。白土坡上看着就是一棵黑的枯树，树冠往左歪。每个点：横、往里、多深、半宽
struct vein { int n; float p[7][4]; };
static const vein V_[] = {
	{7, {{1.75f, -0.60f, 0.02f, 0.42f}, {1.30f, 0.80f, 0.44f, 0.25f}, {1.70f, 1.95f, 0.86f, 0.18f}, {1.15f, 3.20f, 1.05f, 0.14f}, {1.60f, 4.60f, 1.00f, 0.11f}, {1.35f, 6.10f, 0.92f, 0.10f}, {1.70f, 8.60f, 0.85f, 0.12f}}},
	{5, {{1.15f, 3.20f, 1.02f, 0.11f}, {0.40f, 4.00f, 0.84f, 0.09f}, {0.20f, 5.05f, 0.58f, 0.06f}, {-0.40f, 5.95f, 0.30f, 0.04f}, {-0.45f, 6.75f, 0.07f, 0.02f}}},
	{4, {{0.40f, 4.00f, 0.80f, 0.07f}, {-0.65f, 4.70f, 0.54f, 0.05f}, {-1.15f, 5.65f, 0.28f, 0.04f}, {-1.85f, 6.35f, 0.06f, 0.02f}}},
	{5, {{1.35f, 1.10f, 0.50f, 0.13f}, {0.40f, 1.85f, 0.58f, 0.10f}, {-0.30f, 2.95f, 0.52f, 0.07f}, {-1.25f, 3.80f, 0.34f, 0.05f}, {-1.75f, 4.85f, 0.08f, 0.02f}}},
	{4, {{-0.30f, 2.95f, 0.50f, 0.05f}, {-1.45f, 3.20f, 0.32f, 0.04f}, {-2.30f, 3.85f, 0.18f, 0.03f}, {-2.85f, 4.75f, 0.05f, 0.02f}}},
	{5, {{1.70f, 1.95f, 0.84f, 0.12f}, {2.45f, 2.85f, 0.72f, 0.09f}, {2.65f, 3.95f, 0.52f, 0.06f}, {3.30f, 4.90f, 0.30f, 0.04f}, {3.40f, 5.90f, 0.07f, 0.02f}}},
	{4, {{2.45f, 2.85f, 0.68f, 0.06f}, {3.45f, 3.45f, 0.42f, 0.05f}, {4.05f, 4.45f, 0.22f, 0.03f}, {4.85f, 5.15f, 0.06f, 0.02f}}},
	{4, {{1.60f, 4.50f, 0.86f, 0.06f}, {2.25f, 5.30f, 0.52f, 0.05f}, {2.45f, 6.15f, 0.26f, 0.03f}, {2.95f, 6.80f, 0.06f, 0.02f}}},
	{3, {{1.40f, 5.80f, 0.80f, 0.04f}, {0.80f, 6.45f, 0.26f, 0.03f}, {0.70f, 7.15f, 0.06f, 0.02f}}},
};
static float cutdown(float x, float t, float top, float* in) {  // 沟底那一溜和两边立着的壁；in = 离沟多近
	const float wx = x + 0.17f * gn(V(x * 1.0f, 0, t * 1.0f), 41) + 0.085f * gn(V(x * 2.7f, 0, t * 2.7f), 42) + 0.03f * gn(V(x * 7.0f, 0, t * 7.0f), 47), wt = t + 0.17f * gn(V(x * 1.0f, 7, t * 1.0f), 43) + 0.085f * gn(V(x * 2.7f, 7, t * 2.7f), 44) + 0.03f * gn(V(x * 7.0f, 7, t * 7.0f), 48); float y = top; *in = 0;
	for (int j = 0; j < 9; j++) {
		const vein& v = V_[j];
		for (int i = 0; i + 1 < v.n; i++) {
			const float *a = v.p[i], *b = v.p[i + 1], dx = b[0] - a[0], dt = b[1] - a[1], q = sat(((wx - a[0]) * dx + (wt - a[1]) * dt) / (dx * dx + dt * dt)), r = std::hypot(wx - a[0] - q * dx, wt - a[1] - q * dt); if (r > 1.6f) continue;
			const float w = mix(a[3], b[3], q) * (1.0f + 0.5f * gn(V((i + q) * 3.1f, j * 5.0f, wx > a[0] ? 3.0f : 0.0f), 45)), side = std::fmax(r - w, 0.0f), deep = mix(a[2], b[2], q);
			y = std::fmin(y, whole(a[0] + q * dx, a[1] + q * dt) - deep + 5.0f * side); *in = std::fmax(*in, step01(0.9f, 0.30f, r - w));
		}
	}
	return y;
}
#include "gully.hpp"
static float env(const char* n, float d) { const char* e = getenv(n); return e ? (float)atof(e) : d; }
static const ground& LAND() {
	static const ground g = gullied(-8.60f, 8.60f, -1.20f, 9.60f, 0.045f, (int)env("GS", 40), env("GC", 0.006f),
		[](float x, float t) { float in; return cutdown(x, t, whole(x, t), &in) + 0.02f * fbm(V(x * 1.4f, 0, t * 1.4f), 4, 61); },
		[](float x, float y, float t) { float in; cutdown(x, t, 9, &in); return soilkind{1.0f + 0.4f * gn(V(x * 0.7f, 3, t * 0.7f), 63), env("GT", 4.2f) * (1.0f + 0.35f * gn(V(x * 1.1f, y * 1.1f, t * 1.1f), 69)), mix(0.40f, 0.03f, in), mix(env("GN", 1.6f), env("GI", 0.45f), in)}; },
		[](float x, float t) { return t < -0.55f; });
	return g;
}
struct clod_ { float x, t, w, l, yaw, up, back, side; };       // 沟口的土块：从沟壁上掉下来，顺着沟滚出来的
static std::vector<clod_> strew() {
	std::vector<clod_> o;
	for (int i = 0; i < 34; i++) {
		auto R = [&](int q) { return rnd(hsh(i, q, 9, 61)); }; const float q = R(0) * R(1), x = mix(1.75f, 1.35f, q) + mix(1.05f, 0.18f, sat(q * 2.5f)) * (2 * R(2) - 1), t = mix(-0.75f, 1.6f, q), size = 0.05f + 0.17f * R(3) * R(4);
		o.push_back({x, t, size, size * (0.6f + 0.35f * R(5)), 6.28f * R(6), size * (0.5f + 0.6f * R(7)), 0.8f * (R(8) - 0.4f), 0.9f * (R(10) - 0.5f)});
	}
	static const float far_[][3] = {{-5.35f, 0.15f, 0.34f}, {-5.85f, -0.25f, 0.17f}, {-4.90f, -0.35f, 0.12f}, {-2.30f, 1.55f, 0.15f}, {4.25f, 1.10f, 0.21f}, {4.75f, 0.55f, 0.13f}, {5.55f, 1.45f, 0.10f}, {-0.75f, 0.55f, 0.09f}, {6.55f, 0.10f, 0.16f}, {-3.60f, 2.80f, 0.09f}};      // 坡上零零落落几块，左脚下一堆三块
	for (int i = 0; i < 10; i++) { auto R = [&](int q) { return rnd(hsh(i, q, 5, 67)); }; const float z = far_[i][2]; o.push_back({far_[i][0], far_[i][1], z, z * (0.6f + 0.3f * R(1)), 6.28f * R(2), z * (0.55f + 0.4f * R(3)), 0.7f * (R(4) - 0.4f), 0.8f * (R(5) - 0.5f)}); }
	return o;
}
static const std::vector<clod_>& CLODS() { static const std::vector<clod_> c = strew(); return c; }
static float land(float x, float t) {
	auto fan = [&](float cx, float w, float h) { const float r = std::hypot((x - cx) / w, (t + 0.30f) / 0.95f) + 0.12f * gn(V(x * 1.5f, 5, t * 1.5f), 71); return h * step01(1.0f, 0.0f, r); };     // 沟里冲出来的灰，在沟口摊成一片
	const float y = smax(LAND().at(x, t), -0.13f + fan(1.65f, 1.9f, 0.32f), 0.09f); float o = y;
	for (const clod_& c : CLODS()) {
		const float dx = x - c.x, dt = t - c.t; if (dx * dx + dt * dt > sqr(c.w + c.l)) continue; const float k = std::cos(c.yaw), s = std::sin(c.yaw), u = dx * k + dt * s, v = -dx * s + dt * k;
		const float cut = 0.86f * std::fabs(u) / c.w + 0.55f * std::fabs(v) / c.l, e = std::fmin(std::fmin(1 - std::fabs(u) / c.w, 1 - std::fabs(v) / c.l), 1.12f - cut) * std::fmin(c.w, c.l); if (e > 0) o = std::fmax(o, std::fmin(y + c.up - c.back * v + c.side * u, y - 0.03f + 3.0f * e));
	}
	return o;
}
static float base(v3 p) {
	const float t = -p.z, y = land(p.x, t); float d = (p.y - y) * 0.50f;
	d += 0.010f * fbm(p * 1.9f, 3, 77);
	return smax(smax(d, std::fabs(p.x) - 8.38f, 0.05f), -9.40f - p.z, 0.05f);
}
static float fresh(v3 p) { return 0.0f; }
static const earth& MAIN() { static const earth c{coat("excavated_soil_wall", 0.42f, 1.0f, 15.0f, 0.2f, 0.5f, 1.0f, 0.5f), coat("dry_riverbed_rock", 0.40f, 1.0f, 55.0f, 0.3f, 0.1f, 0.9f, 0.5f), 0.55f, 0.88f}; return c; }
#include "dress.hpp"
extern "C" void prepare() {
	EDGE = 0.10f; SHUT = 0.06f; SLIM = 0.12f;
	quarry(BOX, {0.045f, 0.0175f, 2.4f, 420, 0.0020f, 0.080f, 2.2f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(0.10f, 0.70f, p.y); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("dry_riverbed_rock", 0.10f, 0.7f, 70.0f, 0.4f, 0.9f, 0.6f, 0.4f); return c; }
static const float TONE = 1.6f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
static float under(v3 p) { return 0.30f; }
static float wet_at(v3 p) { return 0.0f; }
#define OWN_SKIN
#include "soil.hpp"
#include "kernels.hpp"
#include "peek.hpp"
