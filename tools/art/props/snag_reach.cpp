// 塌石堆里挤出来的树。讲一件事：石头塌下来把它推歪了，没倒完，从石缝里斜着伸出来，伸到路当中人头顶上，像是要拦人。
// 主干直直地往左上走三米三，到头往左弯平，越走越低，最后一枝耷拉下来；分杈的地方另有一根往天上去，出画。底下都是空的，人从底下走过去。
// 摆法：第一章 27 号位，原点（0，0，0）是它从石缝里出来的那一点，摆在离地 2.3 米；根往右下、往后扎进石堆里，得有石头压着，单独摆着不像样。
// 最远往左 8.5 米，往上 6.5 米；往左 1.8 米以外，最低的地方离地 3.4 米，碰不着人。主干靠石头那头粗五十五六厘米，到头一个杈收到三十来厘米，当中拧了一把。
#include "quick.hpp"
static const box BOX = {{-8.60f, -1.75f, -1.00f}, {1.55f, 6.75f, 1.00f}};
#include "grow.hpp"
static std::vector<pin> GROOVE;                                       // 主干上凹下去的两道长槽：一串点，r 是槽多宽（负的 = 一道的头）
static int TRUNK = 0, ROPE = 0;
static float near_s(const strand& q, v3 p) { float b = 1e9f, at = 0; for (size_t i = 0; i < q.p.size(); i++) { const float g = len(q.p[i] - p); if (g < b) { b = g; at = q.s[i]; } } return at; }
// 主干：靠石头那头五十多厘米粗，往前一路收细；当中拧了一把，里头一股从底下绕到前头、再翻到上头去，接着长成往天上去的那根枝，两边各夹出一道槽
static void wring(int a, int b, int stub) {
	const float S0 = near_s(T[a], V(0, 0, 0)), S1 = near_s(T[a], V(-2.46f, 2.08f, 0)), S2 = near_s(T[a], V(-3.84f, 2.56f, 0.08f)); const v3 Z = V(0, 0, 1);
	{
		strand& q = T[a]; q.twist = 0.80f; const strand o = q;
		for (size_t i = 0; i < q.p.size(); i++) {
			const float t = (o.s[i] - S0) / (S1 - S0); if (o.s[i] > S2) break;
			const float want = t < 0 ? mix(0.300f, 0.190f, sat(-t / 0.36f)) : t < 1 ? mix(0.290f, 0.152f, std::pow(t, 0.80f)) + 0.016f * bell(t - 0.40f, 0.10f) : mix(0.152f, 0.126f, sat((o.s[i] - S1) / (S2 - S1)));
			q.r[i] = t < 1 ? want : std::min(o.r[i], want);
			const v3 top = norm(cross(o.k[i], Z)); const float on = step01(0.0f, 0.15f, t) * step01(1.0f, 0.85f, t);
			q.p[i] = o.p[i] + top * (on * (0.070f * std::sin(6.283f * t) + 0.030f * std::sin(15.0f * t + 1.0f))) + Z * (on * 0.050f * std::sin(5.0f * t + 0.6f));
		}
		finish(q);
	}
	const float A0 = near_s(T[a], V(0, 0, 0)), A1 = near_s(T[a], V(-2.46f, 2.08f, 0));
	auto turn = [](float t) { return mix(165.0f, 2.0f, step01(-0.05f, 1.0f, t)) * 0.01745329f; };      // 那一股绕到哪边：0 在上头，90 在前头，180 在底下
	auto spot_ = [&](float t, float w, float out, float* r) { v3 k; const v3 c = along(T[a], (A0 + t * (A1 - A0)) / T[a].s.back(), r, &k), top = norm(cross(k, Z)); return c + (top * std::cos(w) + Z * std::sin(w)) * (*r * out); };
	std::vector<pin> c; const float start = -0.26f;
	for (int i = 0; i <= 13; i++) { const float t = mix(start, 0.95f, i / 13.0f); float r; const v3 p = spot_(t, turn(t), 0.74f, &r); c.push_back({p.x, p.y, p.z, r * mix(0.40f, 0.58f, step01(start, 0.05f, t))}); }
	{ float r; v3 p = along(T[b], 0.075f, &r); c.push_back({p.x, p.y, p.z, 0.80f * r}); p = along(T[b], 0.14f, &r); c.push_back({p.x, p.y, p.z, 0.62f * r}); }
	ROPE = thread(c, 741, {0.012f, 0.10f, false, 0.030f, 0.80f}); TRUNK = a;
	GROOVE.clear();
	for (int g = 0; g < 2; g++) for (int i = 0; i <= 22; i++) {
		const float t = g ? mix(0.16f, 1.02f, i / 22.0f) : mix(0.02f, 0.90f, i / 22.0f), u = i / 22.0f; float r; const v3 p = spot_(t, turn(t) + (g ? 0.98f : -1.06f), g ? 0.98f : 0.97f, &r);
		GROOVE.push_back({p.x, p.y, p.z, (g ? 0.040f : 0.078f) * std::sqrt(r / 0.22f) * std::pow(4.0f * u * (1.0f - u) + 1e-4f, 0.45f) * (1.0f + 0.35f * gn(V(t * 7.0f, 3.0f * g, 1.0f), 742)) * (i ? 1.0f : -1.0f)});
	}
	// 主干当中那根枝早就撕掉了：剩一圈鼓着的根和几片长短不齐的茬
	{
		float r; const v3 p = along(T[a], 0.27f, &r), d = norm(V(-0.30f, 0.95f, 0.30f)), e = p + d * (r + 0.06f), f = p + d * (r + 0.24f) + V(-0.020f, 0, 0), h = p + d * (r + 0.52f) + V(-0.095f, 0.01f, 0.01f);
		const strand old = T[stub]; const int me = thread({{p.x, p.y, p.z, 0.150f}, {e.x, e.y, e.z, 0.128f}, {f.x, f.y, f.z, 0.098f}, {h.x, h.y, h.z, 0.084f}}, 711, {0.010f, 0.2f, true});
		strand q = T[me]; T.pop_back(); q.from = old.from; q.born = 0.27f * T[a].s.back(); q.root = r; q.tear = 1.28f; T[stub] = q;
		for (strand& w : T) if (w.role == 3 && w.from == stub) w.dead = true;
		fray(stub, 7, 2.5f, 1211);
	}
}
static int plant(int sd) {
	bend o{0.026f, 0.38f, false, 0.030f, 0.45f};
	// 主干一直连到最远的那头
	int a = thread({{0.86f, -0.86f, -0.02f, 0.120f}, {0.62f, -0.60f, -0.02f, 0.200f}, {0.36f, -0.32f, 0.00f, 0.238f}, {0.00f, 0.00f, 0.00f, 0.245f}, {-0.60f, 0.50f, 0.03f, 0.222f}, {-1.26f, 1.04f, 0.04f, 0.204f}, {-1.90f, 1.62f, 0.02f, 0.190f}, {-2.46f, 2.08f, 0.00f, 0.178f}, {-3.12f, 2.38f, 0.04f, 0.146f}, {-3.84f, 2.56f, 0.08f, 0.126f}, {-4.52f, 2.84f, 0.08f, 0.108f}, {-5.24f, 2.86f, 0.10f, 0.090f}, {-5.86f, 3.04f, 0.10f, 0.070f}, {-6.50f, 3.06f, 0.08f, 0.052f}, {-7.06f, 3.30f, 0.06f, 0.038f}, {-7.62f, 3.26f, 0.04f, 0.027f}, {-7.96f, 3.42f, 0.04f, 0.020f}}, 701, o);
	// 往天上去的一根
	int b = thread({{-2.36f, 1.98f, -0.02f, 0.150f}, {-2.62f, 2.62f, -0.06f, 0.128f}, {-3.02f, 3.18f, -0.10f, 0.112f}, {-3.12f, 3.82f, -0.12f, 0.094f}, {-3.62f, 4.40f, -0.12f, 0.074f}, {-3.78f, 5.02f, -0.12f, 0.054f}, {-4.30f, 5.56f, -0.12f, 0.036f}, {-4.40f, 6.06f, -0.12f, 0.022f}}, 702, o);
	// 弯平了以后朝左上的一根
	int c = thread({{-3.92f, 2.60f, 0.04f, 0.088f}, {-4.40f, 3.18f, 0.00f, 0.074f}, {-5.02f, 3.62f, -0.04f, 0.060f}, {-5.30f, 4.22f, -0.06f, 0.047f}, {-5.96f, 4.56f, -0.08f, 0.035f}, {-6.34f, 4.98f, -0.08f, 0.023f}}, 703, o);
	// 耷拉下来的一枝
	int d = thread({{-5.60f, 2.96f, 0.12f, 0.066f}, {-6.20f, 2.84f, 0.20f, 0.056f}, {-6.66f, 2.48f, 0.24f, 0.047f}, {-6.86f, 2.10f, 0.24f, 0.037f}, {-7.12f, 1.78f, 0.24f, 0.027f}, {-7.17f, 1.50f, 0.24f, 0.019f}}, 704, o);
	const int stub = peg(a, 0.27f, 101, 0.30f, 0.40f, 0.115f, 0.070f, 711); peg(b, 0.30f, 20, 0.30f, 0.16f, 0.052f, 0.040f, 712); peg(a, 0.52f, -62, 0.40f, 0.13f, 0.046f, 0.036f, 713);
	bend r{0.034f, 0.34f, false, 0.030f, 0.5f, 1, 1.15f}, x = r; x.torn = true;
	// 根：连根带泥从缝里挤出来一半，大多扯断了，长短不齐地支着；只有一条翻过石头的沿、一条往下，还扎着
	thread({{-0.04f, 0.10f, -0.08f, 0.150f}, {0.30f, 0.10f, -0.16f, 0.128f}, {0.70f, -0.14f, -0.18f, 0.104f}, {1.02f, -0.24f, -0.20f, 0.082f}, {1.30f, -0.66f, -0.22f, 0.060f}}, 721, r);
	thread({{0.46f, -0.38f, 0.10f, 0.165f}, {0.62f, -0.78f, 0.16f, 0.128f}, {0.98f, -1.08f, 0.14f, 0.096f}, {1.08f, -1.56f, 0.14f, 0.070f}}, 722, r);
	static const float S[][8] = {{0.12f, -0.08f, 0.14f, 0.02f, -0.52f, 0.30f, 0.082f, 731}, {0.34f, -0.30f, 0.16f, 0.30f, -0.66f, 0.42f, 0.060f, 732}, {0.24f, -0.20f, -0.16f, 0.16f, -0.44f, -0.46f, 0.066f, 733}, {0.66f, -0.56f, -0.14f, 0.60f, -1.12f, -0.30f, 0.074f, 734}, {0.78f, -0.72f, 0.06f, 1.16f, -0.92f, 0.32f, 0.058f, 735}, {0.52f, -0.34f, -0.16f, 0.92f, -0.42f, -0.48f, 0.056f, 736}, {0.06f, 0.06f, 0.14f, 0.34f, 0.16f, 0.36f, 0.050f, 737}};
	for (auto& q : S) { v3 A = V(q[0], q[1], q[2]), B = V(q[3], q[4], q[5]), m = (A + B) * 0.5f + V(0.05f * std::sin(q[7]), 0.04f, 0.05f * std::cos(q[7])); int t = thread({{A.x, A.y, A.z, q[6] * 1.35f}, {m.x, m.y, m.z, q[6]}, {B.x, B.y, B.z, q[6] * 0.62f}}, (int)q[7], x); T[t].tear = 1.4f; fray(t, 3, 2.2f, (int)q[7] + 40); }
	habit h; h.seed = sd; h.pull = V(-0.50f, 0.30f, 0); h.drag = 0.30f; h.longy = 1.05f; h.ang0 = 26; h.ang1 = 56; h.side = 0.52f; h.snap = 0.40f; h.lost = 0.22f; h.stub = 0.24f; h.room = 0.150f; h.gap = 0.155f; h.kink = 0.38f; h.tip = 0.0072f;
	h.in = [](v3 p) { return p.x > -8.10f && p.x < -2.2f && p.y > 1.34f && p.y < 6.20f && std::fabs(p.z) < 0.75f && !(p.x > -5.6f && p.y < 2.5f) ? 1.0f : 0.0f; };
	grower g(h); g.dress(a, 0.60f, 0.98f, 0.36f, 0.32f, 0.54f, 0.75f); g.dress(b, 0.30f, 0.98f, 0.34f, 0.32f, 0.54f, 0.3f); g.dress(c, 0.28f, 0.98f, 0.30f, 0.34f, 0.58f, 0.4f); g.dress(d, 0.40f, 0.95f, 0.26f, 0.34f, 0.56f);
	g.lead(a); g.lead(b); g.lead(c); g.lead(d); g.run();
	wring(a, b, stub);                                                  // 枝子都长好了再收拾主干，枝子一根不动
	return (int)T.size();
}
static const int PLANTED = plant(14);
#define MOSS(p, up) (0.62f * (up) - 0.52f - 0.3f * step01(2.4f, 4.0f, (p).y))      // 苔长在朝天的那一面
#define EXTRA
#define TEXEL 0.0034f
#include "deadwood.hpp"
static float groove(v3 p, float* wide = nullptr) {                    // 离槽的正中多远（按槽宽减掉）
	float d = 9.0f; for (size_t i = 0; i + 1 < GROOVE.size(); i++) { if (GROOVE[i + 1].r < 0) continue; const pin &A = GROOVE[i], &B = GROOVE[i + 1]; const v3 a = V(A.x, A.y, A.z), e = V(B.x, B.y, B.z) - a; const float t = sat(dot(p - a, e) / dot(e, e)), w = mix(std::fabs(A.r), B.r, t), l = len(p - a - e * t) - w; if (l < d) { d = l; if (wide) *wide = w; } }
	return d;
}
static float extra(v3 p, float d, spot* h, bool) {
	if (d > 0.06f || d < -0.14f || h->t < 0 || p.x < -2.85f || p.x > 0.4f || !(h->t == TRUNK || h->t == ROPE)) return d;
	return smax(d, -groove(p) * 0.9f, 0.016f);
}
const hide HIDE = {0.046f, 0.22f, 0.019f, 0.012f, 0.45f, 0.9f};
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || T[h.t].role == 3) return -1.0f;
	if (T[h.t].role == 1) return 0.28f + 0.7f * gn(q * V(3.4f, 3.0f, 3.4f), 721);
	const float in = (h.t == TRUNK || h.t == ROPE) && q.x > -2.9f ? 1.5f * step01(0.045f, 0.0f, groove(q)) : 0.0f;      // 槽里没有皮
	return 0.34f - in + 0.66f * gn(q * V(2.0f, 2.0f, 2.4f), 721) + 0.22f * gn(q * 8.0f, 722) - 0.45f * step01(-2.8f, -5.0f, q.x) - (h.r < 0.045f ? 0.35f : 0.0f) - (h.end < 9.0f ? 1.3f * step01(0.50f, 0.10f, h.end) : 0.0f);
}
static const bool HASHED = (hash_all(BOX), true);
