// 真崖的起伏：从扫描的整面真崖（relief.py 拍平好的 .relief，几十米长）上取一段，贴到自己设计的大形上。大形、轮廓、哪儿断开还是自己的函数，
// 三米以下的层理、裂缝、崩口、雨水冲的印子照真崖来。每件取不同的一段，所以没有重样的。
// 用法跟 coat 一样：static const crag& MAIN() { static const crag c("coastal_cliff_02", …); return c; }，prepare() 里叫 hew(…)（不叫 quarry）。
#pragma once
#include <type_traits>
#include "cliff.hpp"
#include "scan.hpp"

struct relief {
	int w = 0, h = 0; float px = 0.006f, lum = 0.1f, rgh = 0.8f;
	struct level { int w, h; std::vector<float> H; std::vector<uint8_t> L, R; };
	std::vector<level> a;
	static float srgb(uint8_t v) { return sqr(v / 255.0f); }
	// 只留要用的那一块：x0…x1、y0…y1 是真崖上的米数，从左下角量
	void load(const char* name, float x0, float y0, float x1, float y1, float stain) {
		const char* d = std::getenv("TAPER_SCANS"); std::string home = d && d[0] ? d : std::string(std::getenv("HOME")) + "/.cache/taper-tools/scans";
		FILE* f = std::fopen((home + "/" + name + ".relief").c_str(), "rb");
		if (!f) { std::fprintf(stderr, "没有拍平的崖 %s，先跑 relief.py %s\n", name, name); std::abort(); }
		char m[4]; int W, H_; float q[8]; size_t ok = std::fread(m, 1, 4, f) + std::fread(&W, 4, 1, f) + std::fread(&H_, 4, 1, f) + std::fread(q, 4, 8, f);
		px = q[0]; lum = q[3]; rgh = q[4];
		const size_t N = (size_t)W * H_; std::vector<uint16_t> A(N); std::vector<uint8_t> B(N), C(N);
		ok += std::fread(A.data(), 2, N, f) + std::fread(B.data(), 1, N, f) + std::fread(C.data(), 1, N, f); std::fclose(f);
		if (ok != 14 + 3 * N) { std::fprintf(stderr, "拍平的崖 %s 不全\n", name); std::abort(); }
		int i0 = clampi((int)(x0 / px), 0, W - 64), i1 = clampi((int)(x1 / px), i0 + 64, W), j0 = clampi(H_ - (int)(y1 / px), 0, H_ - 64), j1 = clampi(H_ - (int)(y0 / px), j0 + 64, H_);
		level o; o.w = w = i1 - i0; o.h = h = j1 - j0; o.H.resize((size_t)w * h); o.L.resize(o.H.size()); o.R.resize(o.H.size());
		#pragma omp parallel for
		for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { size_t s = (size_t)(j + j0) * W + i + i0, t = (size_t)j * w + i; o.H[t] = q[1] + (q[2] - q[1]) * A[s] / 65535.0f; o.R[t] = C[s]; }
		// 深浅：两米以上的大块压平，留 stain 成，不然一整片莫名其妙地深
		const int k = std::max(1, (int)(0.06f / px)), mw = w / k + 1, mh = h / k + 1, R = std::max(1, (int)(0.7f / (k * px)));
		std::vector<float> lo((size_t)mw * mh, 0.0f), n(lo.size(), 0.0f);
		for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { size_t t = (size_t)(j / k) * mw + i / k; lo[t] += srgb(B[(size_t)(j + j0) * W + i + i0]); n[t] += 1; }
		for (size_t i = 0; i < lo.size(); i++) lo[i] /= std::fmax(n[i], 1.0f);
		for (int pass = 0; pass < 3; pass++) for (int dir = 0; dir < 2; dir++) {
			std::vector<float> t(lo.size());
			for (int j = 0; j < mh; j++) for (int i = 0; i < mw; i++) { float s = 0; for (int e = -R; e <= R; e++) s += dir ? lo[(size_t)clampi(j + e, 0, mh - 1) * mw + i] : lo[(size_t)j * mw + clampi(i + e, 0, mw - 1)]; t[(size_t)j * mw + i] = s / (2 * R + 1); }
			lo.swap(t);
		}
		double all = 0; for (float v : lo) all += v; const float mean = (float)(all / lo.size()); lum = mean;
		#pragma omp parallel for
		for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
			float x = clampf((i + 0.5f) / k - 0.5f, 0, mw - 1.001f), y = clampf((j + 0.5f) / k - 0.5f, 0, mh - 1.001f); int I = (int)x, J = (int)y; size_t t = (size_t)J * mw + I;
			float M = mix(mix(lo[t], lo[t + (I + 1 < mw)], x - I), mix(lo[t + (J + 1 < mh ? mw : 0)], lo[t + (J + 1 < mh ? mw : 0) + (I + 1 < mw)], x - I), y - J), L = srgb(B[(size_t)(j + j0) * W + i + i0]);
			o.L[(size_t)j * w + i] = (uint8_t)clampf(std::sqrt(L * std::pow(mean / std::fmax(M, 0.004f), 1.0f - stain) * 0.30f / mean) * 255 + 0.5f, 0, 255);          // 平均折成 0.30
		}
		a.push_back(std::move(o));
		while (a.back().w > 8 && a.back().h > 8) {
			const level& p = a.back(); level z; z.w = p.w / 2; z.h = p.h / 2; z.H.resize((size_t)z.w * z.h); z.L.resize(z.H.size()); z.R.resize(z.H.size());
			#pragma omp parallel for
			for (int j = 0; j < z.h; j++) for (int i = 0; i < z.w; i++) { size_t s = (size_t)(2 * j) * p.w + 2 * i, t = (size_t)j * z.w + i; z.H[t] = 0.25f * (p.H[s] + p.H[s + 1] + p.H[s + p.w] + p.H[s + p.w + 1]); z.L[t] = (uint8_t)((p.L[s] + p.L[s + 1] + p.L[s + p.w] + p.L[s + p.w + 1] + 2) / 4); z.R[t] = (uint8_t)((p.R[s] + p.R[s + 1] + p.R[s + p.w] + p.R[s + p.w + 1] + 2) / 4); }
			a.push_back(std::move(z));
		}
	}
	static void bend(float f, float* w) { const float g = 1 - f; w[0] = g * g * g / 6; w[1] = (4 - 6 * f * f + 3 * f * f * f) / 6; w[2] = (4 - 6 * g * g + 3 * g * g * g) / 6; w[3] = f * f * f / 6; }
	// u 往右、v 往上，从这一块的左下角量（米）。出了边就照镜子折回来
	template <class T> float read(const std::vector<T> level::*what, float u, float v, float lod) const {
		lod = clampf(lod, 0.0f, (float)a.size() - 1.001f); int k = (int)lod; float t = lod - k, o[2] = {0, 0};
		auto fold = [](float x, float n) { float y = std::fabs(std::fmod(x, 2 * n)); return y > n ? 2 * n - y : y; };
		for (int q = 0; q < (t > 0.01f ? 2 : 1); q++) {
			const level& g = a[k + q]; const float s = 1.0f / (px * (float)(1 << (k + q)));
			float x = clampf(fold(u * s, (float)g.w) - 0.5f, 0.0f, g.w - 1.001f), y = clampf(fold(h * px * s - v * s, (float)g.h) - 0.5f, 0.0f, g.h - 1.001f);
			int i = (int)x, j = (int)y; float fx = x - i, fy = y - j; const T* p = &(g.*what)[(size_t)j * g.w + i];
			if constexpr (std::is_same<T, float>::value) {           // 高低用圆滑的插法（三次样条）：直线插出来的折痕会在斜光底下织出一片布纹
				float wx[4], wy[4]; bend(fx, wx); bend(fy, wy); o[q] = 0;
				for (int b = 0; b < 4; b++) { const T* r = &(g.*what)[(size_t)clampi(j + b - 1, 0, g.h - 1) * g.w]; float e = 0; for (int c = 0; c < 4; c++) e += wx[c] * r[clampi(i + c - 1, 0, g.w - 1)]; o[q] += wy[b] * e; }
			} else o[q] = mix(mix((float)p[0], (float)p[1], fx), mix((float)p[g.w], (float)p[g.w + 1], fx), fy);
		}
		return t > 0.01f ? mix(o[0], o[1], t) : o[0];
	}
};

// 贴法。front 是这件的 (0, mid) 对着真崖上哪一点，side 是朝右、朝左的立面，top 是朝天的面（米，从真崖左下角量）。turn 往正里转，层理往右低
struct crag {
	relief s, t; v3 at[3]; float mid, c, sn, zoom, gain, cap, x0, x1 = 0, flat = 1; bool two = false;
	crag(const char* name, float mid_, v3 front, v3 side, v3 top, float half, float turn = 7.0f, float zoom_ = 1, float gain_ = 1, float cap_ = 0.32f, float stain = 0.5f, const char* ground = nullptr, float flat_ = 1.0f)
		: mid(mid_), c(std::cos(turn * 0.01745329f)), sn(std::sin(turn * 0.01745329f)), zoom(zoom_), gain(gain_), cap(cap_), flat(flat_), two(ground) {
		at[0] = side; at[1] = top; at[2] = front;
		if (two) { x1 = std::max(top.x - half, 0.0f); t.load(ground, x1, std::max(top.y - half, 0.0f), top.x + half, top.y + half, stain); at[1].y -= std::max(top.y - half, 0.0f); }      // 朝天的面另取一张从正上头拍平的滩（relief.py --from top），高低再乘 flat
		const float a = two ? std::min(front.x, side.x) : std::min({front.x, side.x, top.x}), b = two ? std::max(front.x, side.x) : std::max({front.x, side.x, top.x});
		x0 = std::max(a - half, 0.0f); s.load(name, x0, 0, b + half, 99, stain);
	}
	const relief& of(int k) const { return k == 1 && two ? t : s; }
	v3 spot(int k, v3 p, float sign) const {                    // 第 k 个方向上，这一点落在图上哪儿
		p.z *= SIDE_U; float u = k == 0 ? (sign > 0 ? -p.z : p.z) : p.x, v = k == 1 ? -p.z : p.y - mid; u /= zoom; v /= zoom;
		return V(c * u - sn * v + at[k].x - (k == 1 && two ? x1 : x0), sn * u + c * v + at[k].y, 0);
	}
	float lod(float width) const { return std::log2(std::fmax(width / (s.px * zoom), 1.0f)); }
	// 三个方向各往外推多少米：正面的起伏只往前后推，侧面的只往左右推，两面碰上的棱还是一道利棱。n 只看正负
	v3 push(v3 p, v3 n, float l) const {
		const float a[3] = {n.x, n.y, n.z}; float o[3];
		for (int k = 0; k < 3; k++) {
			const float w = step01(0.22f, 0.55f, std::fabs(a[k])) * (a[k] < 0 ? -1.0f : 1.0f); if (std::fabs(w) < 0.0015f) { o[k] = 0; continue; }      // 稍微歪一点的立面不许吃朝天那张的起伏，不然竖着拉出一道一道的丝
			v3 q = spot(k, p, a[k]); float e = gain * zoom * of(k).read(&relief::level::H, q.x, q.y, l) * (k == 1 ? flat : 1.0f); o[k] = w * cap * std::tanh(e / cap);
		}
		return V(o[0], o[1], o[2]);
	}
	template <class F> float mixed(v3 n, F f) const {
		const float a[3] = {n.x, n.y, n.z}; float o = 0, t = 0;
		for (int k = 0; k < 3; k++) { const float w = std::pow(std::fabs(a[k]), 6.0f); if (w > 0.01f) { o += w * f(k, a[k]); t += w; } }
		return o / std::fmax(t, 1e-6f);
	}
	float tone(v3 p, v3 n, float l = 0) const { return mixed(n, [&](int k, float sign) { v3 q = spot(k, p, sign); return sqr(of(k).read(&relief::level::L, q.x, q.y, l) / 255.0f); }) / 0.30f; }
	float rough(v3 p, v3 n, float l = 0) const { return mixed(n, [&](int k, float sign) { v3 q = spot(k, p, sign); return of(k).read(&relief::level::R, q.x, q.y, l) / 255.0f - of(k).rgh; }); }
};

static const crag& MAIN();
#define CRAG
#include "dress.hpp"
#ifndef LULL
#define LULL(p) V(1, 1, 1)                                    // 哪儿不许推：路压着的台面要平，两头要跟旁边接上（三个方向各几成）
#endif
// 自己设计的大形，没贴真崖以前的，存成格子
static field MID, WAY;                                       // WAY 是 MID 揉过的一份：只拿来问这一点朝哪边
// 往哪边推得一点一点地变：直接在 MID 上量，相邻两格能差出十来度，推出来是一格一格的布纹
static void aimed(float wide) {
	const int S = 2, R = std::max(1, (int)(wide / (S * MID.h) + 0.5f));
	WAY.o = MID.o + V(0.5f, 0.5f, 0.5f) * MID.h; WAY.h = MID.h * S; WAY.nx = MID.nx / S; WAY.ny = MID.ny / S; WAY.nz = MID.nz / S; WAY.a.assign((size_t)WAY.nx * WAY.ny * WAY.nz, 0.0f);
	#pragma omp parallel for
	for (int k = 0; k < WAY.nz; k++) for (int j = 0; j < WAY.ny; j++) for (int i = 0; i < WAY.nx; i++) {
		float s = 0; for (int c = 0; c < 8; c++) s += MID.raw(i * S + (c & 1), j * S + (c >> 1 & 1), k * S + (c >> 2)); WAY.a[((size_t)k * WAY.ny + j) * WAY.nx + i] = clampf(s / 8, -0.5f, 0.5f);
	}
	const int n[3] = {WAY.nx, WAY.ny, WAY.nz}; const size_t d[3] = {1, (size_t)WAY.nx, (size_t)WAY.nx * WAY.ny};
	for (int pass = 0; pass < 3; pass++) for (int e = 0; e < 3; e++) {
		const int A = (e + 1) % 3, B = (e + 2) % 3;
		#pragma omp parallel
		{
			std::vector<float> t(n[e]);
			#pragma omp for collapse(2)
			for (int b = 0; b < n[B]; b++) for (int c = 0; c < n[A]; c++) {
				float* q = &WAY.a[b * d[B] + c * d[A]]; float s = 0;
				for (int i = 0; i < n[e]; i++) t[i] = q[i * d[e]];
				for (int i = -R; i <= R; i++) s += t[clampi(i, 0, n[e] - 1)];
				for (int i = 0; i < n[e]; i++) { q[i * d[e]] = s / (2 * R + 1); s += t[std::min(i + R + 1, n[e] - 1)] - t[std::max(i - R, 0)]; }
			}
		}
	}
}
#ifndef STEER
#define STEER(p, n)                                           // 哪儿的朝向要自己改：十来厘米的错层底下，朝向量出来是歪的，起伏推得深浅不一样，鼓出一片两头尖的，像眼睛
#endif
static inline v3 shove(v3 p, float l) {
	v3 n = WAY.up(p, WAY.h); STEER(p, n); const v3 q = turned(p, n), h = MAIN().push(q, n, l);
	if (q.x == p.x && q.y == p.y && q.z == p.z) return h * LULL(p);
	v3 x = V(1, 0, 0), y = V(0, 1, 0), z = V(0, 0, 1); turned(p, x); turned(p, y); turned(p, z);         // 掉下来的石块歪着，推的方向跟着它歪
#ifdef LULL_ALL                                             // 歪着的石块上也照 LULL 压（不写就只管没歪的地方）
	const v3 k = LULL(p); return V(dot(h, x) * k.x, dot(h, y) * k.y, dot(h, z) * k.z);
#else
	return V(dot(h, x), dot(h, y), dot(h, z));
#endif
}
static inline float rock(v3 p, float l) { return MID.at(p - shove(p, l)); }
static inline v3 aim(v3 p) { return MID.up(p - shove(p, 2.0f), 0.045f); }                                                 // 这一点原来在哪个面上：深浅从那个方向取
#define AIM(p) aim(p)

// 照着已经有的粗格子填细格子：离粗表面 band 米以外的直接抄粗的
template <class T> static void recast(field& f, v3 lo, v3 hi, float cell, const field& guide, float band, T fn) {
	f.size(lo, hi, cell); const int M = 4;
	#pragma omp parallel for schedule(dynamic, 1) collapse(2)
	for (int K = 0; K < f.nz; K += M) for (int J = 0; J < f.ny; J += M) for (int I = 0; I < f.nx; I += M) {
		const bool skip = std::fabs(guide.at(f.o + V(I + M * 0.5f, J + M * 0.5f, K + M * 0.5f) * f.h)) > band + M * f.h * 0.87f;
		for (int k = K; k < std::min(K + M, f.nz); k++) for (int j = J; j < std::min(J + M, f.ny); j++) for (int i = I; i < std::min(I + M, f.nx); i++) {
			const v3 p = f.o + V((float)i, (float)j, (float)k) * f.h; const float g = guide.at(p);
			float rim = std::max({3.0f - i, 3.0f - (f.nx - 1 - i), 3.0f - (f.ny - 1 - j), 3.0f - k, 3.0f - (f.nz - 1 - k)}) * f.h, v = skip || std::fabs(g) > band ? g : (float)fn(p);
			if (!(v > -1e6f && v < 1e6f)) { std::fprintf(stderr, "形状函数算坏了\n"); std::abort(); }
			f.a[((size_t)k * f.ny + j) * f.nx + i] = std::max(v, rim);
		}
	}
}
// 从头到尾一道工序，跟 quarry 一样，只是淋雨以前真崖的起伏已经在上头了，水顺着真的坎和缝走
template <class S, class T> static void hew(const box& all, const work& k, S base, T where) {
	const box B = part(all); const bool form = std::getenv("TAPER_FORM");
	const char* cell = std::getenv("TAPER_CELL");           // 看形时格子多大（米），不写就按大小定
	const float c = form ? (cell ? (float)std::atof(cell) : std::fmax(0.034f, std::fmax(B.hi.x - B.lo.x, B.hi.y - B.lo.y) / 170.0f)) : draft() ? k.rough * 1.15f : k.rough;
	const float l0 = MAIN().lod(c), m = form ? c : std::fmax(0.020f, k.fine * 1.7f), out_ = MAIN().cap * 1.1f + 0.05f;
	tell("开工");
	pour(MID, B.lo - V(out_, out_, out_), B.hi + V(out_, out_, out_), m, base, std::fmax(k.slack, (out_ + 0.10f) / (m * 5.2f)));                    // 自己的形状函数算着慢，填到两厘米就够；真崖的起伏再一厘米一厘米地贴
	remeasure(MID, (int)std::ceil((out_ + 0.18f) / (0.45f * m)));                                                       // 填的时候离表面远的一大块填一个数，这里量成连着变的
	aimed(0.045f);
	tell("大形填好");
	LOD_G = form || draft() ? l0 : MAIN().lod(k.fine);
	if (WAKING) return;
	if (form) { pour(G, B.lo, B.hi, c, [&](v3 p) { return rock(p, l0); }, 4.0f); keep_big(G); remeasure(G, 4); return; }
	field near;
	storm(B, c, [&](v3 p) { return rock(p, l0); }, drops(B, k.per), 230, k.bite, k.wide, k.run, 1, [&](v3 p, v3 n) { return where(p, n) * (SIDE_U < 0.99f ? mix(1.0f, 0.25f, step01(0.62f, 0.86f, std::fabs(n.x))) : 1.0f); }, 4.0f, &near);      // 侧面上的雨沟也淡掉，道理见 hide.hpp 的 planky
	tell("大雨淋完");
	#pragma omp parallel for
	for (size_t i = 0; i < near.a.size(); i++) near.a[i] += WORN.a[i];
	if (draft()) { G = std::move(near); darn(G); plug(G, SHUT); trim(G, 0.085f); keep_big(G); remeasure(G, 4); return; }
	remeasure(near, 6);
	recast(G, B.lo, B.hi, k.fine, near, 0.13f, [&](v3 p) {
		float d = rock(p, LOD_G) + WORN.at(p);
		float e = std::fmax(jut(near, p, 0.08f), 0.8f * jut(near, p, 0.18f)), edge = EDGE * step01(0.08f, 0.30f, e + 0.14f * gn(p * 2.3f, 501));
		return d + edge * (0.050f * std::fmax(chips(p * V(1.0f, 1.25f, 1.0f), 0.21f, 503) + 0.10f, 0.0f) + 0.020f * std::fmax(chips(p, 0.080f, 505) + 0.15f, 0.0f));          // 棱上一片一片崩掉
	});
	tell("细格子填完");
	darn(G);
	plug(G, SHUT);
	back_up(G);
	tell("窄缝填浅，薄皮垫实");
	drizzle(G, drops(B, k.per * 7.0f), 260, k.bite * 0.2f, k.fine * 2.7f, 0.65f, 0.012f, 2, [&](v3 p, v3 n) { return where(p, n) * step01(-0.05f, 0.30f, n.y); });      // 小雨只在朝天、往后仰的面上刻细沟；立着的面刻出来像木纹
	trim(G, SLIM);
	keep_big(G);
	remeasure(G, 5);
	tell("小雨淋完");
}
