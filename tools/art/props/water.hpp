// 雨停在哪儿：从正上方把每一格最高的面量一遍，再从四边往里灌（低处先灌），灌得住的地方就是水洼，边是自己长出来的。
// 用它的 .cpp 先写好 body(v3 p) 和 BOX。pond(p) 返回比水面高多少，没水的地方返回 9。
#pragma once
#include "core.hpp"
#include <mutex>
#include <queue>

struct sheet { float x0, z0, h; int nx = 0, nz = 0; std::vector<float> lev; float most = 0; };
static sheet WET;
static std::once_flag WET_ONCE;
#ifndef POND_LEAST
#define POND_LEAST 0.0030f              // 浅过这个数的不算水洼，只是湿
#endif
#ifndef POND_SPILL
#define POND_SPILL 3                    // 水边上有几格底下是空的就算漏；整片都是实地的（路前头的泥地）写大，别误伤
#endif
#ifndef POND_MOST
#define POND_MOST 0.045f                // 深过这个数的存不住：水从石头缝里漏走，只剩底下这么一汪
#endif

#ifndef POND_SHORE
#define POND_SHORE (POND_LEAST * 0.5f)  // 水面铺到多深的地方为止。留着这一点，水边就断出一毫米半的直坎，平平的泥滩上贴近了看是一圈圈小白边；路前头的地写成差不多 0，铺到真挨着泥的地方
#endif

#ifndef POND_THICK
#define POND_THICK 0.05f                // 水往下算多厚。路面上的小洼五厘米够了；路前头的水有深过五厘米的，得写到比最深还深，不然水面底下是空的，水面破出洞来，露着底下黑的泥
#endif

#ifndef POND_ENDS
#define POND_ENDS(x) false              // 两头要接下一件的写上：接缝左右那几厘米当成漏的。水是一件一件各自灌的，不拦住，这件的水洼一直漫到接缝，隔壁却是干的，像一刀切断
#endif

static void flood() {
	const float h = 0.008f;
	const int nx = (int)((BOX.hi.x - BOX.lo.x) / h) + 1, nz = (int)((BOX.hi.z - BOX.lo.z) / h) + 1;
	std::vector<float> top((size_t)nx * nz);
	#pragma omp parallel for schedule(dynamic, 4)
	for (int k = 0; k < nz; k++) for (int i = 0; i < nx; i++) {
		v3 p = V(BOX.lo.x + i * h, BOX.hi.y, BOX.lo.z + k * h);
		for (int s = 0; s < 400 && p.y > BOX.lo.y; s++) { float d = body(p); if (d < 0.0006f) break; p.y -= std::fmax(d * 0.85f, 0.0010f); }
		top[(size_t)k * nx + i] = std::fmax(p.y, BOX.lo.y);
	}
	std::vector<float> w(top.size(), 1e9f);
	typedef std::pair<float, int> at;
	std::priority_queue<at, std::vector<at>, std::greater<at>> q;
	for (int k = 0; k < nz; k++) for (int i = 0; i < nx; i++) if (!i || !k || i == nx - 1 || k == nz - 1 || POND_ENDS(BOX.lo.x + i * h)) { int c = k * nx + i; w[c] = top[c]; q.push({top[c], c}); }
	const int go[4] = {-1, 1, -nx, nx};
	while (!q.empty()) {
		at t = q.top(); q.pop();
		if (t.first > w[t.second]) continue;
		int x = t.second % nx, z = t.second / nx;
		for (int g = 0; g < 4; g++) {
			if ((g == 0 && !x) || (g == 1 && x == nx - 1) || (g == 2 && !z) || (g == 3 && z == nz - 1)) continue;
			int c = t.second + go[g];
			float v = std::fmax(top[c], t.first);
			if (v < w[c]) { w[c] = v; q.push({v, c}); }
		}
	}
	// 一洼一洼认出来，太小太浅的不要
	std::vector<int> tag(top.size(), 0);
	std::vector<int> some;
	WET.lev.assign(top.size(), -9.0f);
	int n = 0; float all = 0, dry = 0;
	for (int s = 0; s < (int)top.size(); s++) {
		if (tag[s] || w[s] - top[s] < POND_LEAST * 0.5f) continue;
		some.assign(1, s); tag[s] = ++n;
		float deep = 0;
		for (size_t a = 0; a < some.size(); a++) {
			int c = some[a], x = c % nx, z = c / nx; deep = std::fmax(deep, w[c] - top[c]);
			for (int g = 0; g < 4; g++) {
				if ((g == 0 && !x) || (g == 1 && x == nx - 1) || (g == 2 && !z) || (g == 3 && z == nz - 1)) continue;
				int e = c + go[g];
				if (!tag[e] && w[e] - top[e] >= POND_SHORE && std::fabs(w[e] - w[c]) < 0.0005f) { tag[e] = n; some.push_back(e); }
			}
		}
		if (deep < POND_LEAST || some.size() * h * h < 0.0030f) continue;
		float leak = std::fmax(deep - POND_MOST, 0.0f);
		size_t left = 0;
		for (int c : some) if (w[c] - leak > top[c]) { WET.lev[c] = w[c] - leak; left++; }
		// 漏不漏：水边上那一格，在水面那么高的地方得是实的。悬着的根、探出来的石板，从天上看像一道坎，底下其实是空的，存不住
		int spill = 0;
		for (int c : some) if (WET.lev[c] > -8.0f) for (int g = 0; g < 4; g++) {
			int x = c % nx, z = c / nx;
			if ((g == 0 && !x) || (g == 1 && x == nx - 1) || (g == 2 && !z) || (g == 3 && z == nz - 1)) continue;
			int e = c + go[g];
			if (WET.lev[e] < -8.0f && body(V(BOX.lo.x + (e % nx) * h, WET.lev[c] - 0.006f, BOX.lo.z + (e / nx) * h)) > 0.006f) spill++;
		}
		if (spill > POND_SPILL) { for (int c : some) WET.lev[c] = -9.0f; dry += left * h * h; continue; }
		all += left * h * h; WET.most = std::fmax(WET.most, deep - leak);
	}
#ifdef POND_OWN                                                      // 自己定的水面（沟里、塘里的）：POND_OWN(x, z) 答这儿水有多高，没有就答 -9
	// 泥滩上自己积的水洼跟大水面只差几毫米的，都算大水面的：两片水差一两毫米，当中就是一道直坎，烘出来是一圈小白边。
	// 一洼一洼地定，不能一格一格地定：大水面顺着地势斜着淌，淌着淌着差过了十二毫米，同一洼水当中就断出一道笔直的坎
	std::vector<float> own(top.size()); std::vector<int> close_(n + 1, 0), off_(n + 1, 0);
	#pragma omp parallel for schedule(dynamic, 4)
	for (int k = 0; k < nz; k++) for (int i = 0; i < nx; i++) own[(size_t)k * nx + i] = POND_OWN(BOX.lo.x + i * h, BOX.lo.z + k * h);
	for (size_t c = 0; c < top.size(); c++) if (WET.lev[c] > -8.0f && own[c] > -8.0f) (WET.lev[c] < own[c] + 0.012f ? close_ : off_)[tag[c]]++;
	for (size_t c = 0; c < top.size(); c++) if (own[c] > -8.0f && (WET.lev[c] < own[c] || close_[tag[c]] >= off_[tag[c]])) WET.lev[c] = own[c];
#endif
	// 水面往石头底下伸几格：岸上细小的坑洼也接得上水。翻过一道坎就停
	for (int r = 0; r < 5; r++) {
		std::vector<float> b = WET.lev;
		for (int k = 1; k + 1 < nz; k++) for (int i = 1; i + 1 < nx; i++) {
			int c = k * nx + i;
			if (WET.lev[c] > -8.0f && WET.lev[c] > top[c] + 0.0001f) continue;                 // 真有水的不动；旱着的格子，挨着谁就跟谁（高处的小水洼四周也要伸进泥里去）
			float v = std::fmax(std::fmax(WET.lev[c - 1], WET.lev[c + 1]), std::fmax(WET.lev[c - nx], WET.lev[c + nx]));
			if (v > -8.0f && v > WET.lev[c] && top[c] >= v - 0.0004f) b[c] = v;
		}
		WET.lev.swap(b);
	}
	WET.x0 = BOX.lo.x; WET.z0 = BOX.lo.z; WET.h = h; WET.nz = nz; WET.nx = nx;
	std::fprintf(stderr, "    水洼合起来 %.2f 平米，最深 %.1f 厘米；底下是空的、存不住的 %.2f 平米\n", all, WET.most * 100, dry);
}
static inline float water_at(float x, float z) {
	std::call_once(WET_ONCE, flood);
	const float u = (x - WET.x0) / WET.h, v = (z - WET.z0) / WET.h; const int i = (int)std::floor(u + 0.5f), k = (int)std::floor(v + 0.5f);
	if (i < 0 || k < 0 || i >= WET.nx || k >= WET.nz) return -9.0f;
	const float near = WET.lev[(size_t)k * WET.nx + i]; if (near < -8.0f) return near;
	// 斜着淌的水（沟里的、从豁口挤下去的）：一格一格量的水面是一级一级小台阶，烘出来是一排排细条纹。四个角都有水、又差得不多，就在当中抹平
	const int a = (int)std::floor(u), b = (int)std::floor(v); if (a < 0 || b < 0 || a + 1 >= WET.nx || b + 1 >= WET.nz) return near;
	const float* l = &WET.lev[(size_t)b * WET.nx + a]; const float p = l[0], q = l[1], r = l[WET.nx], s = l[WET.nx + 1];
	if (std::fabs(p - near) > 0.012f || std::fabs(q - near) > 0.012f || std::fabs(r - near) > 0.012f || std::fabs(s - near) > 0.012f) return near;
	const float f = u - a, g = v - b; return (p + (q - p) * f) * (1.0f - g) + (r + (s - r) * f) * g;
}
// 比水面高多少；水面叫雨点打出一点点皱
static inline float pond(v3 p) {
	float y = water_at(p.x, p.z);
	if (y < -8.0f || p.y < y - POND_THICK || p.y > y + 0.07f) return 9.0f;
	return p.y - y - 0.0006f * gn(p * 23.0f, 341) - 0.0003f * gn(p * 60.0f, 342);
}
