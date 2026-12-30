// 雾里的枯岭（远景，一百一十米宽、四十米高、六十米深）：止步原、枯灰岗后头那一带的山。没有树的灰土山，雨水从山脚一根主沟往上分叉，枝再分梢，一直啃到山顶上，
// 背光一照，朝左的沟壁全黑、朝右的一线一线亮。最高的偏左，当中偏右给主沟啃出一个豁口；两边各有一条小沟。沟跟沟中间的脊是尖的。
// 不是照着画的，是按水往下流算出来的（gully.hpp）。先当近处的坡做过一版：满坡是沟，人站在跟前像巨人，所以放大六倍半搁到雾里去。
// 摆在 z -45 往后。原点在底边正中，山脚在 z 0，往后六十米。
#include "core.hpp"
#define FLOOR_Y -1.5f
#define BIG 6.5f                                          // 底下的数都照小的写，出来乘六倍半
static const box BOX = {{-54.9f, -2.2f, -61.6f}, {54.9f, 44.0f, 6.8f}};
#include "cliff.hpp"
#include "scan.hpp"

static float crest(float x) {                                  // 岗顶：不是一个圆包，是高高低低的一道，最高的在左边，当中偏右给主沟啃了一口
	static const float n[][2] = {{-9.0f, 2.7f}, {-8.0f, 3.3f}, {-6.4f, 4.7f}, {-4.4f, 4.45f}, {-2.5f, 6.05f}, {-0.5f, 5.45f}, {1.5f, 4.35f}, {3.1f, 5.0f}, {5.2f, 4.15f}, {7.0f, 3.1f}, {8.2f, 2.0f}, {9.0f, 1.6f}};
	int k = 0; while (k < 10 && x > n[k + 1][0]) k++;
	const float f = sat((x - n[k][0]) / (n[k + 1][0] - n[k][0])); return mix(n[k][1], n[k + 1][1], f * f * (3 - 2 * f)) + 0.12f * gn(V(x * 0.9f, 0, 5.0f), 31);
}
static float hill(float x, float t) {                          // 没有沟的坡面：脚下缓，半腰陡，到顶又缓
	const float u = sat((t + 0.7f) / 8.9f), s = mix(u * u * (3 - 2 * u), u, 0.42f);
	return mix(-0.17f - 0.010f * x, crest(x), s) + 0.10f * gn(V(x * 0.45f, 0, t * 0.5f), 33) - 0.60f * sqr(std::fmax(t - 8.0f, 0.0f)) - 0.55f * std::fmax(-0.25f - t, 0.0f);
}
// 大沟先划一道浅印子，水顺着它走，枝和梢自己长出来。每根：几个点（横、往里），多深
struct vein { int n; float p[7][2]; float deep; };
static const vein V_[] = {
	{7, {{1.00f, -0.40f}, {0.75f, 1.00f}, {1.30f, 2.30f}, {0.70f, 3.60f}, {1.35f, 5.00f}, {1.50f, 6.40f}, {1.70f, 7.60f}}, 0.45f},            // 主干，偏右；一路啃到岗顶上，啃出一个豁口
	{5, {{0.70f, 3.60f}, {-0.45f, 4.30f}, {-1.60f, 4.75f}, {-2.60f, 5.60f}, {-3.10f, 6.60f}}, 0.32f},                                          // 往左的大枝
	{4, {{1.30f, 2.30f}, {2.35f, 3.05f}, {3.20f, 4.30f}, {3.45f, 5.90f}}, 0.28f},                                                              // 往右的
	{4, {{0.75f, 1.00f}, {-0.55f, 1.75f}, {-1.75f, 2.40f}, {-2.90f, 3.60f}}, 0.22f},                                                           // 底下一根斜枝
	{3, {{-5.15f, -0.40f}, {-4.95f, 1.00f}, {-5.65f, 2.20f}}, 0.18f},                                                          // 左边一小棵
	{4, {{5.60f, -0.40f}, {5.90f, 1.30f}, {5.55f, 2.70f}, {6.05f, 4.20f}}, 0.24f},                                                              // 右边一小棵
};
static float drawn(float x, float t) {
	const float wx = x + 0.22f * gn(V(x * 0.8f, 0, t * 0.8f), 41) + 0.09f * gn(V(x * 2.3f, 0, t * 2.3f), 42), wt = t + 0.22f * gn(V(x * 0.8f, 7, t * 0.8f), 43) + 0.09f * gn(V(x * 2.3f, 7, t * 2.3f), 44); float o = 0;
	for (const vein& v : V_) for (int i = 0; i + 1 < v.n; i++) { const float dx = v.p[i + 1][0] - v.p[i][0], dt = v.p[i + 1][1] - v.p[i][1], q = sat(((wx - v.p[i][0]) * dx + (wt - v.p[i][1]) * dt) / (dx * dx + dt * dt)), r = std::hypot(wx - v.p[i][0] - q * dx, wt - v.p[i][1] - q * dt); o = std::fmax(o, v.deep * (1.0f - 0.5f * (i + q) / v.n) * step01(0.55f, 0.0f, r)); }
	return o;
}
static float strata(float y, float x) { return y + 0.035f * x + 0.10f * gn(V(x * 0.35f, y * 0.3f, 0), 51); }                       // 土里有几道硬一点的层，沟壁上略略鼓出来一条
static const float HARD[] = {1.05f, 1.95f, 2.28f, 3.42f, 4.30f};
static float hardband(float x, float y) { const float s = strata(y, x); float o = 0; for (int i = 0; i < 5; i++) o = std::fmax(o, bell(s - HARD[i], i == 2 ? 0.05f : 0.08f)); return o; }
#include "gully.hpp"
static float env(const char* n, float d) { const char* e = getenv(n); return e ? (float)atof(e) : d; }
static const ground& LAND() {
	static const ground g = gullied(-8.60f, 8.60f, -1.20f, 9.60f, 0.045f, (int)env("GS", 100), env("GC", 0.013f),
		[](float x, float t) { return hill(x, t) - drawn(x, t) + 0.05f * fbm(V(x * 1.4f, 0, t * 1.4f), 4, 61); },
		[](float x, float y, float t) {
			const float b = hardband(x, y), mid = step01(-4.6f, -2.8f, x) * step01(5.4f, 4.2f, x);                                      // 当中一大棵冲得深，两头浅：两个一样大的黑窝会像眼睛
			return soilkind{(1.0f - 0.55f * b) * mix(0.38f, 1.15f, mid) * (1.0f + 0.35f * gn(V(x * 0.7f, 3, t * 0.7f), 63)), env("GT", 1.55f) * (1.0f + 0.8f * b) * (1.0f + 0.28f * gn(V(x * 0.8f, y * 0.8f, t * 0.8f), 69)), std::fmax(mix(0.03f, 0.35f, step01(-0.10f, 0.22f, gn(V(x * 0.42f + 3.3f, 11, t * 0.42f), 67))), 0.30f * bell(x - 3.6f, 1.1f) * step01(2.6f, 1.4f, t))};
		},
		[](float x, float t) { return t < -0.05f; });
	return g;
}
static float land(float x, float t) {
	auto fan = [&](float cx, float w, float h) { const float r = std::hypot((x - cx) / w, (t + 0.15f) / 0.80f) + 0.10f * gn(V(x * 1.7f, 5, t * 1.7f), 71); return h * step01(1.0f, 0.0f, r); };     // 沟里冲出来的灰，在沟口摊成一片
	const float y = smax(LAND().at(x, t), -0.15f + fan(1.0f, 1.7f, 0.27f) + fan(-5.1f, 1.2f, 0.21f) + fan(5.75f, 1.1f, 0.20f), 0.07f);
	const float apron = mix(-0.14f, 0.15f, step01(-0.75f, 1.35f, t + 0.30f * gn(V(x * 0.5f, 9, 0), 73) + 0.10f * gn(V(x * 1.7f, 9, 0), 74))) + 0.03f * gn(V(x * 1.4f, 9, t * 1.4f), 75) - 0.30f * step01(1.2f, 2.6f, t);      // 坡脚一溜冲下来的浮灰，缓缓地收到地上：没有它，脚底下全是一颗一颗的尖牙
	return smax(y, apron, 0.22f);
}
static float base(v3 q) {
	const v3 p = q * (1.0f / BIG); const float t = -p.z, y = land(p.x, t);
	return smax(smax((p.y - y) * 0.62f, std::fabs(p.x) - 8.38f, 0.05f), -9.40f - p.z, 0.05f) * BIG;
}
static float fresh(v3 p) { return 0.0f; }
#define LULL(p) V(0.08f, 0.08f, 1.0f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", 24.0f, V(40.0f, 5.0f, 0), V(44.0f, 5.0f, 0), V(36.0f, 4.6f, 0), 6.0f, 14.0f, 2.2f, 0.60f, 0.34f); return c; }
extern "C" void prepare() {
	SHUT = 0.40f; EDGE = 0.0f; SLIM = 0.9f;
	hew(BOX, {0.40f, 0.17f, 2.2f, 12, 0.0032f, 0.9f, 12.0f}, base, [](v3 p, v3 n) { return n.y > -0.25f ? 0.6f : 0.0f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("excavated_soil_wall", 5.0f, 1.0f, 15.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 1.15f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
// 主美定的：山脊只许比山身亮一点点，不然缩小了一看是积雪。照得到光的地方颜色压深，细脊压得最狠，只有最上头三分之一放松些
static float unsnow(v3 p, float top) {
	const float lit = step01(-0.05f, 0.25f, dot(G.up(p, 0.14f), SUN)), broad = step01(0.0f, 0.40f, dot(MID.up(p, 2.2f), SUN)), high = step01(0.52f * top, 0.80f * top, p.y);
	return mix(1.0f, mix(0.12f, mix(0.24f, 0.55f, high), broad), lit);
}
static float tint(v3 p) {                                    // 隔着雾看：朝左深，沟底黑，几道硬土层比别处深一线
	const v3 n = MID.up(p, 0.9f), q = p * (1.0f / BIG);
	return unsnow(p, 37.0f) * (1.0f - 0.30f * step01(0.10f, 0.65f, -n.x)) * (1.0f - 0.35f * hardband(q.x, q.y)) * mix(0.55f, 1.0f, step01(-0.5f, 0.3f, jut(G, p, 1.8f)));
}
#define SHADE(p) tint(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
