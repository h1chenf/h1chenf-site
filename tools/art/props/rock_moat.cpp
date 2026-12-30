// 脚下让水掏了一圈的石头：一块又长又矮的石头坐在水边，涨水的时候水绕着它转，把脚跟前的泥沙全卷走了，掏出一圈沟；石头脚也让水啃进去一道凹槽，槽后头还是实石头，没掏穿。
// 卷起来的沙石堆在沟外头，成了半圈低低的滩；背水的左头水慢，沙就留在那儿，拖成一条越来越低的尾巴。
// 石头身上有一道土线：线上头是风吹雨打了几百年的，发黑、满是坑；线下头原来埋在土里，让水剥出来的，又白又滑。土线歪着，水咬的槽是平的。
// 影子：一块平顶的石头整个往左歪着，右边一面大斜坡朝着光；斜坡脚下一道黑的凹进去，再往外是半圈滩，中间空着；左头探在沙尾巴上头。
// 外头那半圈滩别一圈一圈的：石头坐在一圈圈的沙纹里，是日本的枯山水。
#include "core.hpp"
static const box BOX = {{-1.84f, -0.12f, -1.16f}, {1.66f, 0.96f, 1.24f}};
#include "erode.hpp"

static const plane H[] = {                                                                   // 往左歪的一块：右边是大斜坡，左边是往外探的
	side(0.06f, 1.0f, 0.12f, 0.420f), side(0.62f, 0.74f, 0.20f, 0.500f), side(1.0f, -0.12f, 0.06f, 0.800f), side(-0.93f, -0.36f, 0.05f, 0.680f), side(-0.50f, 0.86f, 0.14f, 0.640f),
	side(0.04f, -0.08f, 1.0f, 0.530f), side(0.22f, 0.70f, 0.68f, 0.560f), side(0.66f, 0.14f, 0.74f, 0.670f), side(-0.70f, 0.26f, 0.68f, 0.560f), side(0.02f, 0.10f, -1.0f, 0.560f), side(0.60f, 0.20f, -0.78f, 0.700f), side(0.0f, -1.0f, 0.0f, 0.460f),
};
static inline v3 own(v3 p) { return into(p - V(0.040f, 0.320f, -0.030f), 0.24f, 0.0f, 0.0f); }
static inline float lie0(v3 p) { return p.y + 0.16f * p.x + 0.05f * p.z + 0.020f * gn(p * 1.6f, 71); }      // 层跟着石头一起歪
static float rock(v3 p) {
	v3 w = V(gn(p * 1.5f, 1), 0.6f * gn(p * 1.5f + V(31, 0, 0), 2), gn(p * 1.5f + V(0, 47, 0), 3)) * 0.050f;
	float d = hull(own(p) + w, H, 12, 0.026f);
	if (d > 0.40f) return d;
	float out = step01(0.24f, 0.34f, p.y);                                                 // 土线上头才有层、有断口；埋过的那截是圆滑的
	d -= mix(0.010f, 0.030f, out) * strata(lie0(p), p, 0.230f, 21, 0.80f, 0.12f) + 0.007f * out * strata(lie0(p) + 0.02f, p, 0.060f, 22, 0.40f);
	d += mix(0.016f, 0.026f, out) * facets(p, 0.44f, 23) + 0.012f * out * facets(p + V(3, 0, 0), 0.14f, 24);
	return d;
}
static inline float soil(v3 p) { return 0.330f + 0.050f * (p.x - 0.1f) + 0.016f * gn(p * V(3.0f, 0.5f, 3.0f), 61) + 0.006f * gn(p * V(13.0f, 0.5f, 13.0f), 62); }      // 原来的地皮在石头上多高
// 绕着石头走到哪儿了：0 正右，往前（朝镜头）是正，pi/2 正前，pi 正左
static inline float turn_(v3 p) { return std::atan2((p.z + 0.04f) / 0.62f, (p.x - 0.05f) / 1.00f); }
static inline float hump(float a, float at, float w) { float d = a - at; if (d > 3.14159f) d -= 6.28318f; if (d < -3.14159f) d += 6.28318f; return std::exp(-sqr(d / w)); }
// 水咬进石头脚的槽：平的，不管石头歪不歪；迎水的右头最深，往左浅没。上唇陡、往外探，槽底圆，下唇往外摊开成一层台
static float bite(v3 p, float* prof = nullptr) {
	float a = turn_(p), deep = 0.450f * hump(a, 0.12f, 0.80f) + 0.230f * hump(a, 1.15f, 0.70f) + 0.100f * hump(a, -1.4f, 0.8f);
	deep *= 0.85f + 0.55f * gn(V(a * 1.7f, 0.5f, 0.5f), 63) + 0.22f * gn(V(a * 5.0f, 0.5f, 0.5f), 64);
	float roof = 0.285f + 0.022f * gn(V(a * 2.3f, 3.5f, 0.5f), 65) + 0.010f * gn(p * V(7.0f, 0, 7.0f), 66), t = (p.y - 0.045f) / (roof - 0.045f);      // 0 槽底下沿，1 上唇
	float k = t > 1 ? 0.0f : t < 0 ? 1.0f - 1.3f * sqr(sat(-t * 0.75f)) : std::pow(1.0f - std::pow(t, 3.2f), 0.55f);
	if (t < 0) k = std::fmax(0.0f, 0.86f * k); else k *= 0.86f + 0.14f * std::sin(3.1f * sat(t));
	if (prof) *prof = k * step01(0.02f, 0.07f, deep);
	// 槽里是一窝一窝的，窝跟窝当中有利棱，顺着水横着长
	cell c = worley(V(a * 7.5f, p.y * 13.0f, 0.5f) + V(gn(p * 5.0f, 67), gn(p * 5.0f, 68), 0) * 0.35f, 69, 0.85f);
	return std::fmax(deep, 0.0f) * k + (0.030f * (1.0f - std::fmin(c.f1 * c.f1 * 1.6f, 1.0f)) - 0.008f) * k * step01(0.02f, 0.08f, deep);
}
static float stony(v3 p) { float d = rock(p); if (d > 0.30f || p.y > 0.42f) return d; return d + bite(p); }
// 石头脚跟外头多远（平着量，照没掏过的石头算）
static float outside(v3 p) { return rock(V(p.x, 0.12f, p.z)); }
// 地：一圈沟，沟外头半圈低滩，左头拖一条尾巴。滩高低不匀，正前偏左豁开一道口子，沟里的水从那儿漏走
static float bed_y(v3 p) {
	float a = turn_(p), r = outside(p) + 0.05f * gn(p * V(2.6f, 0, 2.6f), 51);
	float wide = 0.15f + 0.14f * hump(a, 0.10f, 0.9f) + 0.07f * hump(a, 1.5f, 0.5f), h = 0.185f * hump(a, -0.10f, 0.55f) + 0.100f * hump(a, 0.92f, 0.36f) + 0.075f * hump(a, 2.02f, 0.26f) + 0.100f * hump(a, -1.3f, 0.7f) + 0.018f;
	h *= 1.0f + 0.55f * gn(p * V(3.4f, 0, 3.4f), 52);
	float x = (r - wide) / (r < wide ? 0.55f * wide : 0.34f + 0.14f * hump(a, 0.0f, 0.8f)), y = h * std::fmax(1.0f - sqr(x), -1.2f) - 0.020f;                    // 沟边陡，外头缓
	y = std::fmax(y, r < wide ? 0.004f : -0.2f);
	// 左头的沙尾巴：低低的一条，往左一路收没，脊偏一点、弯一点。堆高了单看是个小坟包
	float u = sat((p.x + 1.78f) / 1.14f), side_ = (p.z - 0.05f - 0.16f * std::sin(2.2f * u)) / (0.17f + 0.36f * u);
	float tail = 0.172f * std::pow(u, 1.15f) * std::exp(-sqr(side_)) - 0.016f; tail *= p.x > -0.40f ? step01(-0.10f, -0.40f, p.x) : 1.0f;
	return smax(y, tail, 0.05f) + 0.008f * gn(p * V(5.0f, 0, 5.0f), 53) + 0.0035f * gn(p * V(17.0f, 0, 17.0f), 54) - 0.050f * step01(1.02f, 1.22f, std::sqrt(sqr((p.x - 0.02f) / (p.x < 0 ? 1.62f : 1.36f)) + sqr((p.z - 0.03f) / 0.98f)) + 0.06f * gn(p * V(3.0f, 0, 3.0f), 55));
}
// 滩上和沟里的石子：大水挑过的，右头大、往左越来越小
struct cob { v3 at, r; float yaw, tip; };
static std::vector<cob> COB;
static inline float egg(v3 q, v3 r) { v3 a = V(q.x / r.x, q.y / r.y, q.z / r.z), b = V(a.x / r.x, a.y / r.y, a.z / r.z); float g = len(b), k = len(a); return g > 1e-6f ? k * (k - 1.0f) / g : -std::min({r.x, r.y, r.z}); }
static float cobs(v3 p, int* who = nullptr) {
	float d = 9; if (who) *who = -1;
	if (p.y > 0.40f) return d;
	for (int i = 0; i < (int)COB.size(); i++) {
		const cob& c = COB[i]; v3 q = p - c.at; float far = len(q) - c.r.x;
		if (far > std::fmin(d, 0.10f)) { d = std::fmin(d, far + 0.02f); continue; }
		q = into(q, c.yaw, c.tip, 0.6f * c.tip);
		float e = smax(egg(q, c.r), dot(norm(V(rnd1(i, 5) - 0.5f, 0.8f, rnd1(i, 6) - 0.5f)), q) - 0.58f * c.r.y, 0.30f * c.r.y) + 0.22f * c.r.y * facets(q * 0.8f + V((float)i, 0, 0), c.r.x * 1.1f, 76);
		if (e < d) { d = e; if (who) *who = i; }
	}
	return d;
}
static float base(v3 p) { return std::min({stony(p), (p.y - bed_y(p)) * 0.8f, cobs(p)}); }
extern "C" void ready() {
	COB.clear();
	for (int i = 0; i < 1800 && COB.size() < 72; i++) {
		auto k = [&](int j) { return rnd1(j, i * 31 + 5207); };
		int n = COB.size(); const bool stray = n >= 52; float big = stray ? mix(0.013f, 0.030f, sqr(k(1))) : n < 4 ? mix(0.066f, 0.088f, k(1)) : n < 16 ? mix(0.036f, 0.058f, k(1)) : mix(0.020f, 0.034f, k(1));
		float x = mix(-0.55f, 1.42f, std::sqrt(k(2))), z = mix(-0.70f, 1.05f, std::pow(k(3), 0.6f)); v3 at = V(x, 0, z); float r = outside(at);
		if (stray ? (r < 0.34f || bed_y(at) > 0.012f || x > 1.50f) : (r < 0.10f || r > 0.62f || (r < 0.24f && k(4) < 0.6f))) continue;      // 多数在滩上，沟里留几颗；最后二十颗小的散在滩边外头，滩的边才不像拿刀切的
		if (n < 16 && x < 0.20f && k(12) < 0.8f) continue;                                               // 大的多在迎水的右头
		cob c; c.r = V(big, big * mix(0.50f, 0.72f, k(7)), big * mix(0.70f, 0.92f, k(8))); c.yaw = 6.28f * k(9); c.tip = 0.6f * (k(10) - 0.5f);
		c.at = V(x, std::fmax(bed_y(at), stray ? 0.0f : -1.0f) + c.r.y * mix(-0.15f, 0.30f, k(11)), z);
		if (stony(c.at) < 0.6f * big) continue;
		bool ok = true;
		for (const cob& o : COB) if (len(V(o.at.x - x, 0, o.at.z - z)) < 0.90f * (o.r.x + big)) { ok = false; break; }
		if (ok) COB.push_back(c);
	}
}
static float lie(v3 p) { return lie0(p) + 1.0f; }
static bool is_cob(v3 p) { return cobs(p) < (p.y - bed_y(p)) * 0.8f + 0.001f; }
static bool is_bar(v3 p) { return p.y < 0.42f && std::fmin((p.y - bed_y(p)) * 0.8f, cobs(p)) < stony(p); }
static float below(v3 p) { return step01(0.012f, -0.014f, p.y - soil(p)); }                          // 土线下头（1）还是上头（0）
static float torn(v3 p) { return is_bar(p) ? 1.0f : 0.92f * below(p); }                               // 埋过的那截和石子滩不敲不冲
struct lane { float x, z, dx, dz, w, deep; };                                                  // 雨沟：从哪儿、朝哪边走、多宽、多深。就五道，宽窄悬殊；到处都冲，整块就成了蒸糕、蜡烛
static const lane LANE[] = {{0.300f, 0.260f, 0.90f, 0.44f, 0.060f, 1.00f}, {0.360f, 0.060f, 0.99f, 0.10f, 0.026f, 0.55f}, {0.320f, -0.190f, 0.98f, -0.16f, 0.085f, 0.90f}, {-0.340f, 0.300f, -0.12f, 0.99f, 0.030f, 0.60f}, {0.020f, 0.330f, 0.10f, 0.99f, 0.050f, 0.45f}};
static float gutter(v3 p) {
	float w = 0, bend = 0.035f * gn(V(p.x * 3.0f, p.y * 3.0f, p.z * 3.0f), 35);
	for (const lane& k : LANE) { float ex = p.x - k.x, ez = p.z - k.z, on = ex * k.dx + ez * k.dz, off = std::fabs(-ex * k.dz + ez * k.dx + bend); w = std::fmax(w, k.deep * step01(1.15f * k.w, 0.55f * k.w, off) * step01(-0.10f, 0.02f, on)); }
	return w * (1.0f - below(p));
}
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w; w.seed = 47; w.fin = 0.012f; w.old = 260; w.old_hi = 0.075f; w.leaf = 0.0030f; w.crumb = 0.0032f; w.gut = 0.00022f;
	w.chips = 0; w.foot = 0.06f; w.share = 0; w.least = 200;
	weather(base, lie, torn, gutter, w);
	no_pans(G, 0.005f, 0.30f, is_bar);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.94f, 0.10f, 0.30f)), -0.360f, 0.050f, 0.9f, 141}, {norm(V(0.30f, 0.20f, 0.93f)), 0.300f, 0.040f, 0.5f, 151}};
static const seam SEAM[] = {{1.330f, 0.012f, 0.013f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, -0.420f, 0.046f, 0.74f, 0.34f, 1}, {1, 0.080f, 0.014f, 0.74f, 0.38f, 2}, {1, 0.340f, 0.022f, 0.70f, 0.34f, 3}};
static float crown(v3 p) { return (1.0f - below(p)) * step01(0.36f, 0.62f, p.y); }
static float sore(v3 p) { return (1.0f - below(p)) * step01(0.0f, 0.25f, gn(p * 2.2f, 90)); }
static const float FILM = 0.5f;
static const float PITS = 0.8f;
#define DENT 0.5f
#define WETROUGH 0.42f
#define OWN_SKIN
#include "limestone.hpp"
static float pebble(v3 p, cell* c, float* r) {                                                       // 滩上铺的：大的一层、小的一层叠着，右边粗，越往左越细，尾巴上是粗沙
	const float left = step01(0.40f, -0.70f, p.x), thick = step01(-0.45f, 0.35f, gn(p * V(3.6f, 0, 3.6f), 818)); float best = 0; *r = 0.05f; c->f1 = 1; c->id = 0;
	for (int k = 0; k < 2; k++) {
		const float fine = (k ? 52.0f : 23.0f) * mix(1.0f, 1.7f, left);
		cell q = worley(V(p.x, 0.35f * p.y, p.z) * fine + V(gn(p * 9.0f, 811 + k * 5), k * 7.0f, gn(p * 9.0f, 812 + k * 5)) * 0.35f, 810 + k, 0.85f);
		const float u = rnd(mixh(q.id + 3)), big = k ? mix(0.26f, 0.50f, u) : mix(0.24f, 0.54f, u * u);
		if (rnd(mixh(q.id + 11)) > (k ? 0.90f : 0.72f * thick) * mix(1.0f, 0.45f, left)) continue;               // 有的地方密、有的地方疏。一粒挨一粒一样大，像一堆咖啡豆
		const float h = std::sqrt(std::fmax(1.0f - sqr(q.f1 / big), 0.0f)) * big / fine * (k ? 0.8f : 1.0f);
		if (h > best) { best = h; *c = q; *r = big; }
	}
	return best;
}
static float silty(v3 p) { return 0.90f * step01(0.30f, 0.56f, gn(p * V(2.8f, 0, 2.8f), 816) + 0.30f * step01(0.030f, 0.0f, p.y) + 0.25f * step01(-0.5f, -1.0f, p.x)); }      // 细泥盖住石子的地方：沟底、尾巴梢
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	if (is_bar(p)) {
		if (is_cob(p)) return d + 0.0006f * fbm(p * 60.0f, 3, 161, 0.6f);
		cell c; float r, h = pebble(p, &c, &r), s = silty(p);
		return d + mix(0.0040f - 0.75f * h, 0.0016f * fbm(p * 26.0f, 4, 163, 0.55f), s) + 0.0016f * fbm(p * 70.0f, 3, 162, 0.6f);
	}
	float w = below(p);
	if (w <= 0) return rock_skin(p);
	// 埋过、又让水磨过的：滑，薄层还摸得出来。几道平平的水印子，是水一回一回停在那儿咬的
	float k = 0; bite(p, &k);
	float s = d - 0.0018f * leaf_bed(p) + 0.0009f * fbm(p * 30.0f, 3, 161, 0.6f), at = p.y + 0.004f * gn(p * V(4.0f, 0, 4.0f), 164);
	for (float y : {0.082f, 0.118f, 0.170f, 0.226f}) s += 0.0030f * bell(at - y, 0.0050f) * step01(-0.25f, 0.15f, gn(p * V(3.0f, 0, 3.0f) + V(0, y * 90.0f, 0), 165)) * k;
	return w > 0.995f ? s : mix(rock_skin(p), s, w);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	if (is_bar(p)) {
		Paint c; int who; cobs(p, &who); uint32_t id; float gap = 0;
		if (is_cob(p)) id = mixh(who * 77 + 5); else { cell q; float r; pebble(p, &q, &r); id = q.id; gap = step01(0.80f, 1.10f, q.f1 / r); }
		float t = mix(0.11f, is_cob(p) ? 0.25f : 0.28f, sqr(rnd(mixh(id + 9)))) * (1.0f + 0.22f * gn(p * V(30.0f, 60.0f, 30.0f) + V(rnd(id) * 9, 0, 0), 813) + 0.12f * gn(p * 140.0f, 814)), s = is_cob(p) ? 0.0f : silty(p);
		v3 mud = V(0.098f, 0.087f, 0.070f) * (1.0f + 0.35f * fbm(p * 8.0f, 3, 817));
		c.alb = mix(V(1.0f, 0.99f, 0.95f) * mix(t, 0.060f, gap), mud, s) * mix(1.0f, 0.5f, cave);
		float low = step01(0.045f, 0.010f, p.y), wet = sat(0.45f + 0.5f * low + 0.20f * n.y + 0.3f * gn(p * 4.0f, 815));
		c.rough = mix(0.86f, mix(0.66f, 0.34f, low), wet * (1.0f - 0.5f * gap)); c.damp = wet * 0.8f;
		return c;
	}
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	float w = below(p);
	if (w > 0.0f) {
		float y = bed(p), lay = 0.26f * gn(V(1.7f, y * 11.0f, 0.3f), 191) + 0.18f * gn(V(2.7f, y * 37.0f, 1.3f), 192) + 0.12f * fbm(p * 9.0f, 3, 193);
		v3 a = V(1.0f, 0.985f, 0.94f) * (0.42f * (1.0f + lay)) * (1.0f + 0.35f * edge) * mix(1.0f, 0.55f, cave);
		a = a * mix(1.0f, 0.60f, step01(0.35f, 0.65f, dot(n, V(0.45f, 0.55f, -0.70f))));
		a = a * (1.0f - 0.22f * step01(0.10f, 0.35f, gn(p * V(5.0f, 1.2f, 5.0f), 195)));                        // 从土线上淌下来的黑水，一缕一缕
		float at = p.y + 0.004f * gn(p * V(4.0f, 0, 4.0f), 164), green = 0;
		for (float yy : {0.082f, 0.118f, 0.170f, 0.226f}) green = std::fmax(green, bell(at - yy, 0.0065f));
		a = a * (1.0f - 0.40f * green) * mix(0.62f, 1.0f, step01(0.040f, 0.095f, at));                            // 水印子发暗，常年泡着的那截最深
		c.alb = mix(c.alb, a, w);
		float slick = step01(-0.30f, 0.35f, gn(V(p.x * 9.0f, p.y * 3.0f, p.z * 9.0f), 194));
		c.rough = mix(c.rough, mix(0.66f, 0.42f, slick), w); c.damp = mix(c.damp, mix(0.40f, 0.80f, std::fmax(slick, step01(0.10f, 0.05f, p.y))), w);
	}
	return c;
}
#include "kernels.hpp"
