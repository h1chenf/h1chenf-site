// 没凿下来的磨盘：一整块又矮又宽、从地里斜着冒出来的石头，石匠在石面上凿圆沟，把磨盘一扇一扇掏下来。
// 左上头那个圆窝已经掏走一扇了，石头顶上因此缺了一个圆口（黑影子里就靠它认）；右边那扇的沟凿到三分之二，一道裂缝正好从它身上穿过去，一直裂到石头两边，就不要了。
// 石面朝右上，稍微朝着镜头，往后仰着三十七度，不是立着的一块板。脚下一摊凿下来的石屑，右头躺着一扇抬到半路摔成两半的。
#include "core.hpp"
static const box BOX = {{-2.00f, -0.14f, -1.12f}, {2.16f, 1.66f, 1.24f}};
#ifndef CELL
#define CELL 0.0058f
#endif
#include "erode.hpp"
#define MARKS
#define NICKS 40
#define WASH 0.09f                      // 新凿的石头，雨只磨掉一点点；多了像化了的
#define NICK_AT(s, q) ((s).seed == ROCK ? 0.35f : 1.0f)
enum { ROCK = 9801, BLANK = 9802 };
#define prepare rained_on               // 淋雨那套照走，走完把凿过的地方的棱补利，见 prepare()
#include "rubble.hpp"
#undef prepare

static const v3 MID = {0.0f, 0.50f, -0.10f};                                                          // 大石头的正中
static const v3 UP = {0.4000f, 0.8000f, 0.4470f}, EAST = {0.8944f, -0.4472f, 0.0f}, NEARER = {-0.2000f, -0.4000f, 0.8944f};      // 石面朝哪边；石面上往右下走、往镜头走。写成死数：摆石头那会儿，要算的数还没算出来
static const v3 ON = {0.42f, 0.12f, 0.12f};                                                              // 右边那扇的圆心（离正中），石面过这一点
struct ring { float e, n, R, wide, deep; int kind; };                                                  // 圆心在石面上哪儿；多大；沟多宽多深；0 掏走了的窝，1 掏到一半的
static const ring RING[] = {{-1.22f, -0.42f, 0.50f, 0.0f, 0.36f, 0}, {0.0f, 0.0f, 0.54f, 0.125f, 0.215f, 1}};
static float begun(float a) {                                                                            // 沟凿到哪儿了：绕着圈走（0 右下，90 朝镜头，180 左上），左上那三分之一还没动；两头一级一级浅上来
	float b = a * 57.29578f; if (b < -90.0f) b += 360.0f;                                              // -90 到 270
	return step01(-104.0f + 360.0f * (b > 200.0f), -72.0f + 360.0f * (b > 200.0f), b) * (b > 200.0f ? 1.0f : step01(152.0f, 120.0f, b));
}
static float beds(v3 q, v3 u) { return dot(q - ON, UP) + 0.016f * gn(u * 1.9f, 631) + 0.005f * gn(u * 7.0f, 632); }       // 离石面多深（往里是负的），石层就顺着它
static float picks(v3 at, int k) { const float x = (at.x * 0.80f + at.y * 0.60f) / 0.034f + 0.6f * gn(at * 5.0f, k), f = x - std::floor(x); return 0.0050f * (1.0f - std::fabs(2.0f * f - 1.0f)) * step01(-0.5f, 0.2f, gn(at * 9.0f, k + 1)); }      // 尖镐斜着凿下来的一道道

// 这一点算不算凿过的地方（1 是，0 不是）：盘面、沟、窝
static float dressed(v3 q) {
	float k = 0.0f;
	for (const ring& r : RING) if (r.kind < 2) {
		const v3 v = q - (ON + EAST * r.e + NEARER * r.n); const float h = dot(v, UP), a = std::hypot(dot(v, EAST), dot(v, NEARER)), far = r.R + (r.kind ? r.wide : 0.0f) + 0.015f;
		const float on = r.kind ? std::fmax(step01(r.R - 0.02f, r.R - 0.05f, a), begun(std::atan2(dot(v, NEARER), dot(v, EAST)))) : 1.0f;
		k = std::fmax(k, on * step01(far + 0.03f, far, a) * step01(-r.deep - 0.05f, -r.deep - 0.01f, h));
	}
	return k;
}

static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed == BLANK) {                                                                                 // 摔成两半的那扇：边是凿圆的，不是车出来的
		const float k = std::hypot(q.x, q.z);
		return std::fmax(d, k - s.r.x + 0.012f + 0.016f * gn(V(q.x / k * 1.6f, 0.5f, q.z / k * 1.6f), 577) + 0.007f * chips(u, 0.055f, 578) + picks(V(std::atan2(q.z, q.x) * k, q.y, 0.3f), 579));
	}
	if (s.seed != ROCK) return d;
	const float t = beds(q, u), away = step01(-0.05f, -0.12f, t);
	// 四边：断面大，顺着石层一级一级的，软的几层掏进去
	auto lick = [&](float at, float thick, float deep, int k) { const float y = (t - at) / thick; return deep * step01(-0.25f, 0.30f, gn(V(u.x * 1.5f, 0.5f, u.z * 1.5f), k)) * (y > 0.0f ? step01(0.18f, 0.0f, y) : step01(-1.0f, -0.10f, y)); };
	d += away * (0.050f * facets(u, 0.42f, 633) + 0.018f * facets(u, 0.17f, 634) + lick(-0.24f, 0.10f, 0.080f, 635) + lick(-0.47f, 0.13f, 0.095f, 636) + lick(-0.72f, 0.09f, 0.060f, 637));
	d += (1.0f - away) * 0.010f * facets(u, 0.30f, 638);                                                  // 石面：顺着层起开的，平，有几片薄的揭掉了
	const float peel = step01(0.02f, 0.10f, gn(V(u.x * 1.3f, u.y * 1.3f, u.z * 1.3f), 639) + 0.10f * gn(u * 6.0f, 640));
	d = std::fmax(d, t + 0.030f * peel);
	for (const ring& k : RING) {
		const v3 c = ON + EAST * k.e + NEARER * k.n, v = q - c; const float h = dot(v, UP), x = dot(v, EAST), z = dot(v, NEARER), r = std::hypot(x, z), a = std::atan2(z, x);
		const float R = k.R + 0.010f * gn(V(std::cos(a) * 1.7f, std::sin(a) * 1.7f, k.e), 641) + 0.004f * gn(V(std::cos(a) * 7.0f, std::sin(a) * 7.0f, k.e), 642), mark = picks(V(a * k.R, h, k.e), 643);
		if (k.kind == 0) {                                                                             // 窝：壁往里收一点，底不平，当中留着没凿净的一道棱
			const float floor_ = -k.deep + 0.020f * facets(V(x, z, 0.7f), 0.20f, 644) + 0.010f * chips(V(x, z, 0.1f), 0.07f, 645) + 0.022f * step01(0.10f, 0.0f, std::fabs(x * 0.6f + z * 0.8f - 0.06f));
			d = smax(d, -std::fmax(r - R + 0.10f * (-h) + mark, floor_ - h), 0.008f);
		} else if (k.kind == 1) {
			const float go = begun(a), in = R, out = R + k.wide + 0.012f * gn(V(std::cos(a) * 2.3f, std::sin(a) * 2.3f, 3.0f), 646), deep = k.deep * (0.78f + 0.30f * step01(-0.6f, 0.7f, std::cos(a - 1.0f))) * std::pow(go, 0.7f);      // 朝镜头那边掏得深
			const float moat = std::fmax(std::fmax(in + 0.05f * (h + deep) - r + mark, r - out - 0.12f * (h + deep) + mark), -deep + 0.014f * chips(V(x, z, 0.4f), 0.06f, 647) - h);
			if (go > 0.02f) d = smax(d, -moat, 0.005f);
			if (r < in) d = std::fmax(d, h + 0.016f * std::fmax(go, step01(in - 0.02f, in - 0.09f, r)) + 0.0025f * chips(V(x, z, 0.9f), 0.060f, 648));      // 盘面先凿平过一遍，比四周低一指
			d = std::fmax(d, h + 0.012f * step01(0.013f, 0.004f, std::fabs(r - R - 0.02f)) * step01(-0.30f, 0.05f, gn(V(std::cos(a) * 9.0f, std::sin(a) * 9.0f, 1.0f), 649)) - 0.004f);      // 没动的那三分之一：只啄了一圈印子
			for (int i = 0; i < 6; i++) {                                                                // 沟底往盘子底下掏的楔眼，一排，等着打木楔
				const float b = 0.35f + 0.30f * i, off = std::fabs(a - b) * in;
				d = smax(d, -std::fmax(std::fmax(off - 0.026f, std::fabs(h + deep - 0.030f) - 0.020f), std::fmax(in - 0.095f - r, r - in - 0.03f)), 0.005f);
			}
			d = smax(d, -std::fmax(std::fmax(std::fabs(x) - 0.036f, std::fabs(z) - 0.036f) + 0.10f * (-h), -0.052f - h), 0.004f);      // 当中的方眼，刚起了个头
		}
	}
	// 坏了事的那道裂缝：从前沿斜着上去，穿过右边那扇，一直裂到石头后沿；右边那半沉下去一指
	const float x = dot(q - ON, EAST), z = dot(q - ON, NEARER), line = x * 0.90f + z * 0.43f - 0.09f + 0.050f * facets(V(z * 1.0f, x * 0.4f, 0.3f), 0.17f, 650) + 0.012f * gn(V(x, z, t) * 14.0f, 651);
	d = std::fmax(d, t + 0.016f * step01(0.0f, 0.004f, line) * step01(0.9f, 0.5f, line));
	d = smax(d, -std::fmax(std::fabs(line) - 0.0100f - 0.012f * step01(0.35f, 0.85f, std::fabs(z)), -0.62f - t), 0.003f);
	return d;
}
static void lay() {
	crag(MID, V(1.86f, 1.02f, 0.96f), {{UP, dot(ON, UP)}, {V(0.05f, 1, 0.12f), 0.93f}, {V(-0.94f, 0.34f, 0.10f), 1.62f}, {V(-0.55f, 0.12f, 0.82f), 1.13f}, {V(-0.42f, 0.66f, 0.62f), 0.485f}, {V(0.02f, 0.22f, 1), 0.775f}, {V(0.55f, 0.05f, 0.83f), 0.84f}, {V(1, 0.30f, 0.10f), 1.355f}, {V(0, 0.10f, -1), 0.667f}, {V(0, -1, 0), 0.66f}}, ROCK).wear = 0.012f;
	// 抬到半路摔成两半的那扇：一半平躺着陷在泥里，一半翘起来搭在它身上，断口朝右上
	const v3 n = norm(V(0.88f, 0.05f, 0.47f));
	{ ash& s = put(V(1.24f, 0.075f, 0.62f), V(0.43f, 0.095f, 0.43f), BLANK, 0, 4.0f, -5.0f); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.0f; s.wear = 0.018f; s.tone = 0.80f; s.old = 0.7f; snap(s, n, -0.015f, 1.0f); }
	{ ash& s = put(V(1.42f, 0.195f, 0.60f), V(0.43f, 0.095f, 0.43f), BLANK, 14.0f, 9.0f, -27.0f); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.0f; s.wear = 0.018f; s.tone = 0.86f; s.old = 0.6f; snap(s, -n, -0.015f, -1.0f); }
	// 石屑：凿下来的都是扁的、一头薄
	auto drop = [](int many, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < many; i++) { const float r = big * (0.38f + 0.80f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.16f + 0.05f * (i % 7) + 0.10f * rnd1(i, seed + 7), mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.3f + 0.6f * rnd1(i, seed + 3)), r * (0.32f + 0.20f * rnd1(i, seed + 4)), r), seed + 20 + i, 360.0f * rnd1(i, seed + 5), 30.0f * (rnd1(i, seed + 6) - 0.5f)); } };
	drop(20, 0.10f, 1.05f, 0.72f, 1.02f, 0.115f, 9820);
	drop(12, -0.95f, 0.10f, 0.80f, 1.02f, 0.090f, 9860);
	drop(8, 1.35f, 1.85f, -0.05f, 0.40f, 0.120f, 9900);
#ifndef UNSETTLED
	#include "settled/ruin_quarry.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.5f) return 9.0f;
	static const float M[][5] = {{-0.30f, 0.10f, 1.55f, 0.92f, 0.090f}, {0.70f, 0.45f, 0.75f, 0.55f, 0.085f}, {1.45f, 0.42f, 0.55f, 0.55f, 0.045f}};
	return mound(p, M);
}
// 凿过的地方雨没淋几年，棱还是利的：淋完了照原来凿好的样子补回来
extern "C" void prepare() {
	rained_on();
	if (std::getenv("TAPER_FORM")) return;
	const field wet = G;
	fill(G, BOX.lo, BOX.hi, CELL, [&](v3 p) {
		const float d = wet.at(p);
		if (std::fabs(d) > 0.05f) return d;
		touch t; const float k = pile_d(p, &t);
		return t.i >= 0 && STONES[t.i].seed == ROCK && dressed(t.q) > 0.5f ? std::fmin(d, k) : d;
	}, 1.6f);
	redistance(G, 2);
	humble(G);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.38f, 0.46f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.35f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define OWN_RELIEF
#include "masonry_skin.hpp"
// 石头自己断开的那几面：顺着石层的坎、敲出来的茬口、几道细缝；凿过的地方（盘面、沟、窝）不动，留着镐印
static float own_relief(const touch& t, v3 p, v3 n, float d, float r) {
	const ash& s = STONES[t.i];
	if (s.seed != ROCK) return r;
	const v3 q = t.q, u = tint(s, q); const float lay = beds(q, u);
	const float cut = dressed(q);
	const float flat = step01(-0.09f, -0.02f, lay), k = (1.0f - cut) * (1.0f - 0.55f * flat), fresh = step01(-0.35f, 0.15f, gn(u * 2.1f, 614));
	if (cut > 0.0f) {                                                                                    // 凿过的：一排一排斜着的镐印，不长裂纹
		const v3 v = q - ON; const float x = dot(v, EAST) * 0.80f + dot(v, NEARER) * 0.60f + 0.35f * dot(v, UP), y = dot(v, NEARER) * 0.80f - dot(v, EAST) * 0.60f, w = x / 0.030f + 0.7f * gn(q * 4.0f, 661), f = w - std::floor(w);
		const float hit = step01(-0.35f, 0.25f, gn(V(std::floor(w) * 1.37f, y * 6.0f, 0.5f), 662));
		r += cut * (0.0034f * hit * std::pow(1.0f - std::fabs(2.0f * f - 1.0f), 1.6f) + 0.0010f * facets(q, 0.022f, 663));
	}
	if (k < 0.01f) return r;
	const v3 w = V(q.x, 0, q.z) * 0.55f + UP * (lay * 1.7f) + V(gn(p * 9.0f, 611), gn(p * 9.0f, 612), gn(p * 9.0f, 613)) * 0.012f;
	r += k * (0.0140f * facets(w, 0.150f, 615) + fresh * (0.0060f * facets(w, 0.060f, 616) + 0.0014f * facets(w, 0.023f, 617)));
	for (int i = 0; i < 9; i++) {                                                                        // 石层之间的细缝，断一截续一截
		const float at = -0.085f - 0.118f * i - 0.030f * rnd1(i, 622), x = std::fabs(lay - at - 0.007f * gn(u * 5.0f, 620 + i)), on = step01(-0.12f, 0.22f, gn(V(u.x * 1.7f, i * 3.7f, u.z * 1.7f), 621));
		r += k * on * 0.0130f * step01(0.0070f, 0.0012f, x);
	}
	return r;
}
