// 老木头的皮：软的年轮烂掉、硬的凸出来；干裂的长缝往芯子里走；节疤把年轮挤开；脚下发黑往上洇。
// 用它的 .cpp 先写好：
//   frame(p)    那一点在这根木头里的位置：t 顺着长、a 和 b 横着（离芯子）
//   PITH        树芯偏在哪儿（锯出来的方料，芯子多半不在正中）
//   KNOT[]      节疤：t、朝哪边（度）、多大
//   SPLIT[]     干裂的长缝：朝哪边、从 t0 到 t1、多宽、多深
//   RINGW       一圈年轮多宽（米）。比真的宽一倍，镜头里才看得见
//   RELIEF      硬的比软的高出多少（米）
//   damp_at(p, q)  潮气洇到哪儿：1 发黑，0 干的
#pragma once
#include "core.hpp"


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
	return r;
}
static inline float knot_at(const tim& q, float* rim) {
	float w = 0; *rim = 0;
	for (const knot& k : KNOT) {
		if (k.size <= 0) continue;
		float c = std::cos(k.ang * 0.01745329f), s = std::sin(k.ang * 0.01745329f), a = q.a - PITH[0], b = q.b - PITH[1], out = a * c + b * s;
		if (out < 0) continue;
		float side = -a * s + b * c, d = std::sqrt(side * side + sqr((q.t - k.t - out * 0.25f) * 0.72f));
		w = std::fmax(w, step01(k.size * 1.05f, k.size * 0.80f, d)); *rim = std::fmax(*rim, bell(d - k.size * 0.98f, k.size * 0.13f));
	}
	return w;
}
// 一圈里头：先软后硬，到头陡地断开。0 最软，1 最硬
static inline float hard(float r, float w) { float f = r / w; f -= std::floor(f); return std::pow(f, 2.1f) * step01(1.0f, 0.94f, f); }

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

static float wood_skin(v3 p, float d) {
	tim q = frame(p);
	float r = ringr(q), rim, kn = knot_at(q, &rim);
	float wear = 0.55f + 0.45f * step01(-0.25f, 0.35f, gn(V(q.a * 5.0f, q.t * 1.3f, q.b * 5.0f), 521));
	float R = RELIEF * wear * mix(1.0f, 0.35f, kn);
	d += R * (1.0f - hard(r, RINGW)) + 0.30f * R * (1.0f - hard(r + 0.0013f, RINGW * 0.29f));
	d -= 0.0040f * kn; d += 0.0050f * rim;                                             // 节疤硬，鼓着，外头一圈缝
	// 纤维：一丝一丝顺着长；再有些短短的细裂
	d += 0.0011f * gn(V(q.a * 170.0f, q.t * 5.0f, q.b * 170.0f), 523) + 0.0009f * gn(V(q.a * 330.0f, q.t * 12.0f, q.b * 330.0f), 524);
	float hair = std::fabs(gn(V(q.a * 52.0f, q.t * 1.5f, q.b * 52.0f), 525));
	d += 0.0042f * step01(0.055f, 0.0f, hair) * step01(-0.05f, 0.25f, gn(V(q.a * 9.0f, q.t * 2.6f, q.b * 9.0f), 526));
	// 虫眼
	cell w = worley(V(q.a * 42.0f, q.t * 30.0f, q.b * 42.0f), 527);
	d += 0.0060f * step01(0.16f, 0.09f, w.f1) * (rnd(w.id) < 0.35f ? 1.0f : 0.0f) * step01(0.15f, 0.35f, gn(V(q.a * 4.0f, q.t * 2.2f, q.b * 4.0f), 528));
	return d;
}

static Paint wood_paint(v3 p, v3 n, float flow, float cave, float edge) {
	Paint c;
	tim q = frame(p);
	float r = ringr(q), rim, kn = knot_at(q, &rim), h = hard(r, RINGW), h2 = hard(r + 0.0013f, RINGW * 0.29f);
	// 风吹雨打多年，木头是银灰的；凸的亮，凹的积黑
	float t = 0.265f * (0.62f + 0.46f * h + 0.16f * h2) * (1.0f + 0.22f * gn(V(q.a * 150.0f, q.t * 4.0f, q.b * 150.0f), 531) + 0.30f * fbm(V(q.a * 5.0f, q.t * 1.1f, q.b * 5.0f), 3, 532));
	t *= (1.0f + 0.60f * edge) * mix(1.0f, 0.18f, cave);
	v3 a = mix(V(0.97f, 1.0f, 1.03f), V(1.14f, 1.0f, 0.82f), step01(-0.1f, 0.4f, gn(V(q.a * 4.0f, q.t * 1.7f, q.b * 4.0f), 533)) * 0.7f) * t;
	a = mix(a, a * 0.45f, kn * 0.8f + 0.5f * rim);
	// 潮气：从脚下、断头往里洇，边上一缕一缕的
	float comb = gn(V(q.a * 60.0f, q.t * 1.8f, q.b * 60.0f), 534) + 0.6f * gn(V(q.a * 16.0f, q.t * 1.2f, q.b * 16.0f), 535);
	float soak = sat(step01(0.30f, 0.72f, damp_at(p, q) + 0.30f * comb));
	a = mix(a, V(0.055f, 0.052f, 0.046f) * (0.75f + 0.8f * h + 0.9f * edge) * mix(1.0f, 0.4f, cave), 0.88f * soak);
	float run = step01(0.55f, 1.3f, flow * (1.0f + 0.8f * comb));
	a = a * mix(1.0f, 0.62f, run);
	// 朝天的面、裂缝里头长苔
	float m = step01(0.35f, 0.80f, n.y) * step01(0.0f, 0.30f, gn(p * 6.0f, 536) + 0.25f * soak) * 0.85f;
	a = mix(a, V(0.085f, 0.110f, 0.052f) * (1.0f + 0.8f * gn(p * 80.0f, 537)) * mix(1.0f, 0.4f, cave), m);
	c.alb = V(clampf(a.x, 0.015f, 0.7f), clampf(a.y, 0.015f, 0.7f), clampf(a.z, 0.015f, 0.7f));
	c.rough = mix(mix(0.86f, 0.66f, soak), 0.96f, m);
	c.damp = sat(0.25f + 0.65f * soak + 0.4f * sat(flow) + 0.3f * cave - 0.3f * edge) * mix(1.0f, 0.55f, m);
	return c;
}
