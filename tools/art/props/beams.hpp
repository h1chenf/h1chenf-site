// 拆房子拆下来的旧方料：补路的垫木、断桥的横木都从这儿来。写一张表，一行一根，没有两根一样。
// 一根料是这么来的：圆木砍成方的，棱上还留着一溜没砍到的圆皮；四个面让阔斧一片一片削过；身上有原先房子上的卯眼、搭口、榫头；两头或锯平、或斧子砍、或烂圆、或撕断。
// 木头的皮和颜色照 timber.hpp。各根各顺各的纹：第 i 根的 t 加上 10 米乘 i，KNOT[]、SPLIT[] 里写给哪一根就把 t 写到哪一段去。
// 用它的 .cpp 先写好：
//   BEAM[]、NBM                  料
//   SLOT[]                      身上挖掉的：卯眼、搭口、钉眼
//   KNOT[] SPLIT[] RINGW RELIEF  见 timber.hpp
// 装进来以后写好：
//   float soil_near(v3 p)       离土多远（挨着土的地方发黑、烂）
//   float trodden(v3 p)         脚磨得多厉害，0 到 1
#pragma once
#include "core.hpp"

struct beam {
	v3 a, b;                    // 两头的正中，a 是 t = 0 那头
	float ha, hb, roll;         // 半宽、半厚、顺着长转过去多少（弧度，正的 = 宽的那一面往上抬）
	int seed;                   // 每根一个号，不许重
	float wane, bow;            // 棱上留着多少圆皮：0 四棱见线，1 跟圆木差不多；中间往下坠多少（米）
	int e0, e1;                 // 两头：0 锯平 1 斧子砍 2 烂圆了 3 撕断的 4 榫头
	float x0, x1;               // 斧口深浅、烂进去多深、茬多长、榫头多长
	float tone, rot;            // 比别的深还是浅（1 = 一样）；整根烂了几成
};
struct slot { int of, face; float t, off, len, wide, deep; };              // 第几根；哪一面（0 宽的那头、1 朝上、2 宽的另一头、3 朝下）；顺着长在哪、横着偏多少；半长、半宽、多深。半长等于半宽的是圆眼
struct posed { v3 T, A, B; float L; v3 lo, hi; };
static std::vector<posed> POSED;
extern const beam BEAM[]; extern const slot SLOT[]; extern const int NBM, NSL;
static thread_local int BM = 0;                                            // 眼下这一点是哪一根的

// 圆木不是一样粗的：写了 GIRTH(i, u, q) 的，第 i 根从头到尾第 u 成（0 到 1）那儿粗成几倍（q.a、q.b 是横着的两个方向）。不写就一样粗。GIRTH_MOST 是最粗的倍数
#ifndef GIRTH
#define GIRTH(i, u, q) 1.0f
#define GIRTH_MOST 1.0f
#endif
static bool pose() {
	if (!POSED.empty()) return true;
	for (int i = 0; i < NBM; i++) {
		const beam& m = BEAM[i]; posed g;
		g.L = len(m.b - m.a); g.T = norm(m.b - m.a);
		v3 up = norm(V(0, 1, 0) - g.T * g.T.y), sd = cross(up, g.T); const float c = std::cos(m.roll), s = std::sin(m.roll);
		g.A = sd * c + up * s; g.B = up * c - sd * s;
		g.lo = V(9e9f, 9e9f, 9e9f); g.hi = V(-9e9f, -9e9f, -9e9f);
		for (int k = 0; k < 8; k++) {
			v3 w = (k & 1 ? m.b + g.T * (m.e1 == 4 ? m.x1 : m.e1 == 3 ? 2.4f * m.x1 : 0.0f) : m.a - g.T * (m.e0 == 4 ? m.x0 : m.e0 == 3 ? 2.4f * m.x0 : 0.0f)) + g.A * ((k & 2 ? 1 : -1) * m.ha * GIRTH_MOST) + g.B * ((k & 4 ? 1 : -1) * m.hb * GIRTH_MOST);
			g.lo = V(std::fmin(g.lo.x, w.x), std::fmin(g.lo.y, w.y - m.bow), std::fmin(g.lo.z, w.z)); g.hi = V(std::fmax(g.hi.x, w.x), std::fmax(g.hi.y, w.y), std::fmax(g.hi.z, w.z));
		}
		POSED.push_back(g);
	}
	return true;
}
static thread_local float FAT = 1.0f;                                      // 刚量的那一点上，这根粗成几倍
static inline tim in_beam(v3 p, int i) {
	const posed& g = POSED[i]; const v3 e = p - BEAM[i].a; tim q{dot(e, g.T), dot(e, g.A), dot(e, g.B)};
	const float u = sat(q.t / g.L); q.b += BEAM[i].bow * 4.0f * u * (1.0f - u);
	FAT = GIRTH(i, u, q); q.a /= FAT; q.b /= FAT; return q;
}
static const float PITH[2] = {0.0f, 0.0f};
static tim frame(v3 p) { tim q = in_beam(p, BM); q.t += 10.0f * BM; return q; }
static tim grain(v3 p) {                                                   // 树芯多半不在正中：各根偏各的
	tim q = frame(p); const beam& m = BEAM[BM];
	q.a -= 0.75f * m.ha * (rnd1(m.seed, 851) - 0.5f); q.b -= 0.75f * m.hb * (rnd1(m.seed, 852) - 0.5f) - 0.12f * m.hb; return q;
}
static float damp_at(v3 p, const tim& q);
#include "timber.hpp"

// 阔斧一斧一斧削下来的平窝：隔一拃一个，斜着的，交界一道浅坎；有一片没一片
static inline float axed(float t, float c, int s) {
	const float w = (t + 0.45f * c) / 0.150f + 0.60f * gn(V(t * 1.9f, c * 4.0f, s * 1.7f), 811) + 90.0f; const int k = (int)std::floor(w); const float f = w - k, r = rnd1(k, 812 + s);
	return (0.0010f + 0.0052f * r * r) * 6.75f * f * f * (1.0f - f) * step01(-0.35f, 0.15f, gn(V(t * 2.3f, c * 5.0f, s * 2.9f), 813));
}
// 撕断的头：木头顺着纹一片一片撕开，片片长短差得远，越往梢上越薄；薄板子顺着宽撕，粗梁顺着年轮撕
static float torn_end(const tim& q, float out, float x, int sd, bool board) {
	const float th = board ? 1.45f + 0.2f * (rnd1(sd, 861) - 0.5f) : 1.1f * (rnd1(sd, 861) - 0.5f), co = std::cos(th), si = std::sin(th), big = board ? 0.052f : 0.040f;
	const float c = (q.b * co + q.a * si) / big + 0.55f * gn(V(q.a * 9.0f, q.b * 9.0f, sd * 1.3f), 862) + 40.0f, l = (q.a * co - q.b * si), root_ = out + 0.10f * x + 0.35f * x * gn(V(c * 0.35f, l * 7.0f, sd * 2.1f), 863);
	if (root_ < 0) return root_ * 0.7f;                                        // 茬子根上：高高低低的一片断面
	const int i = (int)std::floor(c); float d = root_ * 0.7f;
	for (int k = i - 1; k <= i + 1; k++) {
		const float r = rnd1(k, 864 + sd), L = x * (0.10f + 2.1f * r * r * r) * (0.75f + 0.8f * gn(V(l * 11.0f, k * 3.1f, sd * 1.7f), 865)), u = sat(out / std::fmax(L, 0.01f));
		const float half = 0.5f * (0.70f + 0.6f * rnd1(k, 866 + sd)) * (1.0f - 0.80f * u * u), off = 0.35f * u * (rnd1(k, 867 + sd) - 0.5f);
		d = std::fmin(d, smax((std::fabs(c - k - 0.5f - off) - half) * big * 0.75f, (out - L - 0.018f * gn(V(l * 60.0f, c * 5.0f, sd), 868)) * 0.55f, 0.003f));
	}
	return d;
}
static float beam_d(int i, const tim& q) {
	const beam& m = BEAM[i]; const posed& g = POSED[i];
	const float t0 = m.e0 == 4 ? m.x0 : m.e0 == 3 ? 2.4f * m.x0 : 0.0f, t1 = g.L + (m.e1 == 4 ? m.x1 : m.e1 == 3 ? 2.4f * m.x1 : 0.0f), rude = std::fmax(std::fmax(std::fabs(q.a) - m.ha, std::fabs(q.b) - m.hb), std::fmax(-q.t - t0, q.t - t1));
	if (rude > 0.07f) return rude - 0.03f;                                  // 远的随便答，只许小不许大
	const float s = m.seed * 3.71f, N = q.t + s, va = q.a > 0 ? 1.5f : 4.5f, vb = q.b > 0 ? 7.5f : 11.5f;
	const float fa = std::fabs(q.a) - m.ha * (1.0f + 0.050f * gn(V(N * 0.9f, va, 0.5f), 801)) + 0.0040f * gn(V(N * 3.3f, q.b * 6.0f, va), 802) + axed(N, q.b, m.seed * 4 + (q.a > 0));
	const float fb = std::fabs(q.b) - m.hb * (1.0f + 0.050f * gn(V(N * 0.8f, vb, 0.5f), 801)) + 0.0040f * gn(V(N * 3.1f, q.a * 6.0f, vb), 802) + axed(N, q.a, m.seed * 4 + 2 + (q.b > 0));
	const float r = std::sqrt(q.a * q.a + q.b * q.b), R = mix(std::sqrt(m.ha * m.ha + m.hb * m.hb), 1.05f * std::fmax(m.ha, m.hb), m.wane) * (1.0f + 0.050f * gn(V(N * 0.8f, q.a * 4.0f, q.b * 4.0f), 803));
	const float soft = 0.007f + 0.014f * step01(-0.20f, 0.35f, gn(V(N * 2.3f, va, vb), 804));
	float d = smax(smax(fa, fb, soft), r - R, 0.014f);
	d += 0.0050f * gullies({N, q.a, q.b});                                  // 雨水顺着纹冲出来的长沟
	if (m.rot > 0) d += m.rot * (0.022f * sat(0.15f + fbm(V(N * 2.6f, q.a * 9.0f, q.b * 9.0f), 3, 623, 0.6f)) + 0.014f * step01(0.15f, 0.45f, gn(V(N * 1.3f, q.a * 4.0f, q.b * 4.0f), 624)));
	for (int e = 0; e < 2; e++) {                                           // 两头
		const int kind = e ? m.e1 : m.e0, sd = m.seed * 2 + e; const float x = e ? m.x1 : m.x0; float out = e ? q.t - g.L : -q.t;
		if (out < -0.32f) continue;
		out += 0.17f * (rnd1(sd, 821) - 0.5f) * q.a + 0.17f * (rnd1(sd, 822) - 0.5f) * q.b;
		const float z = s + 5.3f * e;
		if (kind == 0) d = smax(d, out + 0.0034f * gn(V(q.a * 15.0f, q.b * 15.0f, z), 611), 0.008f);
		else if (kind == 1) {                                                  // 斧子两面对着砍断的：一个扁楔子，每一斧一个面
			const float k = 1.45f * x / m.hb, r0 = 0.5f * (rnd1(sd, 825) - 0.5f) * m.hb;
			d = smax(d, (out + k * std::fabs(q.b - r0 + 0.20f * q.a) + 0.45f * x * facets(V(q.a, q.b, z), 0.070f, 613) + 0.12f * x * chips(V(q.a, q.b, z), 0.03f, 614)) / std::sqrt(1.0f + k * k), 0.006f);
		} else if (kind == 2) {                                               // 烂了：边上秃，芯子空
			const float u = sqr(q.a / m.ha) + sqr(q.b / m.hb);
			d = smax(d, (out + x * (0.55f * u - 0.35f + 0.95f * bell(std::sqrt(u), 0.50f) + 1.15f * fbm(V(q.a * 13.0f, q.b * 13.0f, z), 3, 615, 0.6f))) * 0.55f, 0.010f);
		}
		else if (kind == 3) d = smax(d, torn_end(q, out, x, sd, m.hb < 0.06f), 0.003f);
		else {                                                              // 榫头：当中三分之一厚的一片舌头，头上磕秃了
			const float tongue = std::fmax(std::fabs(q.a + 0.10f * m.ha) - 0.34f * m.ha, std::fabs(q.b) - 0.78f * m.hb), tip = out - x + 0.35f * x * std::fmax(gn(V(q.b * 9.0f, z, 0.5f), 617) + 0.55f * q.b / m.hb, 0.0f);
			d = smax(d, std::fmin(out, smax(tongue, tip, 0.008f)), 0.005f);
		}
	}
	for (int k = 0; k < NSL; k++) {                                         // 卯眼、搭口：凿出来的，四边不齐
		const slot& c = SLOT[k]; if (c.of != i) continue;
		const float e = q.t - c.t, w = ((c.face & 1) ? q.a : q.b) - c.off, in = c.face == 0 ? m.ha - q.a : c.face == 1 ? m.hb - q.b : c.face == 2 ? m.ha + q.a : m.hb + q.b;
		float h = c.len == c.wide ? std::sqrt(e * e + w * w) - c.len : smax(std::fabs(e + 0.06f * w) - c.len, std::fabs(w - 0.03f * e) - c.wide, 0.008f);
		h += 0.0035f * gn(V(e * 21.0f, w * 21.0f, in * 12.0f + s), 831);
		d = smax(d, -std::fmax(h, in - c.deep + 0.007f * gn(V(e * 17.0f, w * 17.0f, s), 832)), 0.005f);
	}
	return cracks(d, {q.t + 10.0f * i, q.a, q.b});
}
// 离最近的料多远；which 是哪一根（-1 = 附近没有）
static float beams(v3 p, int* which) {
	float d = 0.25f; *which = -1;
	for (int i = 0; i < NBM; i++) {
		const posed& g = POSED[i];
		const v3 o = V(std::fmax(std::fmax(g.lo.x - p.x, p.x - g.hi.x), 0.0f), std::fmax(std::fmax(g.lo.y - p.y, p.y - g.hi.y), 0.0f), std::fmax(std::fmax(g.lo.z - p.z, p.z - g.hi.z), 0.0f));
		if (len(o) - 0.03f > d) continue;
		const tim q = in_beam(p, i); const float fat = FAT, v = beam_d(i, q) * std::fmin(fat, 1.0f);
		if (v < d) { d = v; *which = i; }
	}
	return d;
}
// ==== 往下只管细处和颜色 ====
static float soil_near(v3 p);
static float trodden(v3 p);
static float damp_at(v3 p, const tim& q) {
	const float L = POSED[BM].L, t = q.t - 10.0f * BM, end = std::fmin(t, L - t);
	const float under = 0.60f * step01(-0.15f, -0.85f, q.b / BEAM[BM].hb), tip = 0.72f * step01(0.20f, 0.01f, end + 0.03f * gn(V(q.a * 40.0f, q.b * 40.0f, BM * 3.1f), 841));
	const float wet = BEAM[BM].hb < 0.06f ? 0.50f : mix(0.95f, 0.55f, step01(0.2f, 0.7f, q.b / BEAM[BM].hb));      // 朝天的那一面再湿也不烂成一小块一小块的；薄板子四面都不烂成块，不然窄边上一道黑一道白，像桦树
	return std::fmax(std::fmax(wet * step01(0.085f, 0.0f, soil_near(p)), under), std::fmax(tip, 0.80f * BEAM[BM].rot));
}
static inline float on_end(v3 n) { return step01(0.62f, 0.86f, std::fabs(dot(n, POSED[BM].T))); }        // 端面，露着一圈圈年轮
static inline float eye(const tim& q) {                                                               // 端面上的年轮：有密有疏，不是一圈一圈画出来的靶子。0 软 1 硬
	const float r = ringr(q), w = 0.45f * RINGW, u = r / w + 0.55f * gn(V(r * 31.0f, 0.5f, BM * 1.9f), 847) + 0.22f * gn(V(q.a * 13.0f, q.b * 13.0f, BM * 2.3f), 846);
	return mix(0.55f, hard(u, 1.0f), 0.30f + 0.70f * step01(-0.25f, 0.30f, gn(V(q.a * 8.0f, q.b * 8.0f, BM * 4.1f), 848)));
}
static inline float rays(const tim& q) {                                                              // 端面上从树芯往外裂的一道道
	const float l = std::sqrt(q.a * q.a + q.b * q.b) + 1e-5f, z = BM * 1.7f + (q.t - 10.0f * BM > 0.5f * POSED[BM].L ? 5.0f : 0.0f);
	const float x = std::fabs(gn(V(q.a / l * 3.6f, q.b / l * 3.6f, z), 643) + 0.22f * gn(V(q.a * 50.0f, q.b * 50.0f, z), 644)), y = std::fabs(gn(V(q.a / l * 12.0f, q.b / l * 12.0f, z + 3.0f), 645));
	const float some = step01(-0.25f, 0.25f, gn(V(q.a / l * 1.3f, q.b / l * 1.3f, z + 9.0f), 646)) * (0.45f + 0.75f * rnd1(BM, 853));          // 半边裂得多、半边少；各根也不一样
	const float board = BEAM[BM].hb < 0.06f ? 0.55f * step01(0.1f, 0.8f, q.b / BEAM[BM].hb) : 1.0f;       // 薄板子只从朝天那面往下裂半道
	return board * some * std::fmax(step01(0.060f, 0.006f, x), 0.32f * step01(0.09f, 0.0f, y)) * step01(0.010f, 0.035f, l);
}
static float beam_skin(v3 p, float d, int i, v3 n) {
	BM = i; const tim q = grain(p); const float end = on_end(n), top = step01(0.55f, 0.85f, dot(n, POSED[i].B)) * step01(0.45f, 0.75f, n.y);
	float r = wood_skin(p, d);
	if (end > 0) r = mix(r, d + 0.0021f * (1.0f - eye(q)) + 0.0068f * rays(q) + 0.0026f * fbm(p * 45.0f, 3, 842) + 0.0014f * gn(V((q.a + 0.3f * q.b) * 9.0f, (q.b - 0.3f * q.a) * 120.0f, BM * 1.3f), 849), end);          // 锯口一道一道的
	const float worn = trodden(p) * top;
	if (worn > 0) r = mix(r, d + 0.0022f * (1.0f - hard(ringr(q), RINGW)) + 0.0008f * gn(V(q.a * 170.0f, q.t * 5.0f, q.b * 170.0f), 523), 0.85f * worn);      // 脚踩的当中磨平了
	return r;
}
static Paint beam_paint(v3 p, v3 n, float flow, float cave, float edge, int i) {
	BM = i; const tim q = grain(p); const float end = on_end(n), top = step01(0.45f, 0.80f, n.y), worn = trodden(p) * top;
	Paint c = wood_paint(p, n, flow, cave, edge);
	c.alb = c.alb * BEAM[i].tone;
	if (end > 0) {                                                                                    // 端面吃水，比身上深；年轮硬的那几圈浅
		const tim o = frame(p); const float rim = step01(0.70f, 1.0f, std::fmax(std::fabs(o.a) / BEAM[i].ha, std::fabs(o.b) / BEAM[i].hb) + 0.12f * gn(V(q.a * 16.0f, q.b * 16.0f, BM * 2.9f), 845));
		const float t = (BEAM[i].hb < 0.06f ? 0.145f : 0.200f) * BEAM[i].tone * (0.72f + 0.40f * eye(q)) * (1.0f - 0.72f * rays(q)) * (1.0f - 0.35f * rim) * (1.0f + 0.55f * fbm(p * 16.0f, 4, 843, 0.6f) + 0.8f * edge) * mix(1.0f, 0.3f, cave);
		c.alb = mix(c.alb, V(1.04f, 1.0f, 0.92f) * t, end); c.rough = mix(c.rough, 0.86f, end); c.damp = mix(c.damp, 0.60f, end);
	}
	if (top > 0) {                                                                                    // 走的那一面：雨打脚踩，发黑，当中磨出光来
		const float h = hard(ringr(q), RINGW), film = step01(-0.12f, 0.35f, gn(V(p.x * 2.7f, 0.5f, p.z * 2.2f), 355) + 0.35f * gn(V(p.x * 9.0f, 0.5f, p.z * 8.0f), 356));
		const float t = 0.205f * BEAM[i].tone * (0.62f + 0.58f * h) * (1.0f + 0.30f * gn(V(q.a * 150.0f, q.t * 4.0f, 0.5f), 531) + 0.45f * edge) * mix(1.0f, 0.4f, cave);
		c.alb = mix(c.alb, V(1.03f, 1.0f, 0.93f) * t, 0.80f * top); c.rough = mix(c.rough, mix(0.80f, 0.50f, std::fmax(0.8f * worn, 0.6f * film)), top); c.damp = mix(c.damp, 0.35f + 0.55f * film, top);
	}
	return c;
}
