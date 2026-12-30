// 钟乳石、石笋一根一根的长法，几件都用这一份。不是蜡：身上是往里凹的竖沟，沟和沟之间是利脊；断口平，看得见一圈一圈的纹。
// 一节一节是这么来的：长到一半断过、堵过，又从断口当中接着长出细一圈的一节，正中也挪了一点；断口的边沿上另外挂出几个小尖。
#pragma once
#include "cave.hpp"

// 根在哪、多长、根有多粗、尖往哪边歪多少（米）、几道沟、断没断（0 没断，不然断在几成的地方）
struct drip { v3 at; float len, r, bx, bz; int flutes; float cut; int seed; };
struct on_drip { int i; float t, r, R, ang, face; };          // 哪一根（0 = 都不是）、从根到尖走到几成、离轴心多远、那儿有多粗、朝哪边、离断口多近（1 就在断口上）
// flare 根上摊开几倍；up = 真的话是石笋（根在底下，尖朝上）
static float drip_d(v3 p, const drip& k, on_drip* at = nullptr, float flare = 0.75f, bool up = false) {
	const float down = up ? p.y - k.at.y : k.at.y - p.y, t = down / k.len, bow = 0.21f * k.r;
	const float lx = p.x - k.at.x - k.bx * t * std::fabs(t) - bow * gn(V(p.y * 4.0f, 0.2f, k.seed * 1.7f), 31), lz = p.z - k.at.z - k.bz * t * std::fabs(t) - bow * gn(V(p.y * 4.0f, 5.2f, k.seed * 1.7f), 32);
	const float wide = std::sqrt(lx * lx + lz * lz), far = std::fmax(wide - k.r * (1.45f + flare), std::fmax(down - k.len * 1.04f - 0.3f * k.r, -down - 0.35f));
	if (far > 0.05f) return far * 0.9f + 0.004f;
	const int N = std::max(1, std::min(5, (int)(k.len / (3.4f * k.r + 0.11f) + 0.6f)));
	auto end = [&](int i) { return i >= N ? 1.0f : std::pow((i + 0.60f * (rnd1(i, k.seed + 40) - 0.5f)) / N, 0.90f); };          // 第 i 节在几成的地方起头
	auto env = [&](float q) { return 0.06f + 0.94f * std::pow(sat(1.0f - q), 0.80f); };
	float d = 9.0f, ox = 0, oz = 0; on_drip o{k.seed, t, wide, k.r, 0, 0};
	for (int i = 0; i < N; i++) {
		const float b0 = i ? end(i) : 0.0f, b1 = end(i + 1), y0 = b0 * k.len, y1 = b1 * k.len;
		if (i) { float g = 6.2831853f * rnd1(i, k.seed + 41), m = k.r * env(b0) * (0.08f + 0.20f * rnd1(i, k.seed + 42)); ox += std::cos(g) * m; oz += std::sin(g) * m; }
		const bool last = i == N - 1;
		if (i && down < y0 - 1.6f * k.r) break;
		const float ex = lx - ox, ez = lz - oz, r = std::sqrt(ex * ex + ez * ez), a = std::atan2(ez, ex), ca = std::cos(a), sa = std::sin(a), u = (down - y0) / (y1 - y0), v = sat(u);
		const float Rs = k.r * env(b0) * (i ? mix(0.80f, 0.94f, rnd1(i, k.seed + 43)) : 1.0f), Re = last ? 0.0f : std::fmin(k.r * env(b1) * mix(1.06f, 1.30f, rnd1(i + 1, k.seed + 44)), Rs * 0.97f);
		float R = last ? Rs * (0.05f + 0.95f * std::pow(1.0f - v, 0.74f)) : mix(Rs, Re, std::pow(v, 0.9f)) * (1.0f + 0.06f * step01(0.70f, 0.95f, v));
		if (!i) R += flare * k.r * sqr(sqr(sat(1.0f - down / (0.06f + 0.9f * k.r))));                            // 根上往外摊开
		R *= 1.0f + 0.085f * gn(V(ca * 1.5f, down * 6.5f, sa * 1.5f + k.seed), 41) + 0.040f * gn(V(ca * 4.0f, down * 17.0f, sa * 4.0f + k.seed), 42);
		// 竖沟：一节是一节的，宽窄深浅都不匀，三条里一条几乎没有；沟往里凹，沟和沟之间留一道利脊
		const int M = std::max(4, k.flutes - i);
		const float w = a * M / 6.2831853f + 0.75f * gn(V(ca * 1.0f, down * 0.9f + i * 3.0f, sa * 1.0f + k.seed), 34) + 0.26f * gn(V(ca * 1.6f, down * 5.5f + i * 3.0f, sa * 1.6f + k.seed), 47) + 0.12f * gn(V(ca * 3.0f, down * 13.0f, sa * 3.0f + k.seed), 45) + rnd1(i, k.seed + 46), fl = w - std::floor(w);
		const int rib = ((int)std::floor(w) % M + M) % M;
		const float deep = rnd1(rib + 16 * i, k.seed + 60), start = rnd1(rib + 16 * i, k.seed + 61);
		R *= 1.0f - (deep < 0.33f ? 0.02f : 0.04f + 0.17f * deep) * 4.0f * fl * (1.0f - fl) * step01(start * 0.5f - 0.25f, start * 0.5f + 0.10f, i ? v + 0.3f : v);
		// 身上一圈圈细细的水纹，断断续续
		R += 0.0011f * std::sin((down + 0.006f * std::sin(a * 2.0f + k.seed)) * 6.2831853f / 0.0135f + 2.2f * gn(V(a * 1.7f, down * 9.0f, k.seed * 1.9f), 39)) * step01(-0.15f, 0.25f, gn(V(ca * 1.1f, down * 5.0f, sa * 1.1f + k.seed * 2.7f), 40));
		float e;
		if (last) e = std::fmax((r - R) * 0.80f, (down - k.len - 0.006f) * 0.9f);
		else {
			// 断口：一边长一边短，沿儿不齐，底下斜着收进去
			const float g = 6.2831853f * rnd1(i, k.seed + 47), lie = y1 + Re * (0.42f * std::cos(a - g) + 0.55f * gn(V(ca * 1.9f, i * 2.0f, sa * 1.9f + k.seed), 48) + 0.22f * gn(V(ca * 5.0f, i * 2.0f, sa * 5.0f + k.seed), 49));
			e = smax((r - R) * 0.80f, (down - lie - 0.75f * std::fmax(R - r, 0.0f)) * 0.72f, 0.10f * Re);
			// 沿儿上另外挂出来的小尖
			if (k.r > 0.052f && down > y1 - 0.8f * Re && down < y1 + 2.0f * Re) for (int j = 0; j < 4; j++) {
				if (rnd1(j + 8 * i, k.seed + 50) < 0.35f) continue;
				const float h = g + 6.2831853f * (j + 0.7f * rnd1(j + 8 * i, k.seed + 51)) / 4.0f, z0 = y1 + Re * 0.42f * std::cos(h - g) - 0.10f * Re, L = Re * mix(0.45f, 1.35f, sqr(rnd1(j + 8 * i, k.seed + 52))), q = (down - z0) / L;
				if (q < -0.6f || q > 1.3f) continue;
				const float dx = ex - std::cos(h) * 0.84f * Re, dz = ez - std::sin(h) * 0.84f * Re, rr = std::fmax(0.0085f, Re * mix(0.13f, 0.22f, rnd1(j + 8 * i, k.seed + 53)));
				e = smin(e, std::fmax((std::sqrt(dx * dx + dz * dz) - rr * std::pow(sat(1.0f - std::fmax(q, 0.0f)), 0.7f)) * 0.75f, (down - z0 - L) * 0.8f), 0.12f * Re);
			}
		}
		if (e < d) o = {k.seed, t, r, R, a, 0};
		d = i ? smin(d, e, 0.10f * k.r * env(b0) + 0.002f) : e;
	}
	d = std::fmax(d, -down - 0.34f);
	if (k.cut > 0) {                                          // 断口：斜着断的，不平
		float ex = lx, ez = lz, lie = (k.cut * k.len - down) + (0.35f * ex * (k.seed % 2 ? 1 : -1) - 0.22f * ez) + 0.10f * k.r * facets(p, 0.75f * k.r, 35);
		o.face = step01(0.012f, 0.002f, std::fabs(lie)) * step01(0.004f, -0.004f, d); d = smax(d, -lie, 0.004f);
	}
	if (at) *at = o;
	return d;
}
// 断口上的圈：芯子里一个小眼（水就是从那儿下来的），一圈深一圈浅。返回 -1 到 1，hole 是那个眼
static inline float drip_rings(const on_drip& a, float* hole) {
	float q = a.r / std::fmax(a.R, 0.01f), w = a.r + 0.10f * a.R * gn(V(std::cos(a.ang) * 1.4f, std::sin(a.ang) * 1.4f, a.i * 1.3f), 37);
	*hole = step01(0.11f, 0.05f, q);
	return std::sin(w * 6.2831853f / 0.0105f + 2.0f * gn(V(w * 40.0f, a.i * 2.0f, 0.3f), 38)) * step01(0.06f, 0.18f, q);
}
