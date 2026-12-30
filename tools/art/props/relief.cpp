// 把一件扫描的大崖从正前头（或者正上头）拍平：每个像素记下离镜头最近的那个三角和落在三角的哪儿。relief.py 用。
// g++ -O3 -march=native -fopenmp -shared -fPIC
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
extern "C" void flatten(int nv, const float* P, int nf, const int32_t* F, int w, int h, float* z, int32_t* id, float* bary) {      // P 已经换成像素：x 往右，y 往下，z 朝镜头
	#pragma omp parallel for
	for (int64_t i = 0; i < (int64_t)w * h; i++) { z[i] = -1e9f; id[i] = -1; }
	const int B = 64; std::vector<std::vector<int>> bin((h + B - 1) / B);       // 横着分条，一条归一个线程
	for (int f = 0; f < nf; f++) {
		const float *a = P + 3 * F[3 * f], *b = P + 3 * F[3 * f + 1], *c = P + 3 * F[3 * f + 2];
		float lo = std::min({a[1], b[1], c[1]}), hi = std::max({a[1], b[1], c[1]});
		int p = std::max(0, (int)std::ceil(lo - 0.5f)), q = std::min(h - 1, (int)std::floor(hi - 0.5f));
		for (int k = p / B; p <= q && k <= q / B; k++) bin[k].push_back(f);
	}
	#pragma omp parallel for schedule(dynamic)
	for (int k = 0; k < (int)bin.size(); k++) for (int f : bin[k]) {
		const float *a = P + 3 * F[3 * f], *b = P + 3 * F[3 * f + 1], *c = P + 3 * F[3 * f + 2];
		float A = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
		if (std::fabs(A) < 1e-9f) continue;
		int y0 = std::max(k * B, (int)std::ceil(std::min({a[1], b[1], c[1]}) - 0.5f)), y1 = std::min(std::min(h, (k + 1) * B) - 1, (int)std::floor(std::max({a[1], b[1], c[1]}) - 0.5f));
		int x0 = std::max(0, (int)std::ceil(std::min({a[0], b[0], c[0]}) - 0.5f)), x1 = std::min(w - 1, (int)std::floor(std::max({a[0], b[0], c[0]}) - 0.5f));
		for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
			float px = x + 0.5f - a[0], py = y + 0.5f - a[1], u = (px * (c[1] - a[1]) - py * (c[0] - a[0])) / A, v = ((b[0] - a[0]) * py - (b[1] - a[1]) * px) / A;
			if (u < -1e-4f || v < -1e-4f || u + v > 1.0001f) continue;
			float d = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]); int64_t i = (int64_t)y * w + x;
			if (d > z[i]) { z[i] = d; id[i] = f; bary[2 * i] = u; bary[2 * i + 1] = v; }
		}
	}
}
// 坡度封顶：高的那边的沿不动，沿底下往外垫成斜的，一格最多低 k。直上直下的一面从正前头拍不到，照搬会在格子里化成一圈一圈的台阶印
extern "C" void cone(int w, int h, float* H, float k) {
	const float d = k * 1.41421356f;
	for (int turn = 0; turn < 2; turn++) {
		for (int y = 0; y < h; y++) {
			float* a = H + (int64_t)y * w; const float* b = a - w;
			if (y) for (int x = 0; x < w; x++) a[x] = std::max({a[x], b[x] - k, (x ? b[x - 1] : -1e9f) - d, (x + 1 < w ? b[x + 1] : -1e9f) - d});
			for (int x = 1; x < w; x++) a[x] = std::max(a[x], a[x - 1] - k);
			for (int x = w - 2; x >= 0; x--) a[x] = std::max(a[x], a[x + 1] - k);
		}
		for (int y = h - 1; y >= 0; y--) {
			float* a = H + (int64_t)y * w; const float* b = a + w;
			if (y + 1 < h) for (int x = 0; x < w; x++) a[x] = std::max({a[x], b[x] - k, (x ? b[x - 1] : -1e9f) - d, (x + 1 < w ? b[x + 1] : -1e9f) - d});
			for (int x = 1; x < w; x++) a[x] = std::max(a[x], a[x - 1] - k);
			for (int x = w - 2; x >= 0; x--) a[x] = std::max(a[x], a[x + 1] - k);
		}
	}
}
