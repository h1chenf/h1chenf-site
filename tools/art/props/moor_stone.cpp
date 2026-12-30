// 系船的石头：岸边一块天生的矮石头，上头薄、底下厚，靠顶让人凿穿了一个眼，缆绳从眼里穿过去、翻过顶上那道石梁再拴回来。
// 几十年的缆绳把石梁勒出三道槽，一道深两道浅，眼的上沿也磨豁了；挨着绳子的地方磨得发亮，别处照旧是雨打的老石头。
// 眼开在靠顶的正当中偏右，两边都是厚石头：开在尖头上就成了鱼眼睛。
#include "core.hpp"
static const box BOX = {{-0.74f, -0.14f, -0.42f}, {0.70f, 0.66f, 0.44f}};
#include "erode.hpp"

// 每个面：朝哪边（0 右，90 镜头）、往上仰多少、离轴心多远
static const plane H[] = {
	face( 176, 0.62f, 0.60f), face( 138, 0.40f, 0.46f), face(  95, 0.34f, 0.255f), face(  50, 0.36f, 0.400f), face(   6, 0.44f, 0.560f),
	face( -40, 0.40f, 0.42f), face( -84, 0.30f, 0.245f), face(-140, 0.36f, 0.43f),
	side(0.10f, 1.0f, 0.10f, 0.462f), side(0.42f, 1.0f, -0.06f, 0.500f), side(-0.55f, 1.0f, 0.16f, 0.430f), side(-0.14f, 1.0f, 0.75f, 0.440f),
	side(-0.12f, 1.0f, -0.85f, 0.445f),
};
static inline v3 bend(v3 p) { return p + V(gn(p * 2.6f, 1), 0.5f * gn(p * 2.6f + V(31, 0, 0), 2), gn(p * 2.6f + V(0, 47, 0), 3)) * 0.040f; }
static inline float lie(v3 q) { return q.y - 0.16f * q.x - 0.10f * q.z + 0.012f * gn(q * 3.4f, 71); }       // 岩层往右上翘十来度

// 眼：从前面右边斜着穿到后面，两头让绳子磨成喇叭口
static const v3 EYE = {0.110f, 0.318f, 0.0f};
static const v3 AXIS = norm(V(-0.14f, 0.07f, 1.0f));
// 绳子勒的沟：从眼里往哪个方向走（度，0 朝右，90 朝上）、多深、多宽
struct wornway { float deg, deep, wide; int seed; };
static const wornway ROPE[] = {{79, 0.030f, 0.0175f, 1}, {48, 0.017f, 0.0165f, 2}, {110, 0.011f, 0.0150f, 3}};
static float near_eye(v3 p) { return step01(0.32f, 0.14f, len(p - EYE)); }
static float eye_d(v3 p, float* out = nullptr) {                    // 离眼壁多远：负的在眼里
	v3 q = p - EYE; float a = dot(q, AXIS); v3 r = q - AXIS * a;
	float u = r.x * 1.0f, v = r.y;
	if (out) *out = a;
	return len(V(u * 0.92f, v * 1.08f, 0)) - 0.047f - 0.022f * sqr(clampf(std::fabs(a) / 0.13f, 0.0f, 1.3f)) - 0.004f * gn(p * 17.0f, 5);
}
static float worn(v3 p, float* shine) {                            // 沟吃进去多深；shine 是绳子磨得有多亮
	v3 q = p - EYE; float a = dot(q, AXIS); v3 r = q - AXIS * a;
	const v3 X = norm(V(1, 0, 0) - AXIS * AXIS.x), Y = cross(AXIS, X);
	float x = dot(r, X), y = dot(r, Y), d = 0, sh = 0;
	for (const wornway& w : ROPE) {
		float g = w.deg * 0.01745329f, c = std::cos(g), s = std::sin(g), l = c * x + s * y, off = -s * x + c * y + 0.0035f * gn(p * 9.0f, w.seed + 60);
		float on = step01(0.010f, 0.055f, l);
		off /= w.wide * (1.0f + 0.25f * step01(0.05f, 0.25f, l));
		d = std::fmax(d, w.deep * on * step01(1.35f, 0.15f, std::fabs(off)));
		sh = std::fmax(sh, on * step01(1.9f, 0.5f, std::fabs(off)));
	}
	if (shine) *shine = sh;
	return d;
}

struct lump { v3 at, r; float yaw, pitch, roll; };                  // 脚边压着的两块碎的
static const lump L[] = {
	{{-0.480f, 0.030f, 0.270f}, {0.110f, 0.080f, 0.090f}, 0.50f, 0.20f, -0.20f},
	{{ 0.100f, 0.000f, 0.325f}, {0.075f, 0.055f, 0.060f}, -0.60f, 0.15f, 0.25f},
};
static float base(v3 p) {
	v3 w = bend(p);
	float d = hull(w, H, 13, 0.055f);
	if (d < 0.12f && d > -0.20f) {
		float y = lie(p);
		d -= (0.020f * strata(y, p, 0.125f, 21, 0.80f) + 0.007f * strata(y + 0.03f, p, 0.042f, 22, 0.45f)) * (1.0f - 0.6f * near_eye(p));
		d += (0.018f * facets(p, 0.24f, 23) + 0.006f * facets(p + V(3, 0, 0), 0.090f, 24)) * (1.0f - 0.6f * near_eye(p));
	}
	d = smax(d, -eye_d(p), 0.022f);
	for (int i = 0; i < 2; i++) {
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.010f);
		if (h < 0.08f) h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i);
		d = std::fmin(d, h);
	}
	return d;
}
static float torn(v3) { return 0.0f; }
static float gutter(v3 p) { return step01(0.05f, -0.15f, p.x) * step01(0.10f, 0.28f, p.y) * step01(-0.10f, 0.25f, gn(p * V(3.0f, 0.8f, 3.0f), 89) + 0.10f); }      // 雨冲的沟只在左肩上
extern "C" void prepare() {
	if (form_only([](v3 p) { return base(p) + worn(p, nullptr); })) return;
	wear w; w.cell = 0.0042f; w.fine = 0.0030f; w.fin = 0.010f; w.old = 200; w.old_lo = 0.012f; w.old_hi = 0.045f; w.gut = 0.00008f; w.gut_wide = 0.016f; w.drizzle = 0.000022f; w.leaf = 0.0020f; w.leaf_thick = 0.022f; w.crumb = 0.0030f; w.chips = 160; w.chip_lo = 0.008f; w.chip_hi = 0.030f; w.foot = 0.05f; w.seed = 6;
	weather(base, lie, torn, gutter, w);
	for (int z = 0; z < G.nz; z++) for (int y = 0; y < G.ny; y++) for (int x = 0; x < G.nx; x++) {          // 绳子是后来磨的：勒在雨打过的石头上，沟里是光的
		size_t i = ((size_t)z * G.ny + y) * G.nx + x;
		v3 p = G.o + V((float)x, (float)y, (float)z) * G.h;
		if (len(p - EYE) < 0.42f) G.a[i] += worn(p, nullptr);
	}
	redistance(G, 4);
}
// ==== 往下只管细处和颜色 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.80f, -0.22f, 0.50f)), -0.180f, 0.022f, 0.9f, 141}, {norm(V(0.62f, 0.75f, 0.20f)), 0.150f, 0.018f, 0.6f, 151}};
static const seam SEAM[] = {{0.300f, 0.013f, 0.012f, 171}, {0.120f, 0.010f, 0.010f, 177}};
static const float LOW = 0.11f;
static const inkline INK[] = {{1, -0.330f, 0.034f, 0.460f, 0.140f, 1}, {1, -0.170f, 0.011f, 0.440f, 0.230f, 2}, {-1, 0.05f, 0.026f, 0.450f, 0.150f, 3}};
static float crown(v3 p) { float d = -1e9f; for (int i = 8; i < 12; i++) d = std::fmax(d, dot(H[i].n, p) - H[i].d); return step01(-0.13f, -0.015f, d) * (1.0f - 0.8f * near_eye(p)); }
static float sore(v3 p) { float y = bed(p); return sat(0.9f * step01(0.08f, 0.14f, y) * step01(0.24f, 0.20f, y) + 0.5f * step01(-0.36f, -0.50f, p.x)) * (1.0f - near_eye(p)); }
static const float FILM = 0.8f;
static const float PITS = 0.60f;
#define OWN_SKIN
#include "limestone.hpp"
static float polish(v3 p) { float s; worn(p, &s); return std::fmax(s, 0.8f * step01(0.012f, 0.000f, eye_d(p))) * step01(0.42f, 0.30f, len(p - EYE)); }
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	float s = polish(p), r = rock_skin(p);
	if (s < 0.01f) return r;
	// 磨光的地方：坑和麻面都没了，只剩顺着绳子走向的细道子
	v3 q = p - EYE; float a = dot(q, AXIS); v3 e = q - AXIS * a; float g = std::atan2(e.y, e.x);
	float fine = 0.0007f * gn(V(g * 60.0f, a * 6.0f, len(e) * 5.0f), 301) + 0.0010f * gn(p * 24.0f, 302);
	return mix(r, d + fine, 0.88f * s);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	float s = polish(p) * (0.75f + 0.5f * gn(p * 11.0f, 303));
	if (s > 0.01f) {
		s = sat(s);
		float t = 0.23f * (1.0f + 0.25f * gn(p * 9.0f, 304) + 0.12f * gn(p * 70.0f, 305)) * mix(1.0f, 0.45f, cave);      // 手和绳子的油泥吃进去，颜色发深，滑得反光
		c.alb = mix(c.alb, V(1.02f, 1.0f, 0.94f) * t, 0.80f * s); c.rough = mix(c.rough, 0.34f, 0.85f * s); c.damp = mix(c.damp, 0.35f, s);
	}
	return c;
}
#include "kernels.hpp"
