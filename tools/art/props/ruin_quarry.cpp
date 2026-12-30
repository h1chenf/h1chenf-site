// 没凿下来的磨盘：一整块又矮又宽、从地里斜着冒出来的石头，石匠在石面上凿圆沟，把磨盘一扇一扇掏下来。
// 左边正面掏走过两扇，前后掏通了，石头顶上就缺了半个圆（黑影子里靠它认）；右边那扇的沟凿到三分之二，一道裂缝斜着从它身上穿过去，一直裂到石头边上，就不要了。
// 右边这一面从立着往后仰四十度，朝着右前方，不是立着的一块板。脚下一摊凿下来的石屑，右头躺着一扇抬到半路摔成两半的。
#include "core.hpp"
static const box BOX = {{-2.00f, -0.14f, -1.12f}, {2.16f, 1.66f, 1.24f}};
#ifndef CELL
#define CELL 0.0058f
#endif
#include "erode.hpp"
#define MARKS
#define NICKS 40
#ifndef WASH
#define WASH 0.09f                      // 新凿的石头，雨只磨掉一点点；多了像化了的
#endif
#define NICK_AT(s, q) ((s).seed == ROCK ? 0.35f : 1.0f)
enum { ROCK = 9801, BLANK = 9802 };
#define prepare rained_on               // 淋雨那套照走，走完把凿过的地方的棱补利，见 prepare()
#include "rubble.hpp"
#undef prepare

static const v3 MID = {0.0f, 0.50f, -0.10f};                                                          // 大石头的正中
static const v3 UP = {0.5417f, 0.6428f, 0.5417f}, EAST = {0.7071f, 0.0f, -0.7071f}, NEARER = {0.4545f, -0.7660f, 0.4545f};      // 右边石面朝哪边；石面上平着往右走、顺着坡往下走。写成死数：摆石头那会儿，要算的数还没算出来
static const v3 ON = {0.72f, 0.08f, 0.2288f};                                                              // 右边那扇的圆心（离正中），石面过这一点
struct ring { v3 at, up, east, near; float R, wide, deep; int kind; };                                   // 圆心（离正中）、朝哪边；多大；沟多宽多深；0 掏走了的窝，1 掏到一半的
static const ring RING[] = {
	{{-0.72f, 0.60f, 0.3305f}, {-0.2005f, 0.3008f, 0.9323f}, {0.9777f, 0.0f, 0.2103f}, {-0.0633f, -0.9537f, 0.2941f}, 0.40f, 0.0f, 0.80f, 0},      // 左边正面掏走的：圆心就在石头顶上，前后通的，从前头看就是顶上缺半个圆
	{{0.72f, 0.08f, 0.2288f}, {0.5417f, 0.6428f, 0.5417f}, {0.7071f, 0.0f, -0.7071f}, {0.4545f, -0.7660f, 0.4545f}, 0.46f, 0.140f, 0.230f, 1},
};
static float begun(float a) {                                                                            // 沟凿到哪儿了：左上那三分之一还没动，两头一级一级浅上来
	const float off = std::fabs(std::remainder(a - 4.2935f, 6.2831853f)) * 57.29578f;                       // 离左上正当中（246 度）差多少度
	return step01(52.0f, 84.0f, off);
}
static float beds(v3 q, v3 u) { return dot(q - ON, UP) + 0.016f * gn(u * 1.9f, 631) + 0.005f * gn(u * 7.0f, 632); }       // 离石面多深（往里是负的），石层就顺着它
static float picks(v3 at, int k) { const float x = (at.x * 0.80f + at.y * 0.60f) / 0.034f + 0.6f * gn(at * 5.0f, k), f = x - std::floor(x); return 0.0050f * (1.0f - std::fabs(2.0f * f - 1.0f)) * step01(-0.5f, 0.2f, gn(at * 9.0f, k + 1)); }      // 尖镐斜着凿下来的一道道

// 这一点算不算凿过的地方（1 是，0 不是）：盘面、沟、窝
static float dressed(v3 q) {
	float k = 0.0f;
	for (const ring& r : RING) if (r.kind < 2) {
		const v3 v = q - r.at; const float h = dot(v, r.up), a = std::hypot(dot(v, r.east), dot(v, r.near)), far = r.R + (r.kind ? r.wide : 0.0f) + 0.015f;
		const float on = r.kind ? std::fmax(step01(r.R - 0.02f, r.R - 0.05f, a), begun(std::atan2(dot(v, r.near), dot(v, r.east)))) : 1.0f;
		k = std::fmax(k, on * step01(far + 0.03f, far, a) * step01(-r.deep - 0.05f, -r.deep - 0.01f, h));
	}
	return k;
}

// 山石自己断开的样子：顺着石层一层一层，每层又横着断成一块一块，高低差几厘米，棱是利的。只有顺着石层的长线就像老树皮，横着的断口不能少
static float blocks(float t, float x, float z, v3 size, float edge, int seed) {
	auto part = [&](float v, int& i) { i = (int)std::floor(v); return step01(1.0f - edge, 1.0f, v - i); };
	const float layer_ = t / size.x; int i; const float w = part(layer_ + 0.36f * std::sin(layer_ * 2.1f + seed), i); float o = 0.0f;      // 有厚有薄
	for (int a = 0; a < 2; a++) {
		const int n = i + a; const float wide = 0.7f + 0.7f * rnd1(n, seed + 1); int j, k;
		const float e = edge * 0.5f, x0 = x / (size.y * wide) + 9.0f * rnd1(n, seed + 2), xx = x0 + 0.36f * std::sin(x0 * 2.3f + n), jx = step01(1.0f - e, 1.0f, xx - std::floor(xx)); j = (int)std::floor(xx);
		const float z0 = z / (size.z * wide) + 9.0f * rnd1(n, seed + 3), zz = z0 + 0.36f * std::sin(z0 * 2.3f + n), kz = step01(1.0f - e, 1.0f, zz - std::floor(zz)); k = (int)std::floor(zz);
		auto h = [&](int J, int K) { return rnd1(J * 7 + n * 131, K * 13 + seed); };
		const float g = mix(mix(h(j, k), h(j + 1, k), jx), mix(h(j, k + 1), h(j + 1, k + 1), jx), kz);
		o += g * (a ? w : 1.0f - w);
	}
	return o;
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed == BLANK) {                                                                                 // 摔成两半的那扇：边是凿圆的，不是车出来的
		const float k = std::hypot(q.x, q.z);
		return std::fmax(d, k - s.r.x + 0.012f + 0.016f * gn(V(q.x / k * 1.6f, 0.5f, q.z / k * 1.6f), 577) + 0.007f * chips(u, 0.055f, 578) + picks(V(std::atan2(q.z, q.x) * k, q.y, 0.3f), 579));
	}
	if (s.seed != ROCK) return d;
	const float t = beds(q, u), away = step01(-0.05f, -0.12f, t);
	// 四边：断面大，顺着石层一级一级的，软的几层掏进去
	const float bx = dot(q - ON, EAST), bz = dot(q - ON, NEARER), bend = 0.05f * gn(u * 2.3f, 635), some = step01(0.00f, 0.25f, gn(u * 2.7f, 645));
	const float calm = mix(0.15f, 1.0f, step01(0.02f, 0.20f, 0.733f - dot(q, V(-0.2200f, 0.9700f, 0.1000f)))) * mix(0.25f, 1.0f, step01(0.03f, 0.16f, std::fabs(std::hypot(dot(q - RING[0].at, RING[0].east), dot(q - RING[0].at, RING[0].near)) - 0.38f)));      // 顶沿和窝口边上薄，再往里啃就剩几根刺
	d += away * (0.022f * facets(u, 0.42f, 633) + calm * (0.105f * std::fmax(blocks(t + bend, bx + bend, bz, V(0.175f, 0.50f, 0.42f), 0.08f, 636) - 0.30f, 0.0f) + some * 0.020f * blocks(t + bend, bx, bz + bend, V(0.060f, 0.19f, 0.21f), 0.12f, 637)));
	d += (1.0f - away) * 0.010f * facets(u, 0.30f, 638);                                                  // 石面：顺着层起开的，平，有几片薄的揭掉了
	const float peel = step01(0.02f, 0.10f, gn(V(u.x * 1.3f, u.y * 1.3f, u.z * 1.3f), 639) + 0.10f * gn(u * 6.0f, 640));
	d = std::fmax(d, t + 0.030f * peel);
	for (const ring& k : RING) {
		const v3 v = q - k.at; const float h = dot(v, k.up), x = dot(v, k.east), z = dot(v, k.near), r = std::hypot(x, z), a = std::atan2(z, x), key = k.kind * 1.7f;
		const float R = k.R + 0.010f * gn(V(std::cos(a) * 1.7f, std::sin(a) * 1.7f, key), 641) + 0.004f * gn(V(std::cos(a) * 7.0f, std::sin(a) * 7.0f, key), 642), mark = picks(V(a * k.R, h, key), 643);
		if (k.kind == 0) {                                                                             // 窝：壁往里收一点，底不平，当中留着没凿净的一道棱
			const float floor_ = -k.deep + 0.020f * facets(V(x, z, 0.7f), 0.20f, 644), second = step01(-0.325f, -0.345f, h), lip = 0.014f * step01(0.030f, 0.004f, std::fabs(h + 0.335f));      // 头一扇有一拃半厚，后头又掏了一扇：接着的地方留着一道没凿净的棱，后一扇小一指
			d = smax(d, -std::fmax(r - R + 0.05f * (-h) + 0.014f * second + lip + mark, floor_ - h), 0.006f);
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
	// 坏了事的那道裂缝：从左下斜着上去，穿过圆圈，一直裂到右边石头沿上；底下那半沉下去一指
	const float x = dot(q - ON, EAST), z = dot(q - ON, NEARER), along = x * 0.882f - z * 0.471f, line = x * 0.471f + z * 0.882f - 0.09f + 0.050f * facets(V(along * 1.0f, 0.4f, 0.3f), 0.17f, 650) + 0.012f * gn(V(x, z, t) * 14.0f, 651);
	d = std::fmax(d, t + 0.016f * step01(0.0f, 0.004f, line) * step01(0.9f, 0.5f, line));
	d = smax(d, -std::fmax(std::fabs(line) - 0.0100f - 0.012f * step01(0.35f, 0.85f, std::fabs(along)), -0.62f - t), 0.003f);
	return d;
}
static void lay() {
	{	// 大石头：只要这十个面，不要 crag 自己添的那些，不然两头让它削没了。右边凿磨盘的面、左边正面、顶上往左低一点往右低一点、背后、两头、脚前、底
		ash& s = crag(MID, V(1.90f, 1.00f, 0.98f), {{UP, 0.5656f}, {V(-0.2005f, 0.3008f, 0.9323f), 0.633f}, {V(-0.2200f, 0.9700f, 0.1000f), 0.733f}, {V(0.1400f, 0.9850f, -0.0500f), 0.6515f}, {V(-0.2500f, 0.2000f, -0.9500f), 0.536f},
			{V(-0.970f, 0.240f, 0), 1.300f}, {V(-0.620f, 0.160f, 0.770f), 1.070f}, {V(0.985f, 0.170f, 0.050f), 1.310f}, {V(0.10f, 0.10f, 0.99f), 0.870f}, {V(0, -1, 0), 0.66f}}, ROCK);
		s.wear = 0.012f; HULLS[s.hull].resize(10); }
	// 抬到半路摔成两半的那扇：一半平躺着陷在泥里，一半翘起来搭在它身上，断口朝右上
	const v3 n = norm(V(0.88f, 0.05f, 0.47f));
	{ ash& s = put(V(1.50f, 0.075f, 0.62f), V(0.43f, 0.095f, 0.43f), BLANK, 0, 4.0f, -5.0f); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.0f; s.wear = 0.018f; s.tone = 0.80f; s.old = 0.7f; snap(s, n, -0.015f, 1.0f); }
	{ ash& s = put(V(1.68f, 0.195f, 0.60f), V(0.43f, 0.095f, 0.43f), BLANK, 14.0f, 9.0f, -27.0f); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.0f; s.wear = 0.018f; s.tone = 0.86f; s.old = 0.6f; snap(s, -n, -0.015f, -1.0f); }
	// 石屑：凿下来的都是扁的、一头薄
	auto drop = [](int many, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < many; i++) { const float r = big * (0.38f + 0.80f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.16f + 0.05f * (i % 7) + 0.10f * rnd1(i, seed + 7), mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.3f + 0.6f * rnd1(i, seed + 3)), r * (0.32f + 0.20f * rnd1(i, seed + 4)), r), seed + 20 + i, 360.0f * rnd1(i, seed + 5), 30.0f * (rnd1(i, seed + 6) - 0.5f)); } };
	drop(20, 0.20f, 1.20f, 0.88f, 1.10f, 0.115f, 9820);
	drop(12, -1.00f, 0.15f, 0.82f, 1.06f, 0.090f, 9860);
	drop(8, 1.50f, 1.95f, -0.15f, 0.20f, 0.120f, 9900);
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
		return t.i >= 0 && (STONES[t.i].seed == BLANK || (STONES[t.i].seed == ROCK && dressed(t.q) > 0.5f)) ? std::fmin(d, k) : d;
	}, 1.6f);
	redistance(G, 2);
	humble(G);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.38f, 0.46f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.35f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define OWN_RELIEF
#define OWN_PAINT
#include "masonry_skin.hpp"
// 尖镐一下一下啃出来的印子：斜着一排一排，进得深出得浅。返回这儿啃得多深（0 到 1）
static float pecked(v3 q) {
	const v3 v = q - ON; const float x = dot(v, EAST) * 0.80f + dot(v, NEARER) * 0.60f + 0.35f * dot(v, UP), y = dot(v, NEARER) * 0.80f - dot(v, EAST) * 0.60f, w = x / 0.027f + 0.8f * gn(q * 4.0f, 661), row = std::floor(w), f = w - row;
	const float beat = y / (0.055f + 0.030f * rnd1((int)row, 664)) + 7.0f * rnd1((int)row, 665), h = beat - std::floor(beat);
	const float hit = step01(-0.45f, -0.10f, gn(q * 5.5f, 662)) * (0.40f + 0.60f * rnd1((int)std::floor(beat), (int)row * 13 + 666)) * step01(1.0f, 0.55f, h) * step01(0.0f, 0.10f, h);
	return hit * std::pow(std::fmax(1.0f - std::fabs(f - 0.45f) * 2.2f, 0.0f), 1.25f);
}
// 石头自己断开的那几面：顺着石层的坎、敲出来的茬口、几道细缝；凿过的地方（盘面、沟、窝）不动，留着镐印
static float own_relief(const touch& t, v3 p, v3 n, float d, float r) {
	const ash& s = STONES[t.i];
	if (s.seed != ROCK) return r;
	const v3 q = t.q, u = tint(s, q); const float lay = beds(q, u);
	const float cut = dressed(q);
	const float flat = step01(-0.09f, -0.02f, lay), k = (1.0f - cut) * (1.0f - 0.55f * flat), fresh = step01(-0.35f, 0.15f, gn(u * 2.1f, 614));
	if (cut > 0.0f) {                                                                                    // 凿过的：一排一排斜着的镐印，不长裂纹
		r += cut * (0.0042f * pecked(q) + 0.0010f * facets(q, 0.022f, 663));
	}
	if (k < 0.01f) return r;
	const float bx = dot(q - ON, EAST), bz = dot(q - ON, NEARER), bend = 0.05f * gn(u * 2.3f, 635) + 0.004f * gn(p * 21.0f, 611);
	const float patch = step01(0.10f, 0.30f, gn(u * 3.1f, 619));
	r += k * (patch * 0.0085f * (blocks(lay + bend, bx, bz, V(0.046f, 0.150f, 0.130f), 0.06f, 615) - 0.5f) + 0.0075f * facets(u, 0.110f, 616) + fresh * (0.0040f * facets(u + V(0.3f, 0.1f, 0.7f), 0.045f, 617) + 0.0012f * facets(u, 0.018f, 618)));
	for (int i = 0; i < 4; i++) {                                                                        // 石层之间的细缝，断一截续一截
		const float at = -0.14f - 0.235f * i - 0.05f * rnd1(i, 622), x = std::fabs(lay - at - 0.004f * gn(u * 9.0f, 620 + i)), on = step01(0.02f, 0.26f, gn(V(u.x * 2.4f, i * 3.7f, u.z * 2.4f), 621));
		r += k * on * 0.0130f * step01(0.0070f, 0.0012f, x);
	}
	return r;
}
// 凿过的地方是新茬：镐印啃下去的那一道发白，边上落了灰、淋了雨，不匀；裂缝里头是黑的
static void own_paint(const touch& t, v3 p, v3, float cave, float, Paint& c) {
	if (STONES[t.i].seed == BLANK && STONES[t.i].tone > 0.83f) { c.alb = c.alb * 0.48f; c.rough = mix(c.rough, std::fmax(c.rough, 0.92f), 0.90f); c.damp *= 0.24f; }      // 翘起来的那半扇：湿断口正接着光，比圆圈还抢眼
	if (STONES[t.i].seed != ROCK) return;
	const v3 q = t.q; const float cut = dressed(q);
	{ const ring& k = RING[0]; const v3 v = q - k.at; const float hole = step01(0.50f, 0.44f, std::hypot(dot(v, k.east), dot(v, k.near))) * step01(0.72f, 0.80f, p.y);      // 掏走的那半个圆里头的壁
		c.alb = c.alb * (1.0f - 0.36f * hole); c.rough = mix(c.rough, std::fmax(c.rough, 0.92f), 0.65f * hole); c.damp *= 1.0f - 0.55f * hole; }
	if (cut > 0.01f) { const float w = cut * (0.62f * pecked(q) + 0.10f * gn(q * 2.6f, 671) + 0.06f); c.alb = c.alb * (1.0f + w * (1.0f - 0.6f * cave)); c.rough = mix(c.rough, 0.92f, 0.5f * cut); }
	{ const ring& k = RING[1]; const v3 v = q - k.at; const float r = std::hypot(dot(v, k.east), dot(v, k.near)), in = -dot(v, k.up);                      // 沟里积着泥水，黑：平时镜头里这个圈全靠它跟亮的石面分开
		c.alb = c.alb * mix(1.0f, 0.50f, step01(0.020f, 0.080f, in) * step01(k.R - 0.05f, k.R - 0.015f, r) * step01(k.R + k.wide + 0.05f, k.R + k.wide + 0.015f, r)); }
	{	// 圆圈外头的石面压到四格上下，盘面留亮一点，也弄干一点，不让水光抢（跟 ruin_retone.py 里的 quarry() 是同一个公式）
		const v3 v = q - ON; const float lay = dot(v, UP), r = std::hypot(dot(v, EAST), dot(v, NEARER)), face = step01(-0.110f, -0.060f, lay) * step01(0.060f, 0.030f, lay), out = step01(0.462f, 0.485f, r);
		c.alb = c.alb * (1.0f - face * (0.24f * out - 0.04f * (1.0f - out))); c.rough = mix(c.rough, std::fmax(c.rough, 0.92f), face * (0.75f + 0.20f * out)); c.damp *= 1.0f - 0.85f * face * (0.75f + 0.20f * out); }
	const float x = dot(q - ON, EAST), z = dot(q - ON, NEARER), h = beds(q, tint(STONES[t.i], q)), along = x * 0.882f - z * 0.471f, line = x * 0.471f + z * 0.882f - 0.09f + 0.050f * facets(V(along * 1.0f, 0.4f, 0.3f), 0.17f, 650);
	c.alb = c.alb * mix(1.0f, 0.62f, step01(0.045f, 0.010f, std::fabs(line)) * step01(-0.12f, -0.03f, h) * step01(-0.2f, 0.3f, gn(q * 13.0f, 672) + 0.2f));      // 裂缝两边渗了水
}
