// 井壁：石头里凿出来的竖井，左边、右边、后头三面一整块，朝镜头这面敞着，像山塌掉半边露出来的。四截共用这一份，一截 5.62 米（正好是两层落脚台的间隔），上下随便摞，也能左右翻。
// 人蹲在井底一层一层往下凿：一层一尺多到两尺多高，凿到底，站在新的底上再开下一层，所以每一层下头探着一道窄檐。一层里头站一处凿一片，凿子印一道挨一道斜着往下，片和片搭着；石头自己崩掉的地方没有印子。
// 井的尺寸跟 zc_shaft_deck 对过：井半宽 2 米（人走的 z 前后），台子的大木头插到 ±2.35，插进石头里看不见。
// .cpp 里先写好再 include 这个：
//   LIFTS   一层一层的底有多高，从 0 起，不写最上头的 5.62
//   BEDS    前头断面上一层一层的石头，从下往上：{顶有多高, 软不软, 左边的断面往外探多少, 左边的沿离井口崩掉多少（负的是往井里探）, 左边的沿往上歪多少, 右边三个一样}。头尾那两层是接头，四截一样，这儿不写；最末一层写到 9
// 想改别处先 #define（都不管接头那四十公分）：
//   SHIFT(y) 井身整个往右挪多少；WIDE(y, side) 这一边再往外让多少（side -1 左 1 右）；DEEP(y) 后墙再往后多少；
//   TOP_AT 整件多高（默认一截 5.62）；OWN_INNER、OWN_SECTION、OWN_SHAPE 写了就不用这儿的 inner()、section()、shape()，自己在后头写（井底和旁边开口子的用，见 well_foot.hpp、well_door.cpp）；ENDS(p) 左右两头在哪儿切掉；
//   HOLES(s, y) 脚窝之类往石头里挖多深；BARE(s, y) 石头自己崩掉、没有凿子印的地方（0 到 1）；KEEP(p, b, i) 第 i 层再切掉哪些（大于 0 的切掉）；MORE(p, d) 最后再改一遍大形；GROWN(p) 离后来长出来的流石多远（那上头没有凿子印）；OFF 花样挪到别处取
#pragma once
#include "core.hpp"
#ifndef OFF
#define OFF 0.0f
#endif
#ifndef SHIFT
#define SHIFT(y) 0.0f
#endif
#ifndef WIDE
#define WIDE(y, side) 0.0f
#endif
#ifndef DEEP
#define DEEP(y) 0.0f
#endif
#ifndef HOLES
#define HOLES(s, y) 0.0f
#endif
#ifndef BARE
#define BARE(s, y) step01(0.16f, 0.24f, gn(V((s) * 0.55f + OFF, (y) * 0.75f, 0.3f), 311) + 0.18f * gn(V((s) * 2.3f + OFF, (y) * 2.6f, 0.3f), 312))
#endif
#ifndef KEEP
#define KEEP(p, b, i) -9.0f
#endif
#ifndef MORE
#define MORE(p, d) d
#endif
#ifndef SOLID_X
#define SOLID_X 0.0f                                                                // 只有实心断面那块用：它的正中离井正中多远
#endif
#ifndef GROWN
#define GROWN(p) 9.0f
#endif
#ifndef GROWN_GRIT
#define GROWN_GRIT 0.12f                                                            // 另外长出来的、水磨过的那些面，天生的糙劲留几成
#endif
#ifndef BOTTOM
#define BOTTOM 0.0f                                                                 // 整件最底下在哪。井底那截底下不接别的，往下多带一段山
#endif
#ifndef TOP_AT
#define TOP_AT 5.62f
#endif
#ifndef ENDS                                                                         // 左右两头在哪儿切掉：正的不要
#define ENDS(p) std::fabs(p.x) - OUTER + 0.05f * gn(V(p.y * 1.3f, 0.2f, p.z), 361)
#endif
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float TALL = TOP_AT, HALF = 2.0f, BACK = 2.35f, FACE = 1.16f, LIP = 0.62f, OUTER = 4.06f;            // 一截多高、井半宽、后墙多靠后、前头的断面在哪、沿从哪儿开始往外撇、整件半宽
static const float JOIN = 0.40f;                                                                                // 上下接头各四十公分，四截全一样，左右也一样
static inline float seam_near(float y) { return step01(JOIN + 0.10f, 0.14f, BOTTOM < 0.0f ? TALL - y : std::fmin(y, TALL - y)); }
static inline float own(float y) { return 1.0f - seam_near(y); }
static inline float wave(float x, float z) { const float a = std::fabs(x); return 0.060f * gn(V(a * 0.8f, 3.3f, z * 0.8f), 301) + 0.022f * gn(V(a * 2.9f, 3.3f, z * 2.9f), 302); }      // 接头是一道层面，不是一刀平的
static float bed(v3 p) { return p.y - wave(p.x, p.z) + own(p.y) * (0.055f * p.x + 0.05f * gn(p * V(0.5f, 0.8f, 0.5f), 71) + 0.016f * gn(p * V(1.9f, 1.2f, 1.9f), 72)); }          // 当中的岩层右边低三度

// 脚窝：一左一右往上错，踩着上来的。口子一个一个凿的，没有两个一样：有的踩圆了、磨平了只剩个浅印，有的下沿踩塌了，豁下去一块，有的干脆没凿成
static float footholds(float s, float y, float at, float sway, float from, float to, int seed) {
	float r = 0;
	for (int k = 0; k < 14; k++) {
		const uint32_t h = hsh(k, seed, 5, 377); const float yk = from + 0.41f * k + 0.18f * (rnd(h) - 0.5f), kind = rnd(mixh(h + 4));
		if (yk > to) break;
		if (kind < 0.10f) continue;
		const float dx = s - at - sway * std::sin(0.95f * yk + 0.6f + seed) - ((k & 1) ? 0.18f : -0.18f) - 0.14f * (rnd(mixh(h + 1)) - 0.5f), dy = y - yk;
		if (std::fabs(dx) > 0.40f || dy > 0.30f || dy < -0.50f) continue;
		const float a = 0.55f * (rnd(mixh(h + 5)) - 0.5f), u = std::cos(a) * dx + std::sin(a) * dy; float v = -std::sin(a) * dx + std::cos(a) * dy;
		const bool flat = kind < 0.32f, broke = kind > 0.70f;
		const float rx = (0.082f + 0.040f * rnd(mixh(h + 2))) * (flat ? 1.4f : 1.0f), ry = (0.060f + 0.024f * rnd(mixh(h + 3))) * (flat ? 1.3f : 1.0f);
		if (broke && v < 0) v *= 0.40f;
		const float e = std::pow(std::pow(std::fabs(u / rx), 3.0f) + std::pow(std::fabs(v / ry), 3.0f), 1.0f / 3.0f) + 0.18f * gn(V(dx * 9.0f, dy * 9.0f, k * 3.1f + seed), 378);
		const float deep = flat ? 0.036f : (0.130f + 0.035f * rnd(mixh(h + 6))) * (broke && v < 0 ? step01(-1.15f, -0.15f, v / ry) : 1.0f);
		r = std::fmax(r, step01(1.15f, flat ? 0.35f : 0.78f, e) * (deep + (flat ? 0.0f : 0.030f) * clampf(-v / ry, -1.0f, 1.0f)));
	}
	return r;
}

// ---------------- 井里那一面 ----------------
struct spot { float d, s, y; };                                                    // 离井里那面多远（正的在石头里）、绕着井壁走到哪（正中后墙是 0，左负右正）、多高
static inline spot shaft_in(v3 p) {                                                    // 直上直下的井身
#ifdef SOLID
	return {9.0f, p.x * 0.9f, p.y};                                                 // 没凿过的山，没有井
#endif
	const float w = own(p.y), side = p.x - w * SHIFT(p.y) < 0 ? -1.0f : 1.0f;
	const float x = std::fabs(p.x - w * SHIFT(p.y)), a = HALF + w * WIDE(p.y, side) + 0.030f * gn(V(side * 3.0f, p.y * 0.9f, 0.4f), 305) * w, b = BACK + w * DEEP(p.y), z = p.z + 0.05f;
	if (z >= 0) return {x - a + 0.40f * step01(0.34f, 0.80f, z), side * (3.35f + z), p.y};                  // 再往前归那一圈沿管：一层探进来、一层崩掉
	const float u = x / a, v = -z / b, n = 2.8f, k = std::pow(std::pow(u, n) + std::pow(v, n), 1.0f / n) + 1e-5f, r = std::hypot(x, z);
	return {r * (1.0f - 1.0f / k) * 0.93f, side * std::atan2(u, v) * 2.133f, p.y};
}
#ifdef OWN_INNER
static spot inner(v3 p);
#else
static inline spot inner(v3 p) { return shaft_in(p); }
#endif
static const float LIFT[] = {LIFTS, TALL};
static const int LIFT_N = sizeof(LIFT) / sizeof(LIFT[0]) - 1;
// 站一处凿一片：一层里头第几片。片和片的边是歪的
static inline int patch_of(float s, float y, int i) {
	const float at = s + OFF * 3.0f, q = (at + 0.50f * (y - LIFT[i]) + 0.05f * gn(V(at * 1.7f, y * 1.7f, 0.3f), 321)) / 0.86f + 5.3f * rnd1(i, 322);
	auto edge = [&](int k) { return k + 0.60f * (rnd1(k, 323 + i * 7) - 0.5f); };
	int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
	return k;
}
// 这一点在第几层、离这一层的底多高（0 到 1）、这一层多高。底不是一条直线：一片一片收得有高有低
static inline int lift_of(float s, float y, float* t, float* h) {
	const float at = s + OFF * 3.0f, c = at / 1.15f, f = std::floor(c), step = mix(rnd1((int)f, 315), rnd1((int)f + 1, 315), step01(0.42f, 0.58f, c - f)) - 0.5f;
	const float u = y + own(y) * (0.17f * step + 0.050f * gn(V(at * 0.65f, 0.2f, y * 0.7f), 313) + 0.018f * gn(V(at * 2.6f, 0.2f, y * 1.5f), 314));
	int i = 0; while (i < LIFT_N - 1 && u > LIFT[i + 1]) i++;
	*h = LIFT[i + 1] - LIFT[i]; *t = sat((u - LIFT[i]) / *h);
	return i;
}
// 一层一层的檐：往下凿着凿着就往里收，换一层再让出来
static inline float lifts(float s, float y, float* t, float* h, int* i) {
	*i = lift_of(s, y, t, h);
	const float at = s + OFF * 3.0f, deep = mix(0.034f + 0.034f * rnd1(*i + (int)(OFF * 7.0f), 317) + 0.020f * gn(V(at * 0.9f, *i * 3.0f, 0.2f), 318), 0.040f, seam_near(y));
	const float seen = mix(step01(-0.16f, 0.20f, gn(V(at * 0.8f, *i * 5.0f, 1.2f), 319)), 1.0f, seam_near(y));              // 有的地方两层凿得一般平，那道檐就断了
	return deep * (0.22f + 0.90f * seen) * (1.0f - 1.9f * std::pow(*t, 0.8f));
}
// 凿子印：返回往里凹多少米。片和片、道和道的深浅都不一样；一道是一凿一凿连起来的，起手深、收手浅
static float picks(float s, float y, float t, float h, int i, float* patch) {
	const float at = s + OFF * 3.0f, yy = t * h; const int k = patch_of(s, LIFT[i] + yy, i);
	const uint32_t id = hsh(k, i, 3, 324);
	const float ang = 1.02f + 0.34f * (rnd(id) - 0.5f), ca = std::cos(ang), sa = std::sin(ang), wide = mix(0.058f, 0.088f, rnd(mixh(id + 1)));
	const float along = at * ca - yy * sa, across = at * sa + yy * ca;                                         // 从左上往右下。光多半从右上来，印子要是也从右上往左下，就跟光一个方向，什么都看不见
	const float u = across / wide + 0.85f * gn(V(along * 1.1f, across * 3.4f, (float)k), 325) + 0.24f * gn(V(along * 3.7f, across * 5.3f, (float)k), 330) + 7.0f * rnd(mixh(id + 2));          // 一道跟一道斜得差几度、有宽有窄，别像拿尺子打的
	const int j = (int)std::floor(u); const float f = u - j;
	const float v = along / mix(0.24f, 0.60f, rnd(hsh(j, k, i, 326))) + 9.0f * rnd(hsh(j, k, i, 327)); const int m = (int)std::floor(v); const float g = v - m;
	const float lk = rnd(hsh(j, k, i, 329)), hk = rnd(hsh(j, m, k + i * 13, 328)), line = lk < 0.20f ? 0.22f : mix(0.70f, 1.15f, lk), hit = line * (hk < 0.24f ? 0.10f : mix(0.70f, 1.12f, hk));          // 隔几道浅一道，隔几凿断一截
	*patch = rnd(mixh(id + 3));
	return 0.0092f * hit * mix(1.0f, 0.74f, g) * (1.0f - sqr(2.0f * f - 1.0f)) * mix(0.75f, 1.15f, *patch);
}
static inline float bare_at(float s, float y) { return sat(BARE(s, y)); }
// 井里那面的起伏（正的往井里鼓）
static float relief_in(const spot& q, v3 p) {
	float t, h; int i; const float up = lifts(q.s, q.y, &t, &h, &i), w = own(q.y), b = w * bare_at(q.s, q.y);
	const float patch = rnd(mixh(hsh(patch_of(q.s, LIFT[i] + t * h, i), i, 3, 324) + 3));
	const float broke = b > 0.01f ? 0.060f * facets(p * V(1, 0.8f, 1), 0.62f, 331) + 0.010f * facets(p, 0.21f, 332) - 0.075f : 0.0f;          // 顺着节理掉下来的：退进去一截，面是崩开的
	return mix(up + 0.020f * (patch - 0.5f) * w, broke, b) - w * HOLES(q.s, q.y);
}

// ---------------- 前头的断面：山从这儿塌开的。一层一层真的摞出来，一层探出一层缩 ----------------
struct bedding { float hi; bool soft; float outL, biteL, skewL, outR, biteR, skewR; };
static const bedding BED[] = {{JOIN, false, 0.06f, 0.05f, 0.0f, 0.06f, 0.05f, 0.0f}, BEDS, {99.0f, false, 0.06f, 0.05f, 0.0f, 0.06f, 0.05f, 0.0f}};
static const int BED_N = sizeof(BED) / sizeof(BED[0]);
static inline float bed_top(int i) { return i == BED_N - 1 ? 99.0f : i == BED_N - 2 ? TALL - JOIN : BED[i].hi; }
static inline float bed_mid(int i) { return i == 0 ? 0.5f * JOIN : i == BED_N - 1 ? TALL - 0.5f * JOIN : 0.5f * (bed_top(i - 1) + bed_top(i)); }
template <class S> static inline float stack(float b, S side) {
	int i = 0; while (i < BED_N - 1 && b > bed_top(i)) i++;
	float s = side(i);
	for (int k = -1; k <= 1; k += 2) {
		if (i + k < 0 || i + k >= BED_N) continue;
		const float v = k < 0 ? b - bed_top(i - 1) : bed_top(i) - b;
		if (v > std::fabs(s)) continue;
		const float o = side(i + k);
		s = s > 0 ? std::fmin(s, std::hypot(std::fmax(o, 0.0f), v)) : std::fmax(s, -std::hypot(std::fmax(-o, 0.0f), v));
	}
	return s;
}
#ifdef OWN_SECTION
static float section(v3 p, float* lip_);
#else
static float section(v3 p, float* lip_) {
	const float b = bed(p), a = std::fabs(p.x); const bool left = p.x - own(p.y) * SHIFT(p.y) < 0;
	const float ox = p.x + OFF * 5.0f, sx = (left ? -6.0f : SOLID_X > 0 ? 3.0f : -0.4f) + OFF * 5.0f;
	const shard k = shards(ox, b, sx, -0.8f, sx + 6.4f, 6.6f, 6, 47 + (int)(OFF * 9.0f) + (left ? 0 : 100), left ? 0.30f : -0.26f, 0.0f, [](float, float, float x, float y) { return step01(2.2f, 1.0f, std::fmin(x, y)) * 0.95f + 0.05f; });
	const float rough = 0.8f * shard_out(k, ox, b, 0.24f, 0.28f, 0.20f, 0.018f) + 0.05f * gn(V(ox * 0.7f, b * 0.9f, 2.0f), 92);
	const float same = 0.10f * gn(V(a * 0.9f, 1.1f, 0.6f), 341) + 0.05f * gn(V(a * 2.7f, 1.1f, 0.6f), 342);          // 接头上的样子，左右一样
	const float x = std::fabs(p.x - own(p.y) * SHIFT(p.y));
	const float jag0 = 0.11f * facets(p * V(0.5f, 1, 1), 0.62f, 88) + 0.014f * facets(p, 0.21f, 89);
	return stack(b, [&](int i) {
		const bedding& L = BED[i]; const bool end = i == 0 || i == BED_N - 1;
		// 每一层断一两处，断口是斜的，断开的两边一进一出
		const float wide = 1.7f + 1.3f * rnd1(i, 81), q = (ox + (rnd1(i, 86) < 0.5f ? 0.55f : -0.65f) * (b - 2.5f) + 0.10f * gn(V(ox * 2.0f, b * 2.0f, 0.4f), 82)) / wide + 3.3f * i;
		auto edge = [&](int j) { return j + 0.62f * (rnd1(j, 83 + i * 7) - 0.5f); };
		int j = (int)std::floor(q); if (q < edge(j)) j--; else if (q >= edge(j + 1)) j++;
		const float piece = 0.34f * (rnd1(j, 84 + i * 7) - 0.5f) + 0.34f * (rnd1(j, 85 + i * 7) - 0.5f) * (q - j - 0.5f);
		const float out = end ? same : (left ? L.outL : L.outR) + (L.soft ? 0.3f : 1.0f) * piece + rough;
		const float front = (p.z - FACE - out + 0.14f * step01(3.2f, 4.1f, a)) * 0.92f;
		// 井口朝镜头那一圈沿：一层崩得多、一层崩得少，斜着朝井里
		const float open = end ? 0.95f : mix(0.55f, 1.35f, rnd1(i, left ? 353 : 354)), jag = end ? 0.05f * gn(V(1.7f, p.y * 0.0f, p.z * 2.0f), 355) : 0.09f * gn(V(i * 3.1f, p.z * 1.7f, left ? 0.3f : 4.3f), 87) + jag0;
		const float skew = end ? 0.0f : left ? L.skewL : L.skewR, thick = bed_top(i) - (i ? bed_top(i - 1) : 0.0f), t = i ? (b - bed_top(i - 1)) / thick : 0.0f;
		const float bite = end ? L.biteL : (left ? L.biteL : L.biteR) + (L.soft ? 0.0f : 0.75f * snub(t, thick, p, i, left ? 411 : 417));
		const float grow = step01(0.10f, 0.62f, p.z), lip = (HALF + (bite + skew * (b - bed_mid(i)) + jag) * grow - x + open * std::fmax(0.0f, p.z - LIP) - 2.0f * std::fmax(0.0f, -p.z)) / std::sqrt(1.0f + sqr(p.z > LIP ? open : 0.6f) + skew * skew);
		return std::fmax(std::fmax(front, lip), KEEP(p, b, i));
	});
}
#endif
static float solid(v3 p) {
	const spot q = inner(p);
	if (q.d < -0.9f) return std::fmin(-q.d - 0.25f, 3.0f);
	const float d = -q.d - (std::fabs(q.d) < 0.5f ? relief_in(q, p) : 0.0f);
	return smax(d, section(p, nullptr), 0.02f);
}
#ifdef OWN_SHAPE
static float shape(v3 p);
#elif defined(SOLID)
static float shape(v3 p) { return SOLID(p); }
#else
static float shape(v3 p) {
	float d = solid(p);
	d = MORE(p, d);
	const float v = wave(p.x, p.z), y0 = p.y - v - BOTTOM, y1 = p.y - TALL - v;
	d += 0.050f * std::fmax(BOTTOM < 0.0f ? 0.0f : bell(y0, 0.028f), y1 > 0 ? 1.0f : bell(y1, 0.028f)) * step01(0.2f, 0.5f, p.z);                 // 前头断面上，接头是一道缩进去的软层
	d = std::fmax(d, std::fmax(y1 - 0.055f, -y0));                                                                     // 顶上多出五公分，插进上头那截里藏着：两截的边都磨圆了一点，正对着放会露出一条亮线
	d = std::fmax(d, ENDS(p));
	return std::fmax(d, -BACK - 0.86f - p.z);
}
#endif
#ifndef OWN_FALLS                                                                  // 有掉下来的石块就写 OWN_FALLS，自己写 turned()
static v3 turned(v3 p, v3& n) { return facing(p, n); }
#endif
// 每层台子往上两米，人够得着、踩得着，上上下下多少年，印子蹭平了
static inline float rubbed(float s, float y) { const float at = s + OFF * 3.0f; return step01(2.30f, 1.60f, y + 0.34f * gn(V(at * 0.8f, 0.4f, 1.1f), 373) + 0.12f * gn(V(at * 2.9f, y * 1.3f, 0.3f), 374)); }
// 这儿是不是井里凿出来的那面（0 到 1）：前头的断面、崩掉的地方都不算
static float hewn_at(v3 p, spot* where = nullptr) {
	const spot q = inner(p); if (where) *where = q;
	if (std::fabs(q.d) > 0.30f) return 0.0f;
	return step01(-0.012f, -0.050f, section(p, nullptr)) * step01(0.24f, 0.14f, std::fabs(q.d)) * (1.0f - own(p.y) * bare_at(q.s, q.y)) * step01(0.010f, 0.045f, GROWN(p));
}
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.90f, 0.62f, 2.0f + 3.0f * OFF, 1.9f + 2.0f * OFF, 5.4f); return c; }          // 跟洞口、洞壁、崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.30f, 1.05f, -5.0f + 2.0f * OFF, 0.7f, 2.1f, 1.0f, 0.55f); return c; }
static float grit(v3 p) { return mix(1.0f, 0.24f, hewn_at(p)) * mix(GROWN_GRIT, 1.0f, step01(0.010f, 0.045f, GROWN(p))); }                      // 凿过的面是平的，天生的起伏只剩一点
extern "C" void prepare() {
	const float c = DRY ? 0.030f : QUICK ? 0.024f : 0.0165f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.002f * gn(p * 11.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	knock(G, QUICK ? 420 : 800, 0.028f, 0.12f, 5, [](v3 p, v3 n) { return own(p.y) * step01(0.2f, 0.5f, p.z); });                    // 前头断面的棱
	knock(G, QUICK ? 420 : 1000, 0.014f, 0.060f, 7, [](v3 p, v3 n) { return 0.8f * own(p.y); }, true);                                  // 檐和棱上的小崩口
	redistance(G, 6);
	field big = G;
	const float f = QUICK ? 0.0165f : 0.0110f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	keep_big(G, 0.002f, 1500);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
#ifndef FRESH
#define FRESH(p) 0.0f
#endif
static float fresh(v3 p) { return FRESH(p); }
#ifndef CRACKS
#define CRACKS {norm(V(0.90f, 0.25f, 0.3f)), -1.55f + 0.7f * OFF, 0.06f, 0.8f, 141}
#endif
static const crack CRACK[] = {CRACKS};
static const seam SEAM[] = {{2.90f + 0.4f * OFF, 0.024f, 0.022f, 171}};
static const float LOW = 0.001f;
#ifndef INKS
#define INKS {1, -9.0f, 0.0f, 3.2f, 0.9f, 1}
#endif
static const inkline INK[] = {INKS};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
#ifndef SEEP
#define SEEP(s, y) 0.0f
#endif
// 井壁终年返潮：一片一片往下洇；檐底下积着水珠，最湿
static float seep(v3 p, v3 n, float flow) {
	const spot q = inner(p);
	const float hang = gn(V(q.s * 5.0f, p.y * 0.7f, 1.3f), 222) + 0.5f * gn(V(q.s * 15.0f, p.y * 1.7f, 1.3f), 227), wide = step01(-0.10f, 0.35f, gn(V(q.s * 0.8f + OFF, p.y * 0.35f, 0.4f), 229));
	return sat(0.22f + 0.45f * wide + 0.30f * hang + SEEP(q.s, p.y) + 0.35f * sat(flow - 0.5f));
}
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.25f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
// 凿子印不进网格：一道一两公分深，烘进法线图里
static inline float cut_at(v3 p, float* patch) {
	spot q; const float w = hewn_at(p, &q); *patch = 0.5f;
	if (w < 0.01f) return 0.0f;
	float t, h; const int i = lift_of(q.s, q.y, &t, &h);
	const float worn = step01(0.46f, 0.16f, gn(V(q.s * 0.7f + OFF, q.y * 0.45f, 2.3f), 371));                       // 水常年淌过的地方磨浅了
	const float few = 0.10f + 0.55f * step01(0.12f, 0.34f, gn(V((q.s + OFF * 3.0f) * 1.6f, q.y * 1.1f, 3.3f), 375));          // 磨过的地方只剩浅浅几道
	return w * mix(0.60f, 1.0f, worn) * mix(1.0f, few, rubbed(q.s, q.y)) * picks(q.s, q.y, t, h, i, patch);
}
#ifndef OVER_SKIN                                                                  // 墙上另外长了东西（流石）的，自己管自己那层皮
#define OVER_SKIN(p, old) old
#define OVER_PAINT(c, p, n, ao, edge)
#endif
static float skin(v3 p) {
	const float d = rock_face(p);
	if (d > 0.05f || d < -0.05f) return d;
	float patch; const float cut = d + cut_at(p, &patch); return OVER_SKIN(p, cut);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	float patch; const spot q = inner(p); const float cut = cut_at(p, &patch), w = hewn_at(p);
	c.alb = c.alb * mix(1.0f, (1.0f - 0.28f * sat(cut / 0.0085f)) * mix(0.80f, 0.97f, patch) * mix(1.0f, 0.86f, rubbed(q.s, q.y)), w);                 // 印子底下积着黑，棱上磨得发白；一片跟一片深浅差一点
	OVER_PAINT(c, p, n, ao, edge);
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
