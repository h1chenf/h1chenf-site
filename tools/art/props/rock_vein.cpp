// 带白筋的石头：石头从前裂过，缝里长满了白的方解石，长得比石头还硬。雨把石头冲下去，白筋留着，一道道鼓在外头，像手背上的筋。
// 最粗的一道从右脚斜着穿到左上，顶上的石头全冲没了，只剩这一片白筋戳着，就是它的尖。横着的一道让它错开了一截（先裂的横缝，后裂的斜缝）。
// 影子是一块斜尖的石头，尖上一片薄的，豁着口。
#include "core.hpp"
static const box BOX = {{-0.86f, -0.12f, -0.62f}, {0.92f, 1.10f, 0.66f}};
#include "erode.hpp"

static const plane H[] = {
	side( 0.60f, 0.76f, -0.06f, 0.400f), side( 0.86f, 0.30f, 0.30f, 0.560f), side(-0.93f, 0.26f, 0.10f, 0.430f), side(-0.55f, 0.10f, 0.80f, 0.450f),
	side( 0.10f, 0.20f, 1.0f, 0.375f), side( 0.62f, 0.22f, 0.72f, 0.500f), side(-0.30f, 0.93f, 0.24f, 0.700f), side(-0.40f, 0.24f, -0.90f, 0.400f), side(0.40f, 0.12f, -0.95f, 0.430f),
};
static inline float lie0(v3 p) { return p.y - 0.16f * p.x + 0.06f * p.z + 0.015f * gn(p * 2.1f, 71); }
static inline float lie(v3 p) { return lie0(p) + 1.0f; }
// 白筋：朝哪、离原点多远、半厚、鼓出来多少
struct vein { v3 n; float at, half, out; int seed; };
static const vein V_[] = {
	{norm(V( 0.80f, 0.575f, 0.12f)), 0.300f, 0.0230f, 0.036f, 301},
	{norm(V(-0.27f, 0.930f, 0.22f)), 0.330f, 0.0145f, 0.024f, 311},
	{norm(V( 0.50f, -0.86f, 0.10f)), 0.020f, 0.0125f, 0.022f, 321},
};
static float vein_j(v3 p, int i) {
	const vein& k = V_[i];
	float j = dot(k.n, p) - k.at + 0.030f * gn(p * 1.7f, k.seed) + 0.0095f * gn(p * 5.6f, k.seed + 1) + 0.0040f * gn(p * 17.0f, k.seed + 2) + 0.0014f * gn(p * 46.0f, k.seed + 6);
	if (i == 1) j -= 0.075f * step01(-0.006f, 0.006f, vein_j(p, 0));                       // 让斜的那道错开了
	return j;
}
static float vein_t(v3 p, int i) {                                                      // 半厚：忽宽忽窄
	const vein& k = V_[i];
	float t = k.half * (1.0f + 0.50f * gn(p * 2.9f, k.seed + 3) + 0.22f * gn(p * 9.0f, k.seed + 4));
	if (i == 2) t *= std::sqrt(sat(1.0f - sqr((p.x - 0.34f) / 0.33f)));                   // 右下那道短，两头收尖
	return t;
}
static float vein_d(v3 p) {
	float d = 9;
	for (int i = 0; i < 3; i++) d = std::fmin(d, std::fabs(vein_j(p, i)) - vein_t(p, i));
	return d;
}
static float block(v3 p) {
	v3 w = p + V(gn(p * 1.6f, 1), 0.5f * gn(p * 1.6f + V(31, 0, 0), 2), gn(p * 1.6f + V(0, 47, 0), 3)) * 0.070f;
	float rim, d = hull(w, H, 9, 0.032f, &rim);
	if (d > 0.35f || d < -0.45f) return d;
	d -= 0.022f * strata(lie0(p), p, 0.190f, 21, 0.75f, 0.12f) + 0.008f * strata(lie0(p) + 0.02f, p, 0.056f, 22, 0.40f);
	d += 0.030f * facets(p, 0.36f, 23) + 0.010f * facets(p + V(3, 0, 0), 0.13f, 24);
	// 挨着尖那一片，两边的石头冲下去一大截
	float j = vein_j(p, 0);
	d += 0.115f * step01(0.50f, 0.80f, p.y) * step01(0.0f, 0.05f, std::fabs(j)) * step01(0.60f, 0.10f, std::fabs(j));
	return d;
}
static float ribs(v3 p, float d) {
	float r = 9;
	for (int i = 0; i < 3; i++) {
		float j = std::fabs(vein_j(p, i)), t = vein_t(p, i);
		if (t < 0.002f) continue;
		float high = -1, out = V_[i].out * sat(0.70f + 0.9f * gn(p * 3.3f, V_[i].seed + 5));             // 有的地方鼓得高，有的地方跟石头平了
		if (i == 0) {
			// 尖上那一片：比两边的石头高出一巴掌，断口是平的小棱面，前高后低。别伸太长，伸长了像耳朵
			float z = p.z + 0.05f * gn(p * 5.0f, 331), top = step01(0.52f, 0.70f, p.y);
			float tall = 0.050f, edge = 0.715f + 0.16f * clampf(z, -0.20f, 0.20f) + 0.065f * facets(V(0.5f, 0.5f, p.z), 0.070f, 332) + 0.030f * facets(V(p.y, 0.5f, p.z), 0.030f, 334);
			t *= mix(1.0f, 0.55f, step01(-0.12f, 0.0f, p.y - edge)); high = p.y - edge;                // 越到边上越薄
			out += top * tall;
		}
		r = std::fmin(r, smax(smax(j - t, d - out - 0.006f * facets(p, 0.055f, 335), 0.004f), high * 0.8f, 0.003f));
	}
	return std::fmin(d, r);
}
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{-0.590f, 0.018f, 0.330f}, {0.110f, 0.068f, 0.085f},  0.50f,  0.15f,  0.20f},
	{{ 0.660f, 0.004f, 0.330f}, {0.070f, 0.046f, 0.056f}, -0.35f,  0.10f, -0.25f},
};
static float base(v3 p) {
	float d = block(p);
	if (d < 0.20f) d = ribs(p, d);
	for (int i = 0; i < 2; i++) {
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.008f);
		if (h < 0.12f) h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i);
		d = std::fmin(d, h);
	}
	float ring = len(V(p.x * 0.84f, 0, p.z * 1.05f)) - 0.52f + 0.07f * gn(p * V(2.4f, 0, 2.4f), 66);
	float soil = std::fmax(ring, p.y + 0.030f - 0.024f * gn(p * 4.0f, 67) - 0.040f * step01(0.0f, -0.24f, ring));
	return smin(d, soil, 0.022f);
}
static float torn(v3 p) { (void)p; return 0.0f; }
static float gutter(v3 p) { return step01(0.12f, 0.26f, p.x) * step01(0.60f, 0.48f, p.x) * step01(0.20f, 0.30f, p.y) * step01(-0.05f, 0.20f, gn(p * 2.3f, 89) + 0.10f) * step01(0.030f, 0.060f, vein_d(p)); }       // 右坡上几道沟，绕着白筋走
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 11; w.fin = 0.0075f; w.soft = 2; w.old = 220; w.old_hi = 0.050f; w.chips = 260; w.chip_hi = 0.034f; w.crumb = 0.0030f; w.foot = 0.06f;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { (void)p; return 0.0f; }
static const crack CRACK[] = {{norm(V(0.94f, -0.20f, 0.26f)), -0.180f, 0.026f, 0.9f, 141}};
static const seam SEAM[] = {{1.200f, 0.012f, 0.013f, 171}, {1.560f, 0.012f, 0.013f, 177}};
static const float LOW = 0.13f;
static const inkline INK[] = {{1, -0.300f, 0.030f, 0.640f, 0.420f, 1}, {1, -0.200f, 0.012f, 0.560f, 0.300f, 2}, {1, 0.180f, 0.020f, 0.460f, 0.260f, 3}};
static float crown(v3 p) { return step01(0.42f, 0.70f, p.y) * 0.8f; }
static float sore(v3 p) { return 0.55f * step01(0.10f, 0.30f, gn(p * 2.2f, 90)) + 0.05f; }
static const float FILM = 0.7f;
static const float PITS = 0.70f;
#define DENT 0.6f
#define OWN_SKIN
#include "limestone.hpp"
// 细筋：几毫米宽，满身走，都躲着大的走一段断一段
struct hair { v3 n; float at, half; int seed; };
static const hair HAIR[] = {
	{norm(V( 0.72f, 0.66f, 0.10f)), 0.090f, 0.0044f, 401}, {norm(V( 0.88f, 0.44f, 0.16f)), 0.440f, 0.0034f, 411},
	{norm(V(-0.10f, 0.98f, 0.20f)), 0.170f, 0.0030f, 431}, {norm(V(-0.42f, 0.88f, 0.10f)), 0.520f, 0.0040f, 441}, {norm(V( 0.96f,-0.05f, 0.20f)), 0.060f, 0.0022f, 461},
};
// 一串斜着排的短筋：石头让两边一错，扯开的口子，一个个中间胖两头尖、带一点 S 弯
static float gash_d(v3 p) {
	float r = 9; const float ax = 0.80f, ay = 0.60f;
	for (int k = 0; k < 7; k++) {                                                          // 有长有短，挤着的两个快连上了，中间空一个
		static const float AT[] = {-0.165f, -0.118f, -0.052f, -0.024f, 0.048f, 0.092f, 0.160f}, LEN[] = {0.034f, 0.070f, 0.112f, 0.052f, 0.088f, 0.044f, 0.026f};
		float s = AT[k], cx = -0.245f + ax * s, cy = 0.300f + ay * s, a = 1.75f + 0.34f * (rnd1(k, 472) - 0.5f), L_ = LEN[k];
		float x = p.x - cx + 0.007f * gn(p * 14.0f, 473) + 0.0025f * gn(p * 50.0f, 476), y = p.y - cy, u = x * std::cos(a) + y * std::sin(a), v = -x * std::sin(a) + y * std::cos(a);
		v -= 0.20f * L_ * std::sin(u / L_ * 2.2f);
		r = std::fmin(r, std::fabs(v) - (0.0035f + 0.055f * L_) * (1.0f - sqr(u / L_)));
	}
	return p.z > 0.05f ? r : 9.0f;
}
static float hair_d(v3 p) {                                                             // 离最近一条细筋的边多远，负的在里头
	float r = gash_d(p);
	for (const hair& k : HAIR) {
		float j = std::fabs(dot(k.n, p) - k.at + 0.034f * gn(p * 2.1f, k.seed) + 0.011f * gn(p * 7.0f, k.seed + 1) + 0.0030f * gn(p * 24.0f, k.seed + 2));
		r = std::fmin(r, j - k.half * step01(-0.08f, 0.20f, gn(p * 2.6f, k.seed + 3)) * (1.0f + 0.5f * gn(p * 12.0f, k.seed + 4)) + 0.0004f);
	}
	return r;
}
static inline float white(v3 p, float* thin) {
	float big = step01(0.0025f, -0.0010f, vein_d(p)), small = step01(0.0012f, -0.0008f, hair_d(p));
	if (*thin >= 0) *thin = small * (1.0f - big);
	return std::fmax(big, small);
}
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	float r = rock_skin(p), thin = 0, w = white(p, &thin);
	if (w <= 0) return r;
	// 白筋是一粒粒晶体挤成的：碎的小平面，没坑没苔；当中一道缝，是两边长过来碰头的地方
	float mid = 9;
	for (int i = 0; i < 3; i++) if (std::fabs(vein_j(p, i)) < vein_t(p, i)) mid = std::fabs(vein_j(p, i));
	float c = d + 0.0032f * facets(p, 0.017f, 481) + 0.0012f * facets(p, 0.006f, 483) + 0.0008f * gn(p * 160.0f, 485) + 0.0022f * bell(mid, 0.0016f) * step01(-0.1f, 0.2f, gn(p * 7.0f, 487));
	return mix(r, c - 0.0026f * thin, w);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	c.alb = c.alb * 0.84f;                                                             // 石头自己深一点，白筋才站得出来
	float thin = 0, w = white(p, &thin);
	if (w > 0) {
		float grime = sat(0.55f * cave + 0.35f * step01(0.10f, 0.45f, gn(p * 6.0f, 491)) + 0.6f * moss_at(p, n) + 0.5f * step01(0.12f, 0.02f, p.y));      // 白筋也脏：缝里、脚下糊着泥
		v3 a = V(0.74f, 0.73f, 0.70f) * (1.0f + 0.10f * gn(p * 45.0f, 493) + 0.12f * edge);
		a = mix(a, V(0.30f, 0.28f, 0.24f), 0.75f * grime);
		c.alb = mix(c.alb, V(clampf(a.x, 0.02f, 0.80f), clampf(a.y, 0.02f, 0.80f), clampf(a.z, 0.02f, 0.80f)), w * (0.94f - 0.20f * thin));
		c.rough = mix(c.rough, 0.52f + 0.20f * grime, 0.8f * w);
		c.damp *= mix(1.0f, 0.62f, w);                                                       // 晶体不吃水，淋湿了也不怎么发黑
	}
	return c;
}
#include "kernels.hpp"
