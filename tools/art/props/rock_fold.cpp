// 弯了层的石头：山压弯了的石灰岩，从山上掉下来。弯子的正中在左下角的地底下，露出来的只是半边弧：右头从地里陡陡地起来，往左上一路平过去。
// 右边迎光的那个肩膀断掉了大半：外头几层各断在各的地方，一层比一层短，露出一级一级参差的茬；左头也断得长短不一。脱下来的一截掉在右边脚下，仰着。
// 软的薄层让雨掏空了，一道道黑的弧。最里头是整块的实石头，别留黑道：一圈套一圈的弧正对着镜头，最里头再黑一块，就是土包上一个封死的门洞，是坟。
// 右边的肩也别留整的：又光又匀像面包皮。
#include "core.hpp"
static const box BOX = {{-1.40f, -0.14f, -1.02f}, {1.46f, 1.14f, 0.98f}};
#include "erode.hpp"

static const v3 CORE = {-0.800f, -0.330f, 0.0f};                                           // 弯子的正中，在地底下
static const float OUT = 1.230f, FLAT = 0.720f;                                             // 最外一层离正中多远；横着拉长多少
// 整块往左转二十四度：陡的那面（迎着光的）朝镜头让出来一点
static inline v3 spin(v3 p) { return V(0.9135f * p.x + 0.4067f * p.z, p.y, -0.4067f * p.x + 0.9135f * p.z); }
struct arc { float r, th; };                                                                 // 离正中多远；转到哪儿了（0 贴着地朝右，1.57 正上头）
static arc bend(v3 p) {
	p = spin(p);
	v3 q = p - CORE + V(gn(p * 1.3f, 1), gn(p * 1.3f, 2), 0) * 0.075f;
	const float t = 0.16f * q.z, c = std::cos(t), s = std::sin(t); q = V(c * q.x + s * q.y, -s * q.x + c * q.y, q.z);     // 往里走弯子慢慢扭过去一点
	const float x = FLAT * q.x, y = q.y;
	return {std::sqrt(x * x + y * y) + 0.018f * gn(p * V(2.2f, 2.2f, 1.2f), 3), std::atan2(y, x)};
}
static float fold(v3 p) { return bend(p).r - OUT + 0.470f; }                              // 越往外越大（上色认层用）
// 每层：外沿离正中多远、多厚（里头那个大的不算）；往右下包到哪个角度就断了；左头伸到哪；前脸到哪
struct layer { float top, thick, stop, left, front, skew; int seed; };
static const layer LAY[] = {
	{OUT,          0.080f,  1.120f, -0.820f, 0.360f,  0.20f, 31},
	{OUT - 0.094f, 0.058f,  0.930f, -1.080f, 0.430f, -0.30f, 41},
	{OUT - 0.168f, 0.110f,  0.600f, -0.880f, 0.385f,  0.34f, 51},
	{OUT - 0.294f, 0.066f,  0.490f, -1.040f, 0.440f, -0.10f, 61},
	{OUT - 0.374f, 0.120f,  0.330f, -0.780f, 0.400f,  0.22f, 71},
	{OUT - 0.500f, 0.900f, -1.000f, -0.960f, 0.430f,  0.00f, 81},
};
static const int NL = 6;
static float gap_at(v3 p, int i) { return 0.045f + 0.030f * gn(p * V(2.6f, 2.6f, 2.6f), 91 + i); }        // 软层掏进去多深
static float rock(v3 p) {
	arc b = bend(p); p = spin(p);
	float d = 9, deep = OUT - 0.088f;                                                      // deep = 这个角度上，还剩着的最外一层底下
	for (int i = 0; i < NL; i++) {
		const layer& k = LAY[i];
		float slab = smax(b.r - k.top, k.top - k.thick - b.r, 0.010f);
		float jag = 0.085f * facets(p + V(0, i * 1.3f, 0), 0.30f, k.seed) + 0.030f * facets(p + V(0, i * 1.3f, 0), 0.10f, k.seed + 1);
		float x1 = (k.stop + k.skew * p.z - b.th) * b.r + 1.35f * jag;                          // 往右下断在哪：每层断口斜着走，斜得都不一样
		if (i + 1 < NL) deep -= (k.top - k.thick - LAY[i + 1].top + LAY[i + 1].thick + 0.018f) * step01(-0.055f, 0.045f, x1);
		if (slab > 0.20f) { d = std::fmin(d, slab); continue; }
		float x0 = k.left - p.x + 0.20f * p.z + jag;                                      // 左头
		float z1 = p.z + 0.26f * p.y - 0.10f * p.x - k.front - 0.06f + jag * 0.8f, z0 = -p.z - 0.50f + 0.14f * p.y + 0.10f * std::fabs(p.x) + jag;      // 前脸往后仰，后背
		d = std::fmin(d, smax(slab, std::fmax(std::fmax(x0, x1), std::fmax(z1, z0)), 0.012f));
	}
	// 层跟层之间：软的薄层，缩进去一截；最里头两道不掏，是实的
	float rot = gap_at(p, 0) * step01(OUT - 0.46f, OUT - 0.36f, b.r) * step01(-0.35f, 0.05f, gn(V(b.th * 2.3f, b.r * 9.0f, 0.5f), 96) + 0.25f);
	rot *= mix(1.0f, 0.35f, step01(OUT - 0.115f, OUT - 0.090f, b.r));                        // 最上头那道掏得浅，不然顶上一片像悬着的
	// 露出来的层面上，薄皮没脱干净，一片一片差着一两厘米；顺着坡裂了两道
	deep += 0.015f * step01(-0.03f, 0.03f, facets(p, 0.26f, 97)) + 0.008f * step01(-0.02f, 0.02f, facets(p, 0.12f, 98)) - 0.010f;
	for (int k = 0; k < 2; k++) deep -= 0.030f * bell(p.z - (k ? 0.200f : -0.170f) + 0.035f * gn(V(b.th * 3.0f, k * 5.0f, 0.5f), 99) + 0.02f * facets(p, 0.14f, 100), 0.008f);
	float in = smax(b.r - deep, std::fmax(-0.720f - p.x + 0.20f * p.z, std::fmax(p.z + 0.26f * p.y - 0.10f * p.x - 0.455f + rot, -p.z - 0.44f + 0.14f * p.y + 0.10f * std::fabs(p.x))), 0.012f);
	return std::fmin(d, in);
}
// 滑下去的那片：弯处的外层，还弯着，斜靠在右边
struct flake { v3 at; float yaw, pitch, roll; v3 r; float thick, bow; int seed; };
static const flake F[] = {
	{{ 1.090f, 0.100f, 0.200f},  0.34f, 0.10f,  0.260f, {0.310f, 0.000f, 0.240f}, 0.040f, -0.55f, 101},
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
// 断口：外头几层往右下断开的那道沿
static float torn(v3 p) {
	if (loose(p)) return 0.0f;
	arc b = bend(p); float z = spin(p).z, t = 0;
	for (int i = 0; i < 4; i++) { const layer& k = LAY[i]; t = std::fmax(t, step01(0.13f, 0.06f, std::fabs((k.stop + k.skew * z - b.th) * b.r)) * step01(0.012f, 0.0f, std::fmax(b.r - k.top, k.top - k.thick - b.r))); }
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
#define OWN_SKIN
#include "limestone.hpp"
static float skin(v3 p) { return rock_skin(p); }
// 右边露出来的层面整片正对着光，照实做白过了头：淋了多少年，发乌发毛，颜色压深
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	float lid = step01(0.35f, 0.75f, 0.60f * n.x + 0.80f * n.y) * step01(-0.10f, 0.20f, p.x);
	c.alb = c.alb * mix(1.0f, 0.50f, lid); c.rough = mix(c.rough, std::fmax(c.rough, 0.86f), lid); c.damp *= mix(1.0f, 0.65f, lid);
	return c;
}
#include "kernels.hpp"
