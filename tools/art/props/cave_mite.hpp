// 石笋、石柱一节一节的长法，跟钟乳石反着：水从高处砸下来往四下里溅，每一节的顶上撑成一只歪盘子，沿儿薄，往下耷，崩过几个口，沿底下挂着几滴没滴完的小尖；
// 洞顶滴水的地方挪一点，下一节就从盘子的另一头接着长，所以一节跟一节是错开的，挪开的那边露出半圈台面。
// 不是蜡：身上是往里凹的竖沟，沟底圆、沟和沟之间是一道利脊；断口平，看得见一圈一圈的纹。
#pragma once
#include "cave.hpp"

struct node { float y, r, x, z, waist, plate; };              // 这一节的顶多高、顶上那圈多粗、正中挪到哪儿、底下收到顶上那圈的几成、盘子沿往外伸几成
struct on_mite { int i; float t, r, R, ang, cx, cz; };        // 第几节（从 1 数，0 = 都不是）、这一节里走到几成、离轴心多远、那儿多粗、朝哪边、轴心在哪
struct mite { const node* k; int n; float y0, r0, x0, z0, foot; int flutes, seed; float cup; };      // 从多高起、根上多粗、根的正中、根往外摊多少米、几道沟、顶上滴水砸出来的窝多深

static float mite_d(v3 p, const mite& m, on_mite* at = nullptr) {
	float d = 9.0f, yb = m.y0, rb = m.r0, xb = m.x0, zb = m.z0;
	for (int i = 0; i < m.n; i++) {
		const node& k = m.k[i];
		const int s = m.seed * 131 + i * 17;
		const float tall = k.y - yb, wide = std::fmax(k.r * (1.0f + k.plate), rb) + (i ? 0.0f : m.foot);
		const float v = (p.y - yb) / tall, u = sat(v), go = step01(-0.035f, 0.075f, p.y - yb), cx = mix(xb, k.x, go), cz = mix(zb, k.z, go),          // 水是直着往下滴的，每一节都直着长；挪地方只在节底下那一小段
			 ex = p.x - cx, ez = p.z - cz, r = std::sqrt(ex * ex + ez * ez);
		const float far = std::fmax(r - 1.35f * wide, std::fmax(p.y - k.y - 0.07f, yb - 0.12f - p.y));
		if (far > 0.06f) d = std::fmin(d, far);
		else {
			const float a = std::atan2(ez, ex), ca = std::cos(a), sa = std::sin(a);
			// 竖沟：宽窄深浅都不匀，三条里一条几乎没有
			const int M = std::max(5, m.flutes + (int)(rnd1(i, m.seed + 3) * 3.0f) - 1);
			const float w = a * M / 6.2831853f + 0.80f * gn(V(ca * 1.1f, p.y * 1.1f + i * 3.0f, sa * 1.1f + m.seed), 811) + 0.24f * gn(V(ca * 2.0f, p.y * 6.0f + i * 3.0f, sa * 2.0f + m.seed), 812) + rnd1(i, m.seed + 4), fl = w - std::floor(w);
			const int rib = ((int)std::floor(w) % M + M) % M;
			const float deep = rnd1(rib + 32 * i, m.seed + 5), bowl = std::pow(4.0f * fl * (1.0f - fl), 0.85f), groove = (deep < 0.30f ? 0.03f : 0.06f + 0.26f * deep) * bowl;
			// 顶：斜一点的盘子，沿儿往下耷，沟口那儿缺一牙；脊的头上往下垂
			const float g = 6.2831853f * rnd1(i, m.seed + 6), q = r / std::fmax(k.r, 0.01f);
			float top = k.y - (0.04f + 0.10f * rnd1(i, m.seed + 7)) * (std::cos(a - g) * r) - 0.16f * k.r * sqr(sqr(sat(q))) + 0.05f * k.r * gn(V(ex * 3.0f / k.r, i * 1.7f, ez * 3.0f / k.r), 813);
			if (i == m.n - 1) top -= m.cup * step01(0.66f, 0.22f, q + 0.10f * gn(V(ca * 1.6f, 0.3f, sa * 1.6f + m.seed), 814)) - 0.10f * k.r * gn(V(ca * 2.4f, 0.7f, sa * 2.4f + m.seed), 815) * step01(0.4f, 0.9f, q);
			// 身子：底下收，越往上越撑开，最后一指宽是盘子沿
			const float under = top - p.y, rim = step01(0.050f + 0.030f * (1.0f - bowl), 0.006f, under);
			float R = k.r * mix(k.waist, 1.0f, std::pow(u, 1.9f)) * (1.0f + 0.13f * gn(V(ca * 1.2f, p.y * 3.4f, sa * 1.2f + m.seed), 816) + 0.05f * gn(V(ca * 2.2f, p.y * 8.0f, sa * 2.2f + m.seed), 820) + 0.035f * gn(V(ca * 3.5f, p.y * 15.0f, sa * 3.5f + m.seed), 817));
			R *= 1.0f - groove * mix(0.45f, 1.0f, u);
			// 盘子沿不是一整圈：水往哪边溅得多，哪边才伸出来一片，三成多一点的地方有
			const float lip = k.plate * step01(-0.05f, 0.32f, gn(V(ca * 1.15f, i * 2.3f, sa * 1.15f + m.seed), 819));
			R += k.r * lip * rim * (0.55f + 0.75f * rnd1(rib + 32 * i, m.seed + 8)) * (1.0f - 0.55f * bowl * step01(0.33f, 0.5f, deep));
			if (!i) R += m.foot * std::pow(sat(1.0f - (p.y - m.y0) / (0.10f + 1.2f * m.foot)), 2.6f) * (1.0f - 0.8f * groove * 3.0f);            // 根往外摊
			float e = smax((r - R) * 0.66f, (p.y - top) * 0.90f, 0.007f);
			// 沿上崩过的口：斜着的一刀，平的
			for (int c = 0; c < 3; c++) {
				if (rnd1(c + 8 * i, m.seed + 20) < 0.45f) continue;
				const float h = 6.2831853f * rnd1(c + 8 * i, m.seed + 21), nx = std::cos(h), nz = std::sin(h), ny = mix(0.30f, 0.95f, rnd1(c + 8 * i, m.seed + 23)), l = 1.0f / std::sqrt(1.0f + ny * ny);
				e = smax(e, (ex * nx + ez * nz + ny * (p.y - k.y) - k.r * mix(0.74f, 0.98f, rnd1(c + 8 * i, m.seed + 22)) + 0.05f * k.r * facets(p, 0.6f * k.r, 818)) * l, 0.004f);
			}
			// 沿底下挂的小尖：长在脊的头上
			if (lip > 0.10f && k.r > 0.09f && under > 0.0f && under < 0.24f && r > 0.7f * k.r) for (int c = -1; c <= 1; c++) {
				const int j = ((int)std::floor(w) + c + M) % M;
				if (rnd1(j + 32 * i, m.seed + 30) < 0.60f) continue;
				const float off = (fl - c) * 6.2831853f / M * r, L = k.r * mix(0.15f, 0.45f, sqr(rnd1(j + 32 * i, m.seed + 31))), z = (under - 0.012f) / L, rr = std::fmax(0.0085f, k.r * mix(0.045f, 0.085f, rnd1(j + 32 * i, m.seed + 32))), rx = r - k.r * (0.93f + 0.55f * lip);
				e = smin(e, std::fmax((std::sqrt(off * off + rx * rx) - rr * std::pow(sat(1.0f - std::fmax(z, 0.0f)), 0.7f)) * 0.8f, (z - 1.0f) * L), 0.014f);
			}
			e = std::fmax(e, yb - 0.06f - p.y);
			if (at && e < d) *at = {i + 1, u, r, R, a, cx, cz};
			d = i ? smin(d, e, 0.012f) : e;
		}
		yb = k.y; rb = k.r; xb = k.x; zb = k.z;
	}
	return d;
}
// 断口：不是木头那种一圈挨一圈的年轮。大半是乳白的，几圈宽窄不一的带，当中夹着几道细的泥线；晶体从芯子往外长，隐约有放射的丝；芯子里一个小眼。
// 返回深浅（-1 到 1），line 是泥线（0 到 1），hole 是小眼
static inline float mite_rings(float r, float R, float ang, int s, float* hole, float* line = nullptr) {
	const float ca = std::cos(ang), sa = std::sin(ang), w = r + 0.12f * R * gn(V(ca * 1.2f, sa * 1.2f, s * 1.3f), 821) + 0.030f * R * gn(V(ca * 4.0f, sa * 4.0f, s * 1.3f), 824);
	const float q = clampf(w / std::fmax(R, 0.01f), 0.0f, 1.3f) * 6.0f; const int j = (int)std::floor(q);
	float l = 0, tone = 0;
	for (int k = j - 1; k <= j + 1; k++) { const float at = k + 0.5f + 0.85f * (rnd1(k, s + 825) - 0.5f), how = rnd1(k, s + 826); l = std::fmax(l, step01(0.25f, 0.8f, how) * bell((q - at) * R / 6.0f, 0.0016f + 0.0035f * how) * step01(-0.55f, 0.05f, gn(V(ca * 2.0f, sa * 2.0f, k * 1.7f), 827))); }
	tone = mix(rnd1(j, s + 828), rnd1(j + 1, s + 828), step01(0.6f, 1.0f, q - j)) * 2.0f - 1.0f;
	*hole = step01(0.050f, 0.025f, r / std::fmax(R, 0.01f));
	if (line) *line = l;
	return clampf(0.55f * tone + 0.35f * gn(V(ca * 9.0f, sa * 9.0f, r * 7.0f), 829) + 0.25f * gn(V(ca * 26.0f, sa * 26.0f, r * 11.0f), 830), -1.0f, 1.0f);
}
