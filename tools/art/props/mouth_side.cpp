// 洞口·从侧面走出去的：洞在左边，路顺着后墙往右走出来，头顶压着一整块一米四厚的石头，往外探出去两米多。
// 檐头那一大块早就断了，往下沉了一拃，还歪着，断缝两边的岩层对不上；它半边搁在后墙的墙头上，才没掉下来。
// 檐头的断面、一级一级退上去的顶、后墙的右头都朝着光；檐底下、洞里黑到底，人从黑里走到亮里。
// 墙从 x = -4 往右八米宽，最高八米，左头是齐的，接着崖、洞壁和洞顶。头顶那几层还往左伸出去一米八，一级一级往左下退，搭在旁边的崖头上（五米高上下）。
// 黑口左边有个石墩，底下让水掏空了，一层比一层往左缩，最上头还挂着半截没掉下来的。
// 路从檐底下过：y = 0 是路面，檐底离路三米多，前沿探到路外头（z = 1.1）。
#include "core.hpp"
static const box BOX = {{-6.20f, -0.34f, -3.05f}, {4.80f, 8.20f, 1.75f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float DIP = 0.158f, LEAN = 0.185f;                                    // 跟崖壁一样：岩层右低左高斜九度，竖缝往右歪
static float lay_of(v3 p) { return p.y + DIP * p.x - 0.05f * p.z + 0.08f * gn(p * 0.42f, 84) + 0.022f * gn(p * 1.7f, 85); }
// 从下往上：墙脚、软、墙、墙头；檐下半、檐上半、软、上一、软、上二。墙和墙头、檐的上下半之间不收进去，正面看不出缝，只在右头错开
static const layer LAY[] = {{1.32f, false}, {1.46f, true}, {2.80f, false}, {4.08f, false}, {4.86f, false}, {5.52f, false}, {5.72f, true}, {6.82f, false}, {6.94f, true}, {40.0f, false}};
static const int WALL = 4;                                                          // 0 到 3 是后墙，4 往上是压在头顶上的
static const v3 SLANT = norm(V(0.58f, 0.71f, 0.39f));                               // 逆光里最亮、镜头又看得见的角度
static inline float slant(v3 p, float x, float y, float z) { return dot(SLANT, p - V(x, y, z)); }
static float relief_on(v3 w, int seed, float calm_, float amp) {
	shard s = shards(w.x, w.y, -4.8f, -0.9f, 5.0f, 8.2f, 9, seed, LEAN, -DIP, [&](float cx, float cy, float a, float b) { return sat(step01(1.5f, 0.55f, std::fmin(a, b)) * 0.9f + calm_ * step01(4.4f, 2.0f, std::fmax(a, b))); });
	return shard_out(s, w.x, w.y, amp, 0.14f, 0.16f, 0.036f);
}
static float crest(v3 p, float tall) { return tall * (0.62f - 0.75f * ridge(V(p.x * 0.95f + 0.3f * p.z, 0.4f, p.z * 0.75f), 2, 65) + 0.55f * std::fabs(gn(V(p.x * 2.9f, 0.2f, p.z * 1.4f), 67))); }
static v3 chip(v3 w, float b) {
	const float y = b + 0.045f * gn(w * 3.1f, 271) + 0.016f * gn(w * 9.0f, 272);
	return V(w.x - 0.55f * w.y + 0.30f * w.z + 0.060f * gn(w * 2.7f, 273) + 0.018f * gn(w * 9.0f, 274), y, w.z + 0.35f * w.x + 0.05f * gn(w * 3.0f, 275));
}
//                              墙脚   软     墙     墙头   檐下   檐上   软     上一   软     上二
static const float FZ[] = {-1.08f, -1.46f, -1.22f, -1.27f, 1.10f, 1.02f, 0.62f, 0.72f, 0.30f, 0.38f};      // 正面各层的进出
static const float RX[] = { 1.12f,  0.84f,  1.10f,  1.72f, 2.52f, 3.30f, -1.42f, -1.36f, -2.30f, -2.46f};    // 右头断在哪儿：从墙脚到檐头一层比一层往外探。檐下比檐上长、底下再堆一坡石头，涂黑就是张开的嘴
static const float RY[] = { 0.62f,  1.39f,  2.10f,  3.30f, 4.27f, 5.02f, 5.46f, 6.06f, 6.76f, 7.27f};
static const float RK[] = { 0.40f,  0.50f,  0.40f,  0.22f, 0.12f, 0.22f, 0.60f, 0.66f, 0.60f, 0.60f};      // 断面朝上仰几成：檐头是方的，别收成一个尖嘴
static const float LX[] = {-9.00f, -9.00f, -9.00f, -9.00f, -5.74f, -5.34f, -3.70f, -3.40f, -2.60f, -2.30f};    // 上头几层的左头也断了，往左下一级一级退：最底下那层搭在旁边的崖头上
static const float LB[] = { 0.00f,  0.00f,  0.00f,  0.00f,  4.47f,  5.19f,  5.62f,  6.27f,  6.88f,  7.30f};    // 左头断面正中在岩层里多高
static const float LK[] = { 0.00f,  0.00f,  0.00f,  0.00f, -0.22f,  0.42f,  0.30f,  0.52f,  0.30f,  0.85f};    // 左头断面往哪边歪：几层歪得不一样，才不像台阶
// 断缝：从檐底斜着上去，右边那块就是沉下去的檐头
static float split_at(v3 w) { return dot(w - V(0.50f, 4.06f, 0.0f), norm(V(1.0f, -0.24f, 0.10f))) + 0.07f * facets(w * V(1, 0.8f, 1), 0.60f, 291) + 0.06f * strata(lay_of(w), w, 0.42f, 292, 1.4f) + 0.09f * gn(w * 1.1f, 293); }
static const float SINK = 0.175f;                                                   // 檐头往右歪了将近九度，绕着断缝的脚：缝口朝上张开，漏一道天光
static v3 unsunk(v3 p) { const v3 q = p - V(0.62f, 3.96f, 0.0f) + V(-0.06f, 0.20f, -0.10f); const float c = std::cos(SINK), s = std::sin(SINK); return V(c * q.x - s * q.y, s * q.x + c * q.y, q.z) + V(0.62f, 3.96f, 0.0f); }          // 转回它没沉的时候
static float stack(v3 p, int from, int to) {
	const v3 w = p + V(gn(p * 0.6f, 1), 0.4f * gn(p * 0.6f + V(31, 0, 0), 2), gn(p * 0.6f + V(0, 47, 0), 3)) * 0.13f;
	const float b = lay_of(w), rl = relief_on(w, 23, 0.90f, 0.12f), t1 = thin_beds(b, w.x, 1.32f, 1.46f, 0.20f, 31), t2 = thin_beds(b, w.x, 5.52f, 5.72f, 0.24f, 32), jag = 0.12f * strata(b, w, 0.62f, 33, 1.4f) + 0.05f * strata(b, w, 0.21f, 34, 0.9f);
	float d = pile(b, LAY, [&](int i) {
		if (i < from || i > to) return 9.0f;
		const float jx = 0.06f * gn(V(w.x * 0.8f, i * 2.9f, 4.0f), 203), jz = 0.10f * gn(V(w.z * 1.0f, i * 3.7f, 1.0f), 201);
		float front = 0.975f * (w.z - FZ[i]) + 0.030f * (w.x + 1.0f) - jx - rl * (i < WALL ? 0.8f : 1.0f) + t1 + t2 - 0.04f * strata(b, w, 0.40f, 35, 1.0f);
		if (i == WALL) { const float lo = step01(4.71f, 4.10f, b); front += 0.34f * lo * lo + 0.16f * gn(V(w.x * 0.9f, 0.4f, 0.8f), 36) * lo; }          // 檐底下那条棱往里收
		float right = slant(w, RX[i] + jz, RY[i], i < WALL ? -1.7f : -0.2f) * RK[i] + (1.0f - RK[i]) * (w.x - RX[i] - jz - 0.10f * (w.y - RY[i]) + 0.25f * (w.z - (i < WALL ? -1.7f : -0.2f))) + jag * 0.8f + 0.07f * facets(w, 0.5f, 266);
		if (i >= WALL) right = std::fmax(right, 0.93f * (LX[i] - w.x - jz) + LK[i] * (b - LB[i]) - 0.16f * w.z + jag * 0.8f + 0.15f * facets(w * V(1, 0.7f, 1), 0.72f, 268));
		return std::fmax(std::fmax(front, right) + shed(chip(w, b) + V(0.13f * i, 0, 0), std::fabs(front - right), V(0.36f, 0.24f, 0.32f), 221 + i, 0.40f, 0.48f, 0.17f), -2.90f - w.z);
	});
	if (to == 9) d = smax(d, b - 7.64f + 0.6f * crest(w, 0.30f) * step01(0.3f, -0.5f, w.z) + 0.10f * std::fmax(w.x + 2.6f, 0.0f) + 0.20f * step01(-2.45f, -1.80f, w.x) + 0.035f * facets(w * V(1, 0.6f, 1), 0.62f, 99), 0.03f);
	if (from == WALL) {                                                               // 檐底：一片一片掉下来过，高低错开
		const shard s = shards(w.x, w.z, -4.8f, -3.2f, 3.6f, 1.6f, 7, 67, 0.25f, 0.1f, [](float, float, float a, float c) { return step01(1.4f, 0.6f, std::fmin(a, c)); });
		d = smax(d, (4.08f + shard_out(s, w.x, w.z, 0.20f, 0.30f, -0.12f, -0.03f) + 0.20f * step01(0.2f, 1.2f, w.z) + 0.22f * step01(2.2f, 3.2f, w.x + 0.25f * gn(w * 1.6f, 269)) - b) * 0.88f, 0.03f);
	}
	return d;
}
// 黑口左边的石墩：脚、软、当中、檐底下挂着的那半截。右沿一层比一层往左缩，黑口的左沿就是斜的
static const float JZ[] = { 0.20f, -0.22f,  0.12f,  0.66f}, JX[] = {-2.72f, -3.22f, -3.24f, -2.26f}, JY[] = {0.66f, 1.39f, 2.13f, 3.44f}, JK[] = {0.40f, 0.30f, 0.36f, -0.12f};
static float jamb(v3 p) {
	const v3 w = p + V(gn(p * 0.6f, 1), 0.4f * gn(p * 0.6f + V(31, 0, 0), 2), gn(p * 0.6f + V(0, 47, 0), 3)) * 0.13f;
	const float b = lay_of(w), jag = 0.11f * strata(b, w, 0.48f, 331, 1.2f) + 0.045f * strata(b, w, 0.17f, 332, 0.8f), t = thin_beds(b, w.x, 1.32f, 1.46f, 0.20f, 31);
	auto part = [&](int from, int to) { return pile(b, LAY, [&](int i) {
		if (i < from || i > to) return 9.0f;
		const float j = 0.09f * gn(V(w.z * 1.1f, i * 3.3f, 7.0f), 204);
		const float front = 0.97f * (w.z - JZ[i]) + 0.10f * (w.x + 3.4f) - 0.10f * gn(V(w.x * 0.9f, w.y * 0.7f, i * 2.1f), 205) + t + 0.6f * jag + 0.07f * facets(w * V(1, 0.8f, 1), 0.62f, 206);
		const float right = 0.90f * (w.x - JX[i] - j) + JK[i] * (b - JY[i]) + 0.34f * (w.z - 0.2f) + jag + 0.10f * facets(w, 0.5f, 207);
		return std::fmax(std::fmax(front, right) + shed(chip(w, b) + V(3.1f + 0.13f * i, 0, 0), std::fabs(front - right), V(0.34f, 0.24f, 0.30f), 241 + i, 0.40f, 0.5f, 0.15f), std::fmax(-5.34f - w.x + 0.8f * jag, -1.6f - w.z));
	}); };
	// 挂着的那半截：底下是斜着断的，当中偏左最低
	const float hang = w.x + 2.86f, tip = 2.70f + (hang > 0 ? 0.80f * hang : std::fmin(-0.62f * hang, 0.30f)) - 0.10f * facets(w * V(1, 0.4f, 1), 0.34f, 208) + 0.25f * (0.4f - w.z);
	return std::fmin(part(0, 2), smax(part(3, 3), (tip - b) * 0.72f, 0.02f));
}
static float rocks(v3 p) {
	const float facet = 0.026f * facets(p * V(1, 0.8f, 1), 0.36f, 9);
	float d = stack(p, 0, 3);
	if (p.x < -1.9f && p.y < 5.4f) d = std::fmin(d, jamb(p));
	const float cut = split_at(p);
	if (cut < 0.6f) d = std::fmin(d, smax(stack(p, WALL, 9), cut + 0.015f, 0.025f));
	if (cut > -0.7f) { const v3 q = unsunk(p); d = std::fmin(d, smax(smax(stack(q, WALL, 5), lay_of(q) - 5.46f + crest(q, 0.16f), 0.03f), 0.12f + 0.05f * gn(p * 1.6f, 294) - split_at(q), 0.025f)); }
	d = std::fmin(d, std::fmax(std::fmax(std::fmax(p.z + 2.20f, -2.95f - p.z), std::fmax(-3.98f - p.x, p.x - 0.4f - 0.55f * (p.y - 1.0f) * step01(3.0f, 1.0f, p.y))), p.y - 6.0f + 1.6f * step01(-0.7f, 0.0f, p.x)));          // 后头垫实，断缝里不透亮
	const float low = 3.84f - 0.12f * facets(p * V(1, 0.6f, 1), 0.62f, 303) + 0.10f * step01(-5.0f, -5.6f, p.x);          // 墙到 -4.02 为止；再往左只有头顶那几层，底下搭着旁边的崖头
	return std::fmax(d + facet, std::fmin(-4.02f - p.x, low - lay_of(p)));
}
static const fallen F[] = {
	{{ 2.30f, 0.12f, -1.62f}, {0.72f, 0.20f, 0.44f},  0.35f,  0.10f, -0.12f, 1, 0.03f},          // 檐头上早先掉下来的，都滚到路后头去了；躺平的，别堆高
	{{ 1.62f, 0.10f, -1.44f}, {0.36f, 0.22f, 0.32f}, -0.40f,  0.18f,  0.22f, 2, 0.03f},
	{{ 3.74f, 0.08f, -1.04f}, {0.34f, 0.22f, 0.26f},  0.70f,  0.10f,  0.16f, 3, 0.02f},
	{{ 3.40f, 0.14f, -1.52f}, {0.40f, 0.19f, 0.30f},  0.20f,  0.16f, -0.20f, 4, 0.02f},
	{{ 3.36f, 0.05f, -0.80f}, {0.17f, 0.11f, 0.14f}, -0.20f,  0.12f,  0.30f, 5, 0.02f},
	{{-1.60f, 0.10f, -1.06f}, {0.34f, 0.20f, 0.26f},  0.28f, -0.10f,  0.14f, 6, 0.03f},
	{{-2.16f, 0.15f, -0.06f}, {0.44f, 0.26f, 0.32f}, -0.30f,  0.12f,  0.24f, 7, 0.03f},          // 石墩上掉下来的
	{{-1.58f, 0.03f, -0.16f}, {0.20f, 0.13f, 0.17f},  0.60f, -0.14f, -0.18f, 8, 0.02f},
};
static v3 turned(v3 p, v3& n) { return follow(F, p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.95f, 0.80f, -8.0f, 12.4f, 9.6f, 1.35f); return c; }      // 跟崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 0.95f, 35.0f, 1.9f, 0.1f, 0.9f, 0.4f); return c; }
static float grit(v3 p) { return mix(0.55f, 1.0f, step01(-0.12f, 0.22f, gn(p * 0.55f, 94))); }
static float floor_y(float x, float z) { return 0.10f - 0.42f * step01(-1.15f, -0.70f, z) - 0.36f * step01(3.4f, 4.5f, x) + 0.08f * gn(V(x * 1.3f, 0, z * 1.3f), 61) + 0.04f * gn(V(x * 3.1f, 0, z * 3.1f), 62) + 0.06f * bell(x - 2.7f, 0.9f) * step01(-0.9f, -1.5f, z); }
static float shape(v3 p) {
	float d = rocks(p);
	for (const fallen& f : F) { float e = fallen_d(p, f); d = smin(d, e, 0.02f); }
	d = smin(d, std::fmax(p.y - floor_y(p.x, p.z), std::fmax(-3.98f - p.x, p.x - 4.55f)), 0.08f);
	if (p.y < 0.8f) d = std::fmin(d, scree(p, 0.105f, 312, [](float x, float z) { return step01(-3.9f, -3.6f, x) * step01(4.6f, 4.2f, x) * step01(-0.62f, -1.05f, z) * (0.30f + 0.75f * step01(-0.15f, 0.25f, gn(V(x * 1.1f, 0.2f, z * 1.4f), 63)) + 0.45f * bell(x - 2.5f, 1.1f)); }, floor_y));
	return d;
}
static float bed(v3 p) { return lay_of(p); }
static float sheltered(v3 p) { return step01(2.2f, 0.2f, p.x) * step01(4.41f - DIP * p.x, 3.91f - DIP * p.x, p.y) * step01(-4.3f, -4.0f, p.x); }          // 檐底下、洞里：雨淋不着
static float fresh(v3 p) { return p.x > -0.2f && p.x < 1.9f && p.y > 3.6f ? 0.8f * step01(0.22f, 0.12f, std::fabs(split_at(p) - 0.06f)) : 0.0f; }          // 断缝的两壁
static float gutter(v3 p) {
	const float b = lay_of(p), hang = gn(V(p.x * 1.7f, p.y * 0.25f, p.z * 1.7f), 89);
	const float cap = 0.8f * step01(6.0f, 7.0f, b + 1.0f * hang) * step01(0.02f, 0.30f, gn(V(p.x * 1.5f, 0.7f, p.z * 0.9f), 85));
	const float run = bell(p.x + 2.30f + 0.10f * gn(V(p.y * 0.8f, 0, 0), 87), 0.24f) * step01(4.2f, 5.0f, p.y) * step01(7.1f, 6.8f, b) + 0.7f * bell(p.x - 1.75f + 0.1f * hang, 0.20f) * step01(3.7f, 4.3f, p.y);
	return sat(std::fmax(cap, run)) * (1.0f - fresh(p)) * (1.0f - sheltered(p));
}
extern "C" void prepare() {
	auto rainy = [](v3 p, v3 n) { return step01(0.25f, 0.8f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * gutter(p); };
	auto drizzle = [](v3 p, v3 n) { return step01(0.25f, 0.8f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - sheltered(p)) * mix(0.30f, 1.0f, gutter(p)); };
	const float c = DRY ? 0.046f : QUICK ? 0.040f : 0.028f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.008f * gn(p * 5.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	knock(G, QUICK ? 500 : 800, 0.045f, 0.20f, 5, [&](v3 p, v3 n) { return step01(0.10f, 0.35f, p.y) * (n.y > -0.6f ? 1.0f : 0.4f); });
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
	knock(G, QUICK ? 600 : 1300, 0.025f, 0.13f, 7, [&](v3 p, v3 n) { return step01(0.08f, 0.2f, p.y) * std::fmax(0.35f, fresh(p)) * step01(-0.15f, 0.2f, gn(p * 1.3f, 88) + 0.3f * fresh(p)); }, true);
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const crack CRACK[] = {
	{norm(V(0.90f, -0.16f,  0.30f)), -2.36f, 0.060f, 1.0f, 141},
	{norm(V(0.92f,  0.24f, -0.20f)),  2.82f, 0.050f, 0.8f, 151},
	{norm(V(0.93f, -0.20f,  0.25f)), -5.36f, 0.055f, 0.9f, 161},
};
static const seam SEAM[] = {{4.40f, 0.030f, 0.028f, 171}, {6.28f, 0.026f, 0.024f, 177}};
static const float LOW = 0.35f;
static const inkline INK[] = {{1, -2.62f, 0.13f, 5.58f, 2.0f, 1}, {1, -2.22f, 0.045f, 5.54f, 2.8f, 2}, {1, -3.10f, 0.035f, 5.60f, 3.2f, 3}, {1, 1.62f, 0.08f, 4.84f, 1.6f, 4}, {1, 1.90f, 0.030f, 4.80f, 2.2f, 5}, {1, -4.66f, 0.09f, 6.10f, 3.4f, 6}, {1, -4.36f, 0.035f, 6.05f, 2.6f, 7}};
static float crown(v3 p) { return 0.45f * step01(6.2f, 7.2f, lay_of(p)); }
static float sore(v3 p) { return 0.45f * step01(0.10f, 0.35f, gn(p * 0.7f + V(2, 0, 5), 113)) * bell(bed(p) - 4.28f, 0.22f); }
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return step01(1.3f, -1.6f, p.x) * step01(4.36f - DIP * p.x, 3.76f - DIP * p.x, p.y) * step01(0.02f, -0.45f, p.z); }          // 往洞里走就没有光了；门墩的正面还照得到一点天光
#define PALE
static float pale(v3 p) {                                                           // 檐口底下那一圈潮气一进一出，青黑的东西长不住，石头是干净的浅色
	const float over = std::fabs(p.y - 4.08f + DIP * p.x), w = 0.30f + 0.26f * gn(V(p.x * 0.7f, p.y * 1.1f, 0.4f), 331) + 0.10f * gn(p * 4.0f, 332);
	return step01(w + 0.18f, w * 0.35f, over) * step01(-0.4f, 0.3f, p.z) * step01(-0.38f, 0.10f, gn(p * V(1.3f, 0.8f, 1.3f), 333) + 0.18f);
}
static const float FILM = 1.0f;
static const float PITS = 0.4f;
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
