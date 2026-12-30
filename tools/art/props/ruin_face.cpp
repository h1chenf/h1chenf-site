// 采石场的石壁：好好一道山石，当中让人方方正正咬掉一大口，口子里还留着一块没起走的大石头，四周的沟都凿开了，只剩底下连着。
// 左边那面切壁朝右、往里靠一点，正好接着光，是这件最亮的一大片：上头一排一排斜着的镐印，一层往左斜、一层往右斜。口子右边搁着一根撬杠，人走了。
// 影子靠三样：从左到右一道斜线一路低下去，当中一个直上直下的方口子，口子里一块矮墩墩的石头，两边透天。右边那截要矮，高了转过来看像一张圈椅；石头的顶留着天然的山皮、往右斜，切平了像供桌。别收成一级一级的台阶；两头要一看就是山石，别看成砌的墙。
#include "core.hpp"
static const box BOX = {{-3.42f, -0.14f, -1.52f}, {2.98f, 3.16f, 1.30f}};
#ifndef CELL
#define CELL 0.0092f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#ifndef WASH
#define WASH 0.10f
#endif
#define NICKS 40
#define CROWN 0.30f
enum { HILL = 9701, SPUR = 9702 };
#define NICK_AT(s, q) ((s).seed == HILL || (s).seed == SPUR ? 0.35f : 1.0f)
#define prepare rained_on               // 淋雨照走，走完把切过的面补利，见 prepare()
#include "rubble.hpp"
#undef prepare

static const v3 MID = {0.0f, 1.00f, -0.30f};                                                        // 山石的正中
static const v3 AA = {0.9511f, 0.0f, 0.3090f}, BB = {-0.3090f, 0.0f, 0.9511f};                      // 石匠下刀的两个方向：朝右（往镜头偏 18 度，才看得见又接得着光）、朝人
static const float FLOOR = 0.26f, LEDGE = 1.40f;                                                    // 口子的底；左边切壁上一层跟下一层分开的那道线
static const float KA = 0.06f, KB = 0.02f, KW = 0.51f, KD = 0.43f, KTOP = 1.30f, KSKIN = 1.400f;    // 口子里留着的那块：正中、半宽、半深、右边棱的高、当中山皮的高
// 切掉的空：口子减去留着的那块。返回离切面多远（正的 = 在空里），face = 挨着哪种面：1 朝右、2 朝人（朝后）、3 朝天、4 朝左
struct gone { float d; int face; float s, y; };
static float blocks(float t, float x, float z, v3 size, float edge, int seed);
static bool k_near(float a, float b) { return std::fabs(a - KA) < KW + 0.2f && std::fabs(b - KB) < KD + 0.2f; }
static gone cuts(v3 q) {
	const float a = dot(q, AA), b = dot(q, BB), y = q.y + MID.y, w = 0.010f * gn(V(a * 1.1f, y * 1.3f, b * 1.1f), 601); gone g = {0, 0, 0, y};
	const float left = a + 0.98f + 0.085f * (y - LEDGE) + 0.050f * step01(LEDGE - 0.004f, LEDGE + 0.004f, y) + w, right = 1.52f + 0.05f * (y - 1.0f) + w - a, up = y - FLOOR - 0.016f * facets(V(a, 0.3f, b), 0.26f, 603) - 0.010f * gn(V(a * 3.0f, 0.0f, b * 3.0f), 604) - 0.05f * step01(0.75f, 1.35f, a);
	const float ka = a - KA, kb = b - KB, kr = ka - KW + 0.05f * (y - 0.7f) + w, kl = -ka - KW + 0.04f * (y - 0.7f) - w, kf = kb - KD + 0.03f * (y - 0.7f) + w, kk = -kb - KD - w, kt = k_near(a, b) ? 0.985f * (y - KSKIN) + 0.174f * ka - 0.090f * (blocks(y + 0.176f * ka + 0.03f * gn(V(a * 2.1f, y, b * 2.1f), 602), a, b, V(0.085f, 0.40f, 0.34f), 0.16f, 606) - 0.5f) - 0.030f * facets(V(a, y * 0.5f, b), 0.24f, 607) - 0.030f * gn(V(a * 1.9f, 0.0f, b * 1.9f), 608) : y - KSKIN;      // 顶上是没动过的山皮，往右斜十度
	const float kc = 0.70f * ka + 0.70f * (y - KTOP) - 0.14f * kb - 0.235f + 0.045f * facets(V(a, y, b), 0.26f, 605), k = std::fmax(std::fmax(std::fmax(std::fmax(kr, kl), std::fmax(kf, kk)), kt), kc);      // kc：右后上角崩掉的一块
	g.d = std::fmin(std::fmin(left, right), up); g.face = g.d == left ? 1 : (g.d == right ? 4 : 3);
	if (k < g.d) { g.d = k; g.face = k == kr ? 1 : (k == kl ? 4 : (k == kt || k == kc ? 3 : 2)); g.s = 5.0f; }
	g.s += g.face == 2 ? a : b;
	return g;
}
// 一趟镐印：一尺来高一层，一层往左斜、一层往右斜。层跟层只差一点点，接着的地方断断续续一道浅棱，别齐齐一条，齐了像砌的。返回往里啃多深（米）
static float lifts(const gone& g) {
	const float v = (g.y + 0.055f * gn(V(g.s * 1.1f, g.y * 0.9f, 1.0f), 611) + 0.10f) / 0.390f, i = std::floor(v), f = v - i, dir = ((int)i & 1) ? 1.0f : -1.0f, some = step01(-0.05f, 0.25f, gn(V(g.s * 2.3f, i * 3.0f, 5.0f), 616));
	const float x = (g.s + dir * 0.75f * g.y) / 0.047f + 0.9f * gn(V(g.s * 4.0f, g.y * 4.0f, i), 612), c = std::floor(x), h = x - c, hit = step01(-0.40f, 0.05f, gn(V(g.s * 3.2f, g.y * 3.2f, 2.0f), 613)) * (0.35f + 0.65f * rnd1((int)c, (int)i * 7 + 614));
	return 0.006f * (rnd1((int)i, 615 + g.face) - 0.5f) - 0.006f * some * step01(0.08f, 0.01f, f) + 0.0085f * hit * std::pow(std::fmax(1.0f - std::fabs(h - 0.45f) * 2.2f, 0.0f), 1.2f) + 0.010f * gn(V(g.s * 1.9f, g.y * 1.9f, 3.0f), 617);
}
static bool upright(int face) { return face == 1 || face == 2 || face == 4; }
static float dressed(v3 q) { const gone g = cuts(q); return upright(g.face) ? step01(-0.045f, -0.022f, g.d) : 0.0f; }
// 楔子眼：左边切壁那道线上留着半排（上头那块就是从这儿胀开的）；留着的那块脚底下刚凿好一排，下了几根楔。凿的人一锤一锤估着来，有宽有窄、有深有浅，不是量着画的
struct slot { float x, w, h, y, deep; };                                                    // 正中、半宽、半高、高低差多少、多深
static slot slot_at(int k, float step, int seed) { auto r = [&](int o) { return rnd1(k + 60, seed + o); }; return {k * step + 0.26f * step * (r(0) - 0.5f), 0.022f + 0.018f * r(1), 0.016f + 0.013f * r(2), 0.030f * (r(3) - 0.5f), 0.060f + 0.070f * r(4)}; }
static float eyes(v3 q) {
	const float a = dot(q, AA), b = dot(q, BB), y = q.y + MID.y; float m = 9.0f;
	if (std::fabs(a + 0.98f) < 0.16f && std::fabs(y - LEDGE) < 0.22f) for (int o = -1; o <= 1; o++) {
		const int k = (int)std::round(b / 0.175f) + o; if (rnd1(k + 60, 640) < 0.16f) continue; const slot e = slot_at(k, 0.175f, 634); const float low = LEDGE - 0.045f - 1.05f * e.deep;
		m = std::fmin(m, std::fmax(std::fmax(std::fabs(b - e.x) - e.w * 0.92f * (0.70f + 0.30f * sat((y - low) / 0.10f)), y - LEDGE - 0.02f), std::fmax(low + 0.02f * gn(V(b * 30.0f, k * 3.0f, 0.5f), 635) - y, std::fabs(a + 0.98f) - 0.060f)));
	}
	if (y < 0.55f) for (int o = -1; o <= 1; o++) {
		{ const int k = (int)std::round((b - KB) / 0.180f) + o; if (std::abs(k) < 3) { const slot e = slot_at(k, 0.180f, 650); m = std::fmin(m, std::fmax(std::fmax(std::fabs(b - KB - e.x) - e.w, std::fabs(y - FLOOR - 0.105f - e.y) - e.h), std::fabs(a - KA - KW) - e.deep)); } }
		{ const int k = (int)std::round((a - KA) / 0.180f) + o; if (std::abs(k) < 3) { const slot e = slot_at(k, 0.180f, 660); m = std::fmin(m, std::fmax(std::fmax(std::fabs(a - KA - e.x) - e.w, std::fabs(y - FLOOR - 0.105f - e.y) - e.h), std::fabs(b - KB - KD) - e.deep)); } }
	}
	return m;
}
// 山石自己断开的样子：顺着石层一层一层，每层又横着断成一块一块（跟 ruin_quarry.cpp 里的是同一个）
static float blocks(float t, float x, float z, v3 size, float edge, int seed) {
	auto part = [&](float v, int& i) { i = (int)std::floor(v); return step01(1.0f - edge, 1.0f, v - i); };
	const float layer_ = t / size.x; int i; const float w = part(layer_ + 0.36f * std::sin(layer_ * 2.1f + seed), i); float o = 0.0f;
	for (int a = 0; a < 2; a++) {
		const int n = i + a; const float wide = 0.7f + 0.7f * rnd1(n, seed + 1), e = edge * 0.5f;
		const float x0 = x / (size.y * wide) + 9.0f * rnd1(n, seed + 2), xx = x0 + 0.36f * std::sin(x0 * 2.3f + n), jx = step01(1.0f - e, 1.0f, xx - std::floor(xx)), z0 = z / (size.z * wide) + 9.0f * rnd1(n, seed + 3), zz = z0 + 0.36f * std::sin(z0 * 2.3f + n), kz = step01(1.0f - e, 1.0f, zz - std::floor(zz));
		const int j = (int)std::floor(xx), k = (int)std::floor(zz); auto h = [&](int J, int K) { return rnd1(J * 7 + n * 131, K * 13 + seed); };
		o += mix(mix(h(j, k), h(j + 1, k), jx), mix(h(j, k + 1), h(j + 1, k + 1), jx), kz) * (a ? w : 1.0f - w);
	}
	return o;
}
static float beds(v3 q, v3 u) { return dot(q, V(0.2700f, 0.9560f, 0.1150f)) + 0.045f * gn(u * 1.1f, 621) + 0.008f * gn(u * 5.0f, 622); }      // 石层往右下斜，跟切出来的横线岔开，才不像砌的
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != HILL && s.seed != SPUR) return d;
	const float t = beds(q, u), bend = 0.07f * gn(u * 1.9f, 625), some = step01(-0.05f, 0.25f, gn(u * 1.7f, 626));
	d += 0.060f * facets(u, 0.95f, 627) + 0.026f * facets(u, 0.36f, 623) + 0.215f * std::fmax(blocks(t + bend, q.x + bend, q.z, V(0.400f, 1.05f, 0.80f), 0.09f, 628) - 0.35f, 0.0f) + some * 0.044f * blocks(t + bend, q.x, q.z + bend, V(0.125f, 0.40f, 0.36f), 0.12f, 629) + 0.012f * facets(u, 0.15f, 624);
	if (s.seed == SPUR) return d;
	// 切壁最上头那个角：没下刀以前就风化酥了，一块一块掉下来，斜着缺了一大口，朝右上，接光最足
	const float a = dot(q, AA), top = 0.700f * (a + 1.00f) + 0.714f * (q.y - 1.72f) - 0.10f * dot(q, BB) + 0.110f * (blocks(t + bend, q.x + 0.4f, q.z, V(0.230f, 0.52f, 0.46f), 0.16f, 636) - 0.5f) + 0.030f * facets(u, 0.30f, 632);
	d = smax(d, std::fmin(top, -0.45f - a), 0.010f);
	const gone g = cuts(q);
	if (g.d < -0.14f) return d;
	d = smax(d, upright(g.face) ? g.d + lifts(g) : g.d - 0.010f * facets(u, 0.13f, 633), 0.004f);
	return smax(d, -eyes(q), 0.004f);
}
static void lay() {
	{ ash& s = crag(MID, V(3.35f, 2.15f, 1.20f), {{V(-0.905f, 0.415f, 0.100f), 2.680f}, {V(-0.620f, 0.780f, 0.080f), 2.640f}, {V(-0.260f, 0.965f, -0.030f), 2.160f}, {V(0.560f, 0.828f, 0.030f), 1.118f}, {V(0.780f, 0.620f, 0.080f), 2.110f}, {V(0.930f, 0.360f, 0.050f), 2.350f},
		{V(0.0f, 0.120f, 0.990f), 1.010f}, {V(-0.060f, 0.560f, 0.826f), 1.560f}, {V(-0.600f, 0.140f, 0.788f), 2.180f}, {V(0.600f, 0.160f, 0.784f), 1.980f}, {V(0.03f, 0.10f, -0.99f), 1.050f}, {V(0.16f, 0.50f, -0.85f), 1.420f}, {V(0, -1, 0), 1.16f}}, HILL);
	s.wear = 0.012f; s.tone = 0.96f; s.old = 0.5f; HULLS[s.hull].resize(13); }
	// 左脚下探出来的一截山根：把左边那道坡断成两截，别一溜斜到底
	{ ash& b = crag(V(-2.72f, 0.52f, 0.22f), V(0.80f, 0.80f, 0.80f), {{V(-0.300f, 0.940f, 0.160f), 0.600f}, {V(0.250f, 0.950f, 0.100f), 0.640f}, {V(-0.930f, 0.300f, 0.200f), 0.560f}, {V(-0.500f, 0.150f, 0.850f), 0.640f}, {V(0.300f, 0.150f, 0.940f), 0.640f}, {V(0.980f, 0.100f, 0.150f), 0.700f}, {V(0.0f, 0.100f, -0.990f), 0.700f}, {V(0, -1, 0), 0.68f}}, SPUR);
		b.wear = 0.014f; b.tone = 0.92f; b.old = 0.5f; HULLS[b.hull].resize(8); }
	auto drop = [](int many, float x0, float x1, float z0, float z1, float high, float big, int seed) { for (int i = 0; i < many; i++) { const float r = big * (0.38f + 0.80f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), high + 0.05f * (i % 7) + 0.10f * rnd1(i, seed + 7), mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.3f + 0.6f * rnd1(i, seed + 3)), r * (0.34f + 0.22f * rnd1(i, seed + 4)), r), seed + 20 + i, 360.0f * rnd1(i, seed + 5), 30.0f * (rnd1(i, seed + 6) - 0.5f)); } };
	drop(18, -0.60f, 1.70f, 0.78f, 1.14f, 0.40f, 0.125f, 9720); drop(13, -2.90f, -0.80f, 0.88f, 1.16f, 0.40f, 0.120f, 9760); drop(9, 0.95f, 1.55f, -0.50f, 0.55f, 0.55f, 0.100f, 9800); drop(6, 2.10f, 2.80f, 0.60f, 1.00f, 0.40f, 0.120f, 9840);
	guard(V(1.00f, 0.1f, 0.15f), V(0.60f, 1.2f, 0.0f));
#ifndef UNSETTLED
	#include "settled/ruin_face.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.5f) return 9.0f;
	static const float M[][5] = {{-2.05f, 0.55f, 1.35f, 0.72f, 0.150f}, {0.30f, 0.62f, 1.30f, 0.62f, 0.105f}, {2.15f, 0.45f, 0.95f, 0.72f, 0.120f}};
	return mound(p, M);
}
// ---------------- 撬杠 ----------------
static const float PITH[2] = {0.004f, -0.003f};
static const float RINGW = 0.011f, RELIEF = 0.0032f;
static const knot KNOT[] = {{0.70f, 40.0f, 0.014f}, {1.30f, 200.0f, 0.012f}};
static const split SPLIT[] = {{30.0f, 1.20f, 2.20f, 0.0050f, 0.025f, 1}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o = {{V(0.968f, 0.245f, 0.120f), V(0.196f, 1.760f, -0.236f), 0.046f, 0.038f, 0.0f, 0.0f, 0, 71, true, V(0, 0, 0), V(0, 0, 0), 0.02f}};
		static const int F[][2] = {{-2, 0}, {0, 0}, {1, 0}, {-1, 1}, {1, 1}};                       // 哪几个眼里有楔子：前脸的、右边的
		static const float OUT[] = {0.085f, 0.055f, 0.105f, 0.075f, 0.050f};
		int n = 0;
		for (const auto& f : F) {
			const slot e = slot_at(f[0], 0.180f, f[1] ? 650 : 660); const v3 dir = f[1] ? AA : BB, side = f[1] ? BB : AA, at = MID + side * ((f[1] ? KB : KA) + e.x) + dir * (f[1] ? KA + KW : KB + KD) + V(0, FLOOR + 0.105f + e.y - MID.y, 0);
			o.push_back({at - dir * 0.05f, at + dir * OUT[n] + V(0, 0.012f * (n % 3 - 1), 0), e.w * 0.86f, e.h * 0.72f, 0.0f, 4.0f + 3.0f * n, 0, 81 + n, false, V(0, 0, 0), V(0, 0, 0), 0.0f}); n++;
		}
		return o;
	}();
	return P;
}
static float damp_at(v3 p, const tim&) { return clampf(0.42f + 0.10f * gn(p * 5.0f, 41), 0.32f, 0.60f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f ? d : cracks(d, q); }
extern "C" void prepare() {
	rained_on();
	if (std::getenv("TAPER_FORM")) return;
	const field wet = G;
	fill(G, BOX.lo, BOX.hi, CELL, [&](v3 p) {
		const float d = wet.at(p);
		if (std::fabs(d) > 0.05f) return d;
		touch t; const float k = pile_d(p, &t);
		if (t.i < 0 || (STONES[t.i].seed != HILL && STONES[t.i].seed != SPUR)) return d;
		return std::fmin(d, STONES[t.i].seed == HILL && (dressed(t.q) > 0.5f || eyes(t.q) < 0.012f) ? k : k + 0.011f);      // 切面原样补回来；山石补回来大半，石层的棱才利，雨只啃掉边上一厘米
	}, 1.6f);
	redistance(G, 2);
	humble(G);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{V(0, 1, 0), 9.0f, 0.02f, 0.5f, 641}};
static const seam SEAM[] = {{9.0f, 0.010f, 0.010f, 671}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RUNS (0.10f + 0.40f * step01(-0.05f, 0.40f, gn(p * 1.2f, 445)))      // 水印子几处重几处轻，别一条挨一条像帘子
#define OWN_RELIEF
#define OWN_PAINT
#include "masonry_skin.hpp"
// 山石自己的那几面：顺着石层断开的小坎、茬口、石层之间的缝，宽一段窄一段。切过的面不动，留着镐印
static float own_relief(const touch& t, v3 p, v3 n, float d, float r) {
	const ash& s = STONES[t.i];
	if (s.seed != HILL && s.seed != SPUR) return r;
	const v3 q = t.q, u = tint(s, q); const float k = 1.0f - (s.seed == HILL ? dressed(q) : 0.0f);
	if (k < 0.01f) return r + 0.0010f * facets(q, 0.022f, 663);
	const float lay = beds(q, u), bend = 0.05f * gn(u * 2.3f, 635) + 0.004f * gn(p * 21.0f, 611), patch = step01(-0.10f, 0.15f, gn(u * 1.9f, 619)), fresh = step01(-0.30f, 0.15f, gn(u * 1.5f, 614));
	r += k * (patch * 0.018f * (blocks(lay + bend, q.x + bend, q.z, V(0.075f, 0.270f, 0.230f), 0.055f, 615) - 0.5f) + 0.0095f * facets(u, 0.170f, 616) + fresh * (0.0050f * facets(u + V(0.3f, 0.1f, 0.7f), 0.060f, 617) + 0.0014f * facets(u, 0.021f, 618)));
	for (int i = 0; i < 9; i++) {                                                                        // 石层之间的缝，断一截续一截
		const float at = -0.95f + 0.360f * i + 0.20f * rnd1(i, 622), x = std::fabs(lay - at - 0.006f * gn(u * 7.0f, 620 + i)), on = (0.35f + 0.65f * rnd1(i, 623)) * step01(0.00f, 0.26f, gn(V(u.x * 1.9f, i * 3.7f, u.z * 1.9f), 621));
		r += k * on * 0.022f * step01(0.0035f + 0.0110f * on, 0.0010f, x);
	}
	return r;
}
static void own_paint(const touch& t, v3 p, v3 n, float cave, float edge, Paint& c) {
	const ash& s = STONES[t.i];
	if (s.seed != HILL && s.seed != SPUR) return;
	// 切出来的面干净、干；老石皮深一档，长了灰白的石花：大块的边上清清楚楚，小的一点一点
	const float cutface = s.seed == HILL ? dressed(t.q) : 0.0f, old = (1.0f - cutface) * step01(0.25f, 0.9f, p.y + 0.3f * gn(p * 2.0f, 446));
	const float bloom = old * std::fmax(0.55f * step01(0.13f, 0.25f, gn(p * 2.6f, 447) + 0.45f * gn(p * 12.0f, 448)), step01(0.23f, 0.28f, gn(p * 10.0f, 449) + 0.22f * gn(p * 37.0f, 450))) * sat(0.80f + 0.9f * gn(p * 55.0f, 451));
	c.alb = c.alb * mix(mix(0.84f, 1.10f, bloom) * (1.0f + 0.25f * edge - 0.15f * cave), 0.90f, cutface); c.damp *= mix(mix(1.0f, 0.50f, bloom), 0.36f, cutface); c.rough = mix(c.rough, 0.93f, std::fmax(0.75f * cutface, 0.6f * bloom));
}
