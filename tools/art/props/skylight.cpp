// 洞顶·塌开的天窗：几层岩石压着的洞顶，当中塌透了一道口，下小上大，往左上敞着。左边一级一级退上去，正面、侧面都是直着断的，压在黑里，只有每一级的边上接着一道光；右边一层比一层往外探。
// 口子一直通到后头，不留横着的台子（留了就像一块板子横飘在光里），只有左后头还剩半圈。树的老根从右边的口沿上挂下来，几根穿过亮处，最长的一根垂到人头顶上；有两根是断的。
// 四米三宽，原点在最长那条根的尖底下，洞顶的底面大约在 1.0。两头是齐的，接着垫黑石头。
#include "core.hpp"
static const box BOX = {{-2.24f, -0.06f, -1.76f}, {2.24f, 2.72f, 1.10f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.30f
#include "cave_scan.hpp"

static float bed(v3 p) { return p.y + 0.125f * p.x + 0.05f * gn(p * 0.6f, 71) + 0.015f * gn(p * 2.1f, 72); }
// 从下往上：厚的、软、厚的、软、最上头
static const layer LAY[] = {{0.94f, false}, {1.46f, false}, {1.57f, true}, {2.06f, false}, {2.14f, true}, {40.0f, false}};
static const v3 SLANT = norm(V(0.58f, 0.71f, 0.39f));                               // 台子的断面朝这边，光正好落在上头
static inline float slant(v3 p, float x, float y, float z) { return dot(SLANT, p - V(x, y, z)); }

// ---------------- 岩石 ----------------
//                              空     厚一   软     厚二   软     上
static const float LX[] = { 0.00f, -0.92f, -1.26f, -1.18f, -1.62f, -1.50f};         // 左边那几层的右头
static const float RX[] = { 0.00f,  0.98f,  1.20f,  0.84f,  1.10f,  0.70f};         // 右边那几层的左头：越往上越往外探
static const float FL[] = { 0.00f,  0.70f,  0.34f,  0.52f,  0.24f,  0.62f};         // 左边正面
static const float FR[] = { 0.00f,  0.56f,  0.26f,  0.74f,  0.40f,  0.66f};         // 右边正面
static const float BZ[] = { 0.00f, -0.50f, -0.80f, -0.56f, -1.10f, -0.94f};         // 后头那几层的前沿（在这一层的底上）
static const float EX[] = { 0.00f,  2.00f,  1.84f,  2.08f,  1.90f,  1.96f};         // 两头每一层断的地方不齐
static float cutout(v3 w, int i, float run, float amp, int s) {                      // 断面一截一截，进出不一
	float q = w.x / run + 3.7f * i + 0.12f * gn(V(w.x * 2.0f, w.y * 3.0f, 0.3f), s);
	auto edge = [&](int k) { return k + 0.70f * (rnd1(k, s + i) - 0.5f) + 0.8f * w.y * (rnd1(k, s + 10 + i) - 0.5f); };
	int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
	const float e0 = q - edge(k), e1 = edge(k + 1) - q;
	return amp * (rnd1(k, s + 20 + i) - 0.55f) + 0.30f * (rnd1(k, s + 30 + i) - 0.5f) * (e0 - e1) * 0.5f * run - 0.045f * bell(std::fmin(e0, e1) * run, 0.020f);
}
static float rocks(v3 p) {
	const v3 w = p + V(gn(p * 1.2f, 1), 0.4f * gn(p * 1.2f + V(31, 0, 0), 2), gn(p * 1.2f + V(0, 47, 0), 3)) * 0.07f;
	const float b = bed(w), jag = 0.09f * strata(b, w, 0.26f, 33, 0.9f) + 0.035f * strata(b, w, 0.09f, 34, 0.6f), lump = 0.055f * facets(w * V(1, 0.8f, 1), 0.42f, 35) + 0.020f * facets(w, 0.17f, 36);
	float d = pile(b, LAY, [&](int i) {
		if (i == 0) return 9.0f;                                                       // 洞顶底下是空的
		const float step_ = 0.16f * gn(V(w.z * 1.1f, i * 3.1f, 0.7f), 41);
		// 断头别是方的，像切下来的面包：每一层的上角、下角都崩掉一块，软的那两层不用
		const float lo = LAY[i - 1].hi, thick = std::fmin(LAY[i].hi, 2.60f) - lo, t = (b - lo) / thick, hard = LAY[i].soft ? 0.0f : 1.0f;
		const float nl = hard * 0.80f * snub(t, thick, w, i, 433), cone = thick * std::fmax(0.0f, 0.86f - t + 0.25f * gn(w * 2.1f, 443)), nr = i == 1 ? 1.35f * cone : hard * 0.95f * snub(t, thick, w, i, 434), ne = i == 1 ? 0.30f * cone : 0.0f;          // 吊在最底下的那块上宽下窄，两头都是斜着断的
		const float left = std::fmax(0.12f * slant(w, LX[i] + step_, 0.5f * (LAY[i - 1].hi + std::fmin(LAY[i].hi, 2.7f)) - 0.125f * LX[i], 0.0f) + 0.86f * (w.x - LX[i] - step_ + 0.45f * (w.z - 0.1f) + nl) + jag + lump, (w.z - FL[i] - cutout(w, i, 0.92f, 0.24f, 100)) * 0.92f);
		const float right = std::fmax((RX[i] + 0.8f * step_ - w.x + 0.30f * (b - LAY[i - 1].hi) - 0.22f * (w.z - 0.1f) + nr) * 0.90f + 0.8f * jag + lump, (w.z - FR[i] - cutout(w, i, 0.80f, 0.24f, 200)) * 0.92f);
		const float ends = 0.92f * (std::fabs(w.x + 0.05f * (i & 1)) - EX[i] + ne) + 0.10f * w.z + jag + lump;
		if (i == 1) return std::fmax(std::fmin(left, right), ends);                    // 后头最底下那层整个塌没了，洞顶的边在这儿豁上去一截
		const float back = dot(w - V(0.2f, LAY[i - 1].hi, BZ[i]), norm(V(0.10f, 0.66f, 0.76f))) - 0.16f * gn(V(w.x * 1.0f, i * 2.7f, 0.2f), 43) + 0.7f * jag + lump;          // 后头的断面往后仰，天光正好摊在上头
		return std::fmax(ends, std::fmin(std::fmin(left, right), std::fmax(back, 0.90f * (w.x + 0.62f + 0.30f * (b - 1.9f)) + 0.12f * w.z + jag + lump)));          // 只在左后头剩半圈，当中和右后头是通的
	});
	// 洞顶的底面：一片一片掉下来过，高低错开
	const shard s = shards(w.x, w.z, -2.6f, -1.8f, 2.6f, 1.4f, 7, 67, 0.25f, 0.1f, [](float, float, float a, float c) { return step01(0.9f, 0.4f, std::fmin(a, c)); });
	const float under = LAY[0].hi + shard_out(s, w.x, w.z, 0.18f, 0.28f, -0.11f, -0.03f) + 0.38f * std::pow(step01(1.25f, 2.25f, std::fabs(p.x + 0.10f * gn(p * 1.6f, 75))), 1.4f);          // 两头往上收一点，旁边的洞顶压上来盖住
	d = smax(d, (under - b) * 0.88f, 0.02f);
	d = smax(d, -1.66f - p.z, 0.03f);
	d = smax(d, p.y - 2.52f + 0.07f * facets(p * V(1, 0.3f, 1), 0.5f, 74), 0.02f);
	return std::fmax(d, std::fabs(p.x) - 2.15f);
}

// ---------------- 老根 ----------------
struct root { std::vector<v3> p; std::vector<float> r; v3 lo, hi; };
static std::vector<root> ROOT;
static void sprout(v3 a, v3 dir, float length, float r0, float hang, float curl, uint32_t h, int fork, float cut) {       // 从哪儿钻出来、朝哪边、多长、多粗、多听话地往下垂、弯多少、岔几条、断在几成
	root o; const float ds = 0.035f; const int n = std::max(4, (int)(length / ds)); const float g = rnd(mixh(h + 1)) * 90.0f; v3 q = a;
	const int stop = cut > 0 ? (int)(cut * n) : n;
	for (int i = 0; i <= stop; i++) {
		const float t = (float)i / n;
		o.p.push_back(q); o.r.push_back(std::fmax(0.0068f, r0 * std::pow(1.0f - t, 0.75f) * (1.0f + 0.22f * gn(V(t * length * 7.0f, g, 0.3f), 611))));
		dir = norm(mix(dir, V(0, -1, 0), hang) + V(gn(V(t * length * 2.2f, g, 1.3f), 612), 0.35f * gn(V(t * length * 2.2f, g, 5.3f), 613), 0.8f * gn(V(t * length * 2.2f, g, 9.3f), 614)) * curl);
		q = q + dir * ds;
		if (fork > 0 && i > 3 && i < stop - 4 && rnd(mixh(h + 50 + i)) < 3.2f / n) { fork--; const float s = rnd(mixh(h + 90 + i)) < 0.5f ? -1.0f : 1.0f; sprout(q, norm(dir + V(0.9f * s, 0.1f, 0.4f * s)), length * (1.0f - t) * mix(0.35f, 0.75f, rnd(mixh(h + 130 + i))), o.r.back() * 0.62f, hang, curl * 1.2f, mixh(h + 170 + i), 0, 0.0f); }
	}
	o.lo = o.hi = o.p[0]; for (v3 c : o.p) { o.lo = V(std::fmin(o.lo.x, c.x), std::fmin(o.lo.y, c.y), std::fmin(o.lo.z, c.z)); o.hi = V(std::fmax(o.hi.x, c.x), std::fmax(o.hi.y, c.y), std::fmax(o.hi.z, c.z)); }
	ROOT.push_back(o);
}
static bool plant() {
	sprout(V( 0.84f, 2.34f,  0.20f), V(-0.98f,  0.16f, 0.12f), 3.05f, 0.040f, 0.060f, 0.13f, 13, 4, 0.0f);     // 最长的一根，从右边口沿绕出来，一直垂到底
	sprout(V( 0.98f, 2.12f, -0.16f), V(-0.97f, -0.02f, 0.10f), 1.90f, 0.027f, 0.075f, 0.17f, 23, 3, 0.0f);
	sprout(V( 0.98f, 1.58f,  0.34f), V(-0.85f,  0.05f, 0.40f), 1.05f, 0.021f, 0.130f, 0.22f, 37, 1, 0.0f);
	sprout(V( 0.92f, 2.36f, -0.46f), V(-0.98f,  0.10f, 0.05f), 1.90f, 0.031f, 0.055f, 0.15f, 41, 2, 0.50f);    // 断了的
	sprout(V(-1.50f, 2.06f,  0.10f), V( 0.90f,  0.05f, 0.25f), 1.50f, 0.024f, 0.050f, 0.18f, 53, 2, 0.0f);     // 左边台子上爬下来的
	sprout(V(-1.22f, 1.54f,  0.26f), V( 0.85f, -0.05f, 0.35f), 0.95f, 0.017f, 0.120f, 0.22f, 61, 1, 0.0f);
	sprout(V( 0.30f, 2.30f, -0.96f), V(-0.30f, -0.10f, 0.90f), 1.30f, 0.023f, 0.110f, 0.18f, 71, 1, 0.60f);    // 后头的，断了
	return true;
}
static const bool PLANTED = plant();
static float roots(v3 p, float* along = nullptr, float* thick = nullptr) {
	float d = 9.0f;
	for (const root& o : ROOT) {
		const float bx = std::fmax(std::fmax(o.lo.x - p.x, p.x - o.hi.x), 0.0f), by = std::fmax(std::fmax(o.lo.y - p.y, p.y - o.hi.y), 0.0f), bz = std::fmax(std::fmax(o.lo.z - p.z, p.z - o.hi.z), 0.0f), far = std::sqrt(bx * bx + by * by + bz * bz);
		if (far > 0.09f) { d = std::fmin(d, far - 0.045f); continue; }
		for (size_t i = 0; i + 1 < o.p.size(); i++) {
			const v3 c = p - o.p[i]; if (dot(c, c) > 0.04f && d < 0.12f) continue;
			float t; const float e = seg(p, o.p[i], o.p[i + 1], o.r[i], o.r[i + 1], &t);
			if (e < d) { d = e; if (along) { *along = (i + t) * 0.035f; *thick = mix(o.r[i], o.r[i + 1], t); } }
		}
	}
	return d;
}
static float shape(v3 p) { return smin(rocks(p), roots(p), 0.010f); }
static v3 turned(v3 p, v3& n) { return facing(p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.70f, 0.75f, 4.0f, 9.7f, 13.1f, 1.0f, 0.5f); return c; }          // 跟洞壁、洞口同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.20f, 0.85f, 0.0f, 1.4f, 0.7f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return step01(0.004f, 0.030f, roots(p)); }                                                                 // 根上不贴石头的纹
extern "C" void prepare() {
	const float c = QUICK ? 0.0125f : 0.0080f;
	auto rock = [](v3 p) { return step01(0.02f, 0.05f, roots(p)); };
	fill(G, BOX.lo, BOX.hi, c, rocks, 2.4f);
	redistance(G, 4);
	if (!DRY) {
		knock(G, QUICK ? 200 : 320, 0.026f, 0.11f, 5, [&](v3 p, v3 n) { return rock(p); });
		knock(G, QUICK ? 200 : 400, 0.013f, 0.055f, 7, [&](v3 p, v3 n) { return 0.5f * rock(p); }, true);
	}
	keep_big(G, 0.02f, 300);
	field big = G;
	const float f = QUICK ? 0.0105f : 0.0056f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return smin(crust(big, p, big.at(p)), roots(p), 0.010f); }, 1.8f);
	keep_big(G, 0.02f, 300);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float rooted(v3 p) { return step01(0.012f, 0.004f, roots(p)); }
static float fresh(v3 p) { return 0.55f * step01(-0.1f, 0.25f, gn(p * 1.3f, 91)) * step01(1.05f, 1.3f, bed(p)) * step01(1.2f, 0.8f, std::fabs(p.x - 0.1f)); }          // 塌开的茬口
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 1.46f, 0.05f, 0.8f, 141}, {norm(V(0.94f, 0.22f, -0.2f)), -1.62f, 0.05f, 0.8f, 151}};
static const seam SEAM[] = {{1.24f, 0.018f, 0.018f, 171}, {2.32f, 0.018f, 0.018f, 177}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.55f * step01(0.02f, 0.35f, gn(p * V(2.6f, 0.7f, 2.6f), 221)) * step01(1.6f, 0.9f, std::fabs(p.x)) + 0.30f * gn(p * V(5.0f, 1.0f, 5.0f), 222)); }          // 口沿一圈往下淌水
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.2f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
static float skin(v3 p) {
	const float d = rock_face(p);
	if (d > 0.03f || d < -0.03f) return d;
	float s = 0, r = 0.01f; const float e = roots(p, &s, &r);
	if (e > 0.012f) return d;
	// 老根：顺着长的皱皮，隔一段一个疙瘩
	const float k = step01(0.012f, 0.004f, e);
	return mix(d, body(p) - 0.0016f * gn(V(p.x * 70.0f, s * 9.0f, p.z * 70.0f), 621) - 0.0022f * std::fmax(0.0f, gn(V(s * 22.0f, r * 90.0f, 0.4f), 622)), k);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	float s = 0, r = 0.01f; const float k = step01(0.012f, 0.004f, roots(p, &s, &r));
	if (k < 0.01f) return c;
	const float t = 0.115f * (1.0f + 0.45f * gn(V(p.x * 60.0f, s * 7.0f, p.z * 60.0f), 623) + 0.35f * gn(V(s * 6.0f, 0.3f, 0.8f), 624)) * mix(0.55f, 1.0f, ao);
	c.alb = mix(c.alb, V(1.10f, 1.0f, 0.86f) * std::fmax(t, 0.02f), k); c.rough = mix(c.rough, 0.86f, k); c.damp = mix(c.damp, 0.35f, k);
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
