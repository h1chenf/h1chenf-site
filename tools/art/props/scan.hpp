// 真石头的细处：从扫描（scans.py 换好的 .scan）里读高低、深浅、糙度，按三个方向贴到自己做的大形上。
// 只取比 keep 米小的起伏，大的轮廓全归自己的形状函数。
#pragma once
#include "core.hpp"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <type_traits>

struct scan {
	int n = 0; float size = 1, amp = 0, lum = 0.3f, rgh = 0.7f;                 // 铺几米、最深到最高几米、平均多亮、平均多糙
	std::vector<std::vector<float>> h; std::vector<std::vector<uint8_t>> l, r;    // 一层比一层小一半
	template <class T> static std::vector<std::vector<T>> pyramid(std::vector<T> a, int n) {
		std::vector<std::vector<T>> o; o.push_back(std::move(a));
		while (n > 4) {
			const std::vector<T>& q = o.back(); int m = n / 2; std::vector<T> b((size_t)m * m);
			#pragma omp parallel for
			for (int y = 0; y < m; y++) for (int x = 0; x < m; x++) { size_t i = (size_t)(2 * y) * n + 2 * x; float s = (float)q[i] + q[i + 1] + q[i + n] + q[i + n + 1]; b[(size_t)y * m + x] = (T)(s * 0.25f + (std::is_same<T, uint8_t>::value ? 0.5f : 0.0f)); }
			o.push_back(std::move(b)); n = m;
		}
		return o;
	}
	bool load(const char* name) {
		const char* d = std::getenv("TAPER_SCANS"); std::string home = d && d[0] ? d : std::string(std::getenv("HOME")) + "/.cache/taper-tools/scans";
		FILE* f = std::fopen((home + "/" + name + ".scan").c_str(), "rb");
		if (!f) { std::fprintf(stderr, "没有扫描 %s，先跑 scans.py %s\n", name, name); std::abort(); }
		char m[4]; float q[6]; size_t ok = std::fread(m, 1, 4, f) + std::fread(&n, 4, 1, f) + std::fread(q, 4, 6, f);
		size = q[0]; amp = q[1]; lum = q[2]; rgh = q[3];
		const size_t N = (size_t)n * n;
		std::vector<uint16_t> a(N); std::vector<uint8_t> b(N), c(N); std::vector<float> e(N);
		ok += std::fread(a.data(), 2, N, f) + std::fread(b.data(), 1, N, f) + std::fread(c.data(), 1, N, f); std::fclose(f);
		if (ok != 11 + 3 * N) { std::fprintf(stderr, "扫描 %s 不全\n", name); std::abort(); }
		#pragma omp parallel for
		for (size_t i = 0; i < N; i++) e[i] = (a[i] / 65535.0f - q[4]) * amp;
		h = pyramid(std::move(e), n); l = pyramid(std::move(b), n); r = pyramid(std::move(c), n);
		return true;
	}
	// 去掉比 keep 米大的起伏（一层里横竖各揉几遍，再从最细那层减掉）；亮暗也压平大块的，留 stain 成
	void flatten(float keep, float stain) {
		int k = 0; while (k + 1 < (int)h.size() && (n >> (k + 1)) * keep / size > 10.0f) k++;
		const int m = n >> k; const int R = std::max(1, (int)(keep / size * m * 0.5f));
		auto blur = [&](std::vector<float> a) {
			std::vector<float> t(a.size());
			for (int pass = 0; pass < 3; pass++) for (int dir = 0; dir < 2; dir++) {
				#pragma omp parallel for
				for (int y = 0; y < m; y++) for (int x = 0; x < m; x++) { float s = 0; for (int i = -R; i <= R; i++) s += dir ? a[(size_t)((y + i + m * 4) % m) * m + x] : a[(size_t)y * m + (x + i + m * 4) % m]; t[(size_t)y * m + x] = s / (2 * R + 1); }
				a.swap(t);
			}
			return a;
		};
		std::vector<float> low = blur(h[k]), lo(l[k].size()); for (size_t i = 0; i < lo.size(); i++) lo[i] = sqr(l[k][i] / 255.0f);
		lo = blur(lo);
		auto read = [&](const std::vector<float>& a, float x, float y) { x = x * m / n - 0.5f + m; y = y * m / n - 0.5f + m; int i = (int)x, j = (int)y; float u = x - i, v = y - j; auto g = [&](int X, int Y) { return a[(size_t)(Y % m) * m + X % m]; }; return mix(mix(g(i, j), g(i + 1, j), u), mix(g(i, j + 1), g(i + 1, j + 1), u), v); };
		std::vector<float> e(h[0].size()); std::vector<uint8_t> b(e.size());
		#pragma omp parallel for
		for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) {
			size_t i = (size_t)y * n + x;
			e[i] = h[0][i] - read(low, x + 0.5f, y + 0.5f);
			float L = sqr(l[0][i] / 255.0f), M = read(lo, x + 0.5f, y + 0.5f);
			b[i] = (uint8_t)clampf(std::sqrt(L * std::pow(lum / std::fmax(M, 0.01f), 1.0f - stain) * 0.30f / lum) * 255 + 0.5f, 0, 255);      // 平均折成 0.30，亮的不顶头
		}
		h = pyramid(std::move(e), n); l = pyramid(std::move(b), n);
	}
	template <class T> float read(const std::vector<std::vector<T>>& a, float u, float v, float lod) const {      // u、v 是米；lod 按最细那层的像素算
		lod = clampf(lod, 0.0f, (float)a.size() - 1.001f);
		int k = (int)lod; float t = lod - k, o[2] = {0, 0};
		for (int q = 0; q < (t > 0.01f ? 2 : 1); q++) {
			const int m = n >> (k + q); const std::vector<T>& g = a[k + q];
			float x = u / size, y = v / size; x = (x - std::floor(x)) * m - 0.5f + m; y = (1.0f - (y - std::floor(y))) * m - 0.5f + m;             // 图是从上往下数的
			int i = (int)x, j = (int)y; float fx = x - i, fy = y - j;
			auto c = [&](int X, int Y) { return (float)g[(size_t)(Y % m) * m + X % m]; };
			o[q] = mix(mix(c(i, j), c(i + 1, j), fx), mix(c(i, j + 1), c(i + 1, j + 1), fx), fy);
		}
		return t > 0.01f ? mix(o[0], o[1], t) : o[0];
	}
};

// 一种扫描怎么贴：哪一张、比 keep 米大的起伏不要、放大几倍、转几度、从哪儿开始取、凹凸加几成
#ifndef SIDE_U
#define SIDE_U 1.0f                                           // 朝右转了六七十度的立面，镜头里横着压扁两三倍，花纹看着像竖着的毛。写成 0.4，石纹先顺着深处拉长两倍半，看过去就是圆的（镜头不转，只有正面看得见）
#endif
struct coat {
	scan s; float zoom, c, sn, ox, oy, gain;
	coat(const char* name, float keep, float zoom_ = 1, float turn = 0, float ox_ = 0, float oy_ = 0, float gain_ = 1, float stain = 0.5f)
		: zoom(zoom_), c(std::cos(turn * 0.01745329f)), sn(std::sin(turn * 0.01745329f)), ox(ox_), oy(oy_), gain(gain_) { s.load(name); s.flatten(keep / zoom_, stain); }
	// 从前头看是 x、y，从右边看是 -z、y，从上头看是 x、-z
	template <class F> float three(v3 p, v3 n, F f) const {
		v3 a = V(std::fabs(n.x), std::fabs(n.y) * 0.85f, std::fabs(n.z)); p.z *= SIDE_U;
		float m = std::fmax(a.x, std::fmax(a.y, a.z)), wx = std::pow(a.x / m, 7.0f), wy = std::pow(a.y / m, 7.0f), wz = std::pow(a.z / m, 7.0f), t = wx + wy + wz, o = 0;
		auto at = [&](float u, float v, float dx, float dy) { u /= zoom; v /= zoom; return f(c * u - sn * v + ox + dx, sn * u + c * v + oy + dy); };
		if (wz > 0.02f * t) o += wz * at(p.x, p.y, 0, 0);
		if (wx > 0.02f * t) o += wx * at(n.x > 0 ? -p.z : p.z, p.y, 0.37f * s.size, 0.11f * s.size);
		if (wy > 0.02f * t) o += wy * at(p.x, -p.z, 0.61f * s.size, 0.43f * s.size);
		return o / t;
	}
	float texel() const { return s.size * zoom / s.n; }
	float lod(float width) const { return std::log2(std::fmax(width / texel(), 1.0f)); }                      // width 米宽算一个像素
	float high(v3 p, v3 n, float lod_ = 0) const { return gain * zoom * three(p, n, [&](float u, float v) { return s.read(s.h, u, v, lod_); }); }
	float tone(v3 p, v3 n, float lod_ = 0) const { return three(p, n, [&](float u, float v) { return sqr(s.read(s.l, u, v, lod_) / 255.0f); }) / 0.30f; }        // 1 = 平均那么亮
	float rough(v3 p, v3 n, float lod_ = 0) const { return three(p, n, [&](float u, float v) { return s.read(s.r, u, v, lod_) / 255.0f; }) - s.rgh; }              // 比平均糙多少
};

// 土：立着的面贴一张，平着的面贴另一张，用起来跟 coat 一样
struct earth {
	coat wall, flat; float from, to;                                      // 朝上几成开始换、换完
	static float w(v3 n, float a, float b) { return step01(a, b, n.y); }
	template <class F, class H> static float both(float k, F a, H b) { return k < 0.01f ? a() : (k > 0.99f ? b() : mix(a(), b(), k)); }
	float lod(float width) const { return wall.lod(width); }
	float shift() const { return std::log2(wall.texel() / flat.texel()); }
	float high(v3 p, v3 n, float l = 0) const { return both(w(n, from, to), [&] { return wall.high(p, n, l); }, [&] { return flat.high(p, n, std::fmax(l + shift(), 0.0f)); }); }
	float tone(v3 p, v3 n, float l = 0) const { return both(w(n, from, to), [&] { return wall.tone(p, n, l); }, [&] { return flat.tone(p, n, l); }); }
	float rough(v3 p, v3 n, float l = 0) const { return both(w(n, from, to), [&] { return wall.rough(p, n, l); }, [&] { return flat.rough(p, n, l); }); }
};
