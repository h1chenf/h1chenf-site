// 水磨出槽来的石头：躺在涧底，涨水的时候水从石头背上翻过来，几百年磨出一道滑溜的水槽：从后头的矮口子进，扭一下，从前脸当中流到脚下。
// 石头别处还是糙的、方的、顶上发黑；只有槽里是滑的、浅的，一窝一窝顺着水的波纹。槽的左壁朝着光，亮成弯弯的一片。脚下冲出一个浅窝，窝里窝边一把滚圆的石子。
// 影子是一座左高右低的小山，当中让水豁开一道圆底的口子，看得见后头的雾。左肩越挨着槽越高，右肩矮、长。
// 槽要窄、要弯；宽了直了就是一把椅子、一个马鞍。槽底要露着天，拐到石头背后去就成了一个黑窟窿。
#include "core.hpp"
static const box BOX = {{-1.52f, -0.16f, -0.94f}, {1.58f, 1.26f, 1.10f}};
#include "erode.hpp"

static const plane H[] = {                                                                   // 左肩：高的那块，顶往左斜下去，正脸往后仰
	side(1.0f, 0.10f, 0.10f, 0.700f), side(-1.0f, 0.22f, 0.24f, 0.600f), side(-0.30f, 1.0f, 0.10f, 0.560f), side(0.02f, -1.0f, 0.0f, 0.600f),
	side(-0.10f, 0.26f, 1.0f, 0.620f), side(-0.08f, 0.10f, -1.0f, 0.620f), side(-0.86f, 0.62f, 0.16f, 0.560f), side(-0.38f, 0.30f, 0.86f, 0.650f), side(-0.30f, 0.80f, -0.50f, 0.640f),
};
static const plane R[] = {                                                                   // 右肩：矮的那块，往右一路低下去
	side(1.0f, 0.34f, 0.12f, 0.880f), side(-1.0f, 0.10f, 0.0f, 0.900f), side(0.26f, 1.0f, 0.12f, 0.400f), side(0.02f, -1.0f, 0.0f, 0.600f),
	side(0.10f, 0.24f, 1.0f, 0.580f), side(0.04f, 0.14f, -1.0f, 0.640f), side(0.62f, 0.44f, 0.66f, 0.840f), side(0.66f, 0.70f, -0.36f, 0.760f),
};
static inline v3 left_(v3 p) { return into(p - V(-0.660f, 0.460f, -0.060f), 0.10f, 0.03f, 0.040f); }
static inline v3 right_(v3 p) { return into(p - V(0.560f, 0.300f, 0.000f), -0.12f, 0.02f, -0.050f); }
static inline float lie0(v3 p) { return p.y - 0.10f * p.x + 0.08f * p.z + 0.020f * gn(p * 1.6f, 71); }
static float rock(v3 p) {
	v3 w = V(gn(p * 1.5f, 1), 0.6f * gn(p * 1.5f + V(31, 0, 0), 2), gn(p * 1.5f + V(0, 47, 0), 3)) * 0.070f;
	float a = hull(left_(p) + w, H, 9, 0.045f), b = hull(right_(p) + w, R, 8, 0.060f), d = smin(a, b, 0.080f);
	if (d > 0.35f) return d;
	d -= 0.040f * strata(lie0(p), p, 0.240f, 21, 0.80f, 0.12f) + 0.007f * strata(lie0(p) + 0.02f, p, 0.062f, 22, 0.40f) * step01(-0.10f, 0.25f, gn(p * 1.6f, 25));
	d += 0.044f * facets(p, 0.42f, 23) + 0.012f * facets(p + V(3, 0, 0), 0.15f, 24);
	return d;
}
// 水槽：一条弯路，每一处槽底多高、半宽多少；断面是圆底的，左壁缓些好接光，到上头才陡
struct bend { float x, z, y, w; };
static const bend C[] = {{0.400f, -1.10f, 0.640f, 0.30f}, {0.300f, -0.62f, 0.590f, 0.22f}, {0.110f, -0.26f, 0.490f, 0.20f}, {-0.100f, 0.08f, 0.350f, 0.20f}, {-0.140f, 0.42f, 0.180f, 0.24f}, {0.020f, 0.76f, 0.020f, 0.34f}, {0.250f, 1.16f, -0.060f, 0.55f}};
struct spot { float along, e, w, y; };
static spot path(v3 p) {
	spot o{0, 9, 1, 0}; float best = 9, gone = 0;
	for (int i = 0; i + 1 < 7; i++) {
		float dx = C[i + 1].x - C[i].x, dz = C[i + 1].z - C[i].z, l = std::sqrt(dx * dx + dz * dz), t = ((p.x - C[i].x) * dx + (p.z - C[i].z) * dz) / (l * l);
		t = clampf(t, i ? 0.0f : -1.0f, i < 5 ? 1.0f : 2.0f);
		float qx = p.x - C[i].x - dx * t, qz = p.z - C[i].z - dz * t, r = std::sqrt(qx * qx + qz * qz);
		if (r < best) { best = r; o.y = mix(C[i].y, C[i + 1].y, t); o.w = mix(C[i].w, C[i + 1].w, sat(t)); o.along = gone + l * t; o.e = (dz * qx - dx * qz) > 0 ? r : -r; }
		gone += l;
	}
	return o;
}
// 槽有两截：下半截是水常年走的，磨得滑溜；上半截涨大水才淹得到，还是糙的断口，沿着一条歪歪扭扭的水线分开
struct hollow { float slick, rough, over; };                                                      // 离滑的那层槽面、离糙的那层还有多远（正的 = 在空处）；比水线高出多少
static hollow hole(v3 p) {
	spot s = path(p + V(gn(p * 2.3f, 61), 0, gn(p * 2.3f, 62)) * 0.055f);
	float a = std::fabs(s.e) / s.w, h = p.y - s.y, up = s.e < 0 ? 0.17f * std::pow(a, 1.9f) + 0.05f * std::pow(a, 5.0f) : 0.20f * std::pow(a, 2.3f);
	up += 0.050f * gn(p * V(2.6f, 1.2f, 2.6f), 67) * sat(a);
	// 一窝一窝顺着水的波纹：窝是圆底的，窝和窝当中的棱是利的；大的一层，小的一层浅些。横着的那个数照壁有多长算，不然立起来的壁上全拉成一条条帘子
	float round_ = s.e * 3.2f + (s.e > 0 ? 1.0f : -1.0f) * std::fmax(h, 0.0f) * 4.2f, wob = 0.35f * gn(V(s.along * 2.0f, 0, 0), 63);
	cell c = worley(V(s.along * 3.4f + 0.9f * h, 0.5f, round_ + wob), 64, 0.85f), c2 = worley(V(s.along * 9.0f + 2.0f * h, 0.5f, round_ * 2.3f + wob), 65, 0.9f);
	up += (0.044f * std::fmin(c.f1 * c.f1 * 1.5f, 1.0f) - 0.014f + 0.008f * std::fmin(c2.f1 * c2.f1 * 1.5f, 1.0f)) * (1.0f + 1.2f * sat(a - 0.6f));
	float line = 0.270f + 0.060f * gn(V(s.along * 2.7f, 0.5f, s.e > 0 ? 7.0f : 0.0f), 68) + 0.020f * gn(V(s.along * 9.0f, 0.5f, s.e > 0 ? 7.0f : 0.0f), 69);
	float side_ = line + std::fmax(std::fabs(s.e) - 1.16f * s.w, 0.0f) * 2.8f + (0.10f * facets(p, 0.30f, 70) + 0.030f * facets(p, 0.10f, 72)) * step01(1.05f, 1.35f, a);
	float g = std::sqrt(1.0f + sqr(s.e < 0 ? 0.32f * std::pow(a, 0.9f) / s.w + 0.25f * std::pow(a, 4.0f) / s.w : 0.46f * std::pow(a, 1.3f) / s.w));       // 立着的壁上高差不等于远近，除掉坡度
	return {(h - up) / g, (h - side_) * 0.30f, h - line};
}
static float flume(v3 p) { hollow q = hole(p); return std::fmax(q.slick, q.rough); }
// 脚下：槽口冲出来一个浅窝，冲出来的石子堆在两边
static float bar(v3 p) {
	float h = 0.075f * bell(p.x - 0.72f, 0.42f) * bell(p.z - 0.74f, 0.30f) + 0.085f * bell(p.x + 0.46f, 0.36f) * bell(p.z - 0.76f, 0.26f) + 0.040f * bell(p.x - 0.12f, 0.50f) * bell(p.z - 1.00f, 0.12f);
	h -= 0.085f * bell(p.x - 0.12f, 0.30f) * bell(p.z - 0.72f, 0.20f);
	return h - 0.026f - 0.070f * step01(0.78f, 1.02f, std::sqrt(sqr((p.x - 0.03f) / 1.52f) + sqr((p.z - 0.07f) / 1.00f)) + 0.05f * gn(p * V(3.0f, 0, 3.0f), 54)) + 0.010f * gn(p * V(4.0f, 0, 4.0f), 53);
}
// 滚圆的石子：大的一颗颗摆，小的铺在皮上
struct cob { v3 at, r; float yaw, tip; };
static std::vector<cob> COB;
static inline float egg(v3 q, v3 r) { v3 a = V(q.x / r.x, q.y / r.y, q.z / r.z), b = V(a.x / r.x, a.y / r.y, a.z / r.z); float g = len(b), k = len(a); return g > 1e-6f ? k * (k - 1.0f) / g : -std::min({r.x, r.y, r.z}); }
static float cobs(v3 p, int* who = nullptr) {
	float d = 9; if (who) *who = -1;
	if (p.y > 0.30f) return d;
	for (int i = 0; i < (int)COB.size(); i++) {
		const cob& c = COB[i]; v3 q = p - c.at; float far = len(q) - c.r.x;
		if (far > std::fmin(d, 0.10f)) { d = std::fmin(d, far + 0.02f); continue; }
		q = into(q, c.yaw, c.tip, 0.6f * c.tip);
		float e = smax(egg(q, c.r), dot(norm(V(rnd1(i, 5) - 0.5f, 0.8f, rnd1(i, 6) - 0.5f)), q) - 0.62f * c.r.y, 0.35f * c.r.y) + 0.20f * c.r.y * facets(q * 0.8f + V((float)i, 0, 0), c.r.x * 1.1f, 66);      // 有棱有面的滚石，不是鸡蛋
		if (e < d) { d = e; if (who) *who = i; }
	}
	return d;
}
static float stony(v3 p) { float r = rock(p); if (r > 0.10f) return r; spot s = path(p); return std::fabs(s.e) > 3.2f * s.w ? r : smax(r, flume(p), 0.014f); }
static float base(v3 p) { return std::min({stony(p), (p.y - bar(p)) * 0.8f, cobs(p)}); }
extern "C" void ready() {
	COB.clear();
	for (int i = 0; i < 400 && COB.size() < 46; i++) {
		auto k = [&](int j) { return rnd1(j, i * 31 + 4401); };
		float big = COB.size() < 3 ? mix(0.070f, 0.092f, k(1)) : COB.size() < 14 ? mix(0.038f, 0.058f, k(1)) : mix(0.018f, 0.034f, k(1));
		bool left = k(2) < 0.45f;
		float x = left ? -0.46f + 0.46f * (k(3) + k(4) - 1.0f) : 0.60f + 0.62f * (k(3) + k(4) - 1.0f), z = 0.76f + 0.30f * (k(5) + k(6) - 1.0f);
		if (COB.size() == 3) { x = 0.06f; z = 0.70f; }                                             // 一颗留在窝里
		cob c; c.r = V(big, big * mix(0.55f, 0.75f, k(7)), big * mix(0.72f, 0.92f, k(8))); c.yaw = 6.28f * k(9); c.tip = 0.5f * (k(10) - 0.5f);
		c.at = V(x, bar(V(x, 0, z)) + c.r.y * mix(-0.10f, 0.35f, k(11)), z);
		if (stony(c.at) < 0.5f * big) continue;
		bool ok = true;
		for (const cob& o : COB) if (len(V(o.at.x - x, 0, o.at.z - z)) < 0.86f * (o.r.x + big)) { ok = false; break; }
		if (ok) COB.push_back(c);
	}
}
static float lie(v3 p) { return lie0(p) + 1.0f; }
static bool is_cob(v3 p) { return cobs(p) < (p.y - bar(p)) * 0.8f + 0.001f; }
static bool is_bar(v3 p) { return p.y < 0.30f && std::fmin((p.y - bar(p)) * 0.8f, cobs(p)) < stony(p); }
static float wet_way(v3 p) {                                                                 // 在滑的那截槽里（1）还是在外头（0）
	spot s = path(p); if (std::fabs(s.e) > 2.6f * s.w) return 0.0f;
	float r = rock(p); if (r > 0.05f || is_bar(p)) return 0.0f;
	hollow q = hole(p);
	return step01(-0.010f, 0.012f, q.slick - std::fmax(q.rough, r) + 0.008f * gn(p * 16.0f, 73)) * step01(0.055f, 0.020f, std::fabs(q.slick)) * step01(0.075f, 0.030f, q.over + 0.02f * gn(p * 7.0f, 74)) * step01(1.95f, 1.60f, std::fabs(s.e) / s.w);
}
static float torn(v3 p) { return std::fmax(wet_way(p), is_bar(p) ? 1.0f : 0.0f); }                  // 槽里和石子滩不敲不冲，本来就是磨好的
static float gutter(v3) { return 0.0f; }
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w; w.seed = 31; w.fin = 0.012f; w.old = 330; w.old_hi = 0.075f; w.leaf = 0.0030f; w.crumb = 0.0032f;
	w.chips = 0; w.foot = 0.06f; w.share = 0; w.least = 200;
	weather(base, lie, torn, gutter, w);
	// 细层和碎面也爬到槽里去了：槽重新磨一遍
	const size_t Y = G.nx, Z = (size_t)G.nx * G.ny;
	#pragma omp parallel for schedule(dynamic, 4)
	for (int k = 0; k < G.nz; k++) for (int j = 0; j < G.ny; j++) for (int i = 0; i < G.nx; i++) {
		v3 p = G.o + V((float)i, (float)j, (float)k) * G.h; float& a = G.a[k * Z + j * Y + i];
		if (std::fabs(a) > 0.06f || is_bar(p)) continue;
		float w = wet_way(p); if (w <= 0) continue;
		a = mix(a, smax(rock(p), flume(p), 0.010f), w);
	}
	soften(G, 2, 0.5f, [](v3 p) { float w = wet_way(p); return w > 0.01f && w < 0.99f ? 1.0f : 0.0f; });      // 滑的和糙的交界揉一揉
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
		float s = d - 0.0020f * leaf_bed(p) + 0.0007f * fbm(p * 38.0f, 3, 161, 0.6f) + 0.0022f * step01(0.38f, 0.60f, fbm(p * V(24.0f, 30.0f, 24.0f), 2, 129, 0.45f)) * step01(0.00f, 0.35f, gn(p * 3.0f, 130)) - 0.0004f * veins(p);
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
		float y = bed(p), lay = 0.30f * gn(V(1.7f, y * 11.0f, 0.3f), 191) + 0.22f * gn(V(2.7f, y * 37.0f, 1.3f), 192) + 0.10f * fbm(p * 9.0f, 3, 193);
		v3 a = V(1.0f, 0.99f, 0.96f) * (0.40f * (1.0f + lay)) * (1.0f + 0.35f * edge) * mix(1.0f, 0.55f, cave);
		a = a * mix(1.0f, 0.62f, step01(0.35f, 0.65f, dot(n, V(0.45f, 0.55f, -0.70f))));            // 朝着光的那片压一压，不然一片白
		a = mix(a, V(0.70f, 0.70f, 0.68f) * mix(1.0f, 0.66f, step01(0.35f, 0.65f, dot(n, V(0.45f, 0.55f, -0.70f)))), 0.85f * veins(p));
		c.alb = mix(c.alb, a, w);
		float slick = step01(-0.30f, 0.35f, gn(V(p.x * 9.0f, p.y * 3.0f, p.z * 9.0f), 194));        // 水一缕一缕挂着，不是一整面镜子
		c.rough = mix(c.rough, mix(0.62f, 0.36f, slick), w); c.damp = mix(c.damp, mix(0.45f, 0.85f, slick), w);
	}
	return c;
}
#include "kernels.hpp"
