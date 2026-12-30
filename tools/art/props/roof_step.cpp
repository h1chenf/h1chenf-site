// 洞顶·一级一级断上去的平顶：岩层差不多是平的，当中从底下往上掉了两层，一直通到后头：左边两层断在一处，是一人来高的一大级；右边一层比一层短，是两小级。
// 右边最底下那层石板四拃厚，让上头压得从当中折断，两半往下塌成一个浅“人”字倒过来，茬口上头挤死了，谁也掉不下来；石板跟上头那层之间空出一道缝，后头的光从这儿漏过来，缝里卡着几块碎石头。
// 八米二宽，y = 0 就是路面：底面四米一到五米三，折下来最低的地方三米八。往外盖到路的前沿（z = 1.4），往里到 z = -3.2。顶上、后头、两头都插进黑里，不好看也不用看。
#include "core.hpp"
static const box BOX = {{-4.30f, 3.44f, -3.40f}, {4.30f, 7.24f, 1.86f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.30f
#include "cave_scan.hpp"

static float bed(v3 p) { return p.y + 0.075f * p.x - 0.075f * p.z + 0.050f * gn(p * 0.45f, 71) + 0.016f * gn(p * 1.9f, 72); }          // 往里低一点，镜头才看得见底面
// 从下往上：空、头一层、软、二层、软、三层、软、最上头
static const layer LAY[] = {{4.36f, false}, {4.80f, false}, {4.87f, true}, {5.44f, false}, {5.53f, true}, {6.24f, false}, {6.33f, true}, {40.0f, false}};
static const float FZ[] = {0.0f, 1.24f, 0.86f, 1.42f, 0.96f, 1.16f, 0.72f, 0.86f};          // 前沿到哪儿
//                             空     一      软     二     软   三 …：当中掉了的那个口子，左沿、右沿在前沿上的 x，越往里收得越窄
static const float XL[] = {0.0f, -2.80f, -2.74f, -2.56f, -2.50f, 9.0f, 9.0f, 9.0f};
static const float XR[] = {0.0f,  0.98f,  0.84f, -0.32f, -0.46f, -9.0f, -9.0f, -9.0f};
static const float EL[] = {0.0f, -3.92f, -3.72f, -4.04f, -3.80f, -3.74f, -3.56f, -4.00f}, ER[] = {0.0f, 4.04f, 3.86f, 3.82f, 3.66f, 4.02f, 3.80f, 3.72f};          // 两头每一层断的地方不齐，露出来也不是一刀切
static float cutout(v3 w, int i, float run, float amp, int s) {                      // 前沿一截一截，进出不一
	float q = w.x / run + 3.7f * i + 0.12f * gn(V(w.x * 2.0f, w.y * 3.0f, 0.3f), s);
	auto edge = [&](int k) { return k + 0.70f * (rnd1(k, s + i) - 0.5f) + 0.8f * (w.y - 5.0f) * (rnd1(k, s + 10 + i) - 0.5f); };
	int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
	const float e0 = q - edge(k), e1 = edge(k + 1) - q;
	return amp * (rnd1(k, s + 20 + i) - 0.55f) + 0.30f * (rnd1(k, s + 30 + i) - 0.5f) * (e0 - e1) * 0.5f * run - 0.045f * bell(std::fmin(e0, e1) * run, 0.020f);
}
static inline v3 stir(v3 p) { return p + V(gn(p * 0.9f, 1), 0.4f * gn(p * 0.9f + V(31, 0, 0), 2), gn(p * 0.9f + V(0, 47, 0), 3)) * 0.09f; }
static inline v3 chip(v3 w, float b) { return V(w.x - 0.4f * w.y + 0.050f * gn(w * 2.7f, 273) + 0.018f * gn(w * 9.0f, 274), b + 0.045f * gn(w * 3.1f, 271) + 0.016f * gn(w * 9.0f, 272), w.z + 0.35f * w.x + 0.05f * gn(w * 3.0f, 275)); }
static float under(v3 w, float amp, float pit, int s) { const shard c = shards(w.x, w.z, -4.4f, -3.4f, 4.4f, 1.8f, 8, s, 0.25f, 0.1f, [](float, float, float a, float e) { return step01(1.2f, 0.5f, std::fmin(a, e)); }); return shard_out(c, w.x, w.z, amp, 0.30f, -pit, -0.025f); }
static float lost(v3 w, float run, int s) {                                          // 底边一截一截的：有的段底下掉了，返回往上缩几成
	const float q = (w.x + 0.22f * w.z + 0.05f * gn(w * 2.9f, s)) / run;
	auto edge = [&](int k) { return k + 0.66f * (rnd1(k, s) - 0.5f); };
	int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
	const float a = sqr(rnd1(k, s + 7)), t = (q - edge(k)) / (edge(k + 1) - edge(k)) - 0.5f;
	return sat(a + 0.35f * a * t * (rnd1(k, s + 9) < 0.5f ? 1.0f : -1.0f));
}
static inline float jag_of(v3 w, float b) { return 0.10f * strata(b, w, 0.28f, 33, 1.0f) + 0.038f * strata(b, w, 0.10f, 34, 0.7f); }
static inline float lump_of(v3 w) { return 0.060f * facets(w * V(1, 0.8f, 1), 0.46f, 35) + 0.022f * facets(w, 0.18f, 36); }

// ---------------- 压折了的那层石板：两头搭在 A、B，断在 BREAK ----------------
static const float A = 1.12f, B = 3.60f, BREAK = 2.30f, LO = 4.36f, HI = 4.79f;
static const float SWAY[2] = {0.250f, -0.226f};
static v3 unbent(v3 p, int s) {                                                      // 现在的一点，没塌下来的时候在哪。s 是 0 左 1 右
	const v3 piv = s ? V(B, HI - 0.075f * B, 0.0f) : V(A, HI - 0.075f * A, 0.0f), q = p - piv; const float c = std::cos(SWAY[s]), n = std::sin(SWAY[s]), t = s ? -0.026f : 0.040f;          // 前后也歪着一点
	const v3 u = V(c * q.x - n * q.y, n * q.x + c * q.y, q.z);
	return piv + V(u.x, u.y + t * u.z, u.z - t * u.y);
}
static float half(v3 p, int s) {
	const v3 q = unbent(p, s), w = stir(q); const float b = bed(w);
	if (b < LO - 0.35f || b > HI + 0.35f) return std::fmax(LO - 0.2f - b, b - HI - 0.2f) * 0.8f;
	const float jag = jag_of(w, b), lump = lump_of(w), t = (b - LO) / (HI - LO);
	const float front = (w.z - (s ? 1.02f : 1.20f) - cutout(w, 5 + s, 0.88f, 0.26f, 300)) * 0.92f + 0.8f * jag + lump;
	const float cut = w.x - BREAK - 0.07f * facets(w * V(1, 1, 0.45f), 0.20f, 301) - 0.05f * strata(b, w, 0.11f, 302, 0.7f) - 0.10f * gn(V(w.z * 1.7f, b * 1.4f, 0.2f), 303);          // 茬口：上半截直着断，下半截崩掉一块斜的
	const float side = s ? -cut + 0.004f + 0.24f * sqr(step01(0.62f, 0.10f, t)) * step01(-0.6f, 0.2f, w.z) : cut + 0.004f + 0.06f * step01(0.4f, 0.0f, t);
	const float end = s ? w.x - B - 0.06f + 0.6f * jag : A + 0.02f - w.x + 0.6f * jag;
	const float top = b - HI + 0.035f * facets(w * V(1, 0.5f, 1), 0.36f, 304) + 0.02f, bot = LO + under(w, 0.05f, 0.10f, 67 + s) - b;
	return smax(smax(top, bot * 0.9f, 0.012f), std::fmax(front, std::fmax(side, end) * 0.95f), 0.012f);
}
static const fallen F[] = {                                                          // 卡在缝里的碎石头：都滚到最低的地方了
	{{2.24f, 4.47f, 0.52f}, {0.150f, 0.070f, 0.120f},  0.35f,  0.10f, -0.20f, 1, 0.012f},
	{{1.98f, 4.50f, 0.10f}, {0.110f, 0.058f, 0.100f}, -0.60f,  0.20f,  0.24f, 2, 0.010f},
	{{2.50f, 4.45f, 0.72f}, {0.075f, 0.042f, 0.060f},  0.90f, -0.15f,  0.30f, 3, 0.008f},
	{{1.74f, 4.55f, 0.76f}, {0.090f, 0.032f, 0.070f},  0.20f,  0.12f,  0.20f, 4, 0.008f},
	{{2.68f, 4.47f, 0.20f}, {0.090f, 0.050f, 0.080f}, -0.30f,  0.00f, -0.15f, 5, 0.008f},
};
static float rocks(v3 p) {
	const v3 w = stir(p); const float b = bed(w), jag = jag_of(w, b), lump = lump_of(w);
	float d = pile(b, LAY, [&](int i) {
		if (i == 0) return 9.0f;
		const float front = (w.z - FZ[i] - cutout(w, i, i == 3 ? 1.30f : 1.05f, 0.30f, 100)) * 0.92f + 0.8f * jag + lump, in = FZ[i] - w.z;
		const float ends = 0.92f * std::fmax(EL[i] - w.x, w.x - ER[i]) + 0.10f * w.z + jag + 1.3f * lump;
		if (i > 4) return std::fmax(front, ends);
		const float wave = 0.12f * gn(V(w.z * 1.1f, i * 3.1f, 0.7f), 41), k = LAY[i].hi - b;                 // k：离这一层的顶多远。断面斜着仰起来，底下先掉
		float left = (w.x - XL[i] - 0.08f * in + 0.34f * k + wave) * 0.93f + jag + 1.3f * lump;
		float right = (XR[i] - 0.07f * in - w.x + 0.44f * k + wave) * 0.90f + jag + 1.3f * lump;
		if (i < 3) {                                                                     // 右边头一层：两头剩下的茬，当中是折了的那块，另外算
			const float stub = std::fmin(std::fmax(right, w.x - A + 0.02f + 0.5f * jag), B + 0.06f - w.x + 0.5f * jag);
			right = i == 1 ? stub : std::fmin(std::fmax(right, w.x - A + 0.20f), B + 0.20f - w.x);
		}
		const float m = std::fmax(std::fmin(left, right), ends);
		return std::fmax(front, m) + shed(chip(w, b) + V(0.37f * i, 0, 0), std::fabs(front - m), V(0.34f, 0.22f, 0.30f), 221 + i, 0.40f, 0.50f, 0.15f);
	});
	// 露出来的底面：一片片掉过，底边一截一截的
	const int on = b < 4.84f ? 0 : b < 5.49f ? 1 : 2; const float low = LAY[2 * on].hi;
	const int j = 2 * on - 1; const float in = on ? FZ[j] - w.z : 0.0f;
	const float gap = on == 0 ? 1.0f : std::fmax(w.z - FZ[j], on == 1 && w.x > A - 0.1f && w.x < B + 0.1f ? 1.0f : std::fmin(w.x - XL[j] - 0.08f * in, XR[j] - 0.07f * in - w.x));
	const float open = on == 0 ? 1.0f : step01(-0.06f, 0.16f, gap);
	if (b < low + 0.40f) d = smax(d, (low - 0.45f * (1.0f - open) + open * (under(w, 0.09f, 0.11f, 57 + 10 * on) + (on == 0 ? 0.22f : 0.18f) * lost(w, on == 0 ? 1.05f : 1.30f, 401 + 20 * on)) - b) * 0.88f, 0.015f);
	if (p.x > A - 0.5f && p.y < 5.2f) { d = std::fmin(d, std::fmin(half(p, 0), half(p, 1))); for (const fallen& f : F) d = std::fmin(d, fallen_d(p, f)); }
	d = smax(d, -3.22f - p.z, 0.03f);
	d = smax(d, bed(p) - 6.86f + 0.09f * facets(p * V(1, 0.3f, 1), 0.7f, 74), 0.03f);
	return std::fmax(d, std::fabs(p.x) - 4.16f);
}
static float shape(v3 p) { return rocks(p); }
static v3 turned(v3 p, v3& n) { return follow(F, p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.80f, 0.78f, 3.0f, 21.4f, 8.7f, 1.1f, 0.5f); return c; }          // 跟洞壁、洞口同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.20f, 0.85f, 0.0f, 2.2f, 0.4f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return 1.0f; }
extern "C" void prepare() {
	const float c = DRY ? 0.032f : QUICK ? 0.026f : 0.019f;
	fill(G, BOX.lo, BOX.hi, c, rocks, 2.4f);
	redistance(G, 4);
	if (DRY) { keep_big(G, 0.004f, 60); return; }
	knock(G, QUICK ? 420 : 640, 0.032f, 0.14f, 5, [&](v3 p, v3 n) { return n.y < 0.5f ? 1.0f : 0.0f; });
	field big = G;
	const float f = QUICK ? 0.0155f : 0.0105f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	knock(G, QUICK ? 500 : 900, 0.017f, 0.075f, 7, [&](v3 p, v3 n) { return n.y < 0.5f ? 0.6f : 0.0f; }, true);
	keep_big(G, 0.004f, 60);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) {                                                          // 折断的茬口、当中掉了的那几面
	const float b = bed(p); float m = 9.0f;
	if (p.x > A && b < 5.2f) for (int s = 0; s < 2; s++) { const v3 q = unbent(p, s); if (bed(q) > LO - 0.06f && bed(q) < HI + 0.04f) m = std::fmin(m, std::fabs(q.x - BREAK - (s ? 0.08f : 0.0f))); }
	return std::fmax(0.85f * step01(0.24f, 0.10f, m), 0.50f * step01(-0.05f, 0.3f, gn(p * 0.9f, 91)) * step01(5.55f, 5.40f, b) * step01(-2.0f, -1.6f, p.x) * step01(0.9f, 0.5f, p.x));
}
static const crack CRACK[] = {{norm(V(0.93f, -0.18f, 0.25f)), -3.55f, 0.05f, 0.9f, 141}, {norm(V(0.90f, 0.26f, -0.2f)), 1.16f, 0.05f, 0.8f, 151}, {norm(V(0.95f, 0.10f, 0.3f)), 3.55f, 0.05f, 0.8f, 161}};
static const seam SEAM[] = {{4.62f, 0.020f, 0.020f, 171}, {5.20f, 0.022f, 0.020f, 177}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -2.72f, 0.09f, 5.4f, 4.2f, 1}, {1, -2.44f, 0.030f, 5.3f, 4.2f, 2}, {1, 0.74f, 0.07f, 5.4f, 4.2f, 3}, {1, 3.42f, 0.05f, 5.3f, 4.1f, 4}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat((0.65f * step01(0.02f, 0.32f, gn(p * V(1.1f, 0.5f, 1.1f), 221)) + 0.30f * gn(p * V(4.0f, 1.0f, 4.0f), 222)) * (1.0f - 0.7f * fresh(p))); }
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.9f;
static const float PITS = 0.2f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
