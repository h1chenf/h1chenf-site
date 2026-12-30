// 洞口·垮了的石檐：一层一米二厚的硬岩石往外探出来当檐，底下软的那层掏空了，口子又矮又宽，一直黑到底。
// 檐从当中压断：左半截还架着，右半截掉下去，左头靠在断口上，右头砸在地上，斜斜一大块，把口子的右边收成一个尖角。
// 檐上头的岩层只剩左边一墩，往右一级一级没了。三处朝右朝上的断面接逆光：左墩的侧脸、檐断开的茬口、掉下去那半截的背；正面都留黑。
// 八米宽，左边最高五米半，往右一路矮到地上。左头照崖那条串的办法往里折成竖缝，右头空出来。
#include "core.hpp"
static const box BOX = {{-4.30f, -0.34f, -3.10f}, {4.90f, 6.20f, 1.60f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float DIP = 0.158f, LEAN = 0.185f;                                    // 跟崖壁一样：岩层右低左高斜九度，竖缝往右歪
static float lay_of(v3 p) { return p.y + DIP * p.x - 0.05f * p.z + 0.08f * gn(p * 0.42f, 74) + 0.022f * gn(p * 1.7f, 75); }
// 从下往上：脚、软、墙脚上半截、薄片、檐、薄片、上头两层
static const layer LAY[] = {{0.94f, false}, {1.06f, true}, {2.20f, false}, {2.42f, true}, {3.62f, false}, {3.94f, true}, {4.86f, false}, {4.98f, true}, {40.0f, false}};
static const int BROW = 4;
static const v3 SLANT = norm(V(0.58f, 0.71f, 0.39f));                               // 逆光里最亮、镜头又看得见的角度
static inline float slant(v3 p, float x, float y, float z) { return dot(SLANT, p - V(x, y, z)); }
static float relief_on(v3 w, float slip, int seed, float calm_, float amp) {        // 正面顺着节理一片一片地崩：大面安静，断口和檐边上碎
	const float y = w.y + slip;
	shard s = shards(w.x, y, -4.8f, -0.9f, 5.0f, 7.4f, 9, seed, LEAN, -DIP, [&](float cx, float cy, float a, float b) {
		const float small = step01(1.5f, 0.55f, std::fmin(a, b));
		return sat(small * 0.9f + calm_ * step01(3.4f, 1.4f, std::fmax(a, b)) - 0.45f * bell(cx - 0.9f, 0.7f));
	});
	return shard_out(s, w.x, y, amp, 0.14f, 0.16f, 0.045f);
}
static float crest(v3 p, float tall) { return tall * (0.62f - 0.75f * ridge(V(p.x * 0.95f + 0.3f * p.z, 0.4f, p.z * 0.75f), 2, 65) + 0.55f * std::fabs(gn(V(p.x * 2.9f, 0.2f, p.z * 1.4f), 67))); }
static v3 chip(v3 w, float b) {
	const float y = b + 0.045f * gn(w * 3.1f, 271) + 0.016f * gn(w * 9.0f, 272);
	return V(w.x - 0.55f * w.y + 0.30f * w.z + 0.060f * gn(w * 2.7f, 273) + 0.018f * gn(w * 9.0f, 274), y, w.z + 0.35f * w.x + 0.05f * gn(w * 3.0f, 275));
}
//                              脚     软     半截   薄片   檐     薄片   上一     软     上二
static const float FZ[] = { 0.20f, -0.12f, -0.04f, 0.30f, 0.74f, 0.30f, 0.12f, -0.12f, -0.10f};      // 正面各层的进出
static const float RX[] = {-2.36f, -2.72f, -2.66f, 0.40f, 0.96f, -0.30f, -0.86f, -1.40f, -1.62f};    // 右头断在哪儿
static const float RY[] = { 0.50f,  1.00f,  1.70f, 2.30f, 3.00f, 3.78f, 4.45f, 4.95f, 5.30f};
static const float LL[] = {-3.36f, -3.20f, -3.30f, -3.24f, -3.52f, -3.44f, -3.60f, -3.10f, -2.96f};   // 左头
// 檐从哪儿断：断面朝右、稍稍朝上朝前，参差
static float snap_at(v3 w) { return dot(w - V(0.98f, 3.0f, 0.30f), norm(V(0.86f, 0.30f, 0.34f))) + 0.10f * facets(w * V(1, 0.8f, 1), 0.52f, 291) + 0.09f * strata(lay_of(w), w, 0.36f, 292, 1.2f) + 0.10f * gn(w * 1.4f, 293); }
// 檐前沿：断成三截，一截比一截探得远近不一；底下的棱早崩圆了
static float brow_z(float x, float y) {
	const float u = x + 0.10f * gn(V(x * 1.4f, y * 1.2f, 0.7f), 294);
	return u < -2.52f ? -0.34f + 0.10f * (u + 2.5f) : u < -0.62f ? 0.10f - 0.05f * (u + 0.6f) : -0.13f + 0.12f * (u + 0.6f);
}
// 掉下去的右半截：原先跟左半截是一整块。绕着断口往下栽了三十二度，左头靠着茬口，右头砸在地上
static const float DROP = 0.565f;
static const v3 HINGE = V(1.12f, 2.36f, 0.10f);
static v3 lifted(v3 p) { const v3 q = p - HINGE; const float c = std::cos(DROP), s = std::sin(DROP); return V(c * q.x - s * q.y, s * q.x + c * q.y, q.z + 0.10f * q.x) ; }          // 转回它没掉的时候
static float dropped(v3 p, float* in = nullptr) {
	v3 q = lifted(p); q = q + V(gn(q * 0.7f, 295), 0.5f * gn(q * 0.7f + V(9, 0, 0), 296), gn(q * 0.7f + V(0, 9, 0), 297)) * 0.10f;
	const float b = q.y + 0.60f, st = strata(b, q, 0.36f, 298, 1.0f), st2 = strata(b, q, 0.13f, 299, 0.8f);
	const shard s = shards(q.x, q.y, -0.5f, -0.8f, 3.6f, 0.8f, 6, 47, LEAN, 0.0f, [](float cx, float cy, float a, float h) { return step01(1.4f, 0.6f, std::fmin(a, h)) * 0.8f + 0.12f; });
	const float rl = shard_out(s, q.x, q.y, 0.12f, 0.25f, 0.14f, 0.040f);
	const float front = q.z - 0.56f - 0.05f * q.x - rl - 0.05f * st - 0.018f * st2, back = -1.25f - q.z;
	const float left = (-0.02f - 0.30f * q.y - q.x) * 0.95f + 0.09f * st + 0.10f * facets(q, 0.5f, 301), right = (q.x - 3.02f + 0.35f * q.y + 0.20f * q.z) * 0.90f + 0.12f * st + 0.12f * facets(q, 0.55f, 302);
	const float up = q.y - 0.56f + 0.06f * facets(q * V(1, 0.5f, 1), 0.7f, 303) + 0.035f * gn(V(q.x * 2.3f, 0.3f, q.z * 2.3f), 304) + 0.13f * step01(1.75f, 1.80f, q.x + 0.15f * gn(q * 1.9f, 305)), down = -0.60f - q.y + 0.05f * facets(q, 0.5f, 306);
	if (in) *in = std::fmin(q.x, 3.0f - q.x);
	float d = smax(smax(front, up, 0.030f), down, 0.030f);
	d = smax(smax(d, left, 0.025f), right, 0.025f);
	const float edge = std::fmin(std::fabs(front - up), std::fmin(std::fabs(front - down), std::fabs(front - right)));
	d += shed(chip(q, b), edge, V(0.34f, 0.24f, 0.32f), 307, 0.34f, 0.40f, 0.16f);
	return std::fmax(d, back);
}
static float lid(v3 p) {                                                           // 左墩的顶：两片斜着断开的面，往左矮下去好接崖
	const float x = p.x + 0.14f * gn(V(p.z * 1.4f, p.y * 0.7f, 0.3f), 311) + 0.10f * p.z;
	const plane A = through(-0.26f, 1.0f, 0.26f, -2.90f, 5.04f, -0.3f), B = through(0.22f, 1.0f, 0.30f, -1.90f, 5.72f, -0.3f);
	const float a = dot(A.n, p) - A.d, b = dot(B.n, p) - B.d;
	return x < -2.42f ? std::fmax(a, -std::hypot(std::fmax(-b, 0.0f), x + 2.42f)) : b;
}
static float ceil_y(float x) { return x < 0.9f ? 2.30f - DIP * x : 2.02f - 0.78f * (x - 0.9f); }          // 口子的顶：右边让掉下来的那半截压低
static float rocks(v3 p, float* in_hole = nullptr) {
	v3 w = p + V(gn(p * 0.6f, 1), 0.4f * gn(p * 0.6f + V(31, 0, 0), 2), gn(p * 0.6f + V(0, 47, 0), 3)) * 0.13f;
	const float b = lay_of(w), rl = relief_on(w, 0.0f, 13, 0.62f, 0.12f), facet = 0.026f * facets(p * V(1, 0.8f, 1), 0.36f, 9), top = crest(w, 0.30f);
	const float t1 = thin_beds(b, w.x, 2.20f, 2.42f, 0.22f, 31), t2 = thin_beds(b, w.x, 3.62f, 3.94f, 0.26f, 32);
	const float jag = 0.12f * strata(b, w, 0.62f, 33, 1.4f) + 0.05f * strata(b, w, 0.21f, 34, 0.9f);
	float a = pile(b, LAY, [&](int i) {
		const float jz = 0.13f * gn(V(w.z * 1.0f, i * 3.7f, 1.0f), 201) + 0.05f * gn(V(w.z * 3.1f, i * 3.7f, w.y), 202), jx = 0.06f * gn(V(w.x * 0.8f, i * 2.9f, 4.0f), 203);
		float front = 0.975f * (w.z - FZ[i]) + 0.030f * (w.x + 1.5f) - jx - rl * (i == BROW ? 0.8f : 1.0f) + t1 + t2;
		if (i == BROW) {
			const float lo = step01(2.80f, 2.42f, b);                                  // 檐底下那条棱往里收，水顺着这儿滴
			front += -brow_z(w.x, w.y) + 0.20f * lo * lo - 0.05f * strata(b, w, 0.40f, 35, 1.0f);
		}
		static const float LK[] = {0.0f, 0.1f, -0.06f, 0.2f, 0.10f, 0.4f, 0.30f, -0.2f, 0.42f};
		const float left = (LL[i] + 0.10f * gn(V(i * 5.1f, w.z, 0.3f), 205) + 0.10f * facets(w, 0.45f, 263) - w.x + LK[i] * (w.y - RY[i]) + 0.2f * w.z) / std::sqrt(1.04f + sqr(LK[i]));
		float right;
		if (i == BROW) right = snap_at(w);
		else if (i >= 5) right = slant(w, RX[i], RY[i], 0.0f) * 0.55f + 0.45f * (w.x - RX[i] - 0.10f * (w.y - RY[i])) + jag * 0.8f + 0.07f * facets(w, 0.5f, 266);          // 左墩的侧脸朝右朝上
		else right = (w.x - RX[i] - 0.10f * (w.y - RY[i]) + 0.35f * (w.z - FZ[i]) - jz) * 0.93f + 0.6f * jag;
		return std::fmax(std::fmax(std::fmax(front, right) + shed(chip(w, b) + V(0.13f * i, 0, 0), std::fabs(front - right), V(0.36f, 0.24f, 0.32f), 221 + i, 0.40f, 0.48f, 0.17f), left), -2.70f - w.z);
	});
	a = smax(a, std::fmax(lid(w) + 0.035f * facets(w * V(1, 0.6f, 1), 0.62f, 99), b - 5.95f + 0.6f * top * step01(-0.4f, -1.0f, w.z)), 0.03f);
	// 檐顶上：盖着的那几层没了，留下一片台子，一块一块断得高低不齐
	if (w.x > -1.4f) a = smax(a, std::fmin(b - 3.60f + 0.10f * step01(0.10f, 0.14f, w.x + 0.3f * w.z + 0.10f * gn(w * 1.7f, 212)) + 0.045f * facets(w * V(1, 0.5f, 1), 0.5f, 210), 9.0f * (w.x - RX[5] + 0.0f)), 0.02f);
	// 后头垫着的：左边高，过了断口就矮下去，让光过得来
	float core = std::fmax(std::fmax(w.z + 1.05f - 0.10f * gn(w * 0.8f, 213), -2.95f - w.z), std::fmax(-3.98f + 0.10f * facets(w, 0.5f, 215) - w.x, w.x - 4.15f + 0.35f * (w.y - 0.8f)));
	const float roof = w.x < 0.9f ? b - 3.45f : (w.y - 2.95f + 0.62f * (w.x - 0.9f)) * 0.85f + 0.10f * facets(w, 0.6f, 214);
	core = smax(core, std::fmax(roof, -9.0f), 0.04f);
	if (w.x < -0.9f) core = std::fmin(core, std::fmax(std::fmax(std::fmax(w.z + 1.05f, -2.75f - w.z), std::fmax(-3.72f - w.x, slant(w, -1.0f, 4.30f, -0.6f))), std::fmax(lid(w) + 0.05f, b - 5.70f)));
	// 口子：又矮又宽，往里走往左拐，后头是死的
	const float in = std::fmax(-0.15f - w.z, 0.0f);
	float hole = smax(-2.62f - 0.06f * w.y - 0.10f * in - w.x, w.x - 3.05f + 0.18f * in, 0.10f) * 0.93f;
	hole = smax(hole, (w.y - ceil_y(w.x) - 0.05f + 0.10f * in + 0.05f * gn(p * 1.3f, 37)) * 0.80f, 0.06f);
	hole = smax(hole, (0.02f + 0.12f * in + 0.07f * gn(p * 1.7f, 31)) - p.y, 0.16f);
	hole = std::fmax(hole, -2.45f - p.z);
	if (in_hole) *in_hole = hole;
	core = smax(core, -hole, 0.05f);
	return std::fmin(std::fmin(a, core), dropped(p)) + facet;
}
static const fallen F[] = {
	{{ 3.72f, 0.20f,  0.62f}, {0.56f, 0.34f, 0.40f},  0.35f,  0.14f, -0.30f, 1, 0.03f},          // 右头砸碎的几块
	{{ 2.62f, 0.12f,  0.86f}, {0.44f, 0.24f, 0.32f}, -0.40f,  0.18f,  0.22f, 2, 0.03f},
	{{ 4.22f, 0.02f,  0.92f}, {0.30f, 0.20f, 0.24f},  0.70f,  0.10f,  0.16f, 3, 0.02f},
	{{ 1.78f, 0.06f,  0.74f}, {0.28f, 0.17f, 0.22f},  0.95f,  0.22f, -0.18f, 4, 0.02f},
	{{ 3.18f, 0.02f,  1.14f}, {0.20f, 0.13f, 0.16f}, -0.20f,  0.12f,  0.30f, 5, 0.02f},
	{{-2.30f, 0.14f,  0.66f}, {0.46f, 0.26f, 0.34f},  0.28f, -0.10f,  0.14f, 6, 0.03f},          // 左边墙脚下
	{{-3.10f, 0.04f,  0.88f}, {0.28f, 0.18f, 0.22f}, -0.55f,  0.12f, -0.16f, 7, 0.02f},
	{{ 0.26f, 3.64f, -0.10f}, {0.34f, 0.15f, 0.28f},  0.45f,  0.10f, -0.12f, 8, 0.02f},          // 台子上剩的一块
	{{ 0.42f, 0.02f,  0.96f}, {0.18f, 0.11f, 0.15f},  0.60f,  0.10f,  0.20f, 9, 0.02f},
};
static v3 turned(v3 p, v3& n) { return follow(F, p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.95f, 0.80f, -8.0f, 5.6f, 21.3f, 1.35f); return c; }      // 跟崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 0.95f, 35.0f, 0.2f, 0.9f, 0.9f, 0.4f); return c; }
static float grit(v3 p) { return mix(0.55f, 1.0f, step01(-0.12f, 0.22f, gn(p * 0.55f, 94))); }
static float floor_y(float x, float z) { return 0.14f - 0.40f * step01(0.20f, 1.30f, z) - 0.34f * step01(3.6f, 4.8f, x) + 0.09f * gn(V(x * 1.3f, 0, z * 1.3f), 61) + 0.05f * gn(V(x * 3.1f, 0, z * 3.1f), 62) + 0.20f * bell(x - 3.2f, 0.9f) * step01(1.3f, 0.5f, z); }
static float shape(v3 p) {
	float d = rocks(p);
	for (const fallen& f : F) { float e = fallen_d(p, f); d = smin(d, e, 0.02f); }
	const float side_ = std::fmax(-3.6f - p.x, p.x - 4.65f);
	d = smin(d, std::fmax(p.y - floor_y(p.x, p.z), side_), 0.08f);
	if (p.y < 0.8f) d = std::fmin(d, scree(p, 0.115f, 312, [](float x, float z) { return step01(-3.7f, -3.3f, x) * step01(4.7f, 4.3f, x) * step01(1.35f, 0.65f, z) * (0.35f + 0.75f * step01(-0.15f, 0.25f, gn(V(x * 1.1f, 0.2f, z * 1.4f), 63)) + 0.45f * bell(x - 2.9f, 1.0f)); }, floor_y));
	return d;
}
static float bed(v3 p) { return lay_of(p); }
static float inside(v3 p) { return step01(-0.75f, -1.6f, p.z) * step01(3.4f, 2.8f, std::fabs(p.x)) * step01(2.8f, 2.4f, p.y); }      // 进到洞里几成
// 新断的茬口：左半截的断面、掉下去那半截的两头
static float fresh(v3 p) {
	const float b = lay_of(p);
	float f = b > 2.38f && b < 3.66f && p.x > 0.3f && p.x < 1.9f ? step01(0.05f, 0.01f, std::fabs(snap_at(p))) : 0.0f, in;
	if (p.x > 0.9f && dropped(p, &in) < 0.06f) f = std::fmax(f, step01(0.16f, 0.06f, in));
	return 0.8f * f * step01(-0.9f, -0.4f, p.z);
}
static float gutter(v3 p) {                                                         // 雨冲出沟来的只有几处：左墩的顶、檐台子的前沿一两道
	const float b = lay_of(p), hang = gn(V(p.x * 1.7f, p.y * 0.25f, p.z * 1.7f), 89);
	const float cap = 0.8f * step01(4.4f, 5.3f, b + 1.0f * hang) * step01(0.02f, 0.30f, gn(V(p.x * 1.5f, 0.7f, p.z * 0.9f), 85));
	const float run = bell(p.x + 1.95f + 0.10f * gn(V(p.y * 0.8f, 0, 0), 87), 0.24f) * step01(2.6f, 3.4f, p.y) + 0.7f * bell(p.x + 0.10f + 0.1f * hang, 0.20f) * step01(2.7f, 3.3f, p.y);
	return sat(std::fmax(cap, run)) * (1.0f - fresh(p));
}
extern "C" void prepare() {
	auto rainy = [](v3 p, v3 n) { return step01(0.25f, 0.8f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - inside(p)) * gutter(p); };
	auto drizzle = [](v3 p, v3 n) { return step01(0.25f, 0.8f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - inside(p)) * mix(0.30f, 1.0f, gutter(p)); };
	const float c = DRY ? 0.044f : QUICK ? 0.038f : 0.027f;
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
	{norm(V(0.90f, -0.16f,  0.30f)), -1.36f, 0.060f, 1.0f, 141},
	{norm(V(0.92f,  0.24f, -0.20f)),  0.42f, 0.050f, 0.8f, 151},
};
static const seam SEAM[] = {{2.95f, 0.030f, 0.028f, 171}, {4.42f, 0.026f, 0.024f, 177}};
static const float LOW = 0.35f;
static const inkline INK[] = {{1, -2.20f, 0.13f, 3.70f, 2.2f, 1}, {1, -1.76f, 0.045f, 3.66f, 3.2f, 2}, {1, -2.62f, 0.035f, 3.72f, 3.6f, 3}, {1, -0.02f, 0.08f, 3.52f, 2.6f, 4}, {1, 0.26f, 0.030f, 3.50f, 3.8f, 5}};
static float crown(v3 p) { return 0.55f * step01(0.9f, 0.05f, -lid(p)) * step01(-0.6f, -1.0f, p.x); }
static float sore(v3 p) { return step01(0.10f, 0.35f, gn(p * 0.7f + V(2, 0, 5), 113)) * std::fmax(bell(bed(p) - 1.30f, 0.28f), bell(bed(p) - 4.62f, 0.16f)); }
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) {                                                          // 洞里没有光：越往里越黑，光照不照都黑
	return step01(-0.35f, -1.5f, p.z) * step01(-2.95f, -2.40f, p.x) * step01(ceil_y(p.x) + 0.45f, ceil_y(p.x) + 0.10f, p.y) * step01(3.4f, 2.8f, p.x);
}
#define PALE
static float pale(v3 p) {                                                           // 口沿那一圈潮气一进一出，青黑的东西长不住，石头是干净的浅色
	const float over = std::fabs(p.y - ceil_y(p.x) - 0.10f), side = std::fabs(p.x + 2.55f), w = 0.30f + 0.26f * gn(V(p.x * 0.7f, p.y * 1.1f, 0.4f), 331) + 0.10f * gn(p * 4.0f, 332);
	const float by = p.x < -2.2f ? std::fmin(over, side) : over;
	return step01(w + 0.18f, w * 0.35f, by) * step01(-0.62f, -0.10f, p.z) * step01(0.25f, 0.8f, p.y) * step01(1.6f, 1.0f, p.x) * step01(-0.38f, 0.10f, gn(p * V(1.3f, 0.8f, 1.3f), 333) + 0.18f);
}
static const float FILM = 1.0f;
static const float PITS = 0.4f;
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
