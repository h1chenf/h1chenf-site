// 钟乳石、石笋一根一根的长法，几件都用这一份。不是蜡：身上是往里凹的竖沟，沟和沟之间是利脊；
// 一节一节，节口往外翻一道棱；头是尖的；断口平，看得见一圈一圈的纹。
#pragma once
#include "cave.hpp"

// 根在哪、多长、根有多粗、尖往哪边歪多少（米）、几道沟、断没断（0 没断，不然断在几成的地方）
struct drip { v3 at; float len, r, bx, bz; int flutes; float cut; int seed; };
struct on_drip { int i; float t, r, R, ang, face; };          // 哪一根（0 = 都不是）、从根到尖走到几成、离轴心多远、那儿有多粗、朝哪边、离断口多近（1 就在断口上）
// flare 根上摊开几倍；up = 真的话是石笋（根在底下，尖朝上）
static float drip_d(v3 p, const drip& k, on_drip* at = nullptr, float flare = 0.75f, bool up = false) {
	const float down = up ? p.y - k.at.y : k.at.y - p.y, t = down / k.len;
	v3 c = V(k.at.x + k.bx * t * std::fabs(t), 0, k.at.z + k.bz * t * std::fabs(t));
	float bow = 0.13f * k.r;
	float ex = p.x - c.x - bow * gn(V(p.y * 4.0f, 0.2f, k.seed * 1.7f), 31) * 1.6f, ez = p.z - c.z - bow * gn(V(p.y * 4.0f, 5.2f, k.seed * 1.7f), 32) * 1.6f;
	float r = std::sqrt(ex * ex + ez * ez);
	float far = std::fmax(r - k.r * (1.3f + flare), std::fmax(down - k.len * 1.04f, -down - 0.35f));
	if (far > 0.04f) return far * 0.9f + 0.004f;
	float a = std::atan2(ez, ex), y = sat(t);
	// 一节一节：每节上细下粗，到节口翻出一道棱再收回去
	float q = std::pow(y, 0.86f) * k.len / (0.060f + 0.85f * k.r) + 0.30f * gn(V(a * 0.8f, k.seed * 2.3f, 0), 33);
	int n = (int)std::floor(q); float f = q - n, strong = 0.4f + 0.9f * rnd1(n, k.seed + 40);
	float node = 0.15f * strong * (f * f - 0.35f) * step01(-0.02f, 0.10f, t);
	float lump = 1.0f + 0.16f * gn(V(p.y * 2.6f / (0.4f + k.len), 0.7f, k.seed * 1.1f), 36);
	float R = k.r * lump * (0.09f + 0.91f * std::pow(sat(1.0f - t), 0.82f)) * (1.0f + node);
	R += flare * k.r * sqr(sqr(sat(1.0f - down / (0.06f + 0.9f * k.r))));                // 根上往外摊开
	R *= sat((1.03f - t) * 10.0f);
	// 竖沟：往里凹，沟和沟之间是利脊；顺着往下慢慢转
	float w = a * k.flutes / 6.2831853f + 0.35f * t + 0.22f * gn(V(a * 1.3f, t * 2.0f, k.seed * 0.9f), 34), fl = w - std::floor(w), g = std::fabs(fl - 0.5f) * 2;       // 1 在脊上
	int rib = ((int)std::floor(w) % k.flutes + k.flutes) % k.flutes;
	R *= 1.0f - (0.20f * step01(0.0f, 0.25f, t) + 0.07f) * (1.0f - g * g) * (0.45f + 1.1f * rnd1(rib, k.seed + 60));
	float d = (r - R) * 0.72f, face_ = 0;
	if (k.cut > 0) {                                          // 断口：斜着断的，不平
		float lie = (k.cut * k.len - down) + (0.35f * ex * (k.seed % 2 ? 1 : -1) - 0.22f * ez) + 0.10f * k.r * facets(p, 0.75f * k.r, 35);
		face_ = step01(0.012f, 0.002f, std::fabs(lie)) * step01(0.004f, -0.004f, d); d = smax(d, -lie, 0.004f);
	}
	if (at) *at = {k.seed, t, r, R, a, face_};
	return d;
}
// 断口上的圈：芯子里一个小眼（水就是从那儿下来的），一圈深一圈浅。返回 -1 到 1，hole 是那个眼
static inline float drip_rings(const on_drip& a, float* hole) {
	float q = a.r / std::fmax(a.R, 0.01f), w = a.r + 0.10f * a.R * gn(V(std::cos(a.ang) * 1.4f, std::sin(a.ang) * 1.4f, a.i * 1.3f), 37);
	*hole = step01(0.11f, 0.05f, q);
	return std::sin(w * 6.2831853f / 0.0105f + 2.0f * gn(V(w * 40.0f, a.i * 2.0f, 0.3f), 38)) * step01(0.06f, 0.18f, q);
}
