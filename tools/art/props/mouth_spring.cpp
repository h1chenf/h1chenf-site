// 洞口·出水的扁口：一整块厚石头底下贴着水面的一道长缝，水从里头淌出来，里头黑到底。左边收成一线，往右越张越高；缝顶是断开的，当中垂下来一块，离水一拃。
// 上头那张大脸是空的，只有老水位横着咬出来的一道深槽，走大半面往右淡掉；口沿一圈让水磨得又平又圆，顶上照旧是崩开的硬石头。
// 左边四米高，往右一级一级矮下去，右头塌进水里几块。八米宽；y = 0 是路面，水面在 -0.60，底下一直做到 -1.05，插在水里。
#include "core.hpp"
static const box BOX = {{-4.30f, -1.10f, -3.10f}, {4.95f, 4.70f, 1.60f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float DIP = 0.158f, LEAN = 0.185f;
static float lay_of(v3 p) { return p.y + DIP * p.x - 0.05f * p.z + 0.08f * gn(p * 0.42f, 77) + 0.022f * gn(p * 1.7f, 78); }
static const layer LAY[] = {{2.36f, false}, {2.50f, true}, {3.30f, false}, {3.44f, true}, {40.0f, false}};
static const v3 SLANT = norm(V(0.58f, 0.71f, 0.39f));
static inline float slant(v3 p, float x, float y, float z) { return dot(SLANT, p - V(x, y, z)); }
static float relief_on(v3 w, int seed, float calm_, float amp) {
	shard s = shards(w.x, w.y, -4.8f, -1.6f, 5.0f, 5.4f, 9, seed, LEAN, -DIP, [&](float cx, float cy, float a, float b) {
		return sat(step01(1.5f, 0.55f, std::fmin(a, b)) * 0.9f + calm_ * step01(5.4f, 2.6f, std::fmax(a, b)));
	});
	return shard_out(s, w.x, w.y, amp, 0.14f, 0.16f, 0.030f);
}
static float crest(v3 p, float tall) { return tall * (0.62f - 0.75f * ridge(V(p.x * 0.95f + 0.3f * p.z, 0.4f, p.z * 0.75f), 2, 65) + 0.55f * std::fabs(gn(V(p.x * 2.9f, 0.2f, p.z * 1.4f), 67))); }
static v3 chip(v3 w, float b) {
	const float y = b + 0.045f * gn(w * 3.1f, 271) + 0.016f * gn(w * 9.0f, 272);
	return V(w.x - 0.55f * w.y + 0.30f * w.z + 0.060f * gn(w * 2.7f, 273) + 0.018f * gn(w * 9.0f, 274), y, w.z + 0.35f * w.x + 0.05f * gn(w * 3.0f, 275));
}
//                              厚的   软     上一   软     上二
static const float FZ[] = { 0.24f, -0.06f, -0.12f, -0.42f, -0.46f};
static const float RX[] = { 3.10f,  1.86f,  1.30f, -0.42f, -0.78f};
static const float RY[] = { 0.90f,  2.10f,  2.60f,  3.40f,  3.70f};
static const float LL[] = {-3.66f, -3.40f, -3.52f, -3.20f, -3.06f};
static const float WET = -0.60f;                                                   // 水面
static float mouth(v3 p) {                                                          // 负的就在缝里头
	const float in = std::fmax(0.1f - p.z, 0.0f), x = p.x + 0.22f * p.z - 0.30f * (p.y - WET) + 0.10f * gn(V(p.x * 1.1f, p.y * 1.8f, p.z * 1.2f), 121) + 0.03f * gn(p * 4.0f, 120), y = p.y - WET + 0.045f * gn(V(p.x * 1.4f, 0.3f, p.z * 1.1f), 122) + 0.020f * gn(V(p.x * 4.0f, 0.3f, p.z * 3.0f), 123) + 0.05f * in;
	auto room = [&](float x0, float x1, float top, float tilt, float k) { return smax(smax(x0 - x, x - x1, k), (y - top - tilt * (x - x0)) * 0.98f, k); };
	float d = room(-3.30f, -0.70f, 0.03f, 0.110f, 0.14f);                             // 左边一线，往右慢慢张开
	d = smin(d, room(-1.10f, 0.50f, 0.17f, -0.05f, 0.10f), 0.14f);                    // 垂下来的那块底下
	d = smin(d, room( 0.06f, 2.95f, 0.64f, -0.095f, 0.26f), 0.12f);                   // 右边高的一间，顶顺着岩层往右沉
	d = smin(d, room( 1.16f, 2.44f, 0.90f, -0.160f, 0.22f), 0.12f);                   // 顶上又掉了一块
	return smax(d, (p.x - 2.66f + 0.55f * (p.y + 0.2f) + 0.12f * gn(V(p.y * 1.5f, 0.9f, 0.2f), 126)) * 0.88f, 0.22f);
}
// 老水位：横着是平的。返回往里啃多深
static float tides(v3 p) {
	const float y1 = 1.34f + 0.030f * gn(V(p.x * 0.7f, 0.2f, 0.1f), 127) + 0.014f * gn(V(p.x * 2.6f, 0.2f, 0.1f), 128);
	return 0.42f * step01(-3.9f, -2.2f, p.x) * step01(1.9f, -0.2f, p.x + 0.4f * gn(V(p.x * 0.8f, 0.4f, 0.2f), 130)) * (0.75f + 0.40f * gn(V(p.x * 0.9f, 0.1f, 0.7f), 131)) * notch(y1 - p.y, 0.36f * (0.72f + 0.75f * gn(V(p.x * 0.55f, 0.6f, 0.4f), 119)));
}
static float lid(v3 p) {                                                           // 左边最高，两片斜着断开的面
	const float x = p.x + 0.14f * gn(V(p.z * 1.4f, p.y * 0.7f, 0.3f), 311) + 0.10f * p.z;
	const plane A = through(-0.16f, 1.0f, 0.24f, -3.00f, 3.96f, -0.4f), B = through(0.26f, 1.0f, 0.30f, -2.20f, 4.14f, -0.4f);
	const float a = dot(A.n, p) - A.d, b = dot(B.n, p) - B.d;
	return x < -2.55f ? std::fmax(a, -std::hypot(std::fmax(-b, 0.0f), x + 2.55f)) : b;
}
static float rocks(v3 p, float* in_hole = nullptr) {
	v3 w = p + V(gn(p * 0.6f, 1), 0.4f * gn(p * 0.6f + V(31, 0, 0), 2), gn(p * 0.6f + V(0, 47, 0), 3)) * 0.13f;
	const float b = lay_of(w), hole = mouth(w), worn = step01(0.60f, 0.10f, hole) * step01(1.05f, 0.60f, p.y);          // 口沿那一圈水磨过，崩开的坎都没了
	const float rl = relief_on(w, 19, 0.97f, 0.10f) * (1.0f - 0.8f * worn), facet = 0.026f * facets(p * V(1, 0.8f, 1), 0.36f, 9) * (1.0f - 0.8f * worn), top = crest(w, 0.30f);
	const float t1 = thin_beds(b, w.x, 2.36f, 2.50f, 0.20f, 31);
	const float jag = 0.12f * strata(b, w, 0.62f, 33, 1.4f) + 0.05f * strata(b, w, 0.21f, 34, 0.9f);
	const float under = 0.34f * step01(0.62f, -0.45f, p.y + 0.10f * gn(w * 0.9f, 133)) * step01(-3.7f, -2.6f, p.x) * step01(3.4f, 2.6f, p.x);          // 口子上头那块的脸往里收，收到水面
	float a = pile(b, LAY, [&](int i) {
		const float jz = 0.13f * gn(V(w.z * 1.0f, i * 3.7f, 1.0f), 201) + 0.05f * gn(V(w.z * 3.1f, i * 3.7f, w.y), 202), jx = 0.06f * gn(V(w.x * 0.8f, i * 2.9f, 4.0f), 203);
		float front = 0.975f * (w.z - FZ[i]) + 0.035f * (w.x + 1.0f) - jx - rl + t1 + (tides(w) + under) * 0.9f - 0.04f * strata(b, w, 0.40f, 35, 1.0f) * (1.0f - worn);
		static const float LK[] = {-0.04f, 0.2f, 0.10f, 0.4f, 0.30f};
		const float left = (LL[i] + 0.10f * gn(V(i * 5.1f, w.z, 0.3f), 205) + 0.10f * facets(w, 0.45f, 263) - w.x + LK[i] * (w.y - RY[i]) + 0.2f * w.z) / std::sqrt(1.04f + sqr(LK[i]));
		const float right = slant(w, RX[i], RY[i], 0.0f) * 0.55f + 0.45f * (w.x - RX[i] - 0.10f * (w.y - RY[i]) + 0.30f * w.z) + jag * 0.8f + 0.07f * facets(w, 0.5f, 266) + 0.5f * t1;
		return std::fmax(std::fmax(std::fmax(front, right) + (1.0f - worn) * shed(chip(w, b) + V(0.13f * i, 0, 0), std::fabs(front - right), V(0.36f, 0.24f, 0.32f), 221 + i, 0.40f, 0.48f, 0.17f), left), -2.90f - w.z);
	});
	a = smax(a, std::fmax(lid(w) + 0.035f * facets(w * V(1, 0.6f, 1), 0.62f, 99), b - 4.60f + 0.6f * top * step01(-0.4f, -1.0f, w.z)), 0.03f);
	// 左头后面垫一块，接崖的时候不透亮
	a = std::fmin(a, std::fmax(std::fmax(w.z + 0.95f, -2.90f - w.z), std::fmax(std::fmax(-3.98f + 0.10f * facets(w, 0.5f, 215) - w.x, w.x + 3.0f), lay_of(w) - 3.05f)));
	const float hollow = std::fmax(hole, -2.45f - p.z);
	if (in_hole) *in_hole = hollow;
	const float scoops = worn > 0.02f ? 0.030f * worn * scoop(p.x + 0.4f * p.z, p.y + 0.9f * p.z, 0.34f, 134) : 0.0f;          // 水贴着磨出来的浅窝
	a = smax(a, -hollow, 0.10f);
	return a + facet + scoops;
}
static const fallen F[] = {
	{{ 3.46f, -0.30f,  0.40f}, {0.80f, 0.20f, 0.50f},  0.30f,  0.10f, -0.56f, 1, 0.03f},          // 右头滑进水里的一块板
	{{ 4.24f, -0.72f,  0.62f}, {0.40f, 0.24f, 0.32f}, -0.40f,  0.18f,  0.22f, 2, 0.03f},
	{{ 2.70f, -0.76f,  0.94f}, {0.34f, 0.20f, 0.26f},  0.70f,  0.10f,  0.16f, 3, 0.03f},
	{{-1.90f, -0.82f,  0.86f}, {0.44f, 0.25f, 0.32f},  0.25f,  0.12f, -0.18f, 4, 0.04f},
	{{-3.24f, -0.74f,  0.70f}, {0.36f, 0.24f, 0.28f}, -0.35f, -0.10f,  0.14f, 6, 0.03f},
	{{ 1.96f, -0.62f,  0.62f}, {0.15f, 0.10f, 0.13f},  0.60f,  0.10f,  0.20f, 9, 0.02f},
};
static v3 turned(v3 p, v3& n) { return follow(F, p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.95f, 0.80f, -8.0f, 17.9f, 3.4f, 1.35f); return c; }      // 跟崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 0.95f, 35.0f, 1.3f, 0.6f, 0.9f, 0.4f); return c; }
static float grit(v3 p) { return mix(0.55f, 1.0f, step01(-0.12f, 0.22f, gn(p * 0.55f, 95))) * (1.0f - 0.65f * step01(0.60f, 0.10f, mouth(p)) * step01(1.05f, 0.60f, p.y)); }
// 口子前头淤了一滩碎石，刚好露头
static float floor_y(float x, float z) { return -0.90f - 0.20f * step01(0.6f, 1.4f, z) + 0.27f * std::exp(-sqr((x - 1.10f + 0.5f * (z - 0.4f)) / 0.62f) - sqr((z - 0.40f) / 0.42f)) + 0.05f * gn(V(x * 1.3f, 0, z * 1.3f), 61) + 0.03f * gn(V(x * 3.1f, 0, z * 3.1f), 62); }
static float shape(v3 p) {
	float d = rocks(p);
	for (const fallen& f : F) { float e = fallen_d(p, f); d = smin(d, e, 0.02f); }
	const float side_ = std::fmax(-3.6f - p.x, p.x - 4.65f);
	d = smin(d, std::fmax(p.y - floor_y(p.x, p.z), side_), 0.08f);
	if (p.y < -0.3f) d = std::fmin(d, scree(p, 0.085f, 313, [](float x, float z) { return step01(-3.7f, -3.3f, x) * step01(4.7f, 4.3f, x) * step01(1.4f, 0.8f, z) * (0.20f + 0.9f * std::exp(-sqr((x - 1.10f) / 0.8f) - sqr((z - 0.40f) / 0.6f)) + 0.4f * bell(x - 3.2f, 0.7f)); }, floor_y));
	return d;
}
static float bed(v3 p) { return lay_of(p); }
static float inside(v3 p) { return step01(0.02f, -0.12f, mouth(p)) * step01(0.0f, -0.6f, p.z); }
static float fresh(v3 p) { return 0.0f; }
static float worn_at(v3 p) { return step01(0.55f, 0.12f, mouth(p)) * step01(1.05f, 0.60f, p.y); }
static float gutter(v3 p) {                                                         // 雨冲出沟来的只有几处：左边的顶、当中一道
	const float b = lay_of(p), hang = gn(V(p.x * 1.7f, p.y * 0.25f, p.z * 1.7f), 89);
	const float cap = 0.8f * step01(2.7f, 3.6f, b + 1.0f * hang) * step01(0.02f, 0.30f, gn(V(p.x * 1.5f, 0.7f, p.z * 0.9f), 85));
	const float run = bell(p.x + 2.35f + 0.10f * gn(V(p.y * 0.8f, 0, 0), 87), 0.24f) * step01(1.4f, 2.2f, p.y) + 0.7f * bell(p.x - 0.86f + 0.1f * hang, 0.20f) * step01(1.4f, 2.0f, p.y);
	return sat(std::fmax(cap, run)) * (1.0f - worn_at(p));
}
extern "C" void prepare() {
	auto rainy = [](v3 p, v3 n) { return step01(0.4f, 1.0f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - inside(p)) * gutter(p); };
	auto drizzle = [](v3 p, v3 n) { return step01(0.4f, 1.0f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - inside(p)) * mix(0.30f, 1.0f, gutter(p)); };
	const float c = DRY ? 0.044f : QUICK ? 0.038f : 0.027f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.008f * gn(p * 5.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	knock(G, QUICK ? 500 : 800, 0.045f, 0.20f, 5, [&](v3 p, v3 n) { return step01(-0.7f, -0.4f, p.y) * (n.y > -0.6f ? 1.0f : 0.4f) * (1.0f - 0.9f * worn_at(p)); });
	erode(G, QUICK ? 40000 : 70000, QUICK ? 200 : 300, 0.0016f, 0.075f, 1.10f, 0.55f, 1, rainy);
	redistance(G, 6);
	field big = G;
	LOD_G = MAIN().lod(c * 0.5f);
	fill(G, BOX.lo, BOX.hi, c * 0.5f, [&](v3 p) {
		float d = big.at(p);
		if (std::fabs(d) > 0.12f) return d;
		return crust(big, p, d) + 0.010f * facets(p * V(1.3f, 1, 1.3f), 0.20f, 97) * step01(-0.1f, 0.25f, gn(p * 1.4f, 98)) - 0.030f * strata(bed(p), p, 0.150f, 27, 0.8f) * step01(-0.15f, 0.30f, gn(p * 0.7f, 99));
	});
	erode(G, QUICK ? 60000 : 130000, QUICK ? 200 : 300, 0.0006f, 0.036f, 0.60f, 0.45f, 2, drizzle);
	knock(G, QUICK ? 600 : 1300, 0.025f, 0.13f, 7, [&](v3 p, v3 n) { return step01(-0.7f, -0.5f, p.y) * 0.35f * (1.0f - 0.9f * worn_at(p)) * step01(-0.15f, 0.2f, gn(p * 1.3f, 88) + 0.3f * fresh(p)); }, true);
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const crack CRACK[] = {
	{norm(V(0.90f, -0.16f,  0.30f)), -2.20f, 0.060f, 1.0f, 141},
	{norm(V(0.92f,  0.24f, -0.20f)),  1.62f, 0.050f, 0.8f, 151},
};
static const seam SEAM[] = {{1.70f, 0.030f, 0.028f, 171}, {2.95f, 0.026f, 0.024f, 177}};
static const float LOW = 0.35f;
static const inkline INK[] = {{1, -2.72f, 0.14f, 2.36f, 1.1f, 1}, {1, -2.30f, 0.045f, 2.30f, 1.7f, 2}, {1, -3.10f, 0.035f, 2.40f, 1.5f, 3}, {1, 0.92f, 0.09f, 1.92f, 1.2f, 4}, {1, 1.22f, 0.030f, 1.90f, 1.6f, 5}};
static float crown(v3 p) { return 0.55f * step01(0.9f, 0.05f, -lid(p)); }
static float sore(v3 p) { return 0.45f * step01(0.10f, 0.35f, gn(p * 0.7f + V(2, 0, 5), 113)) * bell(p.y - 1.05f, 0.20f) ;}          // 老水位的槽里长蚀坑
static float polish(v3 p) { return 0.8f * worn_at(p); }
static float flood(v3 p) { return 0.8f * step01(0.10f, -0.35f, p.y + 0.06f * gn(p * 2.0f, 335)); }          // 常泡着的一截：挂泥，一道一道水位线
static float gloom(v3 p) { return step01(0.04f, -0.16f, mouth(p)) * step01(0.25f, -0.75f, p.z); }          // 洞里没有光：越往里越黑
#define PALE
static float pale(v3 p) {                                                           // 口沿那一圈天天水汽蒸着，石头是干净的浅色
	const float w = 0.26f + 0.22f * gn(V(p.x * 0.7f, p.y * 1.1f, 0.4f), 331) + 0.08f * gn(p * 4.0f, 332);
	return step01(w + 0.18f, w * 0.35f, mouth(p)) * step01(-0.30f, 0.05f, p.z) * step01(-0.40f, -0.05f, p.y) * step01(-0.38f, 0.10f, gn(p * V(1.3f, 0.8f, 1.3f), 333) + 0.18f);
}
static const float FILM = 1.0f;
static const float PITS = 0.4f;
#define FOOT(p) std::fmax(p.y + 0.60f, 0.0f)
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
