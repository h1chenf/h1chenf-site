// 弯了层的石头：山压弯了的石灰岩，层跟层一道套一道地弯着，从山上掉下来，弯处朝右上。左边一层一层平平地伸出来，断得长短不一，像台阶；右边陡陡地弯下去。
// 软的薄层让雨掏空了，一道道黑的弧；最外头一层只剩左半边，弯过来的那截早脱开掉在右边脚下，仰着。弯得最狠的地方外沿绷出几道朝外张开的裂口。
// 影子：左边一级一级，右上一个圆肩，肩膀上崩了口。当中别掏出洞来（圆包中间开门），弧也别做得左右一样（像彩虹、像桥洞），右边别斜靠一片弯的（像老汽车的挡泥板）。
#include "core.hpp"
static const box BOX = {{-1.36f, -0.14f, -1.02f}, {1.42f, 1.16f, 0.98f}};
#include "erode.hpp"

static const v3 HINGE = {0.100f, 0.250f, 0.0f};
static const float OUT = 0.470f;
// 整块往左转二十四度：陡的那面（迎着光的）朝镜头让出来一点
static inline v3 spin(v3 p) { return V(0.9135f * p.x + 0.4067f * p.z, p.y, -0.4067f * p.x + 0.9135f * p.z); }
// 换到弯子自己的方向：x 顺着弯的正中往外，y 横过去（大的在右下）
static v3 bend(v3 p) {
	p = spin(p);
	v3 q = p - HINGE;
	q = q + V(gn(p * 1.3f, 1), gn(p * 1.3f, 2), 0) * 0.070f;
	float a = 1.02f + 0.24f * q.z, c = std::cos(a), s = std::sin(a);                       // 往里走弯子慢慢扭过去一点
	return V(q.x * c + q.y * s, q.x * s - q.y * c, q.z);
}
static float fold(v3 p) { v3 b = bend(p); return 0.72f * b.x + std::sqrt(sqr(0.72f * b.y) + sqr(0.120f)) - 0.120f; }     // 越往外越大
// 每层：外沿在哪、多厚（里头那个大的不算）；往右下包到哪；左头伸到哪
struct layer { float top, thick, wrap, left, front; int seed; };
static const layer LAY[] = {
	{OUT,          0.078f, -0.170f, -0.780f, 0.360f, 31},
	{OUT - 0.092f, 0.060f,  0.170f, -1.050f, 0.430f, 41},
	{OUT - 0.168f, 0.105f,  0.660f, -0.860f, 0.385f, 51},
	{OUT - 0.290f, 0.070f,  0.900f, -1.010f, 0.440f, 61},
	{OUT - 0.376f, 0.110f,  0.900f, -0.760f, 0.400f, 71},
	{OUT - 0.500f, 0.900f,  0.900f, -0.930f, 0.430f, 81},
};
static const int NL = 6;
static float gap_at(v3 p, int i) { return 0.045f + 0.030f * gn(p * V(2.6f, 2.6f, 2.6f), 91 + i); }        // 软层掏进去多深
static float rock(v3 p) {
	float f = fold(p); v3 b = bend(p); p = spin(p);
	float d = 9;
	for (int i = 0; i < NL; i++) {
		const layer& k = LAY[i];
		float slab = smax(f - k.top, k.top - k.thick - f, 0.010f);
		if (slab > 0.20f) { d = std::fmin(d, slab); continue; }
		v3 e = V(p.x, p.y, p.z);
		float jag = 0.075f * facets(e + V(0, i * 1.3f, 0), 0.34f, k.seed) + 0.022f * facets(e + V(0, i * 1.3f, 0), 0.10f, k.seed + 1);
		float x0 = k.left - p.x + 0.20f * p.z + jag;                                      // 左头
		float x1 = b.y - k.wrap + (i == 1 && p.z < -0.10f ? -0.016f - 0.25f * (p.z + 0.10f) : 0.16f * p.z) + jag;      // 往右下包到哪。第二层后头收短些，不然右边探出一片卷的，像只耳朵
		float z1 = p.z + 0.26f * p.y - 0.10f * p.x - k.front - 0.06f + jag * 0.8f, z0 = -p.z - 0.50f + 0.14f * p.y + 0.10f * std::fabs(p.x) + jag;      // 前脸往后仰，后背
		d = std::fmin(d, smax(slab, std::fmax(std::fmax(x0, x1), std::fmax(z1, z0)), 0.012f));
	}
	// 层跟层之间：软的薄层，缩进去一截
	float in = smax(f - OUT + 0.09f + 0.085f * step01(0.14f, 0.30f, b.y) + 0.120f * step01(0.50f, 0.68f, b.y), std::fmax(std::fmax(-0.700f - p.x + 0.20f * p.z, b.y - 0.80f), std::fmax(p.z + 0.26f * p.y - 0.10f * p.x - 0.445f + gap_at(p, 0), -p.z - 0.44f + 0.14f * p.y + 0.10f * std::fabs(p.x))), 0.010f);
	d = std::fmin(d, in);
	// 弯处外沿绷开的裂口：朝外张着，往里收没；当中一块顺着裂口掉了
	struct split { float ang, open, deep; int seed; };
	static const split S[] = {{-0.30f, 0.017f, 0.21f, 131}, {0.36f, 0.018f, 0.24f, 133}};           // 就两道，一高一低。裂成一块摞一块，右边就是一张脸：眼窝、颧骨、牙
	float r = std::sqrt(sqr(b.x + 0.10f) + sqr(b.y)), th = std::atan2(b.y, b.x + 0.10f), in_ = OUT - 0.082f - f;                  // 从外头往里多深
	for (const split& k : S) {
		float w = (th - k.ang) * r + 0.030f * gn(p * V(5.0f, 5.0f, 3.0f), k.seed) + 0.030f * facets(p, 0.16f, k.seed + 5), o = k.open * (1.0f - in_ / k.deep);
		if (b.x > 0.0f) d = smax(d, o - std::fabs(w), 0.005f);
	}
	return d;
}
// 滑下去的那片：弯处的外层，还弯着，斜靠在右边
struct flake { v3 at; float yaw, pitch, roll; v3 r; float thick, bow; int seed; };
static const flake F[] = {
	{{ 1.030f, 0.105f, 0.120f},  0.34f, 0.10f,  0.300f, {0.330f, 0.000f, 0.250f}, 0.040f, -0.55f, 101},
	{{ 0.060f, 0.030f, 0.740f},  0.50f, 0.10f, -0.040f, {0.170f, 0.000f, 0.115f}, 0.028f, 0.30f, 111},
};
static float flake_d(v3 p, const flake& f) {
	v3 q = into(p - f.at, f.yaw, f.pitch, f.roll);
	float far = std::fmax(std::fabs(q.x) - f.r.x, std::fabs(q.z) - f.r.z);
	if (far > 0.25f || std::fabs(q.y) > 0.45f) return 0.15f + 0.5f * std::fmax(far, 0.0f);
	float bow = f.bow * q.x * q.x + 0.10f * q.z * q.z + 0.016f * gn(q * 3.0f, f.seed), t = f.thick * (1.0f + 0.30f * gn(q * 2.6f, f.seed + 1));
	float d = std::fabs(q.y + bow) - t;
	float rim = std::fmax(std::fabs(q.x) - f.r.x, std::fabs(q.z) - f.r.z + 0.25f * q.x) + 0.24f * f.r.z * facets(V(q.x, 0.3f * q.y, q.z), 0.80f * f.r.z, f.seed + 2) + 0.07f * f.r.z * facets(q, 0.24f * f.r.z, f.seed + 3);
	return smax(d * 0.85f, rim, 0.006f);
}
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{-1.080f, 0.010f, 0.300f}, {0.105f, 0.060f, 0.080f},  0.50f,  0.15f,  0.20f},
	{{ 1.255f, 0.006f, 0.420f}, {0.070f, 0.042f, 0.056f}, -0.35f,  0.10f, -0.25f},
	{{-0.660f, 0.000f, 0.560f}, {0.062f, 0.036f, 0.050f},  0.20f,  0.10f,  0.15f},
};
static float bits(v3 p) {
	float d = std::fmin(flake_d(p, F[0]), flake_d(p, F[1]));
	for (int i = 0; i < 3; i++) {
		if (len(p - L[i].at) > 0.30f) continue;
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.006f);
		if (h < 0.10f) h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i);
		d = std::fmin(d, h);
	}
	return d;
}
static float base(v3 p) {
	float d = std::fmin(rock(p), bits(p));
	float ring = len(V((p.x - 0.06f) * 0.62f, 0, p.z * 0.92f - 0.03f)) - 0.66f + 0.08f * gn(p * V(2.2f, 0, 2.2f), 66);
	float soil = std::fmax(ring, p.y + 0.030f - 0.028f * gn(p * 4.0f, 67) - 0.045f * step01(0.0f, -0.30f, ring));
	return smin(d, soil, 0.026f);
}
static inline bool loose(v3 p) { return bits(p) < rock(p); }
static float lie(v3 p) { return loose(p) ? 1.6f + p.y * 0.4f : 1.0f + 0.9f * fold(p); }
// 断口：各层的左头、外层弯过来断开的那道沿
static float torn(v3 p) {
	if (loose(p)) return 0.0f;
	v3 b = bend(p); float f = fold(p), t = 0;
	t = std::fmax(t, step01(0.11f, 0.05f, std::fabs(b.y - LAY[0].wrap + 0.16f * p.z)) * step01(OUT - 0.10f, OUT - 0.07f, f));
	t = std::fmax(t, step01(0.11f, 0.05f, std::fabs(b.y - LAY[1].wrap + 0.16f * p.z)) * step01(OUT - 0.18f, OUT - 0.15f, f) * step01(OUT - 0.06f, OUT - 0.09f, f));
	return t * step01(0.05f, 0.12f, p.y);
}
static float gutter(v3 p) { (void)p; return 0.0f; }
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 16; w.fin = 0.0090f; w.soft = 2; w.old = 150; w.old_hi = 0.055f; w.chips = 300; w.chip_hi = 0.034f; w.chip_any = 0.16f; w.crumb = 0.0024f; w.leaf = 0.0046f; w.leaf_thick = 0.030f;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { return 0.55f * torn(p); }
static const crack CRACK[] = {{norm(V(0.72f, 0.55f, 0.42f)), 0.560f, 0.030f, 0.8f, 141}, {norm(V(0.90f, -0.10f, -0.30f)), -0.420f, 0.030f, 0.8f, 151}};
static const seam SEAM[] = {{1.070f, 0.013f, 0.014f, 177}};
static const float LOW = 0.14f;
static const inkline INK[] = {{1, -0.330f, 0.030f, 0.800f, 0.300f, 1}, {1, -0.060f, 0.014f, 0.860f, 0.420f, 2}, {1, 0.250f, 0.022f, 0.820f, 0.340f, 3}};
static float crown(v3 p) { return loose(p) ? 0.35f : 0.75f * step01(OUT - 0.05f, OUT - 0.02f, fold(p)) + 0.30f * step01(0.60f, 0.90f, p.y); }
static float sore(v3 p) { return loose(p) ? 0.25f : 0.45f * step01(0.05f, 0.20f, gn(p * 2.0f, 95)) * std::fmax(step01(0.34f, 0.20f, p.x), step01(0.56f, 0.64f, p.y)); }      // 右边朝光的那片立面不长坑：两撮坑并排着，那片就成了一张脸
static const float FILM = 0.7f;
static const float PITS = 0.60f;
#define DENT 0.22f
#include "limestone.hpp"
#include "kernels.hpp"
