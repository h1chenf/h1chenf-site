// 系船的石头：岸边岩层露出来的一个头。左头一块顺着节理裂开了，往外歪着；当中一级矮台阶；右边还立着一截，上半截叫人凿穿一个大眼，剩头顶一道石梁，缆绳就套在梁上。
// 几十年的缆绳把石梁从上头勒下去一截，勒出三道槽，眼的上沿也磨豁了；挨着绳子的地方磨得发亮，别处照旧是雨打的老石头。
// 眼要大，梁要细，绳子要在：眼小了、孤零零开在高处，远看就是个鱼头。台阶和立着的那截要分得开，揉成一团远看就是个坟包。
#include "core.hpp"
static const box BOX = {{-1.16f, -0.12f, -0.42f}, {0.64f, 0.86f, 0.52f}};
#include "erode.hpp"

static inline plane through(float x, float y, float z, v3 p) { v3 n = norm(V(x, y, z)); return {n, dot(n, p)}; }      // 朝哪边、过哪个点
static const plane TALL[] = {                                       // 立着的那一截：右边直上直下，头上微微往外探
	face(   3, -0.08f, 0.462f), face(  38, 0.12f, 0.450f), face( 178, 0.27f, 0.105f), face(-146, 0.24f, 0.220f),
	face(  80,  0.27f, 0.250f), face( 128, 0.24f, 0.195f), face( -88, 0.20f, 0.240f), face( -40, 0.16f, 0.405f),
	through(0.36f, 1, 0.12f, V(0.20f, 0.765f, 0)), through(-0.85f, 1, 0.15f, V(0.115f, 0.690f, 0)), through(0.95f, 1, -0.10f, V(0.425f, 0.655f, 0)),
};
static const plane STEP[] = {                                       // 当中一级台阶，往前凸出来，朝向跟旁边那截差着几度
	face( 176, 0.16f, 0.330f), face( 134, 0.14f, 0.400f), face(  97, 0.13f, 0.330f), face(-140, 0.20f, 0.380f), face( -94, 0.18f, 0.285f), face(  24, 0.20f, 0.205f),
	through(-0.17f, 1, -0.08f, V(-0.10f, 0.365f, 0)),
};
// 左头那块顺着节理裂开了，往外歪着，上宽下窄一道缝
static const v3 OFF_AT = {-0.488f, 0.0f, 0.010f};
static const plane OFF[] = {
	face( 176, 0.05f, 0.155f), face(   2, 0.02f, 0.150f), face(  84, 0.10f, 0.275f), face( -92, 0.12f, 0.250f), face( 132, 0.08f, 0.245f), face(-146, 0.10f, 0.225f), face(  40, 0.10f, 0.262f),
	through(0.20f, 1, 0.13f, V(0.0f, 0.275f, 0)), through(-0.75f, 1, 0.45f, V(-0.075f, 0.285f, 0.03f)),
};
static inline v3 bend(v3 p) { return p + V(gn(p * 2.6f, 1), 0.5f * gn(p * 2.6f + V(31, 0, 0), 2), gn(p * 2.6f + V(0, 47, 0), 3)) * 0.040f; }
static inline float lie(v3 q) { return q.y - 0.17f * q.x - 0.10f * q.z + 0.012f * gn(q * 3.4f, 71); }       // 岩层往右上翘十来度

// 眼：从前面右边斜着穿到后面，两头让绳子磨成喇叭口
static const v3 EYE = {0.258f, 0.500f, 0.0f};
static const v3 AXIS = norm(V(-0.16f, 0.05f, 1.0f));
static const v3 AX = norm(V(1, 0, 0) - AXIS * AXIS.x), AY = cross(AXIS, AX);
// 绳子勒的沟：从眼里往哪个方向走（度，0 朝右，90 朝上）、多深、多宽
struct wornway { float deg, deep, wide; int seed; };
static const wornway ROPE[] = {{84, 0.026f, 0.0290f, 1}, {52, 0.016f, 0.0170f, 2}, {113, 0.010f, 0.0155f, 3}};
static float near_eye(v3 p) { return step01(0.32f, 0.14f, len(p - EYE)); }
static float eye_d(v3 p) {                                         // 离眼壁多远：负的在眼里
	v3 q = p - EYE; float a = dot(q, AXIS), u = dot(q, AX), v = dot(q, AY);
	return len(V(u * 0.96f, v * (v > 0 ? 1.04f : 0.94f), 0)) - 0.057f - 0.024f * sqr(clampf(std::fabs(a) / 0.13f, 0.0f, 1.3f)) - 0.005f * gn(p * 15.0f, 5);
}
static float worn(v3 p, float* shine) {                            // 沟吃进去多深；shine 是绳子磨得有多亮
	v3 q = p - EYE; float x = dot(q, AX), y = dot(q, AY), d = 0, sh = 0;
	for (const wornway& w : ROPE) {
		float g = w.deg * 0.01745329f, c = std::cos(g), s = std::sin(g), l = c * x + s * y, off = -s * x + c * y + 0.0035f * gn(p * 9.0f, w.seed + 60);
		float on = step01(0.010f, 0.055f, l);
		off /= w.wide * (1.0f + 0.25f * step01(0.05f, 0.25f, l));
		d = std::fmax(d, w.deep * on * step01(1.35f, 0.25f, std::fabs(off)));
		sh = std::fmax(sh, on * step01(1.9f, 0.5f, std::fabs(off)));
	}
	if (shine) *shine = sh;
	return d;
}

struct lump { v3 at; float yaw, pitch, roll, big; int kind; };      // 塌下来的：一片斜靠着台阶，一块半埋在前头，一块在右脚边，一小块卡在裂缝底下
static const lump L[] = {
	{{-0.300f, 0.066f, 0.385f},  0.45f, 0.50f, -0.14f, 1.00f, 0},
	{{ 0.170f, 0.020f, 0.360f}, -0.45f, 0.12f,  0.18f, 1.00f, 1},
	{{ 0.485f, 0.004f, 0.170f},  0.90f, -0.10f, 0.12f, 0.80f, 1},
	{{-0.345f, 0.030f, 0.215f},  1.90f, 0.30f,  0.50f, 0.52f, 1},
};
static const plane FLAKE[] = {side(0.05f, 1, 0.08f, 0.027f), side(-0.08f, -1, 0.05f, 0.026f), side(0.10f, 0.25f, 1, 0.088f), side(-0.18f, 0.10f, -1, 0.092f), side(1, 0.15f, 0.42f, 0.128f), side(-1, 0.30f, 0.25f, 0.140f), side(0.72f, 0.20f, -0.70f, 0.120f), side(-0.85f, -0.10f, -0.70f, 0.128f)};
static const plane CHUNK[] = {side(0.14f, 1, 0.12f, 0.058f), side(0, -1, 0, 0.070f), side(0.16f, 0.15f, 1, 0.068f), side(-0.22f, 0.20f, -1, 0.066f), side(1, 0.22f, -0.28f, 0.090f), side(-1, 0.12f, 0.25f, 0.098f), side(0.62f, 0.85f, 0.40f, 0.080f), side(-0.70f, 0.55f, 0.75f, 0.090f)};
static float base(v3 p) {
	v3 w = bend(p);
	float t = hull(w, TALL, 11, 0.034f), m = hull(w, STEP, 7, 0.026f), o = hull(into(w - OFF_AT, 0.14f, 0.05f, 0.15f), OFF, 9, 0.012f);
	float d = std::fmin(smin(t, m, 0.012f), o);
	if (d < 0.12f && d > -0.20f) {
		float y = lie(p), calm = (1.0f - 0.6f * near_eye(p)) * mix(1.0f, 0.40f, step01(-0.29f, -0.36f, p.x) * step01(0.16f, 0.24f, p.y));      // 左头那块的顶是一整片岩层面，平的，只有边是崩的
		d -= (0.017f * strata(y, p, 0.118f, 21, 0.80f) + 0.007f * strata(y + 0.03f, p, 0.042f, 22, 0.45f)) * calm;
		d += (0.018f * facets(p, 0.24f, 23) + 0.006f * facets(p + V(3, 0, 0), 0.090f, 24)) * calm;
	}
	{                                                              // 脚下让水掏进去一道，前头深、右边浅，一段深一段浅
		float y = p.y - 0.085f - 0.10f * p.x + 0.02f * gn(p * 5.0f, 31), in = 0.060f * step01(-0.02f, 0.30f, gn(V(p.x * 2.6f, 0.4f, p.z * 2.6f), 32) + 0.16f);
		d += in * step01(0.075f, 0.0f, std::fabs(y)) * step01(-0.10f, 0.10f, p.z + 0.5f * p.x);
	}
	d = smax(d, -eye_d(p), 0.022f);
	for (int i = 0; i < 4; i++) {
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll) * (1.0f / L[i].big);
		float h = hull(g + V(gn(g * 9.0f, 41 + i), gn(g * 9.0f, 51 + i), gn(g * 9.0f, 61 + i)) * 0.006f, L[i].kind ? CHUNK : FLAKE, 8, 0.004f);
		if (h < 0.06f) h -= (L[i].kind ? 0.010f : 0.006f) * chips(g + V(i * 2.3f, 0, 0), 0.060f, 65 + i);
		d = std::fmin(d, h * L[i].big);
	}
	return d;
}
static float torn(v3) { return 0.0f; }
static float gutter(v3 p) { return step01(0.10f, 0.02f, p.x) * step01(-0.10f, 0.02f, p.x) * step01(0.30f, 0.42f, p.y) * step01(-0.10f, 0.25f, gn(p * V(3.0f, 0.8f, 3.0f), 89) + 0.10f); }      // 雨冲的沟只在立着的那截的左脸上
extern "C" void prepare() {
	if (form_only([](v3 p) { return base(p) + worn(p, nullptr); })) return;
	wear w; w.cell = 0.0042f; w.fine = 0.0030f; w.fin = 0.009f; w.soft = 2; w.share = 0.001f; w.least = 1500; w.old = 150; w.old_lo = 0.010f; w.old_hi = 0.032f; w.gut = 0.00008f; w.gut_wide = 0.016f; w.drizzle = 0.000022f; w.leaf = 0.0028f; w.leaf_thick = 0.022f; w.crumb = 0.0042f; w.chips = 190; w.chip_lo = 0.008f; w.chip_hi = 0.030f; w.foot = 0.05f; w.seed = 6;
	weather(base, lie, torn, gutter, w);
	for (int z = 0; z < G.nz; z++) for (int y = 0; y < G.ny; y++) for (int x = 0; x < G.nx; x++) {          // 绳子是后来磨的：勒在雨打过的石头上，沟里是光的
		size_t i = ((size_t)z * G.ny + y) * G.nx + x;
		v3 p = G.o + V((float)x, (float)y, (float)z) * G.h;
		if (len(p - EYE) < 0.42f) G.a[i] += worn(p, nullptr);
	}
	redistance(G, 4);
}
// ==== 往下只管细处和颜色 ====
// ---------------- 缆绳 ----------------
// 从眼里穿过去、在石梁上绕两圈，头子在左肩上打两个扣；长的那截松松地搭到台阶边上，再搭过裂开的那块，拖到地上，断了。
// 绕的两圈是贴着石头一点一点量出来的；搭着的那截让它自己往下坠，落在哪儿算哪儿。
static const float RR = 0.0125f;                                    // 绳子半粗
struct strand { std::vector<v3> p, n; std::vector<float> s; float r; int kind; };
static std::vector<strand> T;                                        // 头一根是整条绳子，后头是两头散开的股
static int KNOT0 = 0, KNOT1 = 0, TURN = 0;                           // 整条绳子上从第几点到第几点是绳扣；TURN = 头子从第几点起缠上去
static v3 off_stone(v3 p, float r, float floor_) {
	for (int k = 0; k < 4; k++) { float d = G.at(p) - r; if (d >= 0) break; p = p - G.up(p, 0.006f) * d; }
	p.y = std::fmax(p.y, floor_);
	return p;
}
static void frames(strand& q) {                                      // 走了多远、横着的那根轴（一路带过去不打转）
	int n = (int)q.p.size();
	q.s.assign(n, 0.0f); q.n.assign(n, V(0, 0, 1));
	for (int i = 1; i < n; i++) q.s[i] = q.s[i - 1] + len(q.p[i] - q.p[i - 1]);
	v3 k0 = norm(q.p[1] - q.p[0]), u = norm(cross(k0, std::fabs(k0.y) < 0.9f ? V(0, 1, 0) : V(1, 0, 0)));
	for (int i = 0; i < n; i++) { v3 k = norm(q.p[std::min(i + 1, n - 1)] - q.p[std::max(i - 1, 0)]); u = norm(u - k * dot(u, k)); q.n[i] = u; }
}
static std::vector<v3> evenly(const std::vector<v3>& c, float h) {   // 过几个点顺一条弯线，隔 h 米一个点
	std::vector<v3> q; int n = (int)c.size();
	for (int i = 0; i + 1 < n; i++) for (int j = 0; j < 40; j++) {
		v3 a = c[std::max(i - 1, 0)], b = c[i], e = c[i + 1], f = c[std::min(i + 2, n - 1)]; float t = j / 40.0f, t2 = t * t, t3 = t2 * t;
		q.push_back((b * 2.0f + (e - a) * t + (a * 2.0f - b * 5.0f + e * 4.0f - f) * t2 + (b * 3.0f - a - e * 3.0f + f) * t3) * 0.5f);
	}
	q.push_back(c.back());
	std::vector<v3> o{q[0]}; float left = h;
	for (size_t i = 1; i < q.size(); i++) { v3 a = q[i - 1]; float l = len(q[i] - a), at = 0; while (l - at >= left) { at += left; o.push_back(mix(a, q[i], at / l)); left = h; } left -= l - at; }
	return o;
}
// 让一截绳子自己坠下来：头几点钉死，别的往下掉，碰着石头、碰着地就停。thick(i) = 第 i 点那儿多粗（绳扣那段底下还垫着一圈，要架高）
template <class R> static void settle_rope(std::vector<v3>& x, int pinned, float h, int rounds, R thick) {
	std::vector<v3> was = x; int n = (int)x.size();
	for (int it = 0; it < rounds; it++) {
		for (int i = pinned; i < n; i++) { v3 v = (x[i] - was[i]) * 0.96f; was[i] = x[i]; x[i] = x[i] + v + V(0, -0.000045f, 0); }
		for (int k = 0; k < 14; k++) {
			for (int i = 0; i + 1 < n; i++) {
				v3 e = x[i + 1] - x[i]; float l = len(e), a = i < pinned ? 0.0f : 0.5f, b = i + 1 < pinned ? 0.0f : 0.5f;
				if (a + b == 0) continue;
				e = e * ((l - h) / (l * (a + b))); x[i] = x[i] + e * a; x[i + 1] = x[i + 1] - e * b;
			}
			for (int i = 0; i + 2 < n; i++) {                              // 绳子有筋，弯不死
				v3 e = x[i + 2] - x[i]; float l = len(e), lo = h * 1.965f; if (l >= lo) continue;
				float a = i < pinned ? 0.0f : 0.5f, b = i + 2 < pinned ? 0.0f : 0.5f; if (a + b == 0) continue;
				e = e * ((l - lo) / (l * (a + b)) * 0.6f); x[i] = x[i] + e * a; x[i + 2] = x[i + 2] - e * b;
			}
		}
		for (int i = pinned; i < n; i++) {
			v3 q = off_stone(x[i], thick(i), RR * 0.55f);
			if (len(q - x[i]) > 1e-7f) x[i] = mix(q, was[i] + (q - x[i]), 0.45f), x[i] = off_stone(x[i], thick(i), RR * 0.55f);      // 蹭着的地方涩，不打滑
		}
	}
}
static void fray(v3 at, v3 dir, int seed) {                          // 断头：三股散开，各奔各的
	v3 a = norm(cross(dir, V(0.2f, 0.9f, 0.3f))), b = cross(dir, a);
	for (int i = 0; i < 3; i++) {
		uint32_t h = mixh(seed * 131 + i); float g = i * 2.094f + rnd(h) * 0.7f, L = 0.055f * mix(0.65f, 1.3f, rnd(mixh(h + 1))), sp = mix(0.45f, 1.05f, rnd(mixh(h + 2)));
		v3 q = a * std::cos(g) + b * std::sin(g);
		std::vector<v3> c{at - dir * (RR * 1.6f) + q * (RR * 0.42f), at + dir * (L * 0.35f) + q * (RR * 0.5f + L * sp * 0.25f), at + dir * (L * 0.75f) + q * (L * sp * 0.75f) + V(0, -0.10f * L, 0), at + dir * L + q * (L * sp * 1.25f) + V(0, -0.35f * L, 0)};
		strand t; t.p = evenly(c, 0.012f); t.r = RR * 0.50f; t.kind = 2;
		for (v3& p : t.p) p = off_stone(p, t.r, t.r * 0.6f);
		frames(t); T.push_back(t);
	}
}
static const float WIDE = 0.03f, SEE = 0.022f;
static v3 HO; static int HX, HY, HZ;
static std::vector<std::vector<std::pair<int, int>>> HASH;
static bool lay_rope() {
	const v3 C = EYE + AY * 0.150f;                                       // 石梁的正中
	std::vector<v3> w;                                                    // 绕的两圈
	const int N = 150;
	for (int i = 0; i <= N; i++) {
		float g = mix(95.0f, -625.0f, (float)i / N);
		float x = g > -225 ? mix(-0.078f, 0.0135f, step01(97, 25, g)) : g > -560 ? mix(0.0135f, -0.0135f, step01(-225, -330, g)) : mix(-0.0135f, -0.060f, step01(-560, -625, g));
		v3 d = AXIS * std::cos(g * 0.01745329f) + AY * std::sin(g * 0.01745329f), o = C + AX * x, q = o;
		for (float t = 0.02f; t < 0.42f; t += 0.0015f) {
			q = o + d * t;
			if (G.at(q) < RR * 0.92f) continue;
			bool hit = false;
			for (int j = 0; j + 14 < i && !hit; j++) hit = len(w[j] - q) < 1.88f * RR;
			if (!hit) break;
		}
		w.push_back(q);
	}
	for (int k = 0; k < 60; k++) {                                        // 绳子有筋：坑坑洼洼跨过去，不往里贴
		std::vector<v3> z = w;
		for (int i = 1; i < N; i++) w[i] = off_stone(mix(z[i], (z[i - 1] + z[i + 1]) * 0.5f, 0.5f), RR * 0.92f, 0);
		for (int i = 0; i <= N; i++) for (int j = 0; j + 14 < i; j++) { v3 e = w[i] - w[j]; float l = len(e); if (l < 1.86f * RR) { e = e * ((1.86f * RR - l) * 0.5f / l); w[i] = w[i] + e; w[j] = w[j] - e; } }
	}
	// 长的那截：从左肩往左，搭在台阶边上，过那道缝，搭过裂开的那块，下地
	const float h = 0.0125f;
	std::vector<v3> b = evenly({w[0], w[0] + V(-0.045f, 0.030f, 0.004f), {0.060f, 0.690f, 0.050f}, {-0.110f, 0.520f, 0.085f}, {-0.285f, 0.415f, 0.110f}, {-0.410f, 0.360f, 0.125f}, {-0.540f, 0.330f, 0.140f}, {-0.665f, 0.290f, 0.170f},
		{-0.720f, 0.130f, 0.190f}, {-0.745f, 0.015f, 0.225f}, {-0.830f, 0.012f, 0.290f}, {-0.950f, 0.012f, 0.300f}, {-1.050f, 0.012f, 0.255f}}, h);
	settle_rope(b, 2, h, 1500, [&](int i) { return RR * (i < 8 ? 2.75f : i < 12 ? mix(2.75f, 0.95f, (i - 7) / 5.0f) : 0.95f); });
	// 绳扣：头子绕着长的那截缠两圈，头一圈松、压着第二圈的边
	std::vector<v3> a;
	const int M = 52; const float th0 = -70, th1 = 790;
	for (int i = 0; i <= M; i++) {
		float th = mix(th0, th1, (float)i / M), al = 0.018f + 0.052f * sat((th - 40) / 740) + 0.006f * std::sin((th - 60) * 0.01745329f), r = 1.90f * RR;
		float j = al / h; int k = std::min((int)j, (int)b.size() - 2); v3 c = mix(b[k], b[k + 1], j - k), t = norm(b[std::min(k + 2, (int)b.size() - 1)] - b[std::max(k - 1, 0)]);
		v3 u = norm(V(0, 1, 0) - t * t.y), f = cross(u, t); if (f.z < 0) f = -f;
		a.push_back(c + (u * std::cos(th * 0.01745329f) + f * std::sin(th * 0.01745329f)) * r);
	}
	std::vector<v3> lead = evenly({w[N - 3], w[N], mix(w[N], a[3], 0.5f) + V(0, 0.4f * RR, 0), a[3], a[6]}, h * 0.8f);      // 从背后翻上来，接到绳扣上
	v3 td = norm(a[M] - a[M - 1]);
	std::vector<v3> c = evenly({a[M], a[M] + td * 0.02f + V(-0.004f, 0, 0.006f), a[M] + V(-0.020f, -0.030f, 0.045f), a[M] + V(-0.030f, -0.080f, 0.070f)}, h * 0.8f);
	settle_rope(c, 2, h * 0.8f, 600, [&](int) { return RR * 0.95f; });
	strand all; all.r = RR; all.kind = 0;
	for (size_t i = b.size(); i-- > 1;) all.p.push_back(b[i]);
	KNOT0 = (int)all.p.size() - 8;
	for (int i = 0; i < N - 3; i++) all.p.push_back(w[i]);
	for (size_t i = 0; i + 1 < lead.size(); i++) all.p.push_back(lead[i]);
	TURN = (int)all.p.size();
	for (int i = 6; i <= M; i++) all.p.push_back(a[i]);
	KNOT1 = (int)all.p.size();
	for (size_t i = 1; i < c.size(); i++) all.p.push_back(c[i]);
	frames(all);
	T.push_back(all);
	fray(all.p[0], norm(all.p[0] - all.p[2]), 11); fray(all.p.back(), norm(all.p.back() - all.p[all.p.size() - 3]), 12);
	// 记进格子，问起来快
	HO = BOX.lo; HX = (int)std::ceil((BOX.hi.x - BOX.lo.x) / WIDE); HY = (int)std::ceil((BOX.hi.y - BOX.lo.y) / WIDE); HZ = (int)std::ceil((BOX.hi.z - BOX.lo.z) / WIDE);
	HASH.assign((size_t)HX * HY * HZ, {});
	for (int t = 0; t < (int)T.size(); t++) for (int i = 0; i + 1 < (int)T[t].p.size(); i++) {
		v3 A = T[t].p[i], B = T[t].p[i + 1]; float R = T[t].r + SEE + WIDE * 0.87f;
		int lo[3], hi[3]; const float q[3] = {A.x, A.y, A.z}, e[3] = {B.x, B.y, B.z}, o[3] = {HO.x, HO.y, HO.z}; const int m[3] = {HX, HY, HZ};
		for (int k = 0; k < 3; k++) { lo[k] = std::max(0, (int)std::floor((std::min(q[k], e[k]) - R - o[k]) / WIDE)); hi[k] = std::min(m[k] - 1, (int)std::floor((std::max(q[k], e[k]) + R - o[k]) / WIDE)); }
		for (int z = lo[2]; z <= hi[2]; z++) for (int y = lo[1]; y <= hi[1]; y++) for (int x = lo[0]; x <= hi[0]; x++) if (seg(HO + V(x + 0.5f, y + 0.5f, z + 0.5f) * WIDE, A, B, 0, 0) < R) HASH[((size_t)z * HY + y) * HX + x].push_back({t, i});
	}
	return true;
}
struct strandspot { float d, s, a, b, r; int t; };                    // 离绳子多远、在绳子的哪儿
static float rope_d(v3 p, strandspot* out = nullptr, bool knot = false) {
	static const bool LAID = lay_rope(); (void)LAID;
	int x = (int)std::floor((p.x - HO.x) / WIDE), y = (int)std::floor((p.y - HO.y) / WIDE), z = (int)std::floor((p.z - HO.z) / WIDE);
	if (out) *out = {SEE, 0, 1, 0, RR, -1};
	if (x < 0 || y < 0 || z < 0 || x >= HX || y >= HY || z >= HZ) return SEE;
	float best = SEE, bu = 0; int bt = -1, bi = 0;
	for (const auto& c : HASH[((size_t)z * HY + y) * HX + x]) {
		const strand& q = T[c.first];
		if (knot && (c.first || c.second < KNOT0 || c.second >= KNOT1 || (c.second >= KNOT0 + 8 && c.second < TURN))) continue;
		float u, d = seg(p, q.p[c.second], q.p[c.second + 1], q.r, q.r, &u);
		if (d < best) { best = d; bt = c.first; bi = c.second; bu = u; }
	}
	if (out && bt >= 0) {
		const strand& q = T[bt]; v3 k = norm(q.p[bi + 1] - q.p[bi]), e = p - mix(q.p[bi], q.p[bi + 1], bu), n = mix(q.n[bi], q.n[bi + 1], bu); n = norm(n - k * dot(n, k));
		*out = {best, mix(q.s[bi], q.s[bi + 1], bu), dot(e, n), dot(e, cross(k, n)), q.r, bt};
	}
	return best;
}
// 三股拧的麻绳，股里头还有细丝往反方向拧；散开的单股只有细丝
static float lay(const strandspot& q, float* groove, float* fibre) {
	float R = q.r;
	if (q.t > 0) { float y = 0.5f + 0.5f * std::sin(std::atan2(q.b, q.a) * 5.0f + q.s * 6.2831853f / (R * 5.2f)); *groove = 0.35f * (1 - y); *fibre = y * 2 - 1; return R * 0.16f * (1 - y); }
	float g = q.s * 6.2831853f / (R * 6.4f), best = 1e9f, ang = 0;
	for (int i = 0; i < 3; i++) { float c = g + i * 2.0943951f, x = q.a - std::cos(c) * R * 0.47f, y = q.b - std::sin(c) * R * 0.47f, l = std::sqrt(x * x + y * y); if (l < best) { best = l; ang = std::atan2(y, x) - c; } }
	float H = clampf(best - R * 0.55f - (std::sqrt(q.a * q.a + q.b * q.b) - R), -0.2f * R, 0.7f * R), y = 0.5f + 0.5f * std::sin(ang * 5.0f + q.s * 6.2831853f / (R * 2.6f));
	*groove = sat(H / (0.45f * R)); *fibre = y * 2 - 1;
	return H + R * 0.055f * (1 - y) + R * 0.05f * gn(V(ang * 6.0f, q.s * 160.0f, 0), 401);
}
static float rope_skin(v3 p) { strandspot q; float d = rope_d(p, &q), a, b; return q.t < 0 ? d : d + lay(q, &a, &b); }
static Paint rope_paint(v3 p, v3 n, float ao, float cave) {
	strandspot q; rope_d(p, &q); float g = 0, f = 0; if (q.t >= 0) lay(q, &g, &f);
	float low = step01(0.055f, 0.012f, p.y + 0.02f * gn(p * 14.0f, 402));                             // 拖在地上的那截泡黑了
	float t = 0.30f * (0.50f + 0.75f * (1.0f - g)) * (1.0f + 0.30f * f) * (1.0f + 0.35f * gn(V(q.s * 3.0f, 0.5f, q.t), 403)) * (1.0f + 0.20f * gn(p * 60.0f, 404)) * mix(1.0f, 0.62f, cave);
	t *= mix(1.0f, 0.30f, low) * mix(0.55f, 1.0f, step01(0.05f, 0.55f, ao));
	Paint c; c.alb = V(1.10f, 1.0f, 0.80f) * t; c.rough = mix(0.94f, 0.68f, low); c.damp = mix(0.45f + 0.15f * sat(n.y), 1.0f, low);
	return c;
}

// ---------------- 石头 ----------------
static float stone_body(v3 p) { return G.at(p); }
static float body(v3 p) { return std::fmin(G.at(p), rope_d(p)); }       // 看天、淋雨的时候两样都算，绳子底下才有影子
static float bed(v3 p) { return lie(p); }
static float fresh(v3) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.80f, -0.22f, 0.50f)), -0.180f, 0.022f, 0.9f, 141}, {norm(V(0.62f, 0.75f, 0.20f)), 0.150f, 0.018f, 0.6f, 151}};
static const seam SEAM[] = {{0.300f, 0.013f, 0.012f, 171}, {0.120f, 0.010f, 0.010f, 177}};
static const float LOW = 0.11f;
static const inkline INK[] = {{1, -0.200f, 0.034f, 0.360f, 0.140f, 1}, {1, -0.060f, 0.011f, 0.340f, 0.200f, 2}, {1, 0.105f, 0.022f, 0.690f, 0.260f, 3}};
static float crown(v3 p) {
	float d = -1e9f; for (int i = 8; i < 11; i++) d = std::fmax(d, dot(TALL[i].n, p) - TALL[i].d);
	float low = std::fmax(dot(STEP[6].n, p) - STEP[6].d, -0.5f) - 0.16f * step01(-0.34f, 0.12f, p.x + 0.10f * gn(p * 6.0f, 78) + 0.05f * gn(p * 23.0f, 79));      // 台阶那一级，往右慢慢没了
	return step01(-0.13f, -0.015f, std::fmax(d, low)) * (1.0f - 0.8f * near_eye(p));
}
static float sore(v3 p) { float y = bed(p); return sat(0.9f * step01(0.08f, 0.14f, y) * step01(0.24f, 0.20f, y)) * (1.0f - near_eye(p)); }
static const float FILM = 0.8f;
static const float PITS = 0.60f;
#define OWN_SKIN
#define WETROUGH 0.56f               // 顶面朝着天、正对着光，再滑就有白点子冲过 8.8
#define body stone_body
#include "limestone.hpp"
#undef body
static float polish(v3 p) { float s; worn(p, &s); return std::fmax(s, 0.8f * step01(0.012f, 0.000f, eye_d(p))) * step01(0.42f, 0.30f, len(p - EYE)); }
static float stone_skin(v3 p) {
	float d = stone_body(p);
	if (d > 0.04f || d < -0.04f) return d;
	float s = polish(p), r = rock_skin(p);
	if (s < 0.01f) return r;
	// 磨光的地方：坑和麻面都没了，只剩顺着绳子走向的细道子
	v3 q = p - EYE; float a = dot(q, AXIS); v3 e = q - AXIS * a; float g = std::atan2(e.y, e.x);
	float fine = 0.0007f * gn(V(g * 60.0f, a * 6.0f, len(e) * 5.0f), 301) + 0.0010f * gn(p * 24.0f, 302);
	return mix(r, d + fine, 0.88f * s);
}
static Paint stone_paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	float sky = step01(0.25f, 0.75f, n.y);                               // 朝天的面正对着光：糙一点、少湿一点，留着一片灰，不留白点子
	c.rough = mix(c.rough, std::fmax(c.rough, 0.66f), sky); c.damp *= mix(1.0f, 0.70f, sky);
	float s = polish(p) * (0.75f + 0.5f * gn(p * 11.0f, 303));
	if (s > 0.01f) {
		s = sat(s);
		float t = 0.23f * (1.0f + 0.25f * gn(p * 9.0f, 304) + 0.12f * gn(p * 70.0f, 305)) * mix(1.0f, 0.45f, cave);      // 手和绳子的油泥吃进去，颜色发深，滑得反光
		c.alb = mix(c.alb, V(1.02f, 1.0f, 0.94f) * t, 0.80f * s); c.rough = mix(c.rough, 0.48f, 0.85f * s); c.damp = mix(c.damp, 0.35f, s);
	}
	return c;
}
#if defined(ROPE_PIECE)                                              // 单出绳子这一块（moor_rope.cpp）
static float skin(v3 p) { return rope_skin(p); }
static Paint paint(v3 p, v3 n, float, float ao, float cave, float) { return rope_paint(p, n, ao, cave); }
#elif defined(BOTH_LOOK)                                             // 试样子的时候两样一起看
static float skin(v3 p) { return std::fmin(stone_skin(p), rope_skin(p)); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return rope_skin(p) < stone_skin(p) ? rope_paint(p, n, ao, cave) : stone_paint(p, n, flow, ao, cave, edge); }
#else
static float skin(v3 p) { return stone_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return stone_paint(p, n, flow, ao, cave, edge); }
#endif
#include "kernels.hpp"
// 网格：石头只照石头建，绳子只有绳扣照形状建，别处一圈一圈扫出来（lib.py 的 sweep）
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	rope_d(V(0, 0, 0));
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
#ifdef ROPE_PIECE
		out[((size_t)k * ny + j) * nx + i] = rope_d(p, nullptr, true);
#else
		out[((size_t)k * ny + j) * nx + i] = G.at(p);
#endif
	}
}
#ifdef ROPE_PIECE
// 给 Python 扫绳子用：一行一个点（第几条、哪种、撕没撕、从多远起扫、位置 3、粗、走了多远、横轴 3）。直的地方隔四厘米半一圈，弯的地方密；整条绳子截成几段，头尾互相套进去一截
extern "C" int tubes(float* out, int cap) {
	rope_d(V(0, 0, 0));
	const strand& A = T[0]; const int far = 0, last = (int)A.p.size() - 1, m = KNOT0 / 2, w = (KNOT0 + 8 + TURN) / 2;
	struct cut { int t, a, b; }; std::vector<cut> C{{0, KNOT0 + 4, m}, {0, m + 4, far}, {0, KNOT0 + 5, w}, {0, w - 4, TURN + 4}, {0, KNOT1 - 4, last}};
	for (int t = 1; t < (int)T.size(); t++) C.push_back({t, 0, (int)T[t].p.size() - 1});
	int n = 0;
	for (int c = 0; c < (int)C.size(); c++) {
		const strand& q = T[C[c].t]; int d = C[c].b > C[c].a ? 1 : -1, from = C[c].a; float gone = 0, since = 0; v3 was = norm(q.p[from + d] - q.p[from]);
		for (int i = C[c].a; ; i += d) {
			if (i != from) { float l = len(q.p[i] - q.p[i - d]); gone += l; since += l; }
			bool end = i == C[c].b;
			v3 now = end ? was : norm(q.p[i + d] - q.p[i]);
			if (i == from || end || dot(was, now) < 0.965f || since > 0.045f) {      // 拐了十五度，或者走了四厘米半
				if (out && n < cap) { float* o = out + n * 12; o[0] = (float)c; o[1] = C[c].t ? 2.0f : 1.0f; o[2] = 1; o[3] = -1; o[4] = q.p[i].x; o[5] = q.p[i].y; o[6] = q.p[i].z; o[7] = q.r; o[8] = gone; o[9] = q.n[i].x; o[10] = q.n[i].y; o[11] = q.n[i].z; }
				n++; since = 0; was = now;
			}
			if (end) break;
		}
	}
	return n;
}
extern "C" void around(int n, const float* in, float* out) { for (int i = 0; i < n; i++) out[i] = in[i * 4 + 3]; }
#endif
