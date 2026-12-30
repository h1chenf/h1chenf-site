// 长石阶的细处和颜色。包在 STONES、LAND、extra 都写好以后（见 stair.hpp）。
// 亮在哪儿是定死的：立着的面压到 1 上下；踏面平着看会泛天光，也压；只有脚磨圆的前沿、右边朝光的石头让它亮。
#pragma once
static std::vector<block> make_stones() { std::vector<block> q; STONES(q); return q; }
static const std::vector<block> STONE_LIST = make_stones();
static const block* const BLOCK = STONE_LIST.data();
static const int NB = (int)STONE_LIST.size();
static const bool AWAKE = (lay(BLOCK, NB, BOX), true);
static int step_count() { std::vector<block> q; TREADS(q); return (int)q.size(); }
static const int NT = step_count();                                      // 头 NT 块是踏步
struct hit { float d; int kind, id; v3 e; float over; };
static float stones(v3 p, int* w, v3* e) {
	int i; const float b = blocks(BLOCK, p, &i, e); if (w) *w = i;
	return i >= 0 && i < NT + NFLAT ? smax(b, worn(p), 0.012f) : b;
}
static hit nearest(v3 p) {
	p = straight(p);
	int w; v3 e = p; hit h{0.30f, 2, -1, p, 9};
	const float b = stones(p, &w, &e); h = {b, w >= 0 ? 3 : 2, w, w >= 0 ? e : p, 9};
	int k = 10; const float x = extra(p, &k); if (x < h.d) h = {x, k, -1, p, 9};
	const float g = land(p); if (g < h.d - 0.003f || h.kind == 2) h = {g, 2, -1, p, 9};
	return h;
}
static float base(v3 p) {
	p = straight(p);
	float g = land(p);
	if (g < 0.10f && g > -0.12f) g += 0.014f * gn(p * 7.0f, VAR * 100 + 11) + 0.007f * gn(p * 18.0f, VAR * 100 + 12);
	const float d = smin(g, stones(p, nullptr, nullptr), 0.020f);
	int k; return std::fmin(d, extra(p, &k));
}
static inline float loose(v3 p) { const float u = -p.z; return step01(0.02f, 0.20f, std::fabs(u - USPLIT)) * step01(-0.02f, 0.20f, u); }      // 上下两截对接的地方两边各算各的，零头要一样，不许冲
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 2.4f);
	no_fins(G, 0.008f);
	auto trod = [](v3 p) { p = straight(p); return slot(p.x, -p.z); };                                     // 脚走的槽里磨得光，不磕
	knock(G, 900, 0.012f, 0.070f, VAR * 100 + 21, [&](v3 p, v3 n) { return loose(p) * (n.y > -0.3f ? 1.0f : 0.2f) * mix(1.0f, 0.06f, trod(p)); });
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	erode(G, 90000, 220, 0.00010f, 0.014f, 0.30f, 0.45f, VAR * 100 + 22, [&](v3 p, v3 n) { return loose(p) * step01(-0.3f, 0.0f, n.y) * step01(0.97f, 0.75f, n.y) * step01(0.5f, 0.1f, trod(p)); });
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	redistance(G, 4);
	knock(G, 700, 0.010f, 0.042f, VAR * 100 + 23, [&](v3 p, v3) { return 0.7f * loose(p) * mix(1.0f, 0.10f, trod(p)); }, true);
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色 ====
static float body(v3 p) { return G.at(p); }
static inline float earth(v3 p) { return land(straight(p)); }
static inline float pebbles(v3) { return 9.0f; }
static float walk(v3 p);
static float foot_worn(v3 p) { p = straight(p); return slot(p.x, -p.z); }
static float FRESH(v3 p) { return 0.40f * SCAR.at(p); }
#define FOOT(p) ((p).y - LAND((p).x - bend(-(p).z), -(p).z))
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define LAST_COAT(p, n, c) dim(p, n, c)
static void dim(v3 p, v3 n, Paint& c);
#include "stonework.hpp"
// 离踏面多高：磨过的那个面。踏步和平地的石板才有
static float walk(v3 p) {
	if (AT.kind != 3 || AT.id >= NT + NFLAT) return -1.0f;
	p = straight(p);
	const float u = -p.z; const int k = AT.id < NT ? (int)std::floor(-(BLOCK[AT.id].at.z + BLOCK[AT.id].half.z) / RUN - U0 / RUN + 0.5f) : 0;
	const float t = worn_top(p.x, u, k), o = p.y - std::fmin(t, k ? RISE * k + lifted(k) : BLOCK[AT.id].at.y + BLOCK[AT.id].half.y);
	if (k && u < nose(k) - 0.02f) return -0.5f;
	return o > -0.10f ? o * 0.35f : o;
}
static void dim(v3 p, v3 n, Paint& c) {
	p = straight(p);
	const float sky = step01(0.45f, 0.78f, n.y), turned = 1.0f - sky, g = slot(p.x, -p.z);
	if (AT.kind == 2) { c.alb = c.alb * 0.62f; c.rough = std::fmax(c.rough, 0.90f); c.damp *= 0.5f; LEANING = 0.42f * sky; return; }
	if (AT.kind != 3) return;
	if (AT.id < NT + NFLAT) {
		const float u = -p.z, s = u - nose(tread_at(u)), t = s > RUN - 0.06f ? s - RUN : s, lip = AT.id < NT ? step01(0.20f, 0.05f, s) : 0.0f;                 // 前沿那一拃
		const float lane = AT.id < NT ? step01(0.22f, 0.70f, g) * step01(0.34f, 0.12f, t) * sat(wear(tread_at(u)) * 1.6f) : 0.0f;                            // 槽里让脚磨出来的那片斜面
		const float silk = lane * step01(0.28f, 0.62f, n.y);
		const float facing = step01(0.62f, 0.20f, n.y) * (1.0f - lane);
		c.alb = c.alb * mix(1.0f, 0.46f, facing); c.rough = mix(c.rough, 0.86f, 0.7f * facing);
		const float lit = lip * mix(0.45f, 1.0f, g);                                         // 没磨到的前沿只亮一线；踏面靠里那半压下去
		c.alb = c.alb * mix(1.0f, mix(0.50f, 0.95f, lit), sky * (1.0f - silk)); c.rough = mix(c.rough, mix(0.90f, 0.66f, lit), sky * (1.0f - silk)); c.damp *= mix(1.0f, mix(0.30f, 0.70f, lit), sky);
		// 槽里：几辈人的脚磨出来的，比旁边浅一号。逆光斜着打过来本来就亮，再滑就过 8 格，抢了灯火，所以糙度别低过 0.66、别湿
		const cell pit = worley(p * V(44.0f, 44.0f, 30.0f), VAR * 100 + 34); const float hole = step01(0.30f, 0.12f, pit.f1) * (rnd(pit.id) < 0.45f ? 1.0f : 0.0f);      // 磨光的面上还留着石头原来的麻眼，磨不平
		const float grainy = fbm(p * V(16.0f, 16.0f, 7.0f), 4, VAR * 100 + 33);
		const v3 pale = V(0.190f, 0.188f, 0.182f) * ((0.88f + 0.24f * gn(p * V(5.0f, 5.0f, 2.2f), VAR * 100 + 31) + 0.30f * grainy) * (1.0f - 0.45f * hole));
		c.alb = mix(c.alb, pale, 0.80f * silk); c.rough = mix(c.rough, clampf(0.75f + 0.20f * grainy + 0.14f * hole, 0.66f, 0.92f), silk); c.damp = mix(c.damp, 0.22f - 0.12f * hole, silk);
		ASLANT = 0.25f * silk;
		LEANING = 0.34f * sky * (1.0f - lit) * (1.0f - silk);
	} else {
		const float right = step01(0.05f, 0.45f, n.x);                                       // 两边的石头：朝右、朝上的留亮，正对镜头的压黑
		c.alb = c.alb * mix(mix(0.72f, 0.42f, turned), 0.85f, right); c.rough = mix(c.rough, 0.86f, 0.6f * turned * (1.0f - right)); c.damp *= mix(1.0f, 0.55f, sky);
		LEANING = 0.24f * sky;
	}
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		const v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), line(-p.z) - 0.34f - p.y);                      // 埋在底下的不要
	}
}
