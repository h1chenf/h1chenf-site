// 冲垮了一段的石堰：一道矮石堰斜着横过水面，左头近、右头远，两头各靠着一块天然大石头。石头都横着长，一层压一层，缝错开，朝下游一层一层往回收，每层露出一窄条顶，接得到光；水泡了几十年，棱都圆了，当中还往下沉了一点。
// 右边当中让大水掏走一段，最底下那层还在，水只从那个缺口走；冲下来的几块长石头散在下游，半截泡在水里。
// 别正着横，正着就是一堵墙；别码得太齐，太齐像砖；石头别竖着，竖着排起来像一排书脊；缺口两边别一级一级收成台阶，也别两边对着伸，伸得快碰上了像个门洞。脚底是河床（y = 0），水面该在脚底往上二十公分，水面以下的是黑的、滑的。
#include "core.hpp"
static const box BOX = {{-2.92f, -0.06f, -2.22f}, {2.98f, 1.10f, 2.24f}};
#ifndef CELL
#define CELL 0.0092f
#endif
#include "erode.hpp"
#define WOODY
#define NICKS 40
#ifndef WASH
#define WASH 0.30f
#endif
#define CROWN 0.35f
#include "rubble.hpp"

// 堰自己的架子：s 顺着堰往右后头走，n 朝下游（右前方）。写成死数
static const v3 RUN = {0.8387f, 0.0f, -0.5446f}, DOWN = {0.5446f, 0.0f, 0.8387f};      // 斜 33 度：再斜，正面看过去缺口就让石堰自己的厚度挡没了
static v3 on_weir(float s, float y, float n) { return RUN * s + DOWN * n + V(0, y, 0); }

// 河里的大石头：水冲了几千年，没有棱，只有一片一片大的缓面
static ash& river(v3 at, v3 r, int seed, float yaw, float pitch, float roll) {
	ash& s = put(at, r, seed, yaw, pitch, roll);
	s.kind = 3; s.show = 63; s.mud = 0; s.face = s.flake = 0; s.wear = 0.020f;
	std::vector<plane> h;
	for (int i = 0; i < 52; i++) {
		const float y = 1.0f - 2.0f * (i + 0.5f) / 52, a = i * 2.39996f + 6.28f * rnd1(seed, 931), l = std::sqrt(1 - y * y);
		const v3 n = norm(V(l * std::cos(a), y, l * std::sin(a)) + V(rnd1(i, seed + 1) - 0.5f, rnd1(i, seed + 2) - 0.5f, rnd1(i, seed + 3) - 0.5f) * 0.34f);
		h.push_back({n, std::sqrt(sqr(n.x * r.x) + sqr(n.y * r.y) + sqr(n.z * r.z)) * (0.90f + 0.12f * rnd1(i, seed + 4) + 0.07f * gn(n * 1.3f, seed + 5))});
	}
	s.hull = (int)HULLS.size(); HULLS.push_back(h);
	return s;
}
// 一块横长的石头：上下两面平，两头斜着断，前后鼓一点
static ash& longstone(v3 at, v3 r, int seed, float yaw, float pitch, float roll) {
	auto j = [&](int k) { return rnd1(k, seed) - 0.5f; };
	std::vector<plane> h = {{V(0.05f * j(1), 1, 0.08f * j(2)), r.y}, {V(0.05f * j(3), -1, 0.06f * j(4)), r.y}, {V(1, 0.22f * j(5), 0.34f * j(6)), r.x}, {V(-1, 0.22f * j(7), 0.34f * j(8)), r.x},
		{V(0.10f * j(9), 0.16f * j(10), 1), r.z}, {V(0.10f * j(11), 0.12f * j(12), -1), r.z}, {V(0.05f * j(13), 0.72f, 0.70f), 0.70f * (r.y + r.z) - 0.014f - 0.03f * rnd1(14, seed)}, {V(0.05f * j(15), -0.72f, 0.70f), 0.70f * (r.y + r.z) - 0.010f - 0.02f * rnd1(16, seed)},
		{V(0.74f, 0.05f * j(17), 0.68f), 0.74f * r.x + 0.68f * r.z - 0.02f - 0.07f * sqr(rnd1(18, seed))}, {V(-0.74f, 0.05f * j(19), 0.68f), 0.74f * r.x + 0.68f * r.z - 0.02f - 0.07f * sqr(rnd1(20, seed))},
		{V(0.70f, 0.72f, 0.05f * j(21)), 0.70f * r.x + 0.72f * r.y - 0.012f - 0.05f * sqr(rnd1(22, seed))}, {V(-0.70f, 0.72f, 0.05f * j(23)), 0.70f * r.x + 0.72f * r.y - 0.012f - 0.05f * sqr(rnd1(24, seed))}};
	ash& s = put(at, r, seed, yaw, pitch, roll);
	s.kind = 3; s.show = 63; s.mud = 0; s.face = s.flake = 0; s.wear = 0.016f + 0.008f * rnd1(25, seed); s.along = false; s.tone = 0.80f + 0.30f * rnd1(26, seed);
	for (plane& c : h) c.n = norm(c.n), c.d = c.d;
	s.hull = (int)HULLS.size(); HULLS.push_back(h);
	return s;
}
static const float LV_[6] = {-0.03f, 0.195f, 0.395f, 0.580f, 0.745f, 0.890f};                          // 每层的底，越往上越薄
static const float FACE[5] = {0.430f, 0.345f, 0.255f, 0.170f, 0.090f};                                   // 每层朝下游的面在哪：一层一层往回收
static const float LOST[5][2] = {{9.0f, 9.0f}, {0.44f, 1.78f}, {0.12f, 1.92f}, {0.22f, 9.0f}, {-0.58f, 9.0f}};      // 每层冲掉哪一段：高高低低；上头两层右边全没了
static float sag(float s) { return -0.055f * std::exp(-sqr((s + 0.7f) / 0.75f)) - 0.030f * std::exp(-sqr((s - 1.9f) / 0.5f)); }      // 压了几十年，往下沉
static void lay() {
	int id = 0;
	for (int row = 0; row < 2; row++) {                                                                 // 前后两排，各错各的缝
		std::vector<float> below;
		for (int k = 0; k < 5; k++) {
			const float ym = 0.5f * (LV_[k] + LV_[k + 1]), hh = 0.5f * (LV_[k + 1] - LV_[k]) - 0.003f, deep = row ? 0.150f : 0.185f, n0 = row ? -0.170f : FACE[k] - deep, left = -2.26f + 0.16f * rnd1(k, 801 + row), right = 2.44f - 0.16f * rnd1(k, 803 + row);
			std::vector<std::pair<float, float>> part = {{left, right}};
			if (LOST[k][0] < 5.0f) { part = {{left, LOST[k][0] - (row ? 0.07f : 0.0f)}}; if (LOST[k][1] < right - 0.2f) part.push_back({LOST[k][1] + (row ? 0.08f : 0.0f), right}); }
			std::vector<float> here;
			for (const auto& g : part) {
				float x = g.first; const bool to_gap = LOST[k][0] < 5.0f && g.second < 1.0f;
				while (g.second - x > 0.20f) {
					const float room = g.second - x; float w = room, best = -9.0f;
					for (int t = 0; t < 11; t++) {
						float u = 0.40f + 0.86f * std::pow(rnd1(id * 13 + t, 811), 1.25f); if (room - u < 0.32f) u = room > 1.15f ? room * (0.40f + 0.2f * rnd1(id, 813)) : room;
						float away = 9.0f; for (float b : below) away = std::fmin(away, std::fabs(x + u - b));
						const float sc = std::fmin(away, 0.17f) + 0.05f * rnd1(id * 13 + t, 812); if (sc > best) { best = sc; w = u; }
					}
					auto j = [&](int q) { return rnd1(id * 17 + q, 821) - 0.5f; };
					const bool last = to_gap && room - w < 0.05f, first = !to_gap && x < g.first + 0.01f && LOST[k][0] < 5.0f;
					const float slump = last || first ? 1.0f : 0.0f, thin = row == 0 && k > 0 && w > 0.5f && rnd1(id, 833) < 0.42f ? 0.012f + 0.008f * rnd1(id, 834) : 0.0f, mid = x + 0.5f * w, dip = std::atan2(sag(mid + 0.2f) - sag(mid - 0.2f), 0.4f) * 57.29578f;
					const bool gone = row == 0 && ((k == 3 && id % 7 == 2) || (k == 1 && x < -1.0f && x > -1.6f && w < 0.75f));      // 掉了一两块，露着黑窟窿
					const v3 at = V(mid, ym - thin + sag(mid) * mix(0.35f, 1.0f, k / 4.0f) + 0.010f * j(1) - 0.012f * slump, n0 + 0.050f * j(2) + 0.06f * slump * rnd1(id, 831));      // 先照堰自己的架子摆，摆完一起转过来
					if (!gone) longstone(at, V(0.5f * w - 0.005f, hh - thin + 0.008f * j(3), deep + 0.022f * j(4)), 9900 + id, 7.0f * j(5) + 7.0f * slump * j(6), 4.0f * j(7), dip + 2.4f * j(8) + slump * (last ? -3.6f : 2.8f) * rnd1(id, 832));
					if (thin > 0) for (int c = 0; c < 2; c++) {                                              // 石头薄了一点，上头塞两片薄石头垫平
						const float cw = 0.075f + 0.075f * rnd1(id * 5 + c, 835), cx = mid + (c ? 0.24f : -0.24f) * w + 0.06f * j(9 + c);
						longstone(at + V(cx - mid, hh - 0.2f * thin, deep - 0.10f - 0.05f * rnd1(id * 5 + c, 836)), V(cw, thin * 1.15f, 0.085f), 10100 + id * 2 + c, 16.0f * j(11 + c), 3.0f * j(13 + c), 4.0f * j(15 + c));
					}
					x += w; here.push_back(x); id++;
				}
			}
			below = here;
		}
	}
	// 两头靠着的天然大石头：水冲圆了的
	river(V(-2.30f, 0.24f, 0.10f), V(0.70f, 0.60f, 0.66f), 10041, 24.0f, 6.0f, -9.0f).tone = 0.86f;
	river(V(2.52f, 0.16f, -0.02f), V(0.72f, 0.54f, 0.62f), 10042, -14.0f, -5.0f, 10.0f).tone = 0.90f;
	river(V(1.96f, 0.08f, 0.50f), V(0.30f, 0.22f, 0.24f), 10043, 40.0f, 0.0f, 6.0f).tone = 0.94f;
	// 冲下来的长石头：先在缺口下游半空摆好，再让它们真的滚一遍
	static const float T[][8] = {{0.78f, 0.84f, 0.44f, 0.46f, 0.100f, 0.175f, 24.0f, 8.0f}, {1.52f, 0.96f, 0.40f, 0.38f, 0.090f, 0.160f, -34.0f, -10.0f}, {0.26f, 1.18f, 0.40f, 0.33f, 0.085f, 0.160f, 66.0f, 0.0f}, {1.16f, 1.46f, 0.40f, 0.42f, 0.090f, 0.165f, -12.0f, 6.0f},
		{1.84f, 1.38f, 0.36f, 0.28f, 0.085f, 0.145f, 40.0f, 0.0f}, {-0.46f, 0.86f, 0.36f, 0.27f, 0.080f, 0.140f, 12.0f, 0.0f}};
	for (int i = 0; i < 6; i++) freed(longstone(V(T[i][0], T[i][2], T[i][1]), V(T[i][3], T[i][4], T[i][5]), 9980 + i, T[i][6], 0.0f, T[i][7]));
	for (int i = 0; i < 16; i++) { const float r = 0.040f + 0.055f * sqr(rnd1(i, 841)); falling(V(-0.6f + 2.7f * rnd1(i, 842), 0.30f + 0.08f * i, 0.70f + 1.0f * rnd1(i, 843)), V(r * 1.5f, r * 0.7f, r), 10000 + i, 360.0f * rnd1(i, 844)); }
	for (ash& s : STONES) { auto turn = [](v3 v) { return on_weir(v.x, v.y, v.z); }; s.at = turn(s.at); s.ax = turn(s.ax); s.ay = turn(s.ay); s.az = turn(s.az); }
#ifndef UNSETTLED
	#include "settled/ruin_weir.inc"
#endif
}
static float soil(v3) { return 9.0f; }
// ---------------- 木桩：当年打在下游顶着石头的，剩两根，一根歪着，一根断了半截 ----------------
static const float PITH[2] = {0.008f, -0.006f};
static const float RINGW = 0.013f, RELIEF = 0.0045f;
static const knot KNOT[] = {{0.55f, 90.0f, 0.024f}, {3.42f, 60.0f, 0.022f}};
static const split SPLIT[] = {{85.0f, 0.30f, 1.20f, 0.0100f, 0.050f, 1}, {60.0f, 3.20f, 4.00f, 0.0090f, 0.045f, 2}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o;
		o.push_back({on_weir(-0.40f, -0.10f, 0.58f), on_weir(-0.66f, 1.00f, 0.72f), 0.066f, 0.058f, 0.0f, 0.0f, 1, 61, true, V(0, 0, 0), V(0, 0, 0), 0.02f});
		o.push_back({on_weir(-1.30f, -0.10f, 0.56f), on_weir(-1.36f, 0.74f, 0.62f), 0.062f, 0.056f, 0.0f, 3.0f, 0, 62, true, V(0, 0, 0), V(0.5f, 0.86f, 0.1f), 0.02f});
		return o;
	}();
	return P;
}
static float damp_at(v3 p, const tim&) { return clampf(step01(0.60f, 0.15f, p.y + 0.08f * gn(p * 3.5f, 41)), 0.36f, 0.64f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f ? d : cracks(d + 0.0045f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.46f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.62f, 0.012f, 0.014f, 371}, {0.95f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RUNS 0.55f
#define OWN_PAINT
#include "masonry_skin.hpp"
// 水面在 y = 0.2：底下长年泡着，黑的、滑的；水面往上一拃是涨落打湿的一条，再往上有一线干了的水垢
static void own_paint(const touch&, v3 p, v3 n, float cave, float edge, Paint& c) {
	const float y = p.y + 0.030f * gn(p * 4.0f, 451) + 0.012f * gn(p * 15.0f, 452), under = step01(0.255f, 0.205f, y), lap = step01(0.385f, 0.270f, y), scale = step01(0.375f, 0.405f, y) * step01(0.475f, 0.425f, y) * step01(-0.15f, 0.25f, gn(p * 3.1f, 453));
	c.alb = c.alb * (mix(1.0f, 0.56f, lap) * mix(1.0f, 0.52f, under) * (1.0f + 0.20f * scale));
	c.damp = mix(c.damp, 0.62f, 0.8f * lap); c.rough = mix(c.rough, 0.55f, 0.6f * under);
	const float lit = step01(0.10f, 0.50f, 0.45f * n.x + 0.55f * n.y - 0.70f * n.z) * (1.0f - lap);      // 正接着光的那一溜，湿亮的会过八格：晒得到的地方先干，压到六格上下
	c.alb = c.alb * mix(1.0f, 0.74f, lit); c.damp *= mix(1.0f, 0.40f, lit); c.rough = mix(c.rough, 0.92f, 0.75f * lit);
}
