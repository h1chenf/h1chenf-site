// 大石头的皮：形状和断面是自己的，指甲盖到半米的高低、深浅、糙度从真石头的扫描里来（scan.hpp），雨水、黑垢、泥、苔按这块石头自己的形状长。
// 用它的 .cpp 先写好：
//   fresh(p)            新断口几成
//   MAIN()  FINE()      两层扫描：大的（几米一张）、细的（一两米一张）
//   lip(p)              离头顶上那道淌水的沿往下几米（没有就 99）
//   wetfoot(p)          靠水、泥溅得到的地方（0 到 1）
//   TONE                整块多深
//   SHADE(p) DEEP(p)    可写可不写的宏：哪一片乘深浅几倍；哪儿黑到底（1 是全黑）
//   CALM                可写可不写：扫描自己的深浅留几成（1 全留）。大件往下收到 0.6，先看见几大块，再看见花纹
#pragma once
#include "core.hpp"
#include "dress.hpp"

#ifndef CALM
#define CALM 0.95f
#endif
#ifndef SIDE_U
#define SIDE_U 1.0f
#endif
static inline v3 face_of(v3 p) { return G.up(p, 0.040f); }
#ifndef AIM
#define AIM(p) face_of(p)                                     // 大的那层扫描的深浅从哪个方向取；真崖的起伏（crag.hpp）看这一点原来在哪个面上
#endif

// 镜头永远从正面看。侧着、躺着的面在画面里压成窄窄一条，上头的细花纹、一缕一缕的水痕跟着压扁，看着像毛、像木纹、像化开的蜡：越侧越素，只留大的高低和深浅
#ifndef CALM_SIDE
#define CALM_SIDE 1.0f
#endif
static inline float facing(v3 n) { return mix(1.0f, step01(0.10f, 0.52f, std::fabs(n.z)), CALM_SIDE); }

static float hide_skin(v3 p) {
	v3 in = V(clampf(p.x, BOX.lo.x, BOX.hi.x), clampf(p.y, BOX.lo.y, BOX.hi.y), clampf(p.z, BOX.lo.z, BOX.hi.z));
	if (in.x != p.x || in.y != p.y || in.z != p.z) return len(p - in) + 0.05f;
	float d = G.at(p);
	const float far = LOD_G > 50 ? 0.35f : 0.08f;                 // 草稿里扫描的高低一点没贴进格子，得早点开始问
	if (d > far || d < -far) return d;
	d = G.soft(p);
	v3 n = face_of(p); const float see = facing(n);
#ifdef CRAG
	d -= dot(n, shove(p, 0) - shove(p, LOD_G)) * mix(0.20f, 1.0f, see);
	const v3 q = turned(p, n);
#else
	const v3 q = turned(p, n);
	d -= MAIN().high(q, n, 0) - MAIN().high(q, n, LOD_G);
#endif
	return d - FINE().high(q, n, 0) * mix(0.10f, 1.0f, see);
}

// 朝着光、可近处就给别的石头挡住的小台子，影子图常漏一条碎亮边：先涂黑、涂毛，朝向也背开光（SHY，见 core.hpp），漏了也不亮。
// 往光那头放一束四根线，一米二以内全挡住才算；正好在影子边上的不动。涂黑的那一层边上要化开、别太深：齐刷刷一块黑，近看像贴了一条胶布
#ifndef SUNK
#define SUNK 0.50f
#endif
static float sunk(v3 p, v3 n) {
	static const v3 L = SUN, A = norm(cross(L, V(0, 1, 0))), B = cross(L, A);
	if (dot(n, L) < 0.02f) return 0;
	const v3 o = p + n * 0.030f; float least = 1;
	for (int i = 0; i < 4 && least > 0; i++) {
		const v3 d = norm(L + A * (i & 1 ? 0.09f : -0.09f) + B * (i & 2 ? 0.09f : -0.09f)); float k = 1;
		for (float t = 0.02f; t < 1.2f;) {
			const float h = G.at(o + d * t);
			k = std::fmin(k, sat(h / (0.004f + 0.06f * t)));
			if (h < 0.003f) { k = 0; break; }
			t += std::fmax(h * 0.9f, 0.015f);
		}
		least = std::fmin(least, 1.0f - k);
	}
	return least;
}

// 朝右转了六七十度、要让人看清的面（写了 SIDE_U 的）：水痕也顺着深处拉宽，再淡掉大半。不然镜头里三四厘米宽的一道一道竖着排，石头看着成了木板
static inline float planky(v3 n) { return SIDE_U < 0.99f ? mix(0.30f, 1.0f, step01(0.42f, 0.72f, std::fabs(n.z) + 0.6f * std::fabs(n.y))) : 1.0f; }
// 一缕一缕往下挂的水痕：长的长短的短，边是毛的。s 离沿多远，返回几成
static inline float drips(v3 p, float s, float longest, int seed) {
	float r = 0; p.z *= SIDE_U;
	const float f[3] = {1.7f, 4.6f, 12.0f}, k[3] = {1.0f, 0.75f, 0.50f};
	for (int i = 0; i < 3; i++) {
		v3 q = V(p.x * f[i] + 0.35f * gn(p * V(1.3f, 0.5f, 1.3f), seed + 9), p.y * 0.10f * f[i], p.z * f[i]);
		float a = gn(q, seed + i) + 0.30f * gn(q * V(3.1f, 5.0f, 3.1f), seed + 20 + i), run = longest * k[i] * (0.15f + 1.1f * sat(0.5f + 1.3f * gn(V(p.x * f[i] * 0.6f, 0.5f, p.z * f[i] * 0.6f), seed + 40 + i)));
		r = std::fmax(r, step01(0.02f, 0.30f, a) * step01(1.05f, 0.35f, s / run));
	}
	return r;
}

static Paint hide_paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c;
	v3 N = face_of(p), M = N, A = AIM(p), q = turned(p, M); turned(p, A);
	const float see = facing(N);
	float f = fresh(p), tone = std::pow(MAIN().tone(q, A, 0), mix(0.12f, 1.0f, see)), fine = std::pow(FINE().tone(q, M, 0), mix(0.10f, 1.0f, see)), s = lip(p), e = jut(G, p, 0.05f), wide = jut(G, p, 0.15f);
	edge = sat(edge * 0.6f + sat(e * 1.8f)); cave = sat(std::fmax(cave, std::fmax(-e * 2.0f, -wide * 1.3f)));
	float big = fbm(p * 0.55f, 3, 201), t = 0.46f * std::pow(0.40f, 0.95f - CALM) * std::pow(tone, CALM) * std::pow(fine, 0.55f) * (1.0f + 0.30f * big);
	t = mix(t, t * 1.22f + 0.03f, f);
#ifdef SHADE
	t *= SHADE(p);                                                // 哪一片深、哪一片浅：正面照不到光，几层石头全靠这个分开
#endif
	t *= (1.0f + 0.38f * edge) * mix(1.0f, 0.34f, cave) * mix(0.42f, 1.0f, step01(0.05f, 0.70f, ao));       // 掏空的地方再压一档：背光里全靠这个显形
	// 淋雨的地方结一层黑垢：从沿口往下挂；水常走的道上也有
	float steep = step01(0.80f, 0.45f, std::fabs(N.y)), old = 1.0f - 0.75f * f;
	const float plank = planky(N);
	float hang = drips(p, s, 4.2f, 231) * steep * old * mix(0.15f, 1.0f, see) * plank, cap = step01(0.50f, 0.0f, s + 0.35f * gn(p * V(3.0f, 0.8f, 3.0f), 229)) * old;
	float film = step01(0.30f, 1.3f, flow * (1.0f + 0.8f * see * gn(p * V(7.0f, 0.6f, 7.0f), 221))) * steep * plank;
	float dark = sat(std::fmax(0.80f * cap, 0.72f * hang) + 0.45f * film);
	t *= mix(1.0f, 0.36f, dark);
	float lime = drips(p + V(3.7f, 0, 1.3f), s - 0.4f, 2.6f, 281) * steep * (1 - dark) * see * plank;                             // 有几缕是白的水碱
	t *= 1.0f + 0.35f * lime * lime;
	float foot = wetfoot(p);
	t = mix(t, 0.085f * std::pow(fine, 0.7f) * mix(1.0f, 0.5f, cave), 0.88f * foot);
	v3 a = mix(V(0.965f, 1.0f, 1.03f), V(1.06f, 1.0f, 0.90f), step01(-0.1f, 0.4f, gn(p * 0.6f, 209)) * 0.6f) * t;
	// 苔：朝天、存得住水的地方
	float m = step01(0.50f, 0.85f, N.y + 0.25f * n.y - 0.15f) * step01(-0.05f, 0.25f, gn(p * 1.3f, 173) + 0.35f * gn(p * 6.0f, 174) + 0.5f * cave);
	a = mix(a, V(0.080f, 0.100f, 0.052f) * (1.0f + 0.9f * gn(p * 30.0f, 227) + 0.6f * edge) * mix(1.0f, 0.4f, cave), 0.85f * m);
#ifdef DEEP
	a = a * mix(1.0f, 0.12f, DEEP(p));                           // 说好黑到底的地方
#endif
	const float blind = std::fmax(sunk(p, N), sunk(p, n));         // n 是法线贴图里的那个朝向：裂缝的唇上大面背着光、细处翻过来朝着光，光漏下来就是一道亮丝
	const float faint = blind * step01(0.02f, 0.30f, std::fmax(dot(N, SUN), dot(n, SUN)));
	a = V(std::fmin(a.x, 0.80f), std::fmin(a.y, 0.80f), std::fmin(a.z, 0.80f)) * mix(1.0f, SUNK, faint); SHY = blind;
	c.alb = V(clampf(a.x, 0.015f, 0.80f), clampf(a.y, 0.015f, 0.80f), clampf(a.z, 0.015f, 0.80f)) * TONE;
	c.rough = clampf(mix(mix(mix(0.82f, 0.62f, dark), 0.42f, foot), 0.96f, m) + 0.7f * mix(0.35f, 1.0f, see) * MAIN().rough(q, A, 0), 0.25f, 1.0f);
	c.damp = sat(0.22f + 0.60f * sat(flow) * plank + 0.42f * dark + 0.45f * foot + 0.30f * cave - 0.40f * edge + 0.14f * gn(p * 2.2f, 229)) * mix(1.0f, 0.5f, m);
	c.rough = mix(c.rough, 0.96f, faint); c.damp *= 1.0f - faint;
	return c;
}
#ifndef OWN_SKIN
static float skin(v3 p) { return hide_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return hide_paint(p, n, flow, ao, cave, edge); }
#endif
