// 路前头的地，第六件：滑坡。路肩底下整片地往外滑了一截，后头裂开一道弯口，像咬掉一口；滑下去的草皮断成几大块，一块压一块往后仰着，泥从底下挤出来，往右下淌成一条舌头。
// 谁做的：没人做，连着下了半个月的雨。
// 怎么坏的：口子还在往后退，左头最深，沿上的草皮已经悬空了，几条草根扯着没断；往右越来越浅，到头只剩一道裂缝。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
static const int VAR = 26;
#define VERGE_TOP -0.22f
#include "verge.hpp"
// 弯口：一个大弯。左头又陡又深，往右越来越浅，到右头只剩一道裂缝：两口一般大的弯，远看是一副眼罩；两头对称的弯，平着看过去像桥洞
static const trail LIP = {{0.62f, 0, 6.10f}, {0.86f, 0, 4.70f}, {1.30f, 0, 3.42f}, {2.10f, 0, 2.52f}, {3.20f, 0, 2.16f}, {4.45f, 0, 2.34f}, {5.55f, 0, 2.98f}, {6.55f, 0, 3.80f}, {7.35f, 0, 5.10f}};
static inline float drop_at(float x) { return mix(1.18f, 0.34f, step01(2.6f, 6.2f, x)); }          // 掉下去多深：左边深，右边浅
static const trail TONGUE = {{3.72f, 0, 4.05f}, {4.25f, 0, 5.35f}, {5.05f, 0, 6.90f}, {5.95f, 0, 8.60f}, {6.75f, 0, 10.70f}};
static inline float tufts(float x, float z) {
	const float u = x + 0.25f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 3208), v = z + 0.25f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 3208);
	const float n = gn(V(u * 1.10f, 0.5f, v * 0.95f), 3209) + 0.45f * gn(V(u * 2.8f, 0.5f, v * 2.5f), 3218) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 3219);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
static inline float edge_at(float x, float z, float* s) { return -LIP.at(x, z, s) + 0.10f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 3210) + 0.045f * gn(V(x * 4.2f, 0.5f, z * 4.2f), 3211) + 0.018f * gn(V(x * 11.0f, 0.5f, z * 11.0f), 3212); }        // 正的是滑下去的那一边
// 滑下去的几大块草皮：正中、半宽半厚、朝哪边、往后仰多少。朝镜头那半边让泥糊成缓坡：直着切下去就是一坨黑
struct raft { float x, z, up, hx, hz, yaw, back, side; int seed; };
static const raft RAFT[] = {
	{2.20f, 3.38f, -0.680f, 0.96f, 0.56f, -0.26f, 0.24f, -0.05f, 1}, {3.86f, 3.00f, -0.690f, 0.42f, 0.34f, 0.26f, 0.22f, 0.08f, 2}, {5.14f, 3.98f, -0.760f, 0.40f, 0.30f, 0.55f, 0.14f, 0.10f, 3}, {1.46f, 4.92f, -0.795f, 0.46f, 0.36f, -0.95f, 0.22f, -0.04f, 4}, {3.10f, 4.52f, -0.800f, 0.68f, 0.46f, 0.14f, 0.26f, 0.09f, 5}};
static float rafts(float x, float z, float* top) {                          // 这儿有没有草皮块（1 有），顶上多高
	float on = 0.0f; *top = -9.0f;
	for (const raft& r : RAFT) {
		const float c = std::cos(r.yaw), s = std::sin(r.yaw), ex = x - r.x, ez = z - r.z, u = c * ex + s * ez, v = -s * ex + c * ez, wob = 0.10f * gn(V(x * 1.9f, r.seed * 1.7f, z * 1.9f), 3220) + 0.035f * gn(V(x * 6.0f, r.seed * 1.7f, z * 6.0f), 3221);
		const float e = std::fmax((std::fabs(u) + wob) / r.hx, (std::fabs(v) + wob) / r.hz), k = std::pow(std::pow((std::fabs(u) + wob) / r.hx > 0 ? (std::fabs(u) + wob) / r.hx : 0.0f, 3.0f) + std::pow((std::fabs(v) + wob) / r.hz > 0 ? (std::fabs(v) + wob) / r.hz : 0.0f, 3.0f), 0.333f);
		(void)e; if (k > 1.12f) continue;
		const float bow = v - 0.15f * r.hz, y = r.up + 0.115f + r.back * std::fmin(v, 0.15f * r.hz) - 0.48f * std::fmax(bow, 0.0f) + r.side * u + 0.030f * gn(V(x * 2.4f, r.seed * 2.3f, z * 2.4f), 3222) + 0.012f * gn(V(x * 7.0f, r.seed * 2.3f, z * 7.0f), 3223) - 0.030f * sqr(sat((k - 0.7f) / 0.3f));
		const float in = step01(1.035f, 0.985f, k); if (in <= 0.0f) continue;
		if (y > *top) *top = y;
		on = std::fmax(on, in);
	}
	return on;
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.8f, z); float s; const float t = edge_at(x, z, &s), in = step01(0.0f, 0.045f, t);
	y += far * (0.050f * gn(V(x * 0.58f, 0.5f, z * 0.45f), 3203) + 0.028f * gn(V(x * 1.6f, 0.5f, z * 1.2f), 3204) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 3205));
	// 没滑的那边：草皮厚厚一层，沿口上略略翘着
	const float whole = y + 0.100f * mix(0.55f, 1.0f, drop_at(x)) * step01(1.45f, 2.2f, z) + 0.022f * bell(t + 0.10f, 0.12f);
	// 滑下去的那边：贴着弯口最深，往外慢慢拱起来
	const float deep = y - 0.235f * drop_at(x) * std::exp(-std::fmax(t, 0.0f) / 0.85f) * step01(8.6f, 6.6f, z) - 0.02f * drop_at(x), rough = 0.030f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 3224) + 0.020f * gn(V(x * 5.5f, 0.5f, z * 5.5f), 3225);
	float l; const float w = TONGUE.at(x, z, &l), tw = 0.52f + 0.26f * step01(1.0f, 5.0f, l) + 0.10f * gn(V(l * 1.1f, w > 0 ? 0.5f : 3.5f, 0.5f), 3226);                                             // 挤出来的泥舌头：一道一道横着的褶子，弯着往下
	const float body_ = step01(1.06f, 0.80f, std::fabs(w) / tw) * step01(0.2f, 0.9f, l), fold = (l + 0.42f * sqr(w / tw)) / 0.44f + 0.85f * gn(V(l * 0.8f, 0.5f, w * 0.9f), 3227) + 0.22f * gn(V(l * 2.6f, 0.5f, w * 3.0f), 3228), ff = fold - std::floor(fold), big = 0.35f + 1.10f * rnd1((int)std::floor(fold) + 40, 3229) * step01(-0.35f, 0.15f, gn(V(l * 1.3f, 2.5f, w * 2.0f), 3237));
	float slid = deep + rough + body_ * (0.092f + 0.055f * big * (ff < 0.72f ? ff / 0.72f : (1.0f - ff) / 0.28f));
	slid += 0.110f * tufts(x, z) * step01(5.9f, 7.0f, z) * (1.0f - body_);
	float top; const float on = rafts(x, z, &top); if (on > 0.0f) slid = mix(slid, std::fmax(slid, top), on);
	const float lower = step01(4.9f, 6.3f, z) * (x < 4.0f ? 1.0f : step01(4.0f, 5.6f, z));                                                        // 弯口两头慢慢没了
	const float a = mix(whole, slid, std::fmax(in, lower));
	return a + 0.280f * bell(std::hypot((x - 1.55f) / 1.45f, (z - 9.45f) / 0.90f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 3206), 0.80f);
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.74f;
static float BRIGHT(float x, float z) {                                     // 亮的：弯口沿上那一溜草皮，和泥舌头的脊
	float s, l; const float t = edge_at(x, z, &s), w = TONGUE.at(x, z, &l); const float a = step01(-0.34f, -0.20f, t) * step01(0.03f, -0.01f, t) * step01(0.4f, 1.2f, s) * step01(5.9f, 4.3f, x), b = 0.85f * step01(0.52f, 0.30f, std::fabs(w + 0.05f)) * step01(0.8f, 1.6f, l);
	return std::fmax(a, b);
}
static float SPARED(float x, float z) { float s; const float t = edge_at(x, z, &s); return mix(1.0f, 0.3f, tufts(x, z)) * (std::fabs(t) < 0.12f ? 0.4f : 1.0f); }
static mixes TILT(float x, float z) {
	float s, l, top; const float t = edge_at(x, z, &s), w = std::fabs(TONGUE.at(x, z, &l)), on = rafts(x, z, &top); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.42f * step01(0.02f, -0.06f, t) * step01(5.4f, 4.4f, z) + 0.60f * on - 0.75f * step01(0.75f, 0.45f, w) * step01(0.3f, 1.0f, l) - 0.40f * step01(0.0f, 0.10f, t) * step01(1.3f, 0.6f, t) * (1.0f - on) - 0.20f * step01(2.0f, 1.5f, z);
	m.grit = 0.22f * step01(0.0f, 0.10f, t) * step01(0.9f, 0.4f, t) - 0.12f;
	m.litter = 0.10f * step01(0.0f, -0.2f, t) - 0.04f;
	return m;
}
static void STONES(std::vector<block>& q) {
	// 弯口断面里露着的、滚下来的
	for (int i = 0; i < 16; i++) { const float s = 0.9f + (LIP.end() - 1.8f) * rnd1(i, 3230), o = 0.05f + 0.55f * std::pow(rnd1(i, 3231), 1.6f), w = LIP.yaw(s), r = 0.045f + 0.085f * std::pow(rnd1(i, 3232), 1.5f); const v3 c = LIP.pos(s); const float x = c.x - o * std::sin(w), z = c.z + o * std::cos(w); if (x < 0.5f || x > 7.5f) continue; drop_stone(q, x, z, V(r * 1.35f, r * 0.82f, r), 6.28f * rnd1(i, 3233), 0.5f * (rnd1(i, 3234) - 0.5f), 0.6f * (rnd1(i, 3235) - 0.5f), 3240 + i, 0.32f, 0.72f + 0.25f * rnd1(i, 3236), 1.0f, 2, 0.012f); }
	drop_stone(q, 5.35f, 5.45f, V(0.34f, 0.22f, 0.26f), 0.6f, 0.20f, -0.22f, 3261, 0.38f, 0.92f, 1.0f, 3, 0.020f); drop_stone(q, 6.55f, 8.25f, V(0.26f, 0.16f, 0.20f), -0.4f, 0.14f, 0.18f, 3262, 0.40f, 0.88f, 1.0f, 3, 0.016f);          // 泥舌头推着走的两块
	for (int i = 0; i < 40; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 3270), z = 1.75f + 8.1f * rnd1(i, 3271), r = 0.030f + 0.080f * std::pow(rnd1(i, 3272), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 3273)), r * (0.55f + 0.3f * rnd1(i, 3274)), r), 6.28f * rnd1(i, 3275), 0.4f * (rnd1(i, 3276) - 0.5f), 0.4f * (rnd1(i, 3277) - 0.5f), 3280 + i, 0.25f + 0.25f * rnd1(i, 3278), 0.65f + 0.3f * rnd1(i, 3279), 1.0f, 1, 0.0f);
	}
}
// 扯着没断的草根：从弯口沿上耷拉下来
static std::vector<std::vector<v3>> ROOT_AT; static std::vector<strand> ROOT;
static bool hang() {
	for (int i = 0; i < 11; i++) {
		const float s = 1.5f + (LIP.end() - 3.0f) * (i + 0.7f * rnd1(i, 3300)) / 11.0f, w = LIP.yaw(s), L = 0.16f + 0.16f * rnd1(i, 3301); const v3 c = LIP.pos(s); const float nx = -std::sin(w), nz = std::cos(w);
		std::vector<v3> q; const float y0 = lie(c.z) + 0.045f; for (int k = 0; k < 4; k++) { const float o = -0.10f + 0.075f * k + 0.03f * rnd1(i * 5 + k, 3302); q.push_back(V(c.x + o * nx + 0.05f * (rnd1(i * 5 + k, 3303) - 0.5f), y0 + 0.030f * (k == 1) - (k > 1 ? L * (k - 1) * 0.55f : 0.0f), c.z + o * nz)); }
		ROOT_AT.push_back(q);
	}
	for (size_t i = 0; i < ROOT_AT.size(); i++) ROOT.push_back({ROOT_AT[i].data(), 4, 0.0095f + 0.006f * rnd1((int)i, 3304), 0.0062f, 10, (int)i + 1});
	string_up(ROOT.data(), (int)ROOT.size(), 0.45f);
	return true;
}
static const bool HUNG = hang();
static float extra(v3 p, int* k) { *k = 10; return cords(p).d; }
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.06f, 0.055f, 0.05f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "verge_skin.hpp"
