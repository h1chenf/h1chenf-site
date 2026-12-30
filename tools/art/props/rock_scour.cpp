// 水刷出来的石头：涧底的一块石头，几百年的大水从右头冲上来，在它背上刷出一道一道长长的凹面；凹面和凹面碰头的地方留下利棱，一道比一道高，全往左倒着，像冻住的几个浪头。
// 刷过的地方滑、浅；左头是后来整块崩掉的，断面又糙又黑，看得见它原来是一层一层的灰石头。两道浪当中的窝里卡着一把滚圆的石子，磨它的就是这些。
// 影子：又长又低，背上三四个往左倒的尖，凹着爬上去、陡着掉下来，高低和远近都不一样；左头齐齐断掉。
// 尖别一样高、别排匀：排匀了是恐龙的背、是锯子；尖也别立太高：立起来一片套一片是歌剧院，当中一片最尖的是鱼鳍。
#include "core.hpp"
static const box BOX = {{-1.58f, -0.14f, -0.92f}, {1.72f, 1.02f, 1.06f}};
#include "erode.hpp"

static const plane H[] = {
	side(-1.0f, 0.40f, 0.26f, 1.230f), side(-0.86f, 0.10f, -0.50f, 1.300f), side(1.0f, 0.10f, 0.0f, 1.560f), side(0.03f, 0.16f, 1.0f, 0.560f), side(-0.55f, 0.20f, 0.80f, 0.930f), side(0.42f, 0.20f, 0.88f, 0.860f),
	side(0.0f, 0.16f, -1.0f, 0.700f), side(0.50f, 0.10f, -0.86f, 0.980f), side(0.0f, 1.0f, 0.0f, 1.000f), side(0.0f, -1.0f, 0.0f, 0.500f),
};
static inline float lie0(v3 p) { return p.y - 0.07f * p.x + 0.10f * p.z + 0.018f * gn(p * 1.6f, 71); }
static float rock(v3 p) {                                                                   // 没刷过的那块石头：左头、正面底下、背后
	v3 w = V(gn(p * 1.5f, 1), 0.6f * gn(p * 1.5f + V(31, 0, 0), 2), gn(p * 1.5f + V(0, 47, 0), 3)) * 0.060f;
	float d = hull(p + w, H, 10, 0.030f);
	if (d > 0.35f) return d;
	d -= 0.056f * strata(lie0(p), p, 0.150f, 21, 0.70f, 0.12f) + 0.014f * strata(lie0(p) + 0.02f, p, 0.050f, 22, 0.50f);
	d += 0.050f * facets(p, 0.36f, 23) + 0.014f * facets(p + V(3, 0, 0), 0.13f, 24);
	return d;
}
// 一道一道的浪：尖在哪（顺着水量）、多高、爬上去那段多长、起头多高、越往上越陡几成；背水那面往下斜出去几成（立陡的就成了一片薄刀子）
struct surge { float at, top, run, foot, bend, lean; };
static const surge W[] = {
	{-0.920f, 0.270f, 0.640f, 0.015f, 1.5f, 0.10f},
	{ 0.170f, 0.525f, 1.160f, 0.110f, 1.8f, -0.04f},
	{ 0.760f, 0.400f, 0.560f, 0.270f, 1.4f, 0.16f},
	{ 1.660f, 0.600f, 0.900f, 0.290f, 1.8f, 0.05f},
};
static const int NW = 4;
static inline float down(v3 p) { return -p.x - 0.34f * p.z + 0.120f * gn(V(p.x * 0.9f, 0.5f, p.z * 1.5f), 61) + 0.045f * gn(V(p.x * 2.6f, 0.5f, p.z * 3.4f), 62) + 0.09f * std::sin(2.6f * p.z + 0.6f); }      // 顺着水走到哪儿了：往左、往跟前
static inline float slope(float z) { float a = z > -0.05f ? sat((z + 0.05f) / 0.86f) : sat((-0.05f - z) / 0.80f); return 1.0f - (z > -0.05f ? 0.62f : 0.62f) * std::pow(a, 1.8f); }      // 背往前、往后低下去
static float waves(v3 p, int* who = nullptr) {
	float u = down(p), low = slope(p.z), d = 9;
	for (int i = 0; i < NW; i++) {
		const surge& k = W[i];
		float top = k.top * (1.0f + 0.09f * gn(V(p.z * 2.1f, i * 3.7f, 0.5f), 63)) * low, foot = k.foot * low, s = (u - k.at + k.run) / k.run;
		float y = s > 0 ? foot + (top - foot) * std::pow(std::fmin(s, 1.15f), k.bend) : foot + 0.85f * s * k.run;
		float g = s > 0 ? k.bend * (top - foot) / k.run * std::pow(std::fmin(s, 1.0f), k.bend - 1.0f) : 0.85f;
		// 凹面上还有小的凹面：一窝一窝，顺着水拉长，窝和窝的交界是利的
		cell c = worley(V(u * 2.6f + 0.5f * i, p.z * 5.2f, i + 0.5f) + V(0, 0.45f * gn(V(u * 2.0f, p.z * 2.0f, i + 0.5f), 64), 0), 65 + i, 0.9f), c2 = worley(V(u * 8.0f, p.z * 13.0f, i + 0.5f), 75 + i, 0.9f);
		y += (0.070f * std::fmin(c.f1 * c.f1 * 1.3f, 1.0f) - 0.030f + 0.014f * std::fmin(c2.f1 * c2.f1 * 1.3f, 1.0f)) * low;
		float a = (p.y - y) / std::sqrt(1.0f + g * g), in = std::fmax(top - p.y, 0.0f), back = (u - k.at - k.lean * in + 0.045f * bell(in - 0.20f, 0.10f) + 0.030f * gn(V(p.x * 3.0f, p.y * 5.0f, p.z * 3.0f), 66 + i)) * 0.80f;
		float e = smax(a, back, i == 1 ? 0.075f : 0.034f);                                          // 当中最高的那道磨圆，尖着像鱼鳍
		if (e < d) { if (who) *who = i; }
		d = smin(d, e, 0.022f);
	}
	return d;
}
static float stony(v3 p) { float r = rock(p); if (r > 0.10f) return r; return smax(r, waves(p), 0.012f); }
static float seat(float x, float z) {                                                        // 从天上往下落，石头面在多高
	float y = 1.0f; for (int i = 0; i < 60 && y > -0.1f; i++) { float d = stony(V(x, y, z)); if (d < 0.003f) return y; y -= std::fmax(0.7f * d, 0.004f); } return -0.1f;
}
// 脚下：右头一小片冲来的石子
static float bar(v3 p) {
	float h = 0.090f * bell(p.x - 1.22f, 0.30f) * bell(p.z - 0.40f, 0.34f) + 0.060f * bell(p.x - 0.62f, 0.42f) * bell(p.z - 0.76f, 0.20f) + 0.050f * bell(p.x + 0.52f, 0.50f) * bell(p.z - 0.78f, 0.16f);
	return h - 0.028f - 0.070f * step01(0.78f, 1.02f, std::sqrt(sqr((p.x - 0.07f) / 1.60f) + sqr((p.z - 0.07f) / 0.95f)) + 0.05f * gn(p * V(3.0f, 0, 3.0f), 54)) + 0.010f * gn(p * V(4.0f, 0, 4.0f), 53);
}
// 当中那道浪的背后水慢，沙石就留在那个窝里：一溜斜斜的沙，往跟前低下去
static float nook(v3 p) {
	float x = p.x + 0.215f - 0.05f * std::sin(5.0f * p.z);
	return 0.284f - 0.165f * std::fmax(p.z, 0.0f) + 0.16f * x + 0.010f * gn(p * V(7.0f, 0, 7.0f), 56) - 1.6f * std::fmax(std::fabs(x) - 0.150f, 0.0f) - 2.6f * std::fmax(std::fabs(p.z - 0.08f) - 0.32f, 0.0f);
}
static inline float sand(v3 p) { return std::fmin((p.y - bar(p)) * 0.8f, (p.y - nook(p)) * 0.55f); }
// 滚圆的石子：大的一颗颗摆，小的铺在皮上。头一把卡在当中那个窝里，在那道浪的影子底下；散在亮的坡上，远看是一把黑点
struct cob { v3 at, r; float yaw, tip; };
static std::vector<cob> COB;
static inline float egg(v3 q, v3 r) { v3 a = V(q.x / r.x, q.y / r.y, q.z / r.z), b = V(a.x / r.x, a.y / r.y, a.z / r.z); float g = len(b), k = len(a); return g > 1e-6f ? k * (k - 1.0f) / g : -std::min({r.x, r.y, r.z}); }
static float cobs(v3 p, int* who = nullptr) {
	float d = 9; if (who) *who = -1;
	for (int i = 0; i < (int)COB.size(); i++) {
		const cob& c = COB[i]; v3 q = p - c.at; float far = len(q) - c.r.x;
		if (far > std::fmin(d, 0.10f)) { d = std::fmin(d, far + 0.02f); continue; }
		q = into(q, c.yaw, c.tip, 0.6f * c.tip);
		float e = smax(egg(q, c.r), dot(norm(V(rnd1(i, 5) - 0.5f, 0.8f, rnd1(i, 6) - 0.5f)), q) - 0.62f * c.r.y, 0.35f * c.r.y) + 0.20f * c.r.y * facets(q * 0.8f + V((float)i, 0, 0), c.r.x * 1.1f, 66);      // 有棱有面的滚石，不是鸡蛋
		if (e < d) { d = e; if (who) *who = i; }
	}
	return d;
}
static float base(v3 p) { return std::min({stony(p), sand(p), cobs(p)}); }
extern "C" void ready() {
	COB.clear();
	for (int i = 0; i < 900 && COB.size() < 52; i++) {
		auto k = [&](int j) { return rnd1(j, i * 31 + 4401); };
		bool pocket = COB.size() < 19; float big = pocket ? (COB.size() < 3 ? mix(0.050f, 0.068f, k(1)) : COB.size() < 8 ? mix(0.030f, 0.044f, k(1)) : mix(0.014f, 0.026f, k(1))) : COB.size() < 28 ? mix(0.050f, 0.078f, k(1)) : mix(0.018f, 0.036f, k(1));
		float x, z, y;
		if (pocket) { z = 0.17f + 0.25f * (k(5) + k(6) - 1.0f); x = -0.215f + 0.05f * std::sin(5.0f * z) + 0.13f * (k(3) + k(4) - 1.0f); y = std::fmax(seat(x, z), nook(V(x, 0, z))); if (y < 0.14f || y > 0.34f) continue; }      // 只留在窝里，坡上搁不住
		else { bool r = k(2) < 0.6f; x = r ? 1.14f + 0.44f * (k(3) + k(4) - 1.0f) : 0.10f + 0.9f * (k(3) + k(4) - 1.0f); z = (r ? 0.42f : 0.84f) + (r ? 0.36f : 0.14f) * (k(5) + k(6) - 1.0f); y = bar(V(x, 0, z)); }
		cob c; c.r = V(big, big * mix(0.55f, 0.75f, k(7)), big * mix(0.72f, 0.92f, k(8))); c.yaw = 6.28f * k(9); c.tip = 0.5f * (k(10) - 0.5f);
		c.at = V(x, y + c.r.y * mix(pocket ? 0.0f : 0.10f, 0.50f, k(11)), z);
		if (stony(c.at) < (pocket ? -0.2f : 0.5f) * big) continue;
		bool ok = true;
		for (const cob& o : COB) if (len(V(o.at.x - x, 0, o.at.z - z)) < 0.86f * (o.r.x + big)) { ok = false; break; }
		if (ok) COB.push_back(c);
	}
}
static float lie(v3 p) { return lie0(p) + 1.0f; }
static bool is_cob(v3 p) { float c = cobs(p); return c < sand(p) + 0.001f && c < stony(p); }
static bool is_bar(v3 p) { return is_cob(p) || (p.y < 0.36f && sand(p) < stony(p)); }
static float wet_way(v3 p) {                                                                 // 刷过的面（1）还是没刷过的糙石头（0）
	float r = rock(p); if (r > 0.06f) return 0.0f;
	return step01(-0.012f, 0.010f, waves(p) - r + 0.010f * gn(p * 14.0f, 73));
}
static float torn(v3 p) { return is_bar(p) ? 1.0f : mix(0.88f, 1.0f, wet_way(p)); }                     // 刷过的面和石子滩不敲不冲，本来就是磨好的；断面也少磨：一层一层的台阶磨秃了就成了面团
static float gutter(v3) { return 0.0f; }
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w; w.seed = 31; w.fin = 0.009f; w.old = 150; w.old_hi = 0.060f; w.soft = 1; w.leaf = 0.0034f; w.crumb = 0.0036f; w.drizzle = 0.00005f;
	w.chips = 90; w.chip_hi = 0.034f; w.chip_any = 0.0f; w.foot = 0.06f; w.share = 0; w.least = 200;
	weather(base, lie, torn, gutter, w);
	// 刷过的那几面照原来的形放回去：窝和窝碰头的利棱是水磨出来的，再淋一遍就化了
	const field worn = G;
	fill(G, BOX.lo, BOX.hi, w.fine, [&](v3 p) {
		const float a = worn.at(p); if (std::fabs(a) > 0.045f) return a;
		const float k = is_bar(p) ? 1.0f : wet_way(p); return k > 0.0f ? mix(a, base(p), k) : a;
	});
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.92f, 0.20f, 0.34f)), -0.700f, 0.040f, 0.9f, 141}, {norm(V(0.50f, 0.80f, 0.30f)), 0.640f, 0.030f, 0.8f, 151}};
static const seam SEAM[] = {{1.300f, 0.012f, 0.013f, 171}, {1.620f, 0.010f, 0.012f, 172}};
static const float LOW = 0.10f;
static const inkline INK[] = {{1, -0.900f, 0.050f, 0.95f, 0.12f, 1}, {1, -0.610f, 0.016f, 0.90f, 0.40f, 2}, {1, 0.760f, 0.022f, 0.62f, 0.16f, 3}};
static float crown(v3 p) { return (1.0f - wet_way(p)) * step01(0.42f, 0.86f, p.y + 0.22f * step01(0.2f, 0.9f, p.x)); }
static float sore(v3 p) { return (1.0f - wet_way(p)) * step01(0.0f, 0.25f, gn(p * 2.2f, 90)); }
static const float FILM = 0.4f;
static const float PITS = 0.8f;
#define DENT 0.5f
#define WETROUGH 0.38f
#define OWN_SKIN
#include "limestone.hpp"
// 石子滩：一颗挨一颗滚圆的小石子
static float pebble(v3 p, cell* c, float* r) {
	*c = worley(V(p.x, 0.35f * p.y, p.z) * 27.0f + V(gn(p * 9.0f, 811), 0, gn(p * 9.0f, 812)) * 0.35f, 810, 0.85f);
	*r = 0.30f + 0.22f * rnd(mixh(c->id + 3));
	return std::sqrt(std::fmax(1.0f - sqr(c->f1 / *r), 0.0f)) * *r / 27.0f;
}
// 两道白筋挨着，横着切过水槽，弯成一张弓。别让它跟壁贴着走，贴着走就摊成一片花
static float veins(v3 p) {
	const float d = dot(norm(V(0.30f, 0.34f, 0.89f)), p) - 0.185f + 0.016f * gn(p * 2.2f, 821) + 0.0025f * gn(p * 15.0f, 822), w = 0.0050f * (0.45f + 0.9f * step01(-0.35f, 0.35f, gn(p * 3.4f, 823)));
	return std::fmax(step01(w * 1.3f, w * 0.7f, std::fabs(d)), 0.8f * step01(0.0024f, 0.0012f, std::fabs(d + 0.043f + 0.010f * gn(p * 2.7f, 824))) * step01(-0.10f, 0.10f, gn(p * 4.0f, 825)));
}
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	if (is_bar(p)) {
		if (is_cob(p)) return d + 0.0006f * fbm(p * 60.0f, 3, 161, 0.6f);
		cell c; float r, h = pebble(p, &c, &r);
		return d + 0.0040f - 0.75f * h + 0.0008f * fbm(p * 70.0f, 3, 162, 0.6f);
	}
	float w = wet_way(p);
	// 磨光的地方：薄层还摸得出来，疏疏几个让石子磕的小坑，白筋比石头硬，凸一线
	if (w > 0.0f) {
		float s = d - 0.0010f * leaf_bed(p) + 0.0007f * fbm(p * 38.0f, 3, 161, 0.6f) + 0.0022f * step01(0.38f, 0.60f, fbm(p * V(24.0f, 30.0f, 24.0f), 2, 129, 0.45f)) * step01(0.00f, 0.35f, gn(p * 3.0f, 130)) - 0.0004f * veins(p);
		return w > 0.995f ? s : mix(rock_skin(p), s, w);
	}
	return rock_skin(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	if (is_bar(p)) {
		Paint c; int who; cobs(p, &who); uint32_t id; float gap = 0;
		if (is_cob(p)) id = mixh(who * 77 + 5); else { cell q; float r; pebble(p, &q, &r); id = q.id; gap = step01(0.80f, 1.10f, q.f1 / r); }
		float t = mix(0.17f, 0.46f, sqr(rnd(mixh(id + 9)))) * (1.0f + 0.22f * gn(p * V(30.0f, 60.0f, 30.0f) + V(rnd(id) * 9, 0, 0), 813) + 0.12f * gn(p * 140.0f, 814));
		if (rnd(mixh(id + 21)) < 0.18f) t *= 1.0f + 0.9f * bell(dot(p, norm(V(rnd(id) - 0.5f, 0.6f, rnd(mixh(id)) - 0.5f))) * 30.0f - std::floor(rnd(id) * 7) , 0.12f);      // 几颗带一道白筋
		c.alb = V(1.0f, 0.99f, 0.95f) * (t * mix(1.0f, 0.30f, gap) * mix(1.0f, 0.5f, cave));
		float low = step01(0.05f, -0.03f, p.y), wet = sat(0.55f + 0.4f * low + 0.25f * n.y + 0.3f * gn(p * 4.0f, 815));
		c.rough = mix(0.75f, 0.36f, wet * (1.0f - 0.5f * gap)); c.damp = wet;
		return c;
	}
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	float w = wet_way(p);
	if (w > 0.0f) {
		// 磨光的石头：看得见里头的层，一道深一道浅顺着弯过去；老水位留下两道淡印子
		float lay = 0.26f * gn(V(1.7f, bed(p) * 11.0f, 0.3f), 191) + 0.16f * gn(V(2.7f, bed(p) * 37.0f, 1.3f), 192) + 0.14f * fbm(p * 9.0f, 3, 193);
		v3 a = V(1.0f, 0.99f, 0.96f) * (0.155f * (1.0f + lay)) * (1.0f + 0.30f * edge) * mix(1.0f, 0.55f, cave);
		a = a * mix(1.0f, 0.66f, step01(0.35f, 0.65f, dot(n, V(0.45f, 0.55f, -0.70f))));            // 朝着光的那片压一压，不然一片白：亮的尖顶坐在黑底上是雪山
		a = a * mix(1.0f, 0.62f, step01(0.05f, 0.40f, gn(p * V(3.2f, 5.0f, 3.2f), 196) + 0.35f * step01(0.30f, 0.05f, p.y)));      // 常年湿着的地方长了一层黑膜，一片一片
		a = mix(a, V(0.52f, 0.52f, 0.50f) * mix(1.0f, 0.66f, step01(0.35f, 0.65f, dot(n, V(0.45f, 0.55f, -0.70f)))), 0.85f * veins(p));
		c.alb = mix(c.alb, a, w);
		// 干的地方要哑：逆光擦着湿面过来，反光一亮，颜色再深也是一片白，层纹全看不见。水只剩几缕，顺着窝往下挂
		float slick = step01(0.12f, 0.42f, gn(V(p.x * 5.0f - p.y * 4.0f, p.y * 3.0f, p.z * 13.0f), 194) + 0.35f * cave);
		c.rough = mix(c.rough, mix(0.95f, 0.62f, slick), w); c.damp = mix(c.damp, mix(0.08f, 0.70f, slick), w);
	}
	// 石头是一层一层长的：层有深有浅，当中夹着细细的黑层缝，从刷过的面一直接到断面上，两样才是同一块石头。水刷出来的窝把层切开，弯成一圈一圈的纹
	const float y = bed(p) + 0.022f * gn(p * 1.9f, 197) + 0.004f * gn(p * 11.0f, 198), q = y * 15.0f, big = y * 7.0f; const int i = (int)std::floor(q); const float u = q - i;
	const float at = mix(0.25f, 0.75f, rnd1(i, 301)), wid = mix(0.05f, 0.30f, sqr(rnd1(i, 302))), dark = mix(0.30f, 0.72f, rnd1(i, 303)), ib = std::floor(big), ub = big - ib;
	c.alb = c.alb * mix(mix(0.62f, 1.22f, rnd1((int)ib, 304)), mix(0.62f, 1.22f, rnd1((int)ib + 1, 304)), step01(0.86f, 1.0f, ub)) * (1.0f - dark * step01(wid, wid * 0.55f, std::fabs(u - at)));
	return c;
}
#include "kernels.hpp"
