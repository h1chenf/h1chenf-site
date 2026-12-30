// 摊开的两半：一块竖着的石头顺着节理裂到底，两半各往一边躺倒，新断的面朝着天，像一本翻开扣不上的书。
// 两个断面是对得上的：左边鼓着一个黑燧石疙瘩，右边就有一个一样大的窝；羽毛一样的裂纹从同一个点散开。
#include "core.hpp"
static const box BOX = {{-1.42f, -0.14f, -0.80f}, {1.42f, 0.98f, 0.84f}};
#include "erode.hpp"

// 没裂以前的整块，立着：u 朝左右（裂面在 u = 0），v 朝上，w 朝镜头
static const plane H[] = {
	side(-1.0f, 0.02f, 0.24f, 0.385f), side(-0.74f, 0.30f, -0.60f, 0.500f), side(-0.80f, -0.62f, 0.10f, 0.560f), side(-0.72f, 0.70f, 0.20f, 0.880f),
	side(1.0f, 0.10f, 0.22f, 0.400f), side(0.72f, 0.16f, -0.66f, 0.520f), side(0.80f, -0.42f, 0.42f, 0.560f), side(0.66f, 0.78f, -0.05f, 0.860f),
	side(0.05f, 1.0f, 0.16f, 1.060f), side(-0.10f, 0.74f, 0.68f, 0.960f), side(0.05f, 0.66f, -0.74f, 0.940f), side(0.0f, -1.0f, 0.05f, 0.060f),
	side(0.05f, 0.05f, 1.0f, 0.600f), side(-0.04f, 0.02f, -1.0f, 0.600f), side(0.05f, -0.60f, 0.80f, 0.500f),
};
static inline float lie0(v3 q) { return q.y + 0.10f * q.z + 0.05f * q.x + 0.016f * gn(q * 2.1f, 71); }          // 立着的时候岩层是平的，躺倒了就是一道道竖纹
// 断面的起伏，两半共用一份：大的弯、羽毛纹、一圈圈的停顿线、燧石疙瘩
static const v3 KNOB = {0.0f, 0.560f, 0.170f};
static float relief(float v, float w) {
	v3 q = V(0.3f, v, w);
	float r = 0.046f * gn(q * 1.5f, 11) + 0.024f * facets(q, 0.50f, 12);
	float busy = step01(0.02f, 0.22f, gn(q * 1.9f + V(0, 9, 0), 20));                                             // 细层只在一小片上看得出来，大半是平平的断面；满脸都是坎就成了瓦楞
	r += 0.026f * strata(lie0(q), q, 0.230f, 15, 0.50f, 0.05f) + 0.006f * busy * strata(lie0(q) + 0.01f, q, 0.045f, 16, 0.35f, 0.10f);     // 一层断在一处，层和层之间是一道坎
	float dy = v - 1.10f, dz = w + 0.46f, far = std::sqrt(dy * dy + dz * dz), a = std::atan2(dz, -dy);      // 从顶上靠后那个角裂起
	float some = step01(-0.10f, 0.20f, gn(q * 2.1f, 17)) * step01(0.30f, 0.80f, far);                        // 羽毛纹只在离得远的几片上看得出来
	r += 0.009f * ridge(V(a * 5.0f, far * 1.2f, 2.5f), 2, 13) * some * (1.0f - busy);
	// 燧石疙瘩：扁的、一头大一头小，顺着岩层长
	float ky = (lie0(q) - KNOB.y) / 0.045f + 0.5f * gn(q * 9.0f, 18), kz = (w - KNOB.z) / (0.115f + 0.05f * gn(q * 5.0f, 19));
	float k = 1.0f - ky * ky - kz * kz;
	if (k > 0) r += 0.026f * std::sqrt(k);
	return r;
}
// 左半：躺在自己的背上，断面朝右上；右半躺得更平，转开一点，滑远半尺
static inline v3 left_half(v3 p) { return into(p - V(-0.070f, 0.055f, 0.00f), 0.34f, 0.03f, 1.020f); }
static inline v3 right_half(v3 p) { return into(p - V(0.150f, 0.030f, 0.06f), -0.30f, -0.05f, -1.270f); }
static float half(v3 q, float s) {                       // s = -1 左半（u < 0 那边），1 右半
	v3 w = q + V(gn(q * 1.5f, 1), 0.4f * gn(q * 1.5f + V(31, 0, 0), 2), gn(q * 1.5f + V(0, 47, 0), 3)) * 0.070f;
	float rim, d = hull(w, H, 15, 0.045f, &rim);
	if (d < 0.35f) {
		d -= 0.030f * strata(lie0(q), q, 0.190f, 21, 0.70f, 0.14f) + 0.010f * strata(lie0(q) + 0.02f, q, 0.060f, 22, 0.40f);
		d += 0.028f * facets(q, 0.36f, 23) + 0.010f * facets(q + V(3, 0, 0), 0.13f, 24);
	}
	float r = relief(q.y, q.z), c = s < 0 ? q.x - r : r - q.x;
	return smax(d, c * 0.85f + 0.004f, 0.007f);
}
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{ 0.030f, 0.035f, 0.330f}, {0.080f, 0.060f, 0.100f},  0.40f,  0.15f, -0.20f},
	{{ 0.050f, 0.020f,-0.120f}, {0.065f, 0.055f, 0.080f}, -0.30f,  0.10f,  0.25f},
	{{ 0.060f, 0.000f, 0.560f}, {0.050f, 0.036f, 0.044f},  0.70f,  0.20f,  0.10f},
	{{-0.420f, 0.000f, 0.700f}, {0.085f, 0.052f, 0.060f},  0.20f, -0.15f,  0.12f},
	{{ 1.130f, 0.030f, 0.150f}, {0.110f, 0.080f, 0.120f}, -0.35f,  0.12f, -0.15f},          // 右头翘着，底下垫着一块
};
static float base(v3 p) {
	float d = std::fmin(half(left_half(p), -1), half(right_half(p), 1));
	for (int i = 0; i < 5; i++) {
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.010f);
		if (h < 0.12f) h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i);
		d = std::fmin(d, h);
	}
	float ring = len(V((p.x - 0.02f) * 0.62f, 0, p.z * 1.02f - 0.04f)) - 0.68f + 0.08f * gn(p * V(2.2f, 0, 2.2f), 66);
	float soil = std::fmax(ring, p.y + 0.030f - 0.028f * gn(p * 4.0f, 67) - 0.045f * step01(0.0f, -0.30f, ring));
	return smin(d, soil, 0.026f);
}
// 离哪一半近、在那一半里的坐标
static inline bool is_left(v3 p) { return half(left_half(p), -1) < half(right_half(p), 1); }
static inline v3 own(v3 p, bool l) { return l ? left_half(p) : right_half(p); }
static inline float open_(v3 q) { return std::fabs(q.x - relief(q.y, q.z)); }                    // 离断面多远
static float lie(v3 p) { return lie0(own(p, p.x < 0.04f)) + 1.0f; }
static float torn(v3 p) { v3 q = own(p, p.x < 0.04f); return step01(0.050f, 0.026f, open_(q)) * step01(-0.04f, 0.02f, q.y); }
static float gutter(v3 p) { return 0.0f; }
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 6; w.fin = 0.009f; w.old = 260; w.old_hi = 0.060f;
	w.soft = 2; w.chip_any = 0.35f; w.chips = 90; w.chip_hi = 0.026f; w.crumb = 0.0022f;      // 掰开的面是平的，别敲出一窝一窝来
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { return p.y > 0.03f ? 0.90f * torn(p) : 0.0f; }                              // 掰开有几年了，断面不算新，还是比老皮浅
static const crack CRACK[] = {
	{norm(V(0.86f, 0.42f, 0.30f)), -0.62f, 0.026f, 0.9f, 141},
	{norm(V(-0.30f, 0.20f, 0.93f)), 0.18f, 0.024f, 0.8f, 151},
	{norm(V(0.92f, -0.20f, 0.34f)), 0.80f, 0.026f, 0.8f, 161},
};
static const seam SEAM[] = {{1.300f, 0.012f, 0.014f, 171}, {1.720f, 0.014f, 0.015f, 177}};
static const float LOW = 0.13f;
static const inkline INK[] = {{1, 0.0f, 0.0f, 0.0f, 0.0f, 1}};
// 石头还立着的时候外皮早就黑了；掰开以后里头是浅的，一黑一白，一眼看得出是从当中裂的
static float crown(v3 p) {
	bool l = p.x < 0.04f; v3 q = own(p, l);
	return (1.0f - torn(p)) * step01(0.05f, 0.18f, open_(q)) * mix(0.70f, 1.0f, step01(0.20f, 0.80f, q.y)) * step01(0.02f, 0.10f, p.y);
}
static float sore(v3 p) { return (1.0f - torn(p)) * sat(0.7f * step01(0.0f, 0.30f, gn(p * 2.2f, 90)) + 0.05f); }
static const float FILM = 0.5f;
static const float PITS = 0.70f;
#define DENT 0.25f
#define MOSSY(p) (1.0f - 0.92f * torn(p))
#define DRYCUT 1.0f
#define OWN_SKIN
#include "limestone.hpp"
// 燧石：黑的、滑的，断开像玻璃，外头一圈白皮
static float flint(v3 p, float* rim) {
	v3 q = own(p, p.x < 0.04f);
	float ky = (lie0(q) - KNOB.y) / 0.045f + 0.5f * gn(q * 9.0f, 18), kz = (q.z - KNOB.z) / (0.115f + 0.05f * gn(q * 5.0f, 19)), k = std::sqrt(ky * ky + kz * kz);
	float on = step01(0.05f, 0.03f, open_(q)) * step01(0.0f, 0.05f, p.y);
	*rim = on * bell(k - 1.0f, 0.10f);
	return on * step01(1.0f, 0.92f, k);
}
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	float rim, f = flint(p, &rim), r = rock_skin(p);
	return f > 0 ? mix(r, d - 0.0020f * chips(p, 0.050f, 191) + 0.0004f * gn(p * 160.0f, 192), f) : r;
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	// 断面朝着光，颜色得压下来，不然一片白；掰开有几年了，顶边上的黑水顺着断面往下淌了几道，低处糊着泥
	float t = torn(p);
	if (t > 0) {
		v3 q = own(p, p.x < 0.04f);
		float run = step01(0.10f, 0.42f, gn(V(q.z * 7.0f, q.y * 0.9f, 3.5f), 195) + 0.35f * gn(V(q.z * 24.0f, q.y * 2.0f, 1.5f), 196)) * step01(0.25f, 0.95f, q.y);
		float silt = step01(0.26f, 0.05f, p.y + 0.06f * gn(p * 5.0f, 197));
		c.alb = c.alb * mix(1.0f, 0.38f * (1.0f - 0.42f * run) * (1.0f - 0.35f * silt), t);
		c.alb = c.alb * mix(1.0f, 0.72f, step01(0.0f, -0.10f, p.x) * step01(0.34f, 0.50f, dot(n, V(0.45f, 0.55f, -0.70f))));          // 左半边那一整面正对着光，再压一档，不然平时镜头里就它一片白
	}
	float rim, f = flint(p, &rim);
	c.alb = mix(c.alb, V(0.44f, 0.43f, 0.40f), 0.6f * rim);
	c.alb = mix(c.alb, V(0.060f, 0.062f, 0.066f) * (1.0f + 0.5f * gn(p * 21.0f, 193) + 0.6f * edge), f);
	c.rough = mix(c.rough, 0.46f, f * 0.9f);
	return c;
}
#include "kernels.hpp"
