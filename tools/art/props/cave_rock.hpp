// 洞口和地底石头的皮：石头还是 limestone.hpp 那一种（薄层、裂缝、缝合线、苔都用它的），多了几样洞边上才有的：
// 檐底下淋不着的干白、水泡过的一层泥和一道道水位线、水磨光的窝、新崩开的亮面、发丝一样的细裂。
// 不长地衣：一屏十来米高的大石头，地衣一多就是一身豹子点。
// 干湿：露天的照 limestone.hpp 的算（雨淋得着的湿，檐底下干）；地底没有雨，写 #define UNDER，自己答 seep。
// 用它的 .cpp 除了 limestone.hpp 要的那些，再写几样（没有就答 0）：
//   seep(p, n, flow)  只有 UNDER 的要：地底哪儿渗着水（0 到 1）
//   polish(p)      水磨光的（0 到 1）：没坑没棱，滑
//   flood(p)       水泡过的（0 到 1）：罩一层泥，横着一道道水位线。FLOOD_Y 是最高那道线
//   gloom(p)       照不进光的深处（0 到 1）：1 就是黑到底
//   sore(p)        长蚀坑的地方
//   pale(p)        干净的浅石头（0 到 1），写了 #define PALE 才要
//   MAIN() FINE() grit(p)  扫描那几样，见 cave_scan.hpp
#pragma once
#define OWN_SKIN
#include "limestone.hpp"
#undef FINE                              // 那边拿它当倍数的名字，这儿是一层石纹
#include "cave_scan.hpp"
#ifndef FLOOD_Y
#define FLOOD_Y -99.0f
#endif
#ifndef MAIN_TONE                                                                // 大张扫描的深浅留几成：扫描里的长裂缝也在里头，水磨过的地方留多了像拿东西划过
#define MAIN_TONE(p) mix(0.75f, 1.0f, grit(p))
#endif
#ifdef UNDER                                                                     // 地底终年是湿的，石头本来就暗；渗水的地方结一层白，别处发黑。没有光，不长苔
static const float BASE = 0.33f;
#else
static const float BASE = 0.47f;
#endif
static float rock_face(v3 p) {
	float d = body(p);
	const float far = LOD_G > 50 ? 0.16f : 0.06f;
	if (d > far || d < -far) return d;
	v3 n = G.up(p, 0.030f), m0 = G.up(p, 0.045f), q = turned(p, m0);
	float f = std::fmax(fresh(p), 0.7f * SCAR.at(p)), po = polish(p), old = (1.0f - f) * (1.0f - po), up = std::fabs(n.y), k = grit(p);
	d -= k * (MAIN().high(q, m0, 0) - (LOD_G > 50 ? 0.0f : MAIN().high(q, m0, LOD_G))) + mix(0.45f, 1.0f, k) * FINE().high(q, m0, 0);
	// 薄层：竖着的面上一道凸一道凹，一片有一片没有
	d -= (0.0012f + 0.0024f * f) * (1.0f - 0.8f * po) * leaf_bed(p) * step01(0.95f, 0.5f, up) * step01(-0.10f, 0.35f, gn(p * 1.7f, 119) + 0.5f * f);
	// 新断面上一片一片的崩口
	if (f > 0.02f) d -= f * (0.0095f * flakes(p * V(1.0f, 1.45f, 1.0f), 0.135f, 136) + 0.0045f * flakes(p * V(1.0f, 1.3f, 1.0f), 0.052f, 137));
	// 蚀坑：只在说好的那几处
	float where = sore(p) * old;
	if (where > 0.02f) {
		v3 w = p + V(gn(p * 21.0f, 121), 0.6f * gn(p * 21.0f, 122), gn(p * 21.0f, 123)) * 0.018f;
		float h1 = fbm(w * V(17.0f, 12.0f, 17.0f), 2, 127, 0.45f), h2 = fbm(w * V(52.0f, 40.0f, 52.0f), 2, 129, 0.5f);
		d += 0.0150f * step01(mix(0.62f, 0.16f, where), mix(0.80f, 0.40f, where), h1) + 0.0050f * step01(mix(0.55f, 0.12f, where), mix(0.70f, 0.30f, where), h2);
	}
	// 裂缝
	float h, c = 0;
	for (const crack& r : CRACK) {
		float j = joint(p, r.n, r.at, r.wob, r.seed, &h);
		c = std::fmax(c, r.open * h * bell(j, 0.0030f + 0.0050f * step01(0.0f, 0.4f, gn(p * 9.0f, r.seed + 4))));
	}
	d += 0.0130f * c;
	d += 0.0032f * bell(sut(p), 0.0030f) * step01(-0.05f, 0.15f, gn(p * 2.6f, 159));
#ifndef UNDER
	float m = moss_at(p, n);
	if (m > 0.01f) { cell t = worley(p * 62.0f, 181); d = mix(d, body(p) - 0.0032f - 0.0055f * step01(0.75f, 0.1f, t.f1) * (0.6f + 0.6f * gn(p * 12.0f, 183)), m * 0.85f); }
#endif
	return d;
}
// 水位线：水停在哪儿就留下哪一道，线上头干净，线底下脏；几道深几道浅
static inline float tide(v3 p, float* line) {
	float y = p.y + 0.010f * gn(V(p.x * 1.3f, 0.2f, p.z * 1.3f), 741) + 0.003f * gn(p * 9.0f, 742), r = 0, l = 0;
	const float worn = 0.55f * fbm(p * V(1.9f, 4.5f, 1.9f), 3, 751, 0.6f) + 0.35f * gn(p * V(7.0f, 13.0f, 7.0f), 755);           // 一段有一段没有，断的地方是慢慢淡掉的
	for (int i = 0; i < 7; i++) {
		float at = FLOOD_Y - (0.0f + 0.36f * i + 0.22f * rnd1(i, 743)), t = at - y;
		if (t < -0.02f) continue;
		float how = i == 0 ? 1.0f : 0.15f + 0.75f * sqr(rnd1(i, 747));
		l = std::fmax(l, how * step01(-0.006f, 0.004f, t) * std::exp(-std::fmax(t, 0.0f) / (0.010f + 0.022f * rnd1(i, 749))) * step01(-0.45f, 0.35f, worn + 0.5f * (rnd1(i, 753) - 0.5f)));
		r += how * 0.22f;
	}
	*line = l;
	return sat(r);
}
static Paint rock_coat(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c;
	float f = std::fmax(fresh(p), SCAR.at(p)), po = polish(p), up = n.y, g = gloom(p);
	const v3 q0 = p + V(gn(p * V(3.7f, 1.9f, 3.7f), 215), 0, gn(p * V(3.7f, 1.9f, 3.7f), 216)) * 0.045f + V(gn(p * 11.0f, 217), 0, gn(p * 11.0f, 218)) * 0.012f;          // 水淌下来是歪歪扭扭的
	float hang = gn(V(q0.x * 17.0f, q0.y * 1.3f, q0.z * 17.0f), 221), rag = fbm(p * V(24.0f, 9.0f, 24.0f), 3, 224, 0.6f), drip = gn(V(q0.x * 5.1f, q0.y * 0.55f, q0.z * 5.1f), 222);
	float ink = 0;
	for (const inkline& k : INK) ink = std::fmax(ink, ink_d(p, n, k));
	// 水汇成一股的沟里发黑；别处水走过的淡灰一层
	float steep = step01(0.80f, 0.35f, up) * step01(-0.55f, -0.1f, up);
	float film = step01(0.45f, 1.3f, flow * (1.0f + 0.9f * hang)) * steep, run = step01(1.15f, 2.6f, flow * (1.0f + 0.7f * hang + 0.5f * drip)) * steep * (1.0f - 0.7f * f);
	ink = std::fmax(ink, 0.85f * run * FILM);
#ifdef UNDER
	float wet = std::fmax(seep(p, n, flow), 0.85f * ink);
#else
	float wet = std::fmax(soaked(p, n, flow, hang, rag), 0.85f * ink);
#endif
	float lay = 0.12f * gn(V(1.7f, bed(p) * 7.0f, 0.3f), 191) + 0.13f * leaf_bed(p);
	// 本色：一大片一大片深浅不同，再细下去；干着的浅，新崩开的更浅
	v3 m0 = G.up(p, 0.045f), q = turned(p, m0);
	#ifdef UNDER
	float tone = std::pow(MAIN().tone(q, m0, 0), MAIN_TONE(p)) * std::pow(FINE().tone(q, m0, 0), 0.85f);
#else
	float tone = std::pow(MAIN().tone(q, m0, 0), 0.85f * grit(p)) * std::pow(FINE().tone(q, m0, 0), 0.55f);
#endif
	float t = BASE * tone * (1.0f + 0.7f * lay + 0.26f * fbm(p * 0.9f, 3, 201) + 0.08f * fbm(p * 6.5f, 2, 202, 0.6f));
	t = mix(t, 1.18f * t, 0.75f * (1.0f - wet));
	t = mix(t, 1.20f * t + 0.03f, f);
	t *= mix(0.50f, 1.0f, step01(0.05f, 0.70f, ao));                                // 掏空的地方再压一档：背光里全靠这个显形
	v3 a = mix(V(0.965f, 1.0f, 1.03f), V(1.06f, 1.0f, 0.90f), step01(-0.1f, 0.4f, gn(p * 1.6f, 209)) * 0.6f) * t;
	a = a * (1.0f + 0.50f * edge) * mix(1.0f, 0.34f, cave);
	a = mix(a, V(0.060f, 0.055f, 0.050f), 0.80f * bell(sut(p), 0.0030f) * step01(-0.05f, 0.15f, gn(p * 2.6f, 159)));
	// 顶上常年淋雨，发黑；从顶上往下挂，一缕长一缕短
#ifdef PALE                                                                      // 洞口那一圈干净的浅石头
	const float white = pale(p);
	a = a * (1.0f + 1.15f * white); ink *= 1.0f - 0.85f * white; film *= 1.0f - 0.8f * white;
#endif
	float cap = step01(0.22f, 0.62f, crown(p) + 0.26f * drip + 0.18f * hang + 0.16f * rag + 0.10f * up) * (1 - 0.6f * f);
	a = mix(a, V(0.130f, 0.133f, 0.123f) * (1.0f + 0.75f * edge + 0.40f * rag) * mix(1.0f, 0.45f, cave), 0.90f * cap);
	a = a * mix(1.0f, 0.80f, film * FILM);
	a = mix(a, V(0.098f, 0.101f, 0.092f) * (1.0f + 0.40f * edge + 0.30f * rag) * mix(1.0f, 0.5f, cave), 0.84f * ink);
	a = a * mix(1.16f, 0.86f, wet);
	// 水泡过的：一层泥，朝上的面厚，朝下的薄；一道道水位线
	float fl = flood(p), line = 0;
	if (fl > 0.01f) {
		tide(p, &line);
		float coat = fl * sat(0.30f + 0.55f * step01(0.0f, 0.7f, up) + 0.45f * cave + 0.25f * gn(p * 2.4f, 233) - 0.45f * edge);
		a = mix(a, V(0.20f, 0.175f, 0.140f) * (1.0f + 0.35f * edge + 0.22f * rag) * mix(1.0f, 0.45f, cave), 0.70f * coat);
		a = a * (1.0f - 0.58f * fl * line);
	}
	// 溅上来的泥，再往下是苔
	float mud = step01(LOW * 1.30f, LOW * 0.38f, FOOT(p) + LOW * 0.35f * gn(p * 6.0f, 225)) * 0.55f;
	a = mix(a, V(0.17f, 0.145f, 0.11f) * (1.0f + 0.5f * edge) * mix(1.0f, 0.4f, cave), mud);
#ifdef UNDER
	const float m = 0.0f;
#else
	float m = moss_at(p, n);
#endif
	a = mix(a, V(0.095f, 0.120f, 0.060f) * (1.0f + 0.8f * gn(p * 75.0f, 227) + 0.5f * edge) * mix(1.0f, 0.35f, cave), m);
	a = a * mix(1.0f, 0.05f, g);
	c.alb = V(clampf(a.x, 0.008f, 0.78f), clampf(a.y, 0.008f, 0.78f), clampf(a.z, 0.008f, 0.78f));
	// 糙：干的 0.9；湿的挂一层水，凸出来的粒子把水顶破了还是糙的，高光才碎成一粒一粒。跟 limestone.hpp 一个算法
	float slick = std::fmax(wet, 0.55f * po) * (1.0f - 0.45f * sat(edge * 1.6f)) * mix(0.72f, 1.0f, step01(-0.25f, 0.30f, gn(p * 31.0f, 233) + 0.6f * gn(p * 11.0f, 235)));
	c.rough = clampf(mix(mix(mix(mix(0.92f, 0.80f, f), WETROUGH, slick), 0.95f, m), 1.0f, g) + 0.5f * (1.0f - g) * FINE().rough(q, m0, 0), 0.22f, 1.0f);
	c.damp = sat(wet + 0.25f * mud + 0.25f * cave * wet - 0.25f * edge) * mix(1.0f, 0.55f, m) * (1.0f - g);
	return c;
}
#ifndef OWN_COAT                    // 自己在这层皮上再加东西的（钟乳石的断口、流石的一层层）写 #define OWN_COAT，自己写 skin 和 paint，里头叫 rock_face、rock_coat
static float skin(v3 p) { return rock_face(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return rock_coat(p, n, flow, ao, cave, edge); }
#endif
