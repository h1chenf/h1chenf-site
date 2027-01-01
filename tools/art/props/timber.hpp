// 老木头的皮：软的年轮烂掉、硬的凸出来；干裂的长缝往芯子里走；节疤把年轮挤开；脚下发黑往上洇。
// 用它的 .cpp 先写好：
//   frame(p)    那一点在这根木头里的位置：t 顺着长、a 和 b 横着（离芯子）
//   grain(p)    同上，细纹用的；一件里有两根木头，各顺各的就在这儿分
//   PITH        树芯偏在哪儿（锯出来的方料，芯子多半不在正中）
//   KNOT[]      节疤：t、朝哪边（度）、多大
//   SPLIT[]     干裂的长缝：朝哪边、从 t0 到 t1、多宽、多深
//   RINGW       一圈年轮多宽（米）。比真的宽一倍，镜头里才看得见
//   RELIEF      硬的比软的高出多少（米）
//   damp_at(p, q)  潮气洇到哪儿：1 发黑，0 干的。0.75 往上的地方烂透了，裂成一小块一小块的
//   raw(p, q)   新撕开的茬（0 到 1）：颜色浅、毛的。写 .cpp 时先 #define RAW 再写 raw()，不写就是没有
// 边上磕掉的长木片：prepare() 里 knock(G, 几口, 小, 大, 种子, 哪儿, false, 1.0f, along)，along(p) 答纹理朝哪边
#pragma once
#include "core.hpp"

#ifndef WETWOOD
#define WETWOOD 0.40f                // 挂着水的木头多滑
#endif
#ifndef RINGVARY
#define RINGVARY 0.0f                // 年轮一圈宽一圈窄差多少（0 到 1）。大的平面上写 0.9，不然一道一道一样宽，像瓦楞铁皮
#endif
#ifndef CALM
#define CALM(q) 0.0f                 // 光着、几乎没纹的地方：1 最光。枯树要留出三分之一
#endif

// 到芯子多远（年轮就是按这个一圈一圈数的）
static float ringr(const tim& q) {
	float a = q.a - PITH[0] - 0.022f * gn(V(q.t * 1.1f, 1.5f, 0), 501), b = q.b - PITH[1] - 0.022f * gn(V(q.t * 1.1f, 7.5f, 0), 502);
	float r = std::sqrt(a * a + b * b);
	r += 0.014f * gn(V(q.a * 6.0f, q.t * 0.9f, q.b * 6.0f), 503) + 0.0035f * gn(V(q.a * 19.0f, q.t * 2.4f, q.b * 19.0f), 504);
	for (const knot& k : KNOT) {
		if (k.size <= 0) continue;
		float c = std::cos(k.ang * 0.01745329f), s = std::sin(k.ang * 0.01745329f), out = a * c + b * s;
		if (out < 0) continue;
		float side = -a * s + b * c, d = std::sqrt(side * side + sqr((q.t - k.t - out * 0.25f) * 0.72f));
		r = mix(r, d * 0.85f + 0.004f, step01(k.size * 1.1f, k.size * 0.5f, d));                     // 节疤里头自己又是一圈一圈
		r += k.size * 0.75f * bell(d - k.size * 0.9f, k.size * 1.1f) * step01(k.size * 0.5f, k.size * 1.1f, d);
	}
	return r + RINGVARY * RINGW * gn(V(r / (RINGW * 2.7f), 3.5f, 1.5f), 508);
}
static inline float knot_at(const tim& q, float* rim) {
	float w = 0; *rim = 0;
	for (const knot& k : KNOT) {
		if (k.size <= 0) continue;
		float c = std::cos(k.ang * 0.01745329f), s = std::sin(k.ang * 0.01745329f), a = q.a - PITH[0], b = q.b - PITH[1], out = a * c + b * s;
		if (out < 0) continue;
		float side = -a * s + b * c, d = std::sqrt(side * side + sqr((q.t - k.t - out * 0.25f) * 0.72f));
		// 不是正圆，外头那圈缝也是断断续续的，不然像贴上去的一只眼睛
		d *= 1.0f + 0.22f * gn(V(side / k.size * 0.9f, (q.t - k.t) / k.size * 0.7f, k.ang), 505) + 0.08f * gn(V(side / k.size * 3.0f, (q.t - k.t) / k.size * 3.0f, k.ang), 506);
		w = std::fmax(w, step01(k.size * 1.05f, k.size * 0.80f, d)); *rim = std::fmax(*rim, bell(d - k.size * 0.98f, k.size * 0.10f) * mix(0.10f, 0.85f, step01(-0.15f, 0.30f, gn(V(side / k.size * 1.3f, (q.t - k.t) / k.size * 1.1f, k.ang + 9.0f), 507))));
	}
	return w;
}
// 一圈里头：先软后硬，到头陡地断开。0 最软，1 最硬
static inline float hard(float r, float w) { float f = r / w; f -= std::floor(f); return std::pow(f, 2.1f) * step01(1.0f, 0.94f, f); }
// 没锯过的圆枝干面上看不见年轮，只有顺着长的丝：写 .cpp 时先 #define ROUND
static inline float ringh(const tim& q, float r, float w, int s) {
#ifdef ROUND
	(void)r;
	float k = (1.1f / w) * (1.0f + 0.75f * gn(V(q.a * 5.0f, q.t * 0.8f, q.b * 5.0f), s + 40));                   // 有的地方宽、有的地方窄
	return mix(sat(0.55f + 0.75f * gn(V(q.a * k, q.t * 1.3f, q.b * k), s)), 0.58f, 0.85f * CALM(q));
#else
	(void)q; (void)s;
	return hard(r, w);
#endif
}

// 干裂的长缝：顺着纹理走，中间宽两头尖，往芯子里楔进去
static float cracks(float d, const tim& q) {
	for (const split& k : SPLIT) {
		if (k.wide <= 0 || q.t < k.t0 || q.t > k.t1) continue;
		float tt = (q.t - k.t0) / (k.t1 - k.t0), open = std::pow(std::fmax(std::sin(3.14159265f * tt), 0.0f), 0.65f);
		float c = std::cos(k.ang * 0.01745329f), s = std::sin(k.ang * 0.01745329f), out = q.a * c + q.b * s;
		if (out < 0) continue;
		float lat = -q.a * s + q.b * c + 0.016f * gn(V(q.t * 1.9f, 0.5f, (float)k.seed), 511) + 0.0045f * gn(V(q.t * 8.0f, 0.5f, (float)k.seed), 512) + 0.0012f * gn(V(q.t * 33.0f, 0.5f, (float)k.seed), 513);
		float far = out - d;                                                          // 表面在这个方向上离芯子多远
		float w = k.wide * open * sat(1.0f - (far - out) / (k.deep * open + 0.001f));    // 越往里越窄
		d = smax(d, w - std::fabs(lat), 0.0025f);
	}
	return d;
}

// 大的沟脊：雨水顺着纹理冲出来的长沟，隔三五厘米一道，绕着节疤走。镜头里看得见的就是这个
static float gullies(const tim& q) {
	float bend = 0.022f * gn(V(q.t * 1.7f, 2.5f, 0), 541);
	v3 u = V((q.a + bend) * 17.0f, q.t * 0.75f, (q.b - bend) * 17.0f);
	float g = std::fabs(gn(u, 542) + 0.35f * gn(u * V(2.1f, 2.6f, 2.1f), 543)), w = step01(-0.30f, 0.30f, gn(V(q.a * 3.0f, q.t * 1.3f, q.b * 3.0f), 544));
	return step01(0.17f, 0.0f, g) * mix(0.35f, 1.0f, w);
}
// 撕断的茬：一丛长刺。a、b 是横着的两向，big 一根多粗，tall 高低差多少
static float spikes(float a, float b, float big, float tall, int s) {
	cell c = worley(V(a / big, 0.5f, b / big) + V(gn(V(a * 24.0f, 0, b * 24.0f), s + 1), 0, gn(V(a * 24.0f, 5, b * 24.0f), s + 2)) * 0.35f, s, 0.85f);
	return tall * (rnd(c.id) - 0.35f) - tall * 1.15f * c.f1;
}
// ==== 往下只管细处和颜色 ====
static float wood_skin(v3 p, float d) {
	tim q = grain(p);
	float r = ringr(q), rim, kn = knot_at(q, &rim);
	float wear = (0.55f + 0.45f * step01(-0.25f, 0.35f, gn(V(q.a * 5.0f, q.t * 1.3f, q.b * 5.0f), 521))) * (1.0f - 0.80f * CALM(q));
	float R = RELIEF * wear * mix(1.0f, 0.35f, kn);
	d += R * (1.0f - ringh(q, r, RINGW, 551)) + 0.30f * R * (1.0f - ringh(q, r + 0.0013f, RINGW * 0.29f, 552));
	d -= 0.0040f * kn; d += 0.0050f * rim;                                             // 节疤硬，鼓着，外头一圈缝
	// 纤维：一丝一丝顺着长；再有些短短的细裂
	d += 0.0011f * gn(V(q.a * 170.0f, q.t * 5.0f, q.b * 170.0f), 523) + 0.0009f * gn(V(q.a * 330.0f, q.t * 12.0f, q.b * 330.0f), 524);
	float hair = std::fabs(gn(V(q.a * 52.0f, q.t * 1.5f, q.b * 52.0f), 525));
	d += 0.0042f * (1.0f - 0.9f * CALM(q)) * step01(0.055f, 0.0f, hair) * step01(-0.05f, 0.25f, gn(V(q.a * 9.0f, q.t * 2.6f, q.b * 9.0f), 526));
	// 烂透的地方：顺着纹、横着纹裂成一小块一小块，块和块之间缩开一道缝，有的整块掉了
	float rot = step01(0.62f, 0.88f, damp_at(p, frame(p)) + 0.22f * gn(V(q.a * 14.0f, q.t * 5.0f, q.b * 14.0f), 561)) * (1.0f - kn);
	if (rot > 0) {
		float seam, e = blocks(V(q.a + 0.005f * gn(V(q.a * 22.0f, q.t * 14.0f, q.b * 22.0f), 562), q.t + 0.006f * gn(V(q.a * 24.0f, q.t * 11.0f, q.b * 24.0f), 563), q.b + 0.005f * gn(V(q.a * 22.0f, q.t * 13.0f, q.b * 22.0f), 564)), V(0.030f, 0.036f, 0.030f), 565, &seam);
		d += rot * (0.0052f * bell(seam, 0.0021f) + 0.0040f * step01(0.70f, 0.95f, e) + 0.0012f * e);
	}
	// 虫眼
	cell w = worley(V(q.a * 42.0f, q.t * 30.0f, q.b * 42.0f), 527);
	d += 0.0060f * step01(0.16f, 0.09f, w.f1) * (rnd(w.id) < 0.35f ? 1.0f : 0.0f) * step01(0.15f, 0.35f, gn(V(q.a * 4.0f, q.t * 2.2f, q.b * 4.0f), 528));
	return d;
}

static Paint wood_paint(v3 p, v3 n, float flow, float cave, float edge) {
	Paint c;
	tim q = grain(p);
	float r = ringr(q), rim, kn = knot_at(q, &rim), h = ringh(q, r, RINGW, 551), h2 = ringh(q, r + 0.0013f, RINGW * 0.29f, 552);
	// 风吹雨打多年，木头是银灰的；凸的亮，凹的积黑
	float t = 0.52f * (0.50f + 0.60f * h + 0.18f * h2) * (1.0f + 0.22f * gn(V(q.a * 150.0f, q.t * 4.0f, q.b * 150.0f), 531) + 0.30f * fbm(V(q.a * 5.0f, q.t * 1.1f, q.b * 5.0f), 3, 532));
	t *= (1.0f + 0.60f * edge) * mix(1.0f, 0.18f, cave);
	v3 a = mix(V(0.97f, 1.0f, 1.03f), V(1.14f, 1.0f, 0.82f), step01(-0.1f, 0.4f, gn(V(q.a * 4.0f, q.t * 1.7f, q.b * 4.0f), 533)) * 0.7f) * t;
	a = mix(a, a * 0.45f, kn * 0.8f + 0.5f * rim);
	// 潮气：从脚下、断头往里洇，边上一缕一缕的
	float comb = gn(V(q.a * 60.0f, q.t * 1.8f, q.b * 60.0f), 534) + 0.6f * gn(V(q.a * 16.0f, q.t * 1.2f, q.b * 16.0f), 535);
	float soak = sat(step01(0.30f, 0.72f, damp_at(p, frame(p)) + 0.30f * comb));
	a = mix(a, V(0.088f, 0.084f, 0.075f) * (0.75f + 0.8f * h + 0.9f * edge) * mix(1.0f, 0.4f, cave), 0.88f * soak);
	float run = step01(0.55f, 1.3f, flow * (1.0f + 0.8f * comb));
	a = a * mix(1.0f, 0.62f, run);
	// 朝天的面、裂缝里头长苔
	float m = step01(0.35f, 0.80f, n.y) * step01(0.0f, 0.30f, gn(p * 6.0f, 536) + 0.25f * soak) * 0.85f;
	a = mix(a, V(0.085f, 0.110f, 0.052f) * (1.0f + 0.8f * gn(p * 80.0f, 537)) * mix(1.0f, 0.4f, cave), m);
	// 干湿：淋着的发黑发亮，背着雨的是干的，银灰、糙。湿的地方水挂在硬的那几道棱上，高光是一丝一丝顺着纹的，不是一片油
	float beat = rained(p, n) * sat(0.30f + 0.95f * (n.y * 0.98f + n.x * 0.17f)), rag = fbm(V(q.a * 40.0f, q.t * 3.0f, q.b * 40.0f), 3, 538, 0.6f);
	float wet = step01(0.22f, 0.62f, beat + 0.80f * sat(flow * (1.0f + 0.6f * comb)) + 0.45f * soak + 0.22f * comb * 0.5f + 0.20f * rag);
	float torn_ = 0;
#ifdef RAW
	torn_ = raw(p, q);
	a = mix(a, V(1.10f, 1.0f, 0.80f) * (0.42f * (0.70f + 0.45f * h + 0.35f * rag)) * mix(1.0f, 0.30f, cave), 0.75f * torn_ * (1.0f - 0.6f * soak));
#endif
	a = a * mix(1.25f, 0.80f, wet);
	c.alb = V(clampf(a.x, 0.015f, 0.7f), clampf(a.y, 0.015f, 0.7f), clampf(a.z, 0.015f, 0.7f));
	float slick = wet * mix(0.45f, 1.0f, h) * mix(0.60f, 1.0f, step01(-0.25f, 0.30f, gn(V(q.a * 90.0f, q.t * 9.0f, q.b * 90.0f), 539))) * (1.0f - 0.6f * cave) * (1.0f - 0.5f * torn_);
	c.rough = mix(mix(0.92f, WETWOOD, slick), 0.96f, m);
	c.damp = sat(0.85f * wet + 0.30f * soak + 0.25f * cave * wet - 0.25f * edge) * mix(1.0f, 0.55f, m);
	return c;
}
