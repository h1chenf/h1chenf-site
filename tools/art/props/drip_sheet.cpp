// 石幕：洞顶是斜的，水顺着斜坡往左下头淌，一路淌一路滴，结成一片薄薄的石头幕，像半张帆：右头刚起头只有一点，越往左挂得越长，左边那条直边最长，收在一根滴水的长尖上。
// 幕是折着的，刚离开洞顶还平，越往下折得越深，折边是利的；下沿顺着折子参差，几个折子头上垂着小尖。身上跟下沿平行着一道一道深浅的带，是一年一年往下长出来的。
// 当中崩掉一大片，豁口露着三指厚的断面。不是布：折子不匀、不垂直、不飘，豁口是脆断的。
// 三米宽、三米高，原点在长尖底下，上头带一块斜的洞顶。
#include "core.hpp"
static const box BOX = {{-1.86f, -0.06f, -0.74f}, {2.02f, 3.62f, 0.76f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_mite.hpp"
#include "cave_drip.hpp"
#include "cave_scan.hpp"

static const float X0 = -1.16f, X1 = 1.62f;                                        // 幕从哪儿到哪儿
static inline float left_x(float y) { return X0 + 0.24f * sqr(sat((2.42f - y) / 2.36f)) + 0.03f * gn(V(y * 2.0f, 0.3f, 0.3f), 24); }      // 左边那条边也不是直的，跟着长尖往里弯
static inline float under_y(float x, float z) { return 2.50f + 0.21f * x + 0.05f * gn(V(x * 1.3f, 0.3f, z * 1.3f), 26); }       // 洞顶底面多高：左低右高
static inline float hang(float x) { const float u = sat((X1 - x) / (X1 - X0)); return 0.05f + 1.98f * mix(u, u * u * (3 - 2 * u), 0.5f) * (1.0f + 0.20f * gn(V(x * 1.5f, 0.4f, 0.2f), 11)); }      // 挂下来多长
// 折子：一道一道的折线，左一下右一下，宽窄深浅都不匀。u 折到第几道（小数），返回往前往后偏几成（-1 到 1），near_ 离得最近的折边是第几道、多近
static inline float fold(float x, float down, int* near_, float* close) {
	const float u = 3.3f * x + 0.75f * gn(V(x * 1.4f, 1.0f, 0.3f), 13) + 0.30f * down * gn(V(x * 1.1f, down * 0.7f, 2.3f), 14) + 40.0f;
	const int i = (int)std::floor(u);
	auto at = [&](int k) { return k + 0.50f * (rnd1(k, 15) - 0.5f); };
	int k = u < at(i) ? i - 1 : u >= at(i + 1) ? i + 1 : i;
	const float a = at(k), b = at(k + 1), t = sat((u - a) / (b - a)), s = mix(t, t * t * (3 - 2 * t), 0.45f);
	auto out = [&](int q) { return (q & 1 ? 1.0f : -1.0f) * mix(0.30f, 1.0f, rnd1(q, 16)); };
	*near_ = t < 0.5f ? k : k + 1; *close = std::fmin(t, 1 - t) * (b - a) / 3.3f;
	return mix(out(k), out(k + 1), s);
}
static inline float sheet_z(float x, float y, int* near_, float* close) {
	const float down = std::fmax(under_y(x, 0) - y, 0.0f);
	return 0.05f + 0.10f * gn(V(x * 0.9f, 0.6f, 0.1f), 17) + (0.022f + 0.165f * std::pow(sat(down / 1.6f), 1.05f)) * fold(x, down, near_, close) + 0.05f * down * gn(V(x * 0.7f, y * 0.6f, 0.9f), 18);
}
static inline float low_y(float x, int near_, float close) {                        // 下沿：一折跟一折长短不一，差出一道坎；沿儿本身是圆滑的兜，不是撕出来的毛边
	const float jump = 0.34f * (rnd1(near_, 23) - 0.45f) * step01(0.0f, 0.040f, close) * sat(1.3f * (X1 - x) - 0.3f);
	return under_y(x, 0) - hang(x) - jump + 0.045f * gn(V(x * 2.6f, 0.7f, 0.5f), 20);
}
static const float TIP[][3] = {{-0.90f, 0.16f, 0.024f}, {-0.05f, 0.30f, 0.034f}, {0.10f, 0.10f, 0.020f}, {0.42f, 0.13f, 0.022f}, {0.74f, 0.22f, 0.026f}, {1.22f, 0.09f, 0.018f}};      // 折子头上滴出来的小尖：在哪、多长、多粗
// 豁口：从下沿崩进去的一大片，边是折线，不是弧；右边还有一小块
static float notch_d(v3 p) {
	const float a = std::fmax(std::fmax(dot(p - V(-0.74f, 0.9f, 0), norm(V(-1.0f, 0.22f, 0))), dot(p - V(-0.14f, 1.10f, 0), norm(V(1.0f, 0.46f, 0)))), dot(p - V(-0.45f, 1.50f, 0), norm(V(-0.30f, 1.0f, 0)))),
		b = std::fmax(std::fmax(dot(p - V(0.82f, 0, 0), norm(V(-1.0f, 0.12f, 0))), dot(p - V(1.02f, 1.95f, 0), norm(V(1.0f, 0.50f, 0)))), p.y - 2.10f);
	return std::fmin(a, b) + 0.075f * facets(V(p.x, p.y, 0.3f), 0.30f, 51) + 0.006f * facets(V(p.x, p.y, 0.3f), 0.06f, 52);
}
static const drip D[] = {                                                          // 左边收尾的长尖；洞顶上零星几根短的
	{V(-1.21f, 2.31f, 0.03f), 2.25f, 0.104f, 0.24f, 0.0f, 8, 0.0f, 61}, {V(-1.50f, 2.24f, 0.14f), 0.46f, 0.052f, 0.0f, 0.0f, 6, 0.0f, 62}, {V(0.60f, 2.78f, -0.26f), 0.44f, 0.050f, 0.0f, 0.0f, 6, 0.0f, 64}, {V(1.36f, 2.92f, 0.24f), 0.62f, 0.066f, 0.0f, 0.0f, 7, 0.46f, 65}};
static float grown(v3 p, on_mite* at = nullptr) {
	on_mite o{0, 0, 9, 1, 0, 0, 0};
	float d = 9.0f;
	const float down = under_y(p.x, 0) - p.y, in = std::fmax(left_x(p.y) - p.x, p.x - X1);
	if (in < 0.10f && std::fabs(p.z) < 0.50f && down < hang(p.x) + 0.45f) {
		int n; float c, q; int n2;
		const float x = clampf(p.x, X0, X1), z0 = sheet_z(x, p.y, &n, &c), h = 0.010f, gx = (sheet_z(x + h, p.y, &n2, &q) - sheet_z(x - h, p.y, &n2, &q)) / (2 * h), gy = (sheet_z(x, p.y + h, &n2, &q) - sheet_z(x, p.y - h, &n2, &q)) / (2 * h);
		const float along = sat(down / std::fmax(hang(x), 0.05f)), low = low_y(x, n, c), thick = mix(0.056f, 0.034f, along) + 0.012f * step01(0.03f, 0.0f, c) + 0.05f * step01(0.16f, 0.0f, down) + 0.020f * bell(p.y - low - 0.02f, 0.030f)
			+ 0.007f * gn(V(x * 2.0f, 11.0f * (p.y - low) + 1.2f * gn(V(x * 2.0f, p.y, 0.2f), 28), 0.6f), 29);          // 沿儿上卷着一道厚边；身上跟下沿平行着一棱一棱的
		const float face = std::fabs(p.z - z0) / std::sqrt(1.0f + gx * gx + gy * gy) - 0.5f * thick;
		float e = smax(face, (low - p.y) * 0.80f, 0.014f);
		e = smax(e, -notch_d(p) * 0.9f, 0.004f);
		e = std::fmax(e, std::fmax(in, -down - 0.12f));
		if (e < d) { o = {50 + (n & 7), along, 1, 1, x * 2.6f, 0, 0}; d = e; }
	} else d = std::fmax(0.05f, std::fmax(std::fmax(in, std::fabs(p.z) - 0.45f), down - hang(clampf(p.x, X0, X1)) - 0.40f) * 0.6f);
	for (const auto& t : TIP) {
		if (std::fabs(p.x - t[0]) > 0.16f) continue;
		int n; float c; const float y0 = low_y(t[0], 0, 9.0f), z0 = sheet_z(t[0], y0 + 0.02f, &n, &c), q = (y0 + 0.03f - p.y) / t[1], r = std::hypot(p.x - t[0], p.z - z0);
		if (r > 0.12f || q < -0.8f || q > 1.4f || notch_d(V(t[0], y0 + 0.05f, 0)) < 0.02f) continue;
		const float e = std::fmax((r - t[2] * std::pow(sat(1.0f - std::fmax(q, 0.0f)), 0.7f)) * 0.8f, (std::fabs(y0 + 0.03f - p.y - 0.3f * t[1]) - 0.7f * t[1]) * 0.8f);
		if (e < d) o = {58, sat(q), r, t[2], p.x * 2.6f, 0, 0};
		d = smin(d, e, 0.020f);
	}
	for (const drip& k : D) {
		if (std::hypot(p.x - k.at.x, p.z - k.at.z) > 2.6f * k.r + 0.16f) continue;
		on_drip g{0, 0, 9, 1, 0, 0}; const float e = drip_d(p, k, at ? &g : nullptr);
		if (at && e < d && g.i) o = {80 + g.i, g.t, g.r, g.R, g.ang, 0, 0};
		d = smin(d, e, 0.020f);
	}
	if (at) *at = o;
	return d;
}
static float bed(v3 p) { return p.y - 0.20f * p.x + 0.05f * gn(p * 0.6f, 71); }
static float roof(v3 p) {                                                          // 带着的那块洞顶：斜着的两三层，两头一层比一层短
	if (p.y < 1.85f) return 1.95f - p.y;
	const v3 w = p + V(gn(p * 1.4f, 1), 0.4f * gn(p * 1.4f, 2), gn(p * 1.4f, 3)) * 0.06f;
	const float b = bed(w);
	static const float L0[] = {-1.66f, -1.56f, -1.44f}, R0[] = {1.62f, 1.66f, 1.46f}, Z0[] = {0.46f, 0.42f, 0.52f};
	static const layer L[] = {{2.74f, false}, {2.775f, true}, {9.0f, false}};
	float d = pile(b, L, [&](int i) {
		const float j = 0.06f * facets(w * V(1, 0.4f, 1), 0.30f, 22 + i), z = std::fabs(w.z) - Z0[i] * (1.0f + 0.25f * gn(V(w.x * 1.2f, i * 2.0f, w.z > 0 ? 0.4f : 3.4f), 21));
		return smax(std::fmax(L0[i] - w.x + 0.3f * (b - 2.6f), w.x - R0[i] + 0.25f * w.z), z, 0.03f) * 0.85f + j;
	});
	d = std::fmax(d, (under_y(w.x, w.z) + 0.05f * facets(V(w.x, 0, w.z), 0.36f, 25) - w.y) * 0.85f);
	return std::fmax(d, p.y - 3.26f - 0.10f * p.x - 0.05f * facets(p * V(1, 0.3f, 1), 0.4f, 27));
}
static float shape(v3 p) { return smin(grown(p), roof(p), 0.028f); }
static const coat& MAIN() { static const coat c("rock_2", 0.40f, 1.10f, 0.0f, 0.7f, 0.6f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_08", 0.12f, 0.62f, 0.0f, 0.2f, 0.4f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return mix(0.26f, 1.0f, step01(0.015f, 0.05f, grown(p))); }
extern "C" void prepare() {
	const float c = QUICK ? 0.0095f : 0.0062f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.4f);
	redistance(G, 4);
	if (!DRY) knock(G, 110, 0.015f, 0.055f, 5, [](v3 p, v3 n) { return step01(0.02f, 0.05f, grown(p)); });
	keep_big(G, 0.02f, 300);
	redistance(G, 3);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float snapped(v3 p) {
	const float down = under_y(p.x, 0) - p.y;
	float r = down > 0.12f && p.x > X0 + 0.05f ? step01(0.010f, 0.003f, std::fabs(notch_d(p))) : 0.0f;
	on_drip g{0, 0, 9, 1, 0, 0};
	if (std::fabs(p.x - D[3].at.x) < 0.3f && drip_d(p, D[3], &g) < 0.02f) r = std::fmax(r, g.face);
	return r;
}
#define SNAPPED
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 9.90f, 0.05f, 0.8f, 141}};
static const seam SEAM[] = {{9.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.45f + 0.6f * gn(p * V(5.0f, 0.6f, 5.0f), 222) + 0.3f * step01(1.4f, 0.4f, p.y)); }
static float polish(v3 p) { return 0.45f * step01(0.05f, 0.02f, grown(p)); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.8f;
static const float PITS = 0.1f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
#define paint paint_grown
#define skin skin_grown
#include "cave_grown.hpp"
#undef paint
#undef skin
// 一年一年往下长的带：跟下沿平行，宽窄不一，深一道浅一道；往上越来越密、越来越淡
static inline float bands(v3 p) {
	const float up = p.y - (under_y(p.x, 0) - hang(p.x)) + 0.05f * gn(V(p.x * 2.2f, p.y * 1.1f, 0.4f), 31) + 0.015f * gn(V(p.x * 9.0f, p.y * 5.0f, 0.4f), 32), q = std::pow(std::fmax(up, 0.0f) + 0.02f, 0.80f);
	return (gn(V(0.3f, q * 9.0f, 0.7f), 33) + 0.65f * gn(V(0.3f, q * 27.0f, 0.7f), 34) + 0.35f * gn(V(0.3f, q * 71.0f, 0.7f), 35)) * mix(1.0f, 0.55f, sat(up / 1.8f));
}
static float on_sheet(v3 p) { on_mite a{0, 0, 9, 1, 0, 0, 0}; const float e = grown(p, &a); return a.i >= 50 && a.i < 60 ? step01(0.030f, 0.010f, e) : 0.0f; }
static float skin(v3 p) {
	const float d = skin_grown(p);
	if (d > 0.03f || d < -0.03f) return d;
	return d - on_sheet(p) * (1.0f - snapped(p)) * 0.0016f * bands(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = paint_grown(p, n, flow, ao, cave, edge);
	const float k = on_sheet(p);
	if (k > 0.01f) c.alb = c.alb * mix(1.0f, clampf(1.0f + 1.05f * bands(p), 0.40f, 1.75f), k * (1.0f - 0.5f * snapped(p)));
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
