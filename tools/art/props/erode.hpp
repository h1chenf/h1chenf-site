// 真的淋一场雨：把形状放进格子，雨点落上去顺着面往下淌，淌过的地方磨掉一点；淌的人多的沟越磨越深，
// 于是沟自己长出来，脊自己变尖，不用一道一道摆。磨得最狠的是刚落下来的那一段（刚落的雨最能溶石头），越往下越弱。
// 用它的 .cpp 先写 base(p)（没淋过雨的大形），再 #include 这份，body(p) 就是淋完的。
#pragma once
#include "core.hpp"
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <omp.h>
#include <queue>

struct field {
	v3 o{}; float h = 1; int nx = 0, ny = 0, nz = 0;
	std::vector<float> a;
	inline float raw(int i, int j, int k) const { return a[((size_t)k * ny + j) * nx + i]; }
	inline float at(v3 p) const {
		float x = clampf((p.x - o.x) / h, 0.0f, nx - 1.001f), y = clampf((p.y - o.y) / h, 0.0f, ny - 1.001f), z = clampf((p.z - o.z) / h, 0.0f, nz - 1.001f);
		int i = (int)x, j = (int)y, k = (int)z;
		float u = x - i, v = y - j, w = z - k;
		const float* q = &a[((size_t)k * ny + j) * nx + i];
		const size_t Y = nx, Z = (size_t)nx * ny;
		return mix(mix(mix(q[0], q[1], u), mix(q[Y], q[Y + 1], u), v), mix(mix(q[Z], q[Z + 1], u), mix(q[Z + Y], q[Z + Y + 1], u), v), w);
	}
	// 揉圆了再读（三次样条，六十四个格点）：直接线性读，两三厘米的起伏在斜光里会显出一格一格的布纹
	inline float soft(v3 p) const {
		float x = clampf((p.x - o.x) / h, 1.0f, nx - 2.001f), y = clampf((p.y - o.y) / h, 1.0f, ny - 2.001f), z = clampf((p.z - o.z) / h, 1.0f, nz - 2.001f);
		const int i = (int)x, j = (int)y, k = (int)z; float U[3][4]; const float t[3] = {x - i, y - j, z - k};
		for (int c = 0; c < 3; c++) { const float u = t[c], v = 1 - u; U[c][0] = v * v * v / 6; U[c][1] = (3 * u * u * u - 6 * u * u + 4) / 6; U[c][2] = (3 * v * v * v - 6 * v * v + 4) / 6; U[c][3] = u * u * u / 6; }
		float r = 0;
		for (int c = 0; c < 4; c++) for (int b = 0; b < 4; b++) { const float* q = &a[((size_t)(k + c - 1) * ny + (j + b - 1)) * nx + i - 1]; r += U[2][c] * U[1][b] * (U[0][0] * q[0] + U[0][1] * q[1] + U[0][2] * q[2] + U[0][3] * q[3]); }
		return r;
	}
	inline v3 up(v3 p, float e) const { return norm(V(at(p + V(e, 0, 0)) - at(p - V(e, 0, 0)), at(p + V(0, e, 0)) - at(p - V(0, e, 0)), at(p + V(0, 0, e)) - at(p - V(0, 0, e)))); }
	void size(v3 lo, v3 hi, float cell) {
		static const float COARSE = std::getenv("TAPER_COARSE") ? (float)std::atof(std::getenv("TAPER_COARSE")) : 1.0f;       // 试形状时格子放粗几倍，快
		h = cell * COARSE; o = lo; nx = (int)std::ceil((hi.x - lo.x) / h) + 1; ny = (int)std::ceil((hi.y - lo.y) / h) + 1; nz = (int)std::ceil((hi.z - lo.z) / h) + 1;
		a.assign((size_t)nx * ny * nz, 0.0f);
	}
};
static field G;
// 后来磕掉的新茬在哪儿：跟 G 一样的格子，一格一个字节。上色时照它露出浅的、没淋过几场雨的石头
struct mask {
	v3 o{}; float h = 1; int nx = 0, ny = 0, nz = 0;
	std::vector<uint8_t> a;
	void like(const field& f) { o = f.o; h = f.h; nx = f.nx; ny = f.ny; nz = f.nz; a.assign(f.a.size(), 0); }
	inline float at(v3 p) const {
		if (!nx) return 0.0f;
		float x = clampf((p.x - o.x) / h, 0.0f, nx - 1.001f), y = clampf((p.y - o.y) / h, 0.0f, ny - 1.001f), z = clampf((p.z - o.z) / h, 0.0f, nz - 1.001f);
		int i = (int)x, j = (int)y, k = (int)z;
		float u = x - i, v = y - j, w = z - k;
		const uint8_t* q = &a[((size_t)k * ny + j) * nx + i];
		const size_t Y = nx, Z = (size_t)nx * ny;
		return mix(mix(mix((float)q[0], (float)q[1], u), mix((float)q[Y], (float)q[Y + 1], u), v), mix(mix((float)q[Z], (float)q[Z + 1], u), mix((float)q[Z + Y], (float)q[Z + Y + 1], u), v), w) / 255.0f;
	}
};
static mask SCAR;
// 先看大形：look.py --form 的时候只把 base 填进格子，不淋雨、不磕碰，几秒一张。prepare() 第一句写 if (form_only(base)) return;
static inline bool form_only(float (*f)(v3));
static bool WHOLE = false;           // 真 = 底也是封上的（能随便翻着摆的小块）；假 = 底埋在地里，不封

// 先一大格一大格地问，离表面远的整格填一个数，挨着表面的才一小格一小格问。slack = 形状函数答的远近可能虚报几倍（断口多的地方要给大些，不然漏掉一格一格的）
template <class T> static void fill(field& f, v3 lo, v3 hi, float cell, T fn, float slack = 1.0f) {
	f.size(lo, hi, cell);
	const int M = 6;
	const float far = M * f.h * 1.5f * slack + 0.012f;
	#pragma omp parallel for schedule(dynamic, 1) collapse(2)
	for (int K = 0; K < f.nz; K += M) for (int J = 0; J < f.ny; J += M) for (int I = 0; I < f.nx; I += M) {
		float c = fn(f.o + V(I + M * 0.5f, J + M * 0.5f, K + M * 0.5f) * f.h);
		bool skip = std::fabs(c) > far;
		for (int k = K; k < std::min(K + M, f.nz); k++) for (int j = J; j < std::min(J + M, f.ny); j++) for (int i = I; i < std::min(I + M, f.nx); i++) {
			// 四边和顶上留一圈空的：东西顶到盒子边会一直长出去（底下不管，埋在地里）
			float rim = std::max({WHOLE ? 3.0f - j : -9.0f, 3.0f - i, 3.0f - (f.nx - 1 - i), 3.0f - (f.ny - 1 - j), 3.0f - k, 3.0f - (f.nz - 1 - k)}) * f.h;
			float v = skip ? c : (float)fn(f.o + V((float)i, (float)j, (float)k) * f.h);
			if (!(v > -1e6f && v < 1e6f)) {                       // 算坏了的数会在石头上留一圈怪印子，宁可当场停下
				#pragma omp critical
				{ v3 p = f.o + V((float)i, (float)j, (float)k) * f.h; std::fprintf(stderr, "形状函数在 (%.3f, %.3f, %.3f) 算坏了\n", p.x, p.y, p.z); std::abort(); }
			}
			f.a[((size_t)k * f.ny + j) * f.nx + i] = std::max(v, rim);
		}
	}
}

static inline bool form_only(float (*f)(v3)) {
	const char* e = std::getenv("TAPER_FORM"); if (!e) return false;
	v3 d = BOX.hi - BOX.lo;
	const float n = (float)std::atof(e); fill(G, BOX.lo, BOX.hi, std::max({d.x, d.y, d.z}) / (n > 20.0f ? n : 330.0f * std::fmax(n, 0.3f)), f, 4.0f);      // 最长一边分几格；写的是二十以下的数，就当成“三百三十格的几倍”
	return true;
}

// drops 多少滴；bite 一滴一步磨多少米；wide 磨的那一口多宽（米）；fade 淌多远磨力剩三分之一；where(p, n) 哪儿让磨（0 到 1）
template <class T> static void erode(field& f, int drops, int steps, float bite, float wide, float fade, float inertia, int seed, T where) {
	const float h = f.h, R = wide / h;
	const int r = (int)std::ceil(R);
	const v3 top = f.o + V((float)f.nx, (float)f.ny, (float)f.nz) * h;
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny;
	#pragma omp parallel for schedule(dynamic, 128)
	for (int i = 0; i < drops; i++) {
		uint32_t s = mixh(i * 7919 + seed * 104729);
		v3 p = V(mix(f.o.x, top.x, rnd(s)), top.y - h * 1.5f, mix(f.o.z, top.z, rnd(mixh(s + 9))));
		v3 fall = norm(V(-0.20f + 0.22f * (rnd(mixh(s + 3)) - 0.5f), -1.0f, 0.22f * (rnd(mixh(s + 4)) - 0.5f)));
		float d = 1;
		for (int q = 0; q < 200 && p.y > f.o.y + h; q++) { d = f.at(p); if (d < h * 0.4f) break; p = p + fall * std::max(d * 0.8f, h * 0.4f); }
		if (d >= h * 0.4f) continue;
		v3 vel = V(0, 0, 0);
		float gone = 0;
		for (int q = 0; q < steps; q++) {
			v3 g = f.up(p, h * 1.2f);
			p = p - g * f.at(p);
			if (g.y < -0.5f) break;
			v3 down = V(0, -1, 0) + g * g.y;
			float steep = len(down);
			vel = vel * inertia + down * (1 - inertia);
			vel = vel - g * dot(vel, g);
			float l = len(vel);
			if (l < 0.02f) break;
			p = p + vel * (h * 0.8f / l);
			gone += h * 0.8f;
			if (p.y < f.o.y + 2 * h || p.x < f.o.x + 2 * h || p.x > top.x - 3 * h || p.z < f.o.z + 2 * h || p.z > top.z - 3 * h) break;
			float amt = bite * std::exp(-gone / fade) * (0.25f + 0.75f * steep) * where(p, g);
			if (amt < bite * 0.004f) continue;
			v3 c = (p - f.o) * (1.0f / h);
			int ci = (int)(c.x + 0.5f), cj = (int)(c.y + 0.5f), ck = (int)(c.z + 0.5f);
			for (int z = std::max(ck - r, 0); z <= std::min(ck + r, f.nz - 1); z++) for (int y = std::max(cj - r, 0); y <= std::min(cj + r, f.ny - 1); y++) {
				float* row = &f.a[z * Z + y * Y];
				float yz = (y - c.y) * (y - c.y) + (z - c.z) * (z - c.z);
				for (int x = std::max(ci - r, 0); x <= std::min(ci + r, f.nx - 1); x++) {
					float w = 1.0f - (yz + (x - c.x) * (x - c.x)) / (R * R);
					if (w > 0) row[x] += amt * w;
				}
			}
		}
	}
}

// 磕碰：专挑凸出来的棱，一口一口敲掉小片。真石头的边就是这么来的：一溜大小不一的贝壳口，不是一条揉圆的线。
// many 敲几口；lo、hi 一口多大（米，小的多大的少）；where(p, n) 哪儿让敲（0 到 1）；mark = 记进 SCAR，算新茬；flat = 口子多平（1 普通，大了像刀削的）
// along(p)：木头用的，给出那一点纹理朝哪边，掉的就是顺着纹的长片（长是宽的 STRETCH 倍）；石头不给
static const float STRETCH = 5.0f;
// 几块石头挨在一起的（墙、石堆、碎石），prepare() 里先写 WHICH_ROCK = 一个函数，答这一点归第几块（从 1 数，0 = 不归谁）：敲哪块只掉哪块的。
// 不写的话，一口下去会把旁边那块一起削平，近看是一道横跨两块的平口（废墟残件那条串查出来的）
static int (*WHICH_ROCK)(v3) = nullptr;
template <class T> static int knock(field& f, int many, float lo, float hi, int seed, T where, bool mark = false, float flat = 1.0f, v3 (*along)(v3) = nullptr) {
	const float h = f.h;
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny;
	std::vector<uint32_t> at;
	for (size_t i = 0; i < f.a.size(); i++) if (f.a[i] <= 0 && f.a[i] > -h) at.push_back((uint32_t)i);
	if (at.empty()) return 0;
	if (mark && SCAR.a.size() != f.a.size()) SCAR.like(f);
	int done = 0;
	for (int i = 0; i < many * 60 && done < many; i++) {
		uint32_t s = mixh((uint32_t)i * 7919u + (uint32_t)seed * 104729u);
		size_t c = at[(size_t)(((uint64_t)mixh(s + 1) * at.size()) >> 32)];
		v3 p = f.o + V((float)(c % Y), (float)((c / Y) % f.ny), (float)(c / Z)) * h;
		if (p.x < f.o.x + 6 * h || p.z < f.o.z + 6 * h || p.y < f.o.y + 6 * h) continue;
		float r = lo * std::pow(hi / lo, std::pow(rnd(mixh(s + 2)), 2.2f));
		v3 n = f.up(p, std::fmax(r * 0.7f, h));
		v3 t = norm(std::fabs(n.y) < 0.9f ? cross(n, V(0, 1, 0)) : cross(n, V(1, 0, 0))), b = cross(n, t);
		float e = ((f.at(p + t * r) + f.at(p - t * r) + f.at(p + b * r) + f.at(p - b * r)) * 0.25f - f.at(p)) / r;       // 越凸越大：平面 0，直角的棱 0.35，尖角 0.58
		if (rnd(mixh(s + 3)) >= sat((e - 0.10f) / 0.22f) * where(p, n)) continue;
		if (f.at(p - n * (r * 2.0f)) > -r * 0.9f) continue;                  // 后头是薄的就别敲了，会敲穿
		done++;
		float deep = r * mix(0.20f, 0.42f, rnd(mixh(s + 4))), R = r * mix(1.6f, 4.5f, rnd(mixh(s + 5))) * flat;
		v3 d = norm(n + V(rnd(mixh(s + 6)) - 0.5f, rnd(mixh(s + 7)) - 0.5f, rnd(mixh(s + 8)) - 0.5f) * 1.1f), ball = p + d * (R - deep);
		v3 lay = along ? along(p) : V(0, 0, 0);
		const int me = WHICH_ROCK ? WHICH_ROCK(p) : 0;
		if (along) { d = norm(d - lay * (dot(d, lay) * 0.9f)); ball = p + d * (R - deep); }
		float wide = std::sqrt(2.0f * R * deep) * 1.25f + r * 0.35f, reach = (wide + deep * 1.5f) * (along ? STRETCH : 1.0f) + 2 * h;
		int x0 = std::max(0, (int)((p.x - reach - f.o.x) / h)), x1 = std::min(f.nx - 1, (int)((p.x + reach - f.o.x) / h) + 1);
		int y0 = std::max(0, (int)((p.y - reach - f.o.y) / h)), y1 = std::min(f.ny - 1, (int)((p.y + reach - f.o.y) / h) + 1);
		int z0 = std::max(0, (int)((p.z - reach - f.o.z) / h)), z1 = std::min(f.nz - 1, (int)((p.z + reach - f.o.z) / h) + 1);
		#pragma omp parallel for schedule(static) if ((z1 - z0) > 24)
		for (int z = z0; z <= z1; z++) for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
			v3 q = f.o + V((float)x, (float)y, (float)z) * h; const v3 own = q;
			if (along) q = q - lay * (dot(q - p, lay) * (1.0f - 1.0f / STRETCH));
#ifdef RAGGED                                                          // 崩口别太圆：平面上碰巧磕着一口，圆圆一圈坎，远看像嵌着一枚铜钱。写上这个，边是毛的、里头一片一片的（路和桥写的，12-31 以后新做的都写）
			const float round = len(q - p) * (1.0f + 0.45f * gn(q * (0.8f / r), seed + 41) + 0.25f * gn(q * (2.1f / r), seed + 42));
			float cut = R - len(q - ball) - std::fmax(round - wide, 0.0f) * 1.5f + deep * 0.45f * chips(q, r * 0.8f, seed + 43);
#else
			float cut = R - len(q - ball) - std::fmax(len(q - p) - wide, 0.0f) * 1.5f;
#endif
			float& a = f.a[z * Z + y * Y + x];
			if (cut < a - deep) continue;
			cut += deep * 0.22f * gn(q * (2.6f / r), seed + 40);
			if (cut <= a) continue;
			if (me) { const int it = WHICH_ROCK(own); if (it && it != me) continue; }
			a = cut;
			if (mark && std::fabs(cut) < 2.5f * h) SCAR.a[z * Z + y * Y + x] = 255;
		}
	}
	return done;
}

// 揉：棱角慢慢化圆。k = 揉几成，round = 几遍；where 哪儿揉
template <class T> static void soften(field& f, int rounds, float k, T where) {
	std::vector<float> t(f.a.size());
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny;
	for (int q = 0; q < rounds; q++) {
		std::memcpy(t.data(), f.a.data(), t.size() * sizeof(float));
		#pragma omp parallel for schedule(static)
		for (int z = 1; z < f.nz - 1; z++) for (int y = 1; y < f.ny - 1; y++) for (int x = 1; x < f.nx - 1; x++) {
			size_t i = z * Z + y * Y + x;
			if (std::fabs(f.a[i]) > 4 * f.h) continue;
			float m = (f.a[i - 1] + f.a[i + 1] + f.a[i - Y] + f.a[i + Y] + f.a[i - Z] + f.a[i + Z]) / 6.0f;
			t[i] = mix(f.a[i], m, k * where(f.o + V((float)x, (float)y, (float)z) * f.h));
		}
		f.a.swap(t);
	}
}

// 磨过以后格子里的数不再是真的远近，重新量一遍（只管表面附近几格），不然走光线会穿过去
static void redistance(field& f, int rounds) {
	std::vector<float> s0 = f.a, t(f.a.size());
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny;
	for (int q = 0; q < rounds; q++) {
		std::memcpy(t.data(), f.a.data(), t.size() * sizeof(float));
		#pragma omp parallel for schedule(static)
		for (int z = 1; z < f.nz - 1; z++) for (int y = 1; y < f.ny - 1; y++) for (int x = 1; x < f.nx - 1; x++) {
			size_t i = z * Z + y * Y + x;
			float v = f.a[i], w0 = s0[i];
			float a = v - f.a[i - 1], b = f.a[i + 1] - v, c = v - f.a[i - Y], d = f.a[i + Y] - v, e = v - f.a[i - Z], g = f.a[i + Z] - v, G2;
			if (w0 > 0) G2 = std::max(sqr(std::max(a, 0.f)), sqr(std::min(b, 0.f))) + std::max(sqr(std::max(c, 0.f)), sqr(std::min(d, 0.f))) + std::max(sqr(std::max(e, 0.f)), sqr(std::min(g, 0.f)));
			else G2 = std::max(sqr(std::min(a, 0.f)), sqr(std::max(b, 0.f))) + std::max(sqr(std::min(c, 0.f)), sqr(std::max(d, 0.f))) + std::max(sqr(std::min(e, 0.f)), sqr(std::max(g, 0.f)));
			float sg = w0 / std::sqrt(w0 * w0 + f.h * f.h);
			t[i] = v - 0.45f * sg * (std::sqrt(G2) - f.h);
		}
		f.a.swap(t);
	}
}

// 薄片、细刺去掉：比 2r 还薄的、比 2r 还细的，在石头上留不住。厚的地方原样，利的棱磨成半径 r
static void no_fins(field& f, float r) {
	const int rounds = (int)std::ceil(r / f.h * 2.5f) + 4;
	redistance(f, rounds);
	for (float& a : f.a) a += r;
	redistance(f, rounds);
	for (float& a : f.a) a -= r;
}

// 冲沟的时候偶尔磨出一个四面封死的小窝，雨点在里头打转，越磨越深，黑黑的像一只眼睛。把朝天的死窝填到只剩 keep 深（米）：冲沟分几回冲，冲一回填一回，窝就长不起来。
// low 以下的不管（泥里的坑、水洼留着），skip 答真的地方也不管（木头上的槽），比 most 还深的不是窝（多半是立面上的凹龛）。回答填了多少柱
static int no_pans(field& f, float keep = 0.006f, float low = 0.20f, bool (*skip)(v3) = nullptr, float most = 0.09f) {
	const int X = f.nx, Z = f.nz; const size_t Y = f.nx, L = (size_t)f.nx * f.ny;
	std::vector<float> top((size_t)X * Z, -1e9f), full((size_t)X * Z, 1e9f);
	#pragma omp parallel for schedule(static)
	for (int k = 0; k < Z; k++) for (int i = 0; i < X; i++) for (int j = f.ny - 2; j >= 0; j--) {
		const float a = f.a[k * L + j * Y + i];
		if (a <= 0) { top[(size_t)k * X + i] = f.o.y + (j + a / std::fmin(a - f.a[k * L + (j + 1) * Y + i], -1e-6f)) * f.h; break; }
	}
	std::priority_queue<std::pair<float, int>, std::vector<std::pair<float, int>>, std::greater<std::pair<float, int>>> edge;      // 从外头往里漫水，漫到哪儿就是哪儿的水面
	for (int k = 0; k < Z; k++) for (int i = 0; i < X; i++) if (!i || !k || i == X - 1 || k == Z - 1) { full[k * X + i] = top[k * X + i]; edge.push({top[k * X + i], k * X + i}); }
	while (!edge.empty()) {
		const auto [y, c] = edge.top(); edge.pop();
		for (int b = -1; b <= 1; b++) for (int a = -1; a <= 1; a++) {
			const int i = c % X + a, k = c / X + b, n = k * X + i;
			if (i < 0 || k < 0 || i >= X || k >= Z || full[n] < 1e8f) continue;
			full[n] = std::fmax(top[n], y); edge.push({full[n], n});
		}
	}
	int done = 0;
	for (int k = 0; k < Z; k++) for (int i = 0; i < X; i++) {
		const float t = top[(size_t)k * X + i], to = full[(size_t)k * X + i] - keep;
		if (t < low || to - t < 0.004f || to - t > most || (skip && skip(f.o + V((float)i, 0, (float)k) * f.h + V(0, t - f.o.y, 0)))) continue;
		done++;
		for (int j = std::max(0, (int)((t - f.o.y) / f.h) - 3); j <= std::min(f.ny - 1, (int)((to - f.o.y) / f.h) + 4); j++) { float& a = f.a[k * L + j * Y + i]; a = std::fmin(a, f.o.y + j * f.h - to); }
	}
	return done;
}

// 冲断了悬在空中的渣子去掉：连成一块的留下，太小的扔掉（不到最大那块的几成、不到几格）。散着的一摊把 share 写 0，滚远的小石头才留得住。
// 靠在路边、没跟大件挨着的石板也是这样：比整段路小得多，照几成算就连它一起扔了（石板路那片大薄石丢过半截），写 keep_big(G, 0, 0)。least 写 0 就按大小算，不到一拳头的才算渣子
static void keep_big(field& f, float share = 0.03f, size_t least = 4000) {
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny, N = f.a.size();
	if (!least) least = (size_t)(0.0006f / (f.h * f.h * f.h));
	std::vector<uint8_t> seen(N, 0);
	std::vector<std::vector<uint32_t>> all;
	std::vector<uint32_t> gone;
	size_t most = 0;
	for (size_t s = 0; s < N; s++) {
		if (seen[s] || f.a[s] >= 0) continue;
		std::vector<uint32_t> part{(uint32_t)s}; seen[s] = 1;
		for (size_t q = 0; q < part.size(); q++) {
			size_t i = part[q];
			int x = i % Y, y = (i / Y) % f.ny, z = i / Z;
			auto go = [&](bool ok, size_t j) { if (ok && !seen[j] && f.a[j] < 0) { seen[j] = 1; part.push_back((uint32_t)j); } };
			go(x > 0, i - 1); go(x < f.nx - 1, i + 1); go(y > 0, i - Y); go(y < f.ny - 1, i + Y); go(z > 0, i - Z); go(z < f.nz - 1, i + Z);
		}
		most = std::max(most, part.size());
		if (part.size() < most * share || part.size() < least) gone.insert(gone.end(), part.begin(), part.end());
		else all.push_back(std::move(part));
	}
	for (auto& part : all) if (part.size() < most * share) gone.insert(gone.end(), part.begin(), part.end());
	if (std::getenv("KEEP_REPORT")) for (auto& part : all) if (part.size() < most) {                     // 没跟大的连着、又够不上渣子的，报一声在哪、多大、留没留
		double x = 0, y = 0, z = 0; for (uint32_t i : part) { x += i % Y; y += (i / Y) % f.ny; z += i / Z; } const double n = part.size();
		std::fprintf(stderr, "    单独一块：(%.2f, %.2f, %.2f)　%.1f 升　是最大那块的 %.2f%%%s\n", f.o.x + x / n * f.h, f.o.y + y / n * f.h, f.o.z + z / n * f.h, n * f.h * f.h * f.h * 1000.0, 100.0 * n / most, n < most * share ? "　扔了" : "");
	}
	const float out = 4 * f.h;
	for (uint32_t i : gone) f.a[i] = out;
	// 扔掉的渣子四周还留着一圈“离表面很近”的数，细处的纹一加上去又冒出一团黑点。一起抹掉，挨着留下的石头的不动
	auto near = [&](uint32_t i, int r, auto fn) {
		int x = i % Y, y = (i / Y) % f.ny, z = i / Z;
		for (int c = std::max(0, z - r); c <= std::min(f.nz - 1, z + r); c++) for (int b = std::max(0, y - r); b <= std::min(f.ny - 1, y + r); b++) for (int a = std::max(0, x - r); a <= std::min(f.nx - 1, x + r); a++) fn((size_t)c * Z + b * Y + a);
	};
	for (uint32_t i : gone) near(i, 3, [&](size_t j) {
		if (f.a[j] < 0 || f.a[j] >= out) return;
		bool kept = false;
		near((uint32_t)j, 1, [&](size_t k) { kept |= f.a[k] < 0; });
		if (!kept) f.a[j] = out;
	});
}

// 一块石头从大形到成品的一整套，几块石头都这么走，看着才是同一座山上的：
// 去薄刺，敲老磕碰，磨钝，指定的地方让雨冲出沟，加薄层和碎面，再细细淋一遍，最后敲几处新的（记进 SCAR）。
//   base(p)    大形
//   lie(p)     岩层里的高低
//   torn(p)    新断面：1 就在断面上，不磨、不冲；没有就给 [](v3) { return 0.0f; }
//   gutter(p)  哪儿让雨冲出一道道沟（0 到 1）。一块石头给一两处就够，别处的层和平面要留着，到处都冲就化成蜡了
struct wear {
	float cell = 0.006f, fine = 0.0045f;                     // 前半截、后半截的格子（米）
	float fin = 0.013f;                                      // 比两倍这个数还薄的去掉；棱也磨成这么大的圆角
	int old = 420; float old_lo = 0.018f, old_hi = 0.085f;   // 老磕碰：几口、多大
	int soft = 4;                                            // 磨几遍
	float gut = 0.00022f, gut_wide = 0.022f;                 // 冲沟多狠、多宽
	float leaf = 0.0038f, leaf_thick = 0.034f;               // 薄层出来进去多少、多厚一层
	float crumb = 0.0040f;                                   // 碎面起伏多少
	float drizzle = 0.00008f;                                // 最后那遍细雨多狠
	int chips = 360; float chip_lo = 0.010f, chip_hi = 0.050f, chip_any = 0.25f;     // 新磕碰：几口、多大；断面以外的地方几成
	float foot = 0.10f;                                      // 离地多高以下不磨（米）
	float share = 0.03f; size_t least = 4000;                // 不连着的渣子多小就扔（见 keep_big）
	int seed = 1;
};
template <class L, class N, class U> static void weather(float (*base)(v3), L lie, N torn, U gutter, const wear& w) {
	auto old = [&](v3 p, v3 n) { return (n.y > -0.3f ? 1.0f : 0.0f) * step01(w.foot, w.foot + 0.20f, p.y) * (1.0f - torn(p)); };
	auto keep = [&](v3 p) { return 1.0f - 0.85f * torn(p); };
	fill(G, BOX.lo, BOX.hi, w.cell, base, 7.0f);
	no_fins(G, w.fin);
	knock(G, w.old, w.old_lo, w.old_hi, w.seed * 10 + 5, [&](v3 p, v3 n) { return step01(w.foot - 0.08f, w.foot + 0.02f, p.y) * (n.y > -0.5f ? 1.0f : 0.3f) * (1.0f - torn(p)) * (1.0f - 0.94f * gutter(p)); });      // 冲沟的坡上不敲：老口子早让雨冲没了，留着像拿勺子挖的
	soften(G, w.soft, 0.50f, keep);
	erode(G, 60000, 260, w.gut, w.gut_wide, 0.30f, 0.55f, w.seed * 10 + 1, [&](v3 p, v3 n) { return old(p, n) * gutter(p); });
	redistance(G, 6);
	field big = G;
	fill(G, BOX.lo, BOX.hi, w.fine, [&](v3 p) {
		float d = big.at(p);
		if (std::fabs(d) > 0.05f) return d;
		return d - w.leaf * strata(lie(p) + 0.01f, p, w.leaf_thick, 27, 0.30f) + w.crumb * facets(p * V(1.2f, 1.0f, 1.2f), 0.075f, 97) * step01(-0.15f, 0.25f, gn(p * 2.3f, 98)) + 0.0012f * gn(p * 42.0f, 83) + 0.0008f * gn(p * 95.0f, 84);
	});
	erode(G, 220000, 200, w.drizzle, 0.0110f, 0.14f, 0.45f, w.seed * 10 + 3, [&](v3 p, v3 n) { return old(p, n) * mix(0.35f, 1.0f, gutter(p)); });
	soften(G, 1, 0.40f, keep);
	knock(G, w.chips, w.chip_lo, w.chip_hi, w.seed * 10 + 6, [&](v3 p, v3 n) { return step01(w.foot - 0.07f, w.foot, p.y) * std::fmax(w.chip_any, torn(p)) * step01(-0.05f, 0.25f, gn(p * 2.4f, 88) + 0.25f * torn(p)); }, true);
	keep_big(G, w.share, w.least);
	redistance(G, 5);
}

// 淋一场雨要好几秒，淋完存起来：大形没改就不用再淋
extern "C" int keep(const char* path) {
	FILE* f = std::fopen(path, "wb"); if (!f) return 0;
	std::fwrite(&G.o, sizeof(v3), 1, f); std::fwrite(&G.h, sizeof(float), 1, f); std::fwrite(&G.nx, sizeof(int), 3, f);
	size_t n = std::fwrite(G.a.data(), sizeof(float), G.a.size(), f);
	size_t m = SCAR.a.size() == G.a.size() ? G.a.size() : 0;
	if (m) m = std::fwrite(SCAR.a.data(), 1, m, f) - m;                    // 有新茬就跟在后头
	std::fclose(f); return n == G.a.size() && m == 0;
}
extern "C" int recall(const char* path) {
	FILE* f = std::fopen(path, "rb"); if (!f) return 0;
	size_t ok = std::fread(&G.o, sizeof(v3), 1, f) + std::fread(&G.h, sizeof(float), 1, f) + std::fread(&G.nx, sizeof(int), 3, f);
	G.a.resize((size_t)G.nx * G.ny * G.nz);
	size_t n = std::fread(G.a.data(), sizeof(float), G.a.size(), f);
	if (n == G.a.size()) { SCAR.like(G); if (std::fread(SCAR.a.data(), 1, n, f) != n) SCAR = mask(); }
	std::fclose(f); return ok == 5 && n == G.a.size();
}
