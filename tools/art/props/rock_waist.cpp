// 细腰石：水面在它脚上咬了几百年，咬出一道平顶的深槽，后来脚底下一软，整块往右歪过去，槽也跟着斜了。
// 往右探的那头悬着，已经掉了一角，掉下来的滚到跟前。影子是一块歪着的砧子，头重脚轻。
// 脚别做成圆包，右边也别紧挨着放石头：圆包加一个伸出来的头，背上再驮一块，就是驮碑的龟。
#include "core.hpp"
static const box BOX = {{-1.00f, -0.12f, -0.74f}, {1.20f, 1.72f, 0.80f}};
#include "erode.hpp"

// 歪过去以前的样子：把点转回去
static const float LEAN = -0.150f;                      // 往右倒了八九度
static inline v3 up(v3 p) { return into(p - V(0.02f, 0, 0), 0.0f, 0.035f, LEAN); }
static inline v3 upv(v3 n) { return into(n, 0.0f, 0.035f, LEAN); }
// 整块，头和脚是同一块石头
static const plane H[] = {
	face( 174, 0.10f, 0.74f), face( 134, 0.16f, 0.72f), face( 107, 0.12f, 0.57f), face(  70, 0.08f, 0.64f), face(  16, 0.24f, 1.06f),
	face( -32, 0.20f, 0.90f), face( -84, 0.12f, 0.55f), face(-128, 0.16f, 0.66f),
	side(0.08f, 1.0f, 0.10f, 1.335f), side(0.60f, 1.0f, 0.42f, 1.330f), side(-0.62f, 1.0f, 0.16f, 1.480f), side(-0.05f, 1.0f, 1.10f, 1.340f), side(0.10f, 1.0f, -0.95f, 1.300f),
};
static inline float lie0(v3 q) { return q.y + 0.035f * q.x + 0.10f * q.z + 0.018f * gn(q * 1.9f, 71); }
static inline float lie(v3 p) { return lie0(up(p)); }
static const float ROOF = 0.560f;
// 水咬进去多深：朝右最深，朝左次之，剩四成粗一截腰。朝镜头这面几乎不咬，皮从头一直连到脚，看得出上下是同一块；咬穿了就成两块石头摞着
static float bite(v3 q) {
	float l = std::sqrt(q.x * q.x + q.z * q.z) + 1e-5f, c = q.x / l;
	float side = std::pow(std::fabs(c), 1.5f), front = 1.0f - side;
	float far = mix(q.z > 0 ? 0.075f : 0.200f, c > 0 ? 0.520f : 0.310f, side) + 0.050f * gn(V(q.x / l * 1.7f, 0.5f, q.z / l * 1.7f), 42);
	float t = ROOF + 0.012f * gn(q * V(2.2f, 0, 2.2f), 43) - lie0(q);                      // 槽顶往下多少
	float a = far * step01(-0.004f - 0.13f * front, 0.012f + 0.10f * front, t) * mix(0.20f, 1.0f, 1.0f - step01(0.09f, 0.27f, t)) * step01(ROOF + 0.10f, ROOF - 0.10f, t);
	// 上头还有一道老的、浅的
	float u = ROOF + 0.215f - lie0(q);
	a = std::fmax(a, 0.24f * far * step01(-0.010f, 0.015f, u) * (1.0f - step01(0.02f, 0.13f, u)) * step01(-0.25f, 0.15f, gn(q * 1.7f, 44)));
	return a;
}
// 掉了的那一角：右头底下，顺着节理断的
static inline float lost0(v3 q) { return 0.86f * q.x + 0.30f * q.z - 0.42f * q.y - 0.420f; }
static float lost(v3 q) { return lost0(q) + 0.030f * facets(q, 0.26f, 12) + 0.018f * strata(lie0(q), q, 0.11f, 13, 0.5f) + 0.006f * facets(q, 0.09f, 14); }

static float rock(v3 q) {
	v3 w = q + V(gn(q * 1.3f, 1), 0.35f * gn(q * 1.3f + V(31, 0, 0), 2), gn(q * 1.3f + V(0, 47, 0), 3)) * 0.105f;
	float rim, d = hull(w, H, 13, 0.045f, &rim);
	if (d > 0.40f || d < -0.70f) return d;
	float y = lie0(q);
	d -= 0.046f * strata(y, q, 0.250f, 21, 0.80f, 0.14f) + 0.013f * strata(y + 0.02f, q, 0.070f, 22, 0.42f);
	d += 0.030f * facets(q, 0.44f, 23) + 0.011f * facets(q + V(3, 0, 0), 0.15f, 24);
	// 顶上两层，一层比一层短
	float ledge = q.x + 0.35f * q.z + 0.06f * gn(q * 2.4f, 45) + 0.030f * facets(q, 0.20f, 46);
	d = smax(d, std::fmin(y - 1.215f, ledge - 0.02f), 0.010f);
	d = smax(d, std::fmin(y - 1.085f, ledge - 0.54f + 0.5f * q.z), 0.010f);
	// 槽里头是水泡圆了的：没有棱面、没有一级一级的层，只有一窝一窝的浅坑
	float t = ROOF - y, in = step01(-0.005f, 0.030f, t) * step01(ROOF * 0.66f, ROOF * 0.36f, t), wash = hull(w, H, 13, 0.10f);
	if (in > 0) d = mix(d, wash + 0.020f * gn(q * V(3.1f, 5.0f, 3.1f), 47) - 0.026f * step01(0.75f, 0.10f, worley(q * V(6.5f, 9.0f, 6.5f), 48).f1), 0.85f * in);
	d += bite(q);
	d = smax(d, std::fmin(lost(q), 0.900f - q.y), 0.008f);
	return d;
}
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{ 0.300f, 0.060f, 0.600f}, {0.200f, 0.115f, 0.150f},  0.95f,  0.16f, -0.24f},
	{{ 0.700f, 0.006f, 0.480f}, {0.085f, 0.058f, 0.070f}, -0.45f,  0.20f,  0.20f},
	{{ 1.000f, 0.000f, 0.180f}, {0.060f, 0.042f, 0.052f},  0.70f,  0.10f, -0.20f},
	{{-0.660f, 0.000f, 0.520f}, {0.105f, 0.062f, 0.080f},  0.30f, -0.18f,  0.15f},
};
static float base(v3 p) {
	float d = rock(up(p));
	for (int i = 0; i < 4; i++) {
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.010f);
		if (h < 0.12f) h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i);
		d = std::fmin(d, h);
	}
	float ring = len(V((p.x - 0.08f) * 0.76f, 0, p.z * 0.98f - 0.04f)) - 0.72f + 0.08f * gn(p * V(2.2f, 0, 2.2f), 66);
	float soil = std::fmax(ring, p.y + 0.030f - 0.028f * gn(p * 4.0f, 67) - 0.045f * step01(0.0f, -0.30f, ring));
	return smin(d, soil, 0.030f);
}
static inline float torn(v3 p) { v3 q = up(p); return step01(0.030f, 0.012f, std::fabs(lost(q))) * step01(0.95f, 0.88f, q.y) * step01(0.40f, 0.52f, q.y); }
// 沟只在两处：左肩上一小片，右头往下淌水的前沿
static float gutter(v3 p) {
	v3 q = up(p);
	float r = step01(-0.36f, -0.46f, q.x) * step01(-0.70f, -0.62f, q.x) * step01(-0.10f, 0.15f, q.z) + step01(0.52f, 0.66f, q.x) * step01(1.02f, 0.92f, q.x) * step01(0.05f, 0.25f, q.z);
	return sat(r) * step01(ROOF + 0.12f, ROOF + 0.30f, lie0(q)) * step01(-0.10f, 0.20f, gn(p * V(1.9f, 0.4f, 1.9f), 89) + 0.10f);
}
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 5; w.fin = 0.011f; w.old = 300; w.old_hi = 0.075f;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { return p.y > 0.10f ? 0.8f * torn(p) : 0.0f; }
static const crack CRACK[] = {
	{norm(V(0.90f, 0.16f, 0.36f)), -0.34f, 0.030f, 1.0f, 141},
	{norm(V(0.82f, -0.34f, 0.30f)), 0.12f, 0.026f, 0.9f, 151},
	{norm(V(0.30f, 0.92f, 0.10f)), 1.07f, 0.024f, 0.7f, 161},
};
static const seam SEAM[] = {{0.790f, 0.016f, 0.015f, 171}, {1.060f, 0.013f, 0.014f, 177}};
static const float LOW = 0.20f;
static const inkline INK[] = {
	{ 1, -0.330f, 0.056f, 1.240f, 0.660f, 1},
	{ 1, -0.110f, 0.020f, 1.120f, 0.780f, 2},
	{ 1,  0.420f, 0.034f, 1.010f, 0.560f, 3},
	{ 1,  0.560f, 0.016f, 0.920f, 0.620f, 4},
	{-1,  0.200f, 0.050f, 1.080f, 0.560f, 5},
};
static float crown(v3 p) {
	v3 q = up(p);
	float d = -1e9f;
	for (int i = 8; i < 13; i++) d = std::fmax(d, dot(H[i].n, q) - H[i].d);
	return step01(-0.26f, -0.04f, d);
}
// 坑多在槽里：靠槽顶那一段最密
static float sore(v3 p) {
	float t = ROOF - lie0(up(p));
	return sat(1.0f * step01(-0.01f, 0.04f, t) * step01(0.30f, 0.14f, t) + 0.6f * step01(-0.30f, -0.22f, t) * step01(-0.12f, -0.18f, t) + 0.06f);
}
static const float FILM = 0.9f;
static const float PITS = 0.90f;
#include "limestone.hpp"
#include "kernels.hpp"
