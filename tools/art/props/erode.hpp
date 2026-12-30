// 真的淋一场雨：把形状放进格子，雨点落上去顺着面往下淌，淌过的地方磨掉一点；淌的人多的沟越磨越深，
// 于是沟自己长出来，脊自己变尖，不用一道一道摆。磨得最狠的是刚落下来的那一段（刚落的雨最能溶石头），越往下越弱。
// 用它的 .cpp 先写 base(p)（没淋过雨的大形），再 #include 这份，body(p) 就是淋完的。
#pragma once
#include "core.hpp"
#include <cstdio>
#include <cstdlib>
#include <omp.h>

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
	inline v3 up(v3 p, float e) const { return norm(V(at(p + V(e, 0, 0)) - at(p - V(e, 0, 0)), at(p + V(0, e, 0)) - at(p - V(0, e, 0)), at(p + V(0, 0, e)) - at(p - V(0, 0, e)))); }
	void size(v3 lo, v3 hi, float cell) {
		h = cell; o = lo; nx = (int)std::ceil((hi.x - lo.x) / h) + 1; ny = (int)std::ceil((hi.y - lo.y) / h) + 1; nz = (int)std::ceil((hi.z - lo.z) / h) + 1;
		a.assign((size_t)nx * ny * nz, 0.0f);
	}
};
static field G;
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

// 冲断了悬在空中的渣子去掉：连成一块的留下，太小的（不到最大那块的百分之三）扔掉
static void keep_big(field& f) {
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny, N = f.a.size();
	std::vector<uint8_t> seen(N, 0);
	std::vector<std::vector<uint32_t>> all;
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
		if (part.size() < most * 0.03 || part.size() < 4000) for (uint32_t i : part) f.a[i] = 4 * f.h;
		else all.push_back(std::move(part));
	}
	for (auto& part : all) if (part.size() < most * 0.03) for (uint32_t i : part) f.a[i] = 4 * f.h;
}

// 淋一场雨要好几秒，淋完存起来：大形没改就不用再淋
extern "C" int keep(const char* path) {
	FILE* f = std::fopen(path, "wb"); if (!f) return 0;
	std::fwrite(&G.o, sizeof(v3), 1, f); std::fwrite(&G.h, sizeof(float), 1, f); std::fwrite(&G.nx, sizeof(int), 3, f);
	size_t n = std::fwrite(G.a.data(), sizeof(float), G.a.size(), f); std::fclose(f); return n == G.a.size();
}
extern "C" int recall(const char* path) {
	FILE* f = std::fopen(path, "rb"); if (!f) return 0;
	size_t ok = std::fread(&G.o, sizeof(v3), 1, f) + std::fread(&G.h, sizeof(float), 1, f) + std::fread(&G.nx, sizeof(int), 3, f);
	G.a.resize((size_t)G.nx * G.ny * G.nz);
	size_t n = std::fread(G.a.data(), sizeof(float), G.a.size(), f); std::fclose(f); return ok == 5 && n == G.a.size();
}
