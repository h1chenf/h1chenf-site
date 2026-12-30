// 带棱带角的碎石：山上崩下来的石灰岩，照着节理碎成一块一块，面是平的，棱是利的。新茬的面浅，老面深，一块石头上两样都有。
// 用法跟 egg.hpp 一样：一颗一颗 shard_put，放完 shard_sort()；extra() 里问 shards()，编号用 31。
// 怎么堆：先放大的，再放小的，每颗往下落到碰着底下那层为止（pile），不是按格子排的。
#pragma once
#include "core.hpp"
struct shard { v3 at; float r, R; plane f[10]; int n, seed; float tone, top; };
static std::vector<shard> SHARDS;
static const int SH_NX = 68, SH_NZ = 50; static const float SH_X = -0.44f, SH_Z = -1.18f, SH_DX = 0.07f, SH_DZ = 0.07f;
static std::vector<uint16_t> SH_BIN[SH_NX * SH_NZ];
// 一颗：正中、多大、转多少、扁多少；top 是人踩平的高低（9 = 没人踩）
static shard shard_of(v3 at, float r, int s, float yaw, float pitch, float roll, float squat = 1.0f, float top = 9.0f) {
	shard q; q.at = at; q.r = r; q.seed = s; q.tone = 0.62f + 0.62f * rnd1(s, 4301); q.top = top; q.n = 0; q.R = 0;
	const float half[3] = {r * (0.82f + 0.38f * rnd1(s, 4302)), r * (0.44f + 0.30f * rnd1(s, 4303)) * squat, r * (0.58f + 0.36f * rnd1(s, 4304))};
	const v3 ax[3] = {out_of(V(1, 0, 0), yaw, pitch, roll), out_of(V(0, 1, 0), yaw, pitch, roll), out_of(V(0, 0, 1), yaw, pitch, roll)};
	auto world = [&](v3 l) { return ax[0] * l.x + ax[1] * l.y + ax[2] * l.z; };
	for (int i = 0; i < 6; i++) {                                                       // 六个大面，各歪各的
		const int a = i / 2; const float g = i & 1 ? -1.0f : 1.0f, u = 0.62f * (rnd1(s * 11 + i, 4305) - 0.5f), w = 0.62f * (rnd1(s * 11 + i, 4306) - 0.5f);
		const v3 l = norm(a == 0 ? V(g, u, w) : a == 1 ? V(0.6f * u, g, 0.6f * w) : V(u, w, g));
		q.f[q.n++] = {world(l), half[a] * (0.90f + 0.16f * rnd1(s * 11 + i, 4307))};
	}
	const int cuts = 2 + (int)(2.99f * rnd1(s, 4308));                                  // 崩掉的角
	for (int i = 0; i < cuts && q.n < 10; i++) {
		const v3 l = norm(V((rnd1(s * 7 + i, 4311) < 0.5f ? -1.0f : 1.0f) * (0.35f + 0.8f * rnd1(s * 7 + i, 4312)), (rnd1(s * 7 + i, 4313) < 0.65f ? 1.0f : -1.0f) * (0.25f + 0.9f * rnd1(s * 7 + i, 4314)), (rnd1(s * 7 + i, 4315) < 0.75f ? 1.0f : -1.0f) * (0.25f + 0.8f * rnd1(s * 7 + i, 4316))));
		const float far = std::fabs(l.x) * half[0] + std::fabs(l.y) * half[1] + std::fabs(l.z) * half[2];
		q.f[q.n++] = {world(l), far * (0.56f + 0.28f * rnd1(s * 7 + i, 4317))};
	}
	q.R = std::sqrt(half[0] * half[0] + half[1] * half[1] + half[2] * half[2]) * 1.02f;
	return q;
}
static float shard_flat(v3 e, const shard& q, int* face = nullptr) { float d = -9.0f; for (int i = 0; i < q.n; i++) { const float t = dot(q.f[i].n, e) - q.f[i].d; if (t > d) { d = t; if (face) *face = i; } } return d; }
static void shard_sort() {
	for (int i = 0; i < (int)SHARDS.size(); i++) for (int k = 0; k < SH_NZ; k++) for (int c = 0; c < SH_NX; c++) {
		const float x = SH_X + SH_DX * c, z = SH_Z + SH_DZ * k; const shard& e = SHARDS[i]; const float far = e.R + 0.055f;
		if (e.at.x + far > x && e.at.x - far < x + SH_DX && e.at.z + far > z && e.at.z - far < z + SH_DZ) SH_BIN[k * SH_NX + c].push_back((uint16_t)i);
	}
}
static float shard_d(v3 p, const shard& q) {
	const v3 e = p - q.at; const float l = len(e) - q.R; if (l > 0.055f) return l;
	const v3 o = V(q.seed * 1.31f, q.seed * 0.77f, 0.5f); const v3 u = e + V(gn(e * 6.0f + o, 4321), gn(e * 6.0f + o, 4322), gn(e * 6.0f + o, 4323)) * (0.055f * q.r);
	const float k = 0.0035f + 0.030f * q.r; float d = -9.0f; for (int i = 0; i < q.n; i++) d = i ? smax(d, dot(q.f[i].n, u) - q.f[i].d, k) : dot(q.f[0].n, u) - q.f[0].d;
	if (d < 0.03f && d > -0.05f) { d += 0.050f * q.r * facets(e + o, 0.10f + 0.25f * q.r, 4324) + 0.055f * q.r * std::fmax(chips(e + o, 0.055f + 0.12f * q.r, 4325), 0.0f); if (q.r > 0.14f) d += 0.0050f * std::fabs(gn(V(dot(q.f[2].n, e) * 26.0f, 0.5f, q.seed * 0.7f) + e * 1.6f, 4326)); }
	if (q.top < 8.0f) d = smax(d, p.y - q.top + 0.003f * gn(p * 22.0f, 4327), 0.010f);
	return d;
}
static float shards(v3 p, int* which) {
	*which = -1; float d = 0.055f; const int c = (int)std::floor((p.x - SH_X) / SH_DX), k = (int)std::floor((p.z - SH_Z) / SH_DZ);
	if (c < 0 || c >= SH_NX || k < 0 || k >= SH_NZ) return d;
	for (int i : SH_BIN[k * SH_NX + c]) { const float t = shard_d(p, SHARDS[i]); if (t < d) { d = t; *which = i; } }
	return d;
}
static float shard_skin(v3 p, float d) {
	int w; shards(p, &w); if (w < 0) return d; const shard& q = SHARDS[w]; const v3 e = p - q.at + V(q.seed * 0.41f, 0, 0); int f; shard_flat(p - q.at, q, &f);
	const bool fresh = rnd1(q.seed * 13 + f, 4331) < 0.42f;
	d += 0.0012f * fbm(e * 34.0f, 3, 4332) + 0.0005f * gn(e * 130.0f, 4333);
	if (fresh) d += 0.0011f * std::fabs(gn(e * V(11.0f, 26.0f, 11.0f), 4334));                              // 新茬：细细的贝壳纹
	else d += 0.0042f * step01(0.30f, 0.14f, worley(e * 30.0f, 4335).f1) * step01(-0.1f, 0.3f, gn(e * 7.0f, 4336));   // 老面：雨点啃出来的小坑
	return d;
}
static Paint shard_paint(v3 p, v3 n, float flow, float cave, float edge) {
	int w; shards(p, &w); if (w < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f};
	const shard& q = SHARDS[w]; const v3 e = p - q.at + V(q.seed * 0.41f, 0, 0); int f; shard_flat(p - q.at, q, &f);
	const bool fresh = rnd1(q.seed * 13 + f, 4331) < 0.42f;
	const float silt = step01(0.45f, 0.95f, n.y) * step01(-0.05f, 0.30f, gn(p * V(8.0f, 4.0f, 8.0f), 4341)) * 0.45f, wet = step01(-0.20f, 0.25f, gn(p * 2.1f, 4342) + 0.3f * sat(flow));
	const float stain = fresh ? 1.0f : mix(0.42f, 0.74f, step01(-0.3f, 0.3f, gn(e * 4.0f, 4343)));
	const float t = 0.270f * q.tone * stain * (1.0f + 0.18f * fbm(e * 14.0f, 3, 4344) + 0.12f * gn(e * 66.0f, 4345) + 0.40f * edge) * mix(1.0f, 0.38f, cave);
	Paint c{V(1.02f, 1.0f, 0.96f) * t, mix(fresh ? 0.80f : 0.70f, 0.52f, wet), 0.30f + 0.50f * wet};
	c.alb = mix(c.alb, V(0.110f, 0.100f, 0.084f), silt); c.rough = mix(c.rough, 0.92f, silt); c.damp = mix(c.damp, 0.45f, silt);
	return c;
}
// 往下堆：在一张高低图上，一颗一颗落。at(x,z) 给底下那层多高，落下去以后把自己的背加上去
struct pile {
	float x0, z0, h = 0.02f; int nx, nz; std::vector<float> y;
	template <class T> pile(float ax, float bx, float az, float bz, T f) : x0(ax), z0(az) { nx = (int)((bx - ax) / h) + 1; nz = (int)((bz - az) / h) + 1; y.resize((size_t)nx * nz); for (int j = 0; j < nz; j++) for (int i = 0; i < nx; i++) y[(size_t)j * nx + i] = f(x0 + i * h, z0 + j * h); }
	float at(float x, float z) const { const int i = std::min(std::max((int)std::lround((x - x0) / h), 0), nx - 1), j = std::min(std::max((int)std::lround((z - z0) / h), 0), nz - 1); return y[(size_t)j * nx + i]; }
	// 落一颗：底面碰到哪儿就停在哪儿，再往下坐一点；比 lid 高就不要
	template <class T> bool drop(float x, float z, float r, int s, float yaw, float pitch, float roll, float squat, float sink, T lid, float top = 9.0f) {
		shard q = shard_of(V(x, 0, z), r, s, yaw, pitch, roll, squat, 9.0f);
		const int m = (int)(q.R / h); const int ci = (int)std::lround((x - x0) / h), cj = (int)std::lround((z - z0) / h); float rest = -9.0f;
		std::vector<float> lo, hi; lo.assign((2 * m + 1) * (2 * m + 1), 9.0f); hi = lo;
		for (int b = -m; b <= m; b++) for (int a = -m; a <= m; a++) {
			// 这一根竖线从石头里穿过去，上下各在哪儿
			float t0 = -9.0f, t1 = 9.0f; const v3 e = V(a * h, 0, b * h);
			for (int k = 0; k < q.n; k++) { const float c = dot(q.f[k].n, e) - q.f[k].d, v = q.f[k].n.y; if (std::fabs(v) < 1e-4f) { if (c > 0) t0 = 9.0f; continue; } const float t = -c / v; if (v > 0) t1 = std::fmin(t1, t); else t0 = std::fmax(t0, t); }
			if (t0 >= t1) continue; const int c = (b + m) * (2 * m + 1) + a + m; lo[c] = t0; hi[c] = t1;
			const int i = ci + a, j = cj + b; if (i < 0 || j < 0 || i >= nx || j >= nz) continue; rest = std::fmax(rest, y[(size_t)j * nx + i] - t0);
		}
		if (rest < -8.0f) return false;
		rest -= sink * r; const float peak = rest + q.R * 0.5f; if (peak > lid(x, z)) return false;
		q.at.y = rest; q.top = top; if (top < 8.0f && rest - 0.35f * r > top) return false; SHARDS.push_back(q);
		for (int b = -m; b <= m; b++) for (int a = -m; a <= m; a++) { const int c = (b + m) * (2 * m + 1) + a + m, i = ci + a, j = cj + b; if (hi[c] > 8.0f || i < 0 || j < 0 || i >= nx || j >= nz) continue; float& g = y[(size_t)j * nx + i]; g = std::fmax(g, std::fmin(rest + hi[c], top)); }
		return true;
	}
};
