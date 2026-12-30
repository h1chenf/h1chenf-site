// 挂在崖外的箱子：从路边滑出去，绳子卡住了，没人下去捞。会慢慢晃、慢慢转。原点在绳子卡住的那一点，绳子一米八。
// 绳子原先是四股，磨得只剩一股半；箱盖一头的合页掉了，掀开一条缝，里头的一件衣裳滑出来半截。
#define FLOOR_Y -9.0f
#include "core.hpp"
static const box BOX{V(-0.58f, -3.18f, -0.46f), V(0.62f, 0.08f, 0.50f)};
static const float CELL = 0.0060f, LOW = -0.001f;                        // 整件都在原点底下，LOW 写负的，才不当它是坐在泥里
#define OWNED
#include "case.hpp"
#include "posts.hpp"

// 箱子自己的坐标：绳子勒在左上角那头，所以右头往下栽
static const seat AT_ = {V(0.0f, -2.120f, 0.0f), 0.42f, 0.05f, -0.436f};                       // 绳子拴在哪儿决定它歪多少：总结要正好在箱子重心的正上头
static const v3 R = V(0.385f, 0.205f, 0.225f);
static const crate CASE = {V(0.385f, 0.205f, 0.225f), 0.0110f, 3, 3, 2, false, false, false, 20, 0.8f, 1.0f};
static inline v3 loc(v3 p) { return in_(p, AT_); }
static inline v3 wor(v3 l) { return out_(l, AT_); }
static const seat LID = {V(0.045f, 0.207f, -0.225f), 0.0f, -0.10f, 0.115f};                        // 盖子往低的那头滑出去一截，低的那头掀起来
static void lid(v3 l, hit& h) {
	v3 b = in_(l, LID); float far = brick(b - V(0, 0.02f, 0.24f), V(0.43f, 0.06f, 0.27f), 0.0f); if (far > 0.05f) { h.d = std::fmin(h.d, far); return; }
	const float W[3] = {0.076f, 0.088f, 0.072f}; float z = -0.006f; for (int i = 0; i < 3; i++) { float zc = z + W[i]; z += 2 * W[i]; put(h, board(b, {V(0.004f * (i - 1), 0.0125f, zc), V(R.x + 0.014f, 0.0105f, W[i] - 0.0012f), 0, 0, 0, 46 + i, true, 0.005f})); }
	for (float x : {-0.300f, 0.310f}) put(h, board(b, {V(x, 0.0310f, 0.232f), V(0.226f, 0.0080f, 0.026f), 1.5708f, 0, 0, x < 0 ? 49 : 50, true, 0.004f}));
}
static std::vector<strand> ropes() {
	const float w = 0.0110f; std::vector<strand> k; auto at = [&](float x, float y, float z) { return wor(V(x, y, z)); };
	v3 K = wor(V(-0.168f, R.y + 0.155f, 0.0f));                                                      // 四道绳在箱子上头打的总结
	// 横着勒两道
	k.push_back(route({at(-0.225f, R.y + 0.052f, 0.18f), at(-0.225f, R.y + 0.040f, R.z + 0.022f), at(-0.220f, -R.y - w, R.z + w), at(-0.215f, -R.y - w, -R.z - w), at(-0.222f, R.y + 0.030f, -R.z - w)}, 0.022f, 0.0098f, 61, true, 0.002f, 1.25f));
	k.push_back(route({at(0.180f, R.y + 0.050f, 0.18f), at(0.184f, R.y + 0.040f, R.z + 0.022f), at(0.190f, -R.y - w, R.z + w), at(0.196f, -R.y - w, -R.z - w), at(0.182f, R.y + 0.030f, -R.z - w)}, 0.022f, 0.0098f, 62, true, 0.002f, 1.25f));
	// 吊着的四股：从箱子两道绳上牵到总结，再往上
	k.push_back(lay({at(-0.225f, R.y + 0.050f, 0.16f), at(-0.222f, R.y + 0.110f, 0.10f), K}, 0.0098f, 63, 1.25f)); k.push_back(lay({at(-0.222f, R.y + 0.036f, -0.18f), at(-0.220f, R.y + 0.100f, -0.10f), K}, 0.0098f, 64, 1.25f));
	k.push_back(lay({at(0.182f, R.y + 0.050f, 0.12f), at(0.040f, R.y + 0.100f, 0.080f), at(-0.120f, R.y + 0.140f, 0.040f), K}, 0.0098f, 65, 1.25f)); k.push_back(lay({at(0.182f, R.y + 0.040f, -0.10f), at(0.030f, R.y + 0.092f, -0.060f), at(-0.130f, R.y + 0.140f, -0.020f), K}, 0.0098f, 66, 1.25f));
	k.push_back(trefoil(K, V(0, 0.1f, 1), V(0, 1, 0), 0.036f, 0.0110f, 67, 1.25f, 0.7f, 0.2f));
	// 主绳：往上到卡住的地方；当中一段磨断了，剩两根细的绷着
	v3 T = V(0, 0.03f, 0), M0 = mix(K, T, 0.56f), M1 = mix(K, T, 0.72f);
	k.push_back(lay({K, mix(K, M0, 0.5f) + V(0.003f, 0, 0), M0}, 0.0150f, 68, 1.2f, 1.0f)); k.push_back(lay({T, mix(T, M1, 0.5f), M1}, 0.0150f, 69, 1.2f, 1.0f));
	k.push_back(lay({M0 - V(0, 0.05f, 0), mix(M0, M1, 0.5f) + V(0.007f, 0, 0.004f), M1 + V(0, 0.05f, 0)}, 0.0062f, 70, 1.3f)); k.push_back(lay({M0 - V(0, 0.05f, 0), mix(M0, M1, 0.5f) + V(-0.005f, 0, -0.003f), M1 + V(0, 0.05f, 0)}, 0.0048f, 71, 1.3f));
	k.push_back(lay({K + V(0.01f, 0.0f, 0.02f), K + V(-0.060f, -0.030f, 0.040f), K + V(-0.110f, -0.140f, 0.050f), K + V(-0.120f, -0.300f, 0.050f), K + V(-0.104f, -0.440f, 0.048f)}, 0.0095f, 72, 1.2f, 1.0f));       // 甩在外头的绳头
	return k;
}
static const std::vector<strand> TIE = ropes();
// 滑出来的衣裳：一只湿透的袖子，从低的那头的缝里出来，搭过箱沿垂着。真的缝成一个筒让它掉下来（drape.hpp），里头没有胳膊，瘪的；袖口挽了一道，朝下张着
static const float SP = 0.0125f, INN = 0.200f, OUT = 0.740f, CUFF = 0.056f; static const int NX = 38, NY = (int)((INN + OUT) / SP) + 1;      // 布的格子；压在盖子底下多长、箱沿外头多长、挽起来的那道多宽
static const float TOT = (NY - 1) * SP, ZC = 0.070f;
static float girth(float v) { float s = v - INN; return 0.215f - 0.058f * step01(-0.02f, 0.40f, s) - 0.012f * step01(0.40f, 0.62f, s) + 0.005f * step01(TOT - CUFF - 0.004f, TOT - CUFF + 0.006f, v); }                     // 摊平了多宽（半圈）：肩头宽，往袖口收
static float solid_(v3 p) { v3 l = loc(p); float d = brick(l, R, 0.006f); v3 b = in_(l, LID); return std::fmin(d, brick(b - V(0, 0.014f, 0.240f), V(0.405f, 0.012f, 0.236f), 0.004f)); }
static void sleeve() {
	sheet c; c.stiff = 0.16f; c.thick = 0.0068f; c.stretch = 0.1f; c.rub = 0.70f; c.floor_y = -9.0f; c.damp = 0.9945f; c.flat(NX, NY, SP, V(0, 0, 0), V(1, 0, 0), V(0, 1, 0)); std::vector<int> iL(NY), iR(NY);
	for (int j = 0; j < NY; j++) {
		float v = j * SP, g = girth(v), mid = 0.5f * (NX - 1) + 1.2f * std::sin(v * 7.0f); iL[j] = std::max(0, (int)std::floor(mid - g / SP + 0.5f)); iR[j] = std::min(NX - 1, (int)std::floor(mid + g / SP + 0.5f));
		for (int i = 0; i < NX; i++) {
			int m = c.id(i, j); if (i < iL[j] || i > iR[j]) c.hole[m] = 1; float u = (float)(i - iL[j]) / (iR[j] - iL[j]), a = 6.2831853f * u - 1.2f, rx = g / 3.14159f; float flat_ = mix(0.30f, 0.62f, step01(INN - 0.03f, INN + 0.10f, v));                                     // 起头是横着平伸出去的一个扁筒
			float z = ZC + rx * mix(1.0f, 1.32f, 1.0f - flat_) * std::cos(a), y = R.y + 0.016f + rx * flat_ * (1.0f + std::sin(a)) * 0.92f; if (v < INN) y = R.y + 0.0075f + 0.012f * (1.0f + std::sin(a)) + 0.0030f * std::sin(z * 90.0f);
			c.x[m] = wor(V(R.x - INN + v + 0.006f, y, z)) + V(0.0f, 0.0f, 0.004f * std::sin(v * 23.0f)); if (j < 5) c.w[m] = 0.0f; if (i <= iL[j] || i >= iR[j]) c.fat[m] = 0.0f;
		}
	}
	c.q = c.x;
	c.fall(5000, solid_, [&](int t) {
		if (t == 4000) c.damp = 0.970f;
		for (int j = 0; j < NY; j++) { int a = c.id(iL[j], j), b = c.id(iR[j], j); v3 m = (c.x[a] + c.x[b]) * 0.5f, n = (c.q[a] + c.q[b]) * 0.5f; c.x[a] = c.x[b] = m; c.q[a] = c.q[b] = n; }              // 胳膊底下那道缝
		if (t > 1100) for (int j = 0; j < NY; j++) {                 // 箱子慢慢转，袖子跟不上，拧了小半圈：袖口那头正好把宽的一面转过来朝着人；风再往左推一点
			float k = step01(INN + 0.06f, TOT - 0.10f, j * SP); if (k <= 0) continue; v3 m = V(0, 0, 0); int n = 0; for (int i = iL[j]; i < iR[j]; i++) { m = m + c.x[c.id(i, j)]; n++; } m = m * (1.0f / n); int e0 = iR[j] - iL[j]; v3 wide = c.x[c.id(iL[j] + (int)(0.191f * e0), j)] - c.x[c.id(iL[j] + (int)(0.691f * e0), j)]; float w = clampf(0.03f * (1.30f * k * step01(1100, 3300, t) - std::atan2(wide.x, wide.z)), -0.0012f, 0.0012f), ca = std::cos(w), sa = std::sin(w);
			for (int i = iL[j]; i <= iR[j]; i++) { int e = c.id(i, j); for (v3* r : {&c.x[e], &c.q[e]}) { v3 o = *r - m; *r = m + V(ca * o.x + sa * o.z, o.y, -sa * o.x + ca * o.z); } c.x[e].x -= 0.75f * k * c.dt * c.dt; }
		}
	});
	CLOTH_.add(c, 0, 0, 2, 2); CLOTH_.take(0.0034f, 0.0036f);
}
static hit garment(v3 p) {
	hit h = cloth(p, CLOTH_, 90, 0.62f); h.deep = 0.8f; if (std::fabs(h.d) > 0.02f) return h; float cuff = step01(TOT - CUFF - 0.002f, TOT - CUFF + 0.0015f, h.a); h.b = cuff;
	h.d -= 0.0017f * cuff + 0.0034f * step01(0.0085f, 0.0070f, std::sqrt(sqr(h.t - 0.5f * (NX - 1) * SP - 0.020f) + sqr(h.a - TOT + 0.5f * CUFF)));          // 挽起来的那道厚一层；上头一颗扣子还在
	return h;
}
static void build(v3 p, hit& h) {
	v3 l = loc(p); float far = brick(l, R + V(0.05f, 0.05f, 0.05f), 0.0f);
	if (far < 0.08f) { hit k; crated(k, l, CASE); if (l.y > R.y - 0.024f && std::fabs(l.x) < R.x - 0.022f && std::fabs(l.z) < R.z - 0.022f) k.d = std::fmax(k.d, l.y - R.y + 0.050f); put(h, k); } else h.d = std::fmin(h.d, far);
	lid(l, h);
	for (float x : {-0.290f, 0.285f}) { float o = std::fmax(std::fabs(l.y + 0.012f) - R.y + 0.012f, std::fabs(l.z) - R.z); put(h, iron(smax(smax(std::fabs(o - 0.0022f) - 0.0022f, std::fabs(l.x - x) - 0.0165f, 0.0018f), l.y - R.y + 0.012f, 0.002f), V(l.x - x, l.y, l.z), x < 0 ? 51 : 52, 0.15f)); }
	for (const strand& k : TIE) put(h, rope(p, k));
	put(h, garment(p));
}
extern "C" void prepare() { sleeve(); cast(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static float worn_(v3 l) {                                                    // 从路边滑下去时在石头沿上蹭出来的白印子：底下那条棱和右下角，斜着一道一道
	float low = step01(-R.y + 0.120f, -R.y + 0.010f, l.y + 0.05f * gn(l * 6.0f, 771)), side = step01(R.x - 0.24f, R.x - 0.02f, l.x + 0.06f * gn(l * 5.0f, 772)); float u = l.x * 0.94f + l.y * 0.34f, v = -l.x * 0.34f + l.y * 0.94f;
	return std::fmax(low * (0.35f + 0.65f * side), 0.0f) * step01(0.10f, 0.42f, gn(V(u * 6.0f, v * 88.0f, l.z * 30.0f), 773) + 0.35f * gn(V(u * 14.0f, v * 210.0f, l.z * 60.0f), 774));
}
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	v3 l = loc(p); float up = step01(0.10f, 0.7f, n.y);
	if (q.mat == WOOD) {
		// 雨淋着，歪着挂：水是直着往下淌的，不顺着箱子；背雨的底面反倒干着，浅一些
		float run = step01(0.05f, 0.50f, gn(V(p.x * 26.0f, p.y * 1.3f, p.z * 26.0f), 775) + 0.45f * gn(V(p.x * 70.0f, p.y * 2.6f, p.z * 70.0f), 776)) * step01(0.8f, 0.3f, std::fabs(n.y)), under = step01(-0.35f, -0.80f, n.y);
		c.alb = c.alb * mix(1.0f, 0.52f, run) * mix(1.0f, 1.25f, under); c.damp = sat(c.damp + 0.35f * run + 0.25f * up - 0.3f * under); c.rough = mix(c.rough, 0.42f, 0.6f * std::fmax(run, up));
		float w = worn_(l); c.alb = mix(c.alb, V(0.62f, 0.585f, 0.50f) * (1.0f + 0.2f * gn(p * 90.0f, 777)), 0.80f * w); c.rough = mix(c.rough, 0.85f, w);
		for (float x : {-0.290f, 0.285f}) rust(c, l.x - x, R.y - 0.03f - l.y, 0.40f, 0.024f, 0.45f, l + V(x, 0, 0));
	}
	if (q.mat == ROPE) {                                                       // 磨断的那一截起了毛，发白；别处淋透了发黑
		float raw = bell(p.y + 0.78f, 0.13f); c.alb = mix(c.alb * 0.80f, V(0.56f, 0.52f, 0.43f) * (0.6f + 0.5f * lay_of(q.a, q.t, q.W)), 0.85f * raw); c.damp = mix(sat(c.damp + 0.2f), 0.15f, raw);
	}
	if (q.id == 90) {                                                          // 袖子：越往下越湿，袖口浸透了发黑；挽起来的那道是里子，浅一点；肘弯磨薄了
		float s = q.a - INN, wetter = step01(0.25f, 0.68f, s + 0.05f * gn(p * 11.0f, 778)); c.alb = c.alb * mix(1.0f, 0.62f, wetter) * mix(1.0f, 1.55f, q.b) * (1.0f + 0.35f * bell(s - 0.335f, 0.04f)); c.rough = mix(c.rough, 0.55f, wetter); c.damp = std::fmax(c.damp, 0.35f + 0.5f * wetter);
		float st = std::fabs(q.a - (TOT - CUFF) - 0.006f), but = step01(0.0085f, 0.0070f, std::sqrt(sqr(q.t - 0.5f * (NX - 1) * SP - 0.020f) + sqr(q.a - TOT + 0.5f * CUFF))); c.alb = c.alb * (1.0f - 0.45f * step01(0.0018f, 0.0006f, st) * step01(0.1f, 0.5f, std::sin(q.t * 700.0f)));                       // 一圈针脚
		c.alb = mix(c.alb, V(0.30f, 0.27f, 0.21f), 0.85f * but);
	}
}
#include "goods_end.hpp"
