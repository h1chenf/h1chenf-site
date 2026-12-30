// 洞顶·往右越压越低的：岩层自己就往右斜下去，越往右越陡；下头几层又从左往右一层一层还没掉，所以越往右剩得越多、压得越低。
// 前头一条底边、后头一条更低的底边，两条斜线往右收拢，人往右走，头顶一点一点压下来。
// 底下那层厚石板揭起一片皮，一头已经耷拉下来；上头一层当中掉下来一块，掉了一拃卡住了。
// 八米四宽，y = 0 就是路面：路上左头高五米二，右头两米五，低过三米六的不到四米。往外盖到路的前沿（z = 1.4），往里到 z = -3.2。顶上、后头、两头都插进黑里，不好看也不用看。
#include "core.hpp"
static const box BOX = {{-4.44f, 1.50f, -3.40f}, {4.44f, 7.30f, 1.86f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.30f
#include "cave_scan.hpp"

static inline float fall_(float x) { return 0.235f * x + 0.010f * x * x; }             // 岩层往右沉多少：左头九度，跟外头的山一样；右头十八度
static float bed(v3 p) { return p.y + fall_(p.x) - 0.09f * p.z + 0.055f * gn(p * 0.45f, 71) + 0.016f * gn(p * 1.9f, 72); }          // 往里还低一点，镜头才看得见底面
// 从下往上：空、后头那层、软、厚的、软、上一层、软、上二、软、最上头
static const layer LAY[] = {{3.36f, false}, {3.67f, false}, {3.75f, true}, {4.34f, false}, {4.44f, true}, {5.10f, false}, {5.19f, true}, {5.92f, false}, {6.02f, true}, {40.0f, false}};
static const float FZ[] = {0.0f, -1.44f, -1.70f, 1.16f, 0.72f, 1.40f, 0.92f, 1.10f, 0.66f, 0.80f};          // 前沿到哪儿
static const float LX[] = {0.0f, -1.50f, -1.52f, 0.06f, 0.10f, -9.0f, -9.0f, -9.0f, -9.0f, -9.0f};            // 左头断在哪儿（在前沿上）
static const float LS[] = {0.0f,  0.95f,  0.95f, 0.86f, 0.86f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f};                 // 断的那条边往左后斜：越往里越靠左
static const float LB[] = {0.0f,  1.70f,  0.50f, 1.05f, 0.40f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f};                 // 断面斜着仰起来几成：底下先掉，上头还连着，不是一块块伸出来的木板
static const float RX[] = {0.0f,  4.40f,  4.30f, 4.22f, 4.05f, 4.12f, 3.92f, 3.98f, 3.80f, 3.70f};            // 右头断在哪儿
static float cutout(v3 w, int i, float run, float amp, int s) {                      // 前沿一截一截，进出不一
	float q = w.x / run + 3.7f * i + 0.12f * gn(V(w.x * 2.0f, w.y * 3.0f, 0.3f), s);
	auto edge = [&](int k) { return k + 0.70f * (rnd1(k, s + i) - 0.5f) + 0.8f * (w.y - 4.0f) * (rnd1(k, s + 10 + i) - 0.5f); };
	int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
	const float e0 = q - edge(k), e1 = edge(k + 1) - q;
	return amp * (rnd1(k, s + 20 + i) - 0.55f) + 0.30f * (rnd1(k, s + 30 + i) - 0.5f) * (e0 - e1) * 0.5f * run - 0.045f * bell(std::fmin(e0, e1) * run, 0.020f);
}
static inline v3 stir(v3 p) { return p + V(gn(p * 0.9f, 1), 0.4f * gn(p * 0.9f + V(31, 0, 0), 2), gn(p * 0.9f + V(0, 47, 0), 3)) * 0.09f; }
static inline v3 chip(v3 w, float b) { return V(w.x - 0.4f * w.y + 0.050f * gn(w * 2.7f, 273) + 0.018f * gn(w * 9.0f, 274), b + 0.045f * gn(w * 3.1f, 271) + 0.016f * gn(w * 9.0f, 272), w.z + 0.35f * w.x + 0.05f * gn(w * 3.0f, 275)); }
// 底面：一片一片掉下来过，高低错开
static float under(v3 w, float amp, float pit, int s) { const shard c = shards(w.x, w.z, -4.6f, -3.4f, 4.6f, 1.8f, 8, s, 0.25f, 0.1f, [](float, float, float a, float e) { return step01(1.2f, 0.5f, std::fmin(a, e)); }); return shard_out(c, w.x, w.z, amp, 0.30f, -pit, -0.025f); }
// 底边一截一截的：竖缝把石板切成段，有的段底下整块掉了。返回往上缩几成（0 到 1），多数不缩
static float lost(v3 w, float run, int s) {
	const float q = (w.x + 0.22f * w.z + 0.05f * gn(w * 2.9f, s)) / run;
	auto edge = [&](int k) { return k + 0.66f * (rnd1(k, s) - 0.5f); };
	int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
	const float a = sqr(rnd1(k, s + 7)), t = (q - edge(k)) / (edge(k + 1) - edge(k)) - 0.5f;
	return sat(a + 0.35f * a * t * (rnd1(k, s + 9) < 0.5f ? 1.0f : -1.0f));
}
// 上一层掉了一拃的那块：左右两条竖缝当中
static float plug(v3 w) { return std::fabs(dot(w - V(-2.50f, 4.9f, 0.0f), norm(V(1.0f, -0.16f, 0.22f)))) - 0.50f - 0.05f * facets(w * V(1, 0.6f, 1), 0.4f, 301) - 0.03f * gn(w * 2.3f, 302); }
// 厚石板底下揭起来的那片皮：平面上多大一片
static float peel(v3 w) {
	const float a = 0.05f * facets(w * V(1, 0.2f, 1), 0.36f, 305) + 0.03f * gn(w * V(3.1f, 0, 3.1f), 306);
	return std::fmax(std::fmax(1.32f - w.x + 0.25f * (w.z - 0.8f), w.x - 3.02f + 0.18f * w.z), std::fmax(0.12f - w.z - 0.10f * (w.x - 2.0f), w.z - 1.30f)) + a;
}
static float stack(v3 p, int from, int to) {
	const v3 w = stir(p); const float b = bed(w), jag = 0.10f * strata(b, w, 0.30f, 33, 1.0f) + 0.038f * strata(b, w, 0.10f, 34, 0.7f), lump = 0.060f * facets(w * V(1, 0.8f, 1), 0.46f, 35) + 0.022f * facets(w, 0.18f, 36);
	return pile(b, LAY, [&](int i) {
		if (i == 0 || i < from || i > to) return 9.0f;
		const float front = (w.z - FZ[i] - cutout(w, i, i == 5 ? 1.35f : 1.05f, 0.30f, 100)) * 0.92f + 0.8f * jag + lump;
		const float left = (LX[i] + LS[i] * (w.z - FZ[i]) - w.x + 0.12f * gn(V(w.z * 1.1f, i * 3.1f, 0.7f), 41) - LB[i] * (b - LAY[i].hi)) / std::sqrt(1.0f + LS[i] * LS[i] + LB[i] * LB[i]) + jag + 1.4f * lump;
		const float right = 0.94f * (w.x - RX[i]) + 0.22f * (b - LAY[i].hi) + 0.10f * gn(V(w.z * 1.3f, i * 2.3f, 0.2f), 42) + 0.8f * jag + lump;
		const float m = std::fmax(left, right);
		return std::fmax(front, m) + shed(chip(w, b) + V(0.37f * i, 0, 0), std::fabs(front - m), V(0.34f, 0.22f, 0.30f), 221 + i, 0.40f, 0.50f, 0.15f);
	});
}
static float rocks(v3 p) {
	const v3 w = stir(p); const float b = bed(w);
	float d = stack(p, 1, 9);
	// 底面：后头那层、厚的、上一层各自一片片掉过
	const int on = b < 3.71f ? 0 : b < 4.39f ? 1 : 2; const float low = LAY[2 * on].hi;
	// 底下还有石头接着的地方不露底面
	const float open = on == 0 ? 1.0f : on == 1 ? step01(-1.66f, -1.34f, w.z) : step01(-0.10f, 0.14f, std::fmax(w.z - FZ[3], (LX[3] + LS[3] * (w.z - FZ[3]) - w.x) / 1.32f));
	if (b < low + 0.45f) d = smax(d, (low - 0.45f * (1.0f - open) + open * (under(w, 0.10f, 0.12f, 57 + 10 * on) + (on == 0 ? 0.24f * lost(w, 0.95f, 401) : on == 1 ? 0.26f * lost(w, 1.25f, 421) * step01(1.3f, 0.9f, w.x + 0.3f * w.z) : 0.20f * lost(w, 1.10f, 441))) - b) * 0.88f, 0.015f);
	// 揭起来的那片皮：石板底下空出一片，皮绕着右头往下耷拉
	const float pe = peel(w);
	d = smax(d, -std::fmax(pe - 0.012f, b - 3.900f), 0.008f);
	const v3 hinge = V(3.02f, 2.95f, 0.6f), r = p - hinge; const float an = 0.150f, tw = 0.06f;
	const v3 u = V(std::cos(an) * r.x - std::sin(an) * r.y, std::sin(an) * r.x + std::cos(an) * r.y + tw * r.z, r.z) + hinge, wu = stir(u);
	const float bu = bed(wu);
	d = std::fmin(d, smax(peel(wu) + 0.03f * strata(bu, wu, 0.045f, 307, 0.5f), std::fmax(bu - 3.882f + 0.012f * facets(wu, 0.2f, 308), 3.765f - bu + 0.016f * facets(wu, 0.26f, 309) + 0.02f * step01(-0.2f, 0.0f, peel(wu))), 0.008f));
	// 掉下来卡住的那块
	if (std::fabs(p.x + 2.5f) < 1.0f && b > 3.9f && b < 5.4f) {
		d = std::fmax(d, -std::fmax(std::fmax(plug(w) - 0.016f, -1.90f - w.z), std::fmax(b - 5.12f, 4.42f - b)));          // 后头留一截实的，不然从边上漏光
		const v3 q = into(p - V(-2.5f, 4.9f, 0.6f), 0.02f, 0.025f, 0.045f) + V(-2.5f, 4.9f, 0.6f) + V(0.02f, 0.175f, -0.07f), wq = stir(q); const float bq = bed(wq);
		d = std::fmin(d, smax(std::fmax(stack(q, 5, 5), plug(wq) + 0.012f), std::fmax(std::fmax(bq - 5.09f, -1.88f - wq.z), 4.44f + under(wq, 0.10f, 0.12f, 77) - bq), 0.02f));
	}
	d = smax(d, -3.22f - p.z, 0.03f);
	d = smax(d, bed(p) - 6.75f + 0.09f * facets(p * V(1, 0.3f, 1), 0.7f, 74), 0.03f);
	return std::fmax(d, -4.22f - p.x);
}
static float shape(v3 p) { return rocks(p); }
static v3 turned(v3 p, v3& n) { return facing(p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.80f, 0.78f, -6.0f, 15.2f, 5.3f, 1.1f, 0.5f); return c; }          // 跟洞壁、洞口同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.20f, 0.85f, 0.0f, 0.9f, 2.6f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return 1.0f; }
extern "C" void prepare() {
	const float c = DRY ? 0.036f : QUICK ? 0.030f : 0.022f;
	fill(G, BOX.lo, BOX.hi, c, rocks, 2.4f);
	redistance(G, 4);
	if (DRY) { keep_big(G, 0.02f, 300); return; }
	knock(G, QUICK ? 420 : 640, 0.034f, 0.15f, 5, [&](v3 p, v3 n) { return n.y < 0.5f ? 1.0f : 0.0f; });
	field big = G;
	const float f = QUICK ? 0.017f : 0.0115f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	knock(G, QUICK ? 500 : 900, 0.018f, 0.080f, 7, [&](v3 p, v3 n) { return n.y < 0.5f ? 0.6f : 0.0f; }, true);
	keep_big(G, 0.02f, 300);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) {                                                          // 断的地方：揭了皮的底面、掉了一拃的那块旁边、左头的断面
	const float b = bed(p);
	const float a = step01(0.10f, -0.05f, peel(p)) * step01(4.0f, 3.9f, b) * 0.75f, c = 0.6f * step01(0.16f, 0.05f, std::fabs(plug(p))) * step01(4.2f, 4.45f, b) * step01(5.3f, 5.1f, b);
	return std::fmax(std::fmax(a, c), 0.45f * step01(-0.05f, 0.3f, gn(p * 0.9f, 91)) * step01(1.2f, 0.2f, p.x) * step01(4.5f, 4.3f, b));
}
static const crack CRACK[] = {{norm(V(0.93f, -0.18f, 0.25f)), 1.62f, 0.05f, 0.9f, 141}, {norm(V(0.90f, 0.26f, -0.2f)), 4.05f, 0.05f, 0.8f, 151}, {norm(V(0.95f, 0.10f, 0.3f)), -0.55f, 0.05f, 0.8f, 161}};
static const seam SEAM[] = {{4.02f, 0.022f, 0.022f, 171}, {4.80f, 0.022f, 0.020f, 177}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, 1.02f, 0.09f, 4.9f, 3.0f, 1}, {1, 1.24f, 0.030f, 4.8f, 3.0f, 2}, {1, -1.30f, 0.07f, 5.7f, 4.3f, 3}, {1, 3.10f, 0.05f, 4.2f, 2.4f, 4}};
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
