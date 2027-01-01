// 减面：每次找一条“去掉以后看着差得最少”的边并掉，一直并到剩那么多面。比现成的快算法慢几秒，同样的面数轮廓细得多。
// 每个三角可以带一个轻重（看不见的给小的，面就省给看得见的地方）。thin(点数, 点, 面数, 三角, 轻重, 要剩多少面) 就地改，返回剩下的面数
#include <cmath>
#include <cstdint>
#include <queue>
#include <vector>
#include <algorithm>
namespace {
struct quad {                                                   // 到一堆平面的距离平方和：对称 4x4
	double a = 0, b = 0, c = 0, d = 0, e = 0, f = 0, g = 0, h = 0, i = 0, j = 0;
	void add(const quad& q) { a += q.a; b += q.b; c += q.c; d += q.d; e += q.e; f += q.f; g += q.g; h += q.h; i += q.i; j += q.j; }
	void plane(double x, double y, double z, double w, double k) { a += k * x * x; b += k * x * y; c += k * x * z; d += k * x * w; e += k * y * y; f += k * y * z; g += k * y * w; h += k * z * z; i += k * z * w; j += k * w * w; }
	double at(const double* p) const { double x = p[0], y = p[1], z = p[2]; return a * x * x + 2 * b * x * y + 2 * c * x * z + 2 * d * x + e * y * y + 2 * f * y * z + 2 * g * y + h * z * z + 2 * i * z + j; }
	bool best(double* p) const {
		double D = a * (e * h - f * f) - b * (b * h - f * c) + c * (b * f - e * c), m = (a + e + h) / 3; if (std::fabs(D) < 1e-5 * m * m * m) return false;
		double x = -d, y = -g, z = -i; p[0] = (x * (e * h - f * f) - b * (y * h - f * z) + c * (y * f - e * z)) / D; p[1] = (a * (y * h - z * f) - x * (b * h - f * c) + c * (b * z - y * c)) / D; p[2] = (a * (e * z - f * y) - b * (b * z - y * c) + x * (b * f - e * c)) / D; return true;
	}
};
struct item { double cost; int a, b; uint32_t s; float p[3]; bool operator<(const item& o) const { return cost > o.cost; } };
}
extern "C" int thin(int nv, float* V, int nf, int32_t* F, const float* W, int want, float rim) {
	std::vector<double> P(V, V + 3 * (size_t)nv); std::vector<quad> Q(nv); std::vector<std::vector<int>> near(nv); std::vector<uint32_t> stamp(nv, 0); std::vector<char> dead(nf, 0);
	auto sub = [&](int a, int b, double* o) { for (int k = 0; k < 3; k++) o[k] = P[3 * (size_t)a + k] - P[3 * (size_t)b + k]; };
	auto cross = [](const double* a, const double* b, double* o) { o[0] = a[1] * b[2] - a[2] * b[1]; o[1] = a[2] * b[0] - a[0] * b[2]; o[2] = a[0] * b[1] - a[1] * b[0]; };
	for (int t = 0; t < nf; t++) for (int k = 0; k < 3; k++) near[F[3 * t + k]].push_back(t);
	for (int t = 0; t < nf; t++) {
		const int* f = F + 3 * t; double u[3], v[3], n[3]; sub(f[1], f[0], u); sub(f[2], f[0], v); cross(u, v, n); double l = std::sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]); if (l < 1e-14) continue;
		for (double& x : n) x /= l;
		const double* p = &P[3 * (size_t)f[0]]; quad q; q.plane(n[0], n[1], n[2], -(n[0] * p[0] + n[1] * p[1] + n[2] * p[2]), l * 0.5 * W[t] / 3);
		for (int k = 0; k < 3; k++) Q[f[k]].add(q);
		for (int k = 0; k < 3; k++) {                            // 敞着的边：立一堵墙，不让它往里缩
			int a = f[k], b = f[(k + 1) % 3], c = 0; for (int s : near[a]) if (F[3 * s] == b || F[3 * s + 1] == b || F[3 * s + 2] == b) c++;
			if (c != 1) continue;
			double e[3], m[3]; sub(b, a, e); cross(e, n, m); double L = std::sqrt(m[0] * m[0] + m[1] * m[1] + m[2] * m[2]); if (L < 1e-14) continue;
			const double* r = &P[3 * (size_t)a]; quad w; w.plane(m[0] / L, m[1] / L, m[2] / L, -(m[0] * r[0] + m[1] * r[1] + m[2] * r[2]) / L, L * L * rim * W[t]); Q[a].add(w); Q[b].add(w);
		}
	}
	std::priority_queue<item> heap;
	auto push = [&](int a, int b) {
		if (a > b) std::swap(a, b);
		quad q = Q[a]; q.add(Q[b]); const double *x = &P[3 * (size_t)a], *y = &P[3 * (size_t)b]; double L = 0, p[3], best = 1e300, o[3] = {x[0], x[1], x[2]}; for (int k = 0; k < 3; k++) L += (x[k] - y[k]) * (x[k] - y[k]);
		if (q.best(p)) { double r = 0; for (int k = 0; k < 3; k++) { double m = p[k] - 0.5 * (x[k] + y[k]); r += m * m; } if (r < 2.25 * L) { best = q.at(p); std::copy(p, p + 3, o); } }
		if (best > 1e299) for (int s = 0; s < 3; s++) { double c[3]; for (int k = 0; k < 3; k++) c[k] = s == 0 ? x[k] : s == 1 ? y[k] : 0.5 * (x[k] + y[k]); double e = q.at(c); if (e < best) best = e, std::copy(c, c + 3, o); }
		heap.push({std::max(best, 0.0) + 1e-9 * L * (q.a + q.e + q.h), a, b, stamp[a] + stamp[b], {(float)o[0], (float)o[1], (float)o[2]}});
	};
	for (int t = 0; t < nf; t++) for (int k = 0; k < 3; k++) { int a = F[3 * t + k], b = F[3 * t + (k + 1) % 3]; if (a < b) push(a, b); else { bool twin = false; for (int s : near[a]) if (s != t) for (int j = 0; j < 3; j++) if (F[3 * s + j] == b && F[3 * s + (j + 1) % 3] == a) twin = true; if (!twin) push(a, b); } }
	std::vector<int> mark(nv, -1), ring; int left = nf, tick = 0;
	while (left > want && !heap.empty()) {
		item e = heap.top(); heap.pop(); int a = e.a, b = e.b; if (near[a].empty() || near[b].empty() || e.s != stamp[a] + stamp[b]) continue;
		tick++; int common = 0, shared = 0; ring.clear();         // 两头共同的邻居只能是这条边两边的那两个，不然会捏成一团
		for (int t : near[a]) for (int k = 0; k < 3; k++) { int c = F[3 * t + k]; if (c != a && mark[c] != tick) mark[c] = tick; }
		if (mark[b] != tick) continue;
		for (int t : near[b]) for (int k = 0; k < 3; k++) { int c = F[3 * t + k]; if (c != b && c != a && mark[c] == tick) mark[c] = -tick - 2, common++; }
		for (int t : near[a]) if (F[3 * t] == b || F[3 * t + 1] == b || F[3 * t + 2] == b) shared++;
		if (common != shared) continue;
		bool ok = true;
		for (int side = 0; side < 2 && ok; side++) {
			int me = side ? b : a, him = side ? a : b;
			for (int t : near[me]) {
				const int* f = F + 3 * t; if (f[0] == him || f[1] == him || f[2] == him) continue;
				int k = f[0] == me ? 0 : f[1] == me ? 1 : 2, c = f[(k + 1) % 3], d = f[(k + 2) % 3]; double u[3], v[3], n0[3], n1[3], x[3]; sub(c, me, u); sub(d, me, v); cross(u, v, n0);
				for (int j = 0; j < 3; j++) { u[j] = P[3 * (size_t)c + j] - e.p[j]; v[j] = P[3 * (size_t)d + j] - e.p[j]; x[j] = v[j] - u[j]; }
				cross(u, v, n1); double A = n0[0] * n0[0] + n0[1] * n0[1] + n0[2] * n0[2], B = n1[0] * n1[0] + n1[1] * n1[1] + n1[2] * n1[2], C = n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2];
				if (A > 1e-15 && C < 0.35 * std::sqrt(A * B)) { ok = false; break; }                      // 翻面、折得太狠的不并
				double l = std::max({u[0] * u[0] + u[1] * u[1] + u[2] * u[2], v[0] * v[0] + v[1] * v[1] + v[2] * v[2], x[0] * x[0] + x[1] * x[1] + x[2] * x[2]});
				if (B < 0.0036 * l * l && B < 0.8 * A) { ok = false; break; }                // 细得像针的不要
			}
		}
		if (!ok) continue;
		for (int j = 0; j < 3; j++) P[3 * (size_t)a + j] = e.p[j];
		Q[a].add(Q[b]);
		std::vector<int> keep; keep.reserve(near[a].size() + near[b].size());
		for (int t : near[a]) { int* f = F + 3 * t; if (f[0] == b || f[1] == b || f[2] == b) { dead[t] = 1; left--; for (int k = 0; k < 3; k++) if (f[k] != a && f[k] != b) { auto& w = near[f[k]]; w.erase(std::remove(w.begin(), w.end(), t), w.end()); } } else keep.push_back(t); }
		for (int t : near[b]) if (!dead[t]) { int* f = F + 3 * t; for (int k = 0; k < 3; k++) if (f[k] == b) f[k] = a; keep.push_back(t); }
		near[a].swap(keep); std::vector<int>().swap(near[b]); stamp[a] += 1; tick++;
		for (int t : near[a]) for (int k = 0; k < 3; k++) { int c = F[3 * t + k]; if (c != a && mark[c] != tick) { mark[c] = tick; push(a, c); } }
	}
	int n = 0; for (int t = 0; t < nf; t++) if (!dead[t]) { for (int k = 0; k < 3; k++) F[3 * n + k] = F[3 * t + k]; n++; }
	for (size_t k = 0; k < P.size(); k++) V[k] = (float)P[k];
	return n;
}
// 从 m 个方向望过去，每个三角看不看得见：dirs 每个方向六个数（指向镜头的、朝右的），px 画多细（米）。best 每个三角：0 = 哪儿都看不见，1 = 看得见，侧着的再大些（最大 1 + edgy），露在轮廓边上的最大（1 + rim，旁边两格以内深出去 gap 米以上才算）
extern "C" void sight(int nv, const float* V, int nf, const int32_t* F, int m, const float* dirs, float px, float edgy, float rim, float gap, float* best) {
	std::fill(best, best + nf, 0.0f);
	#pragma omp parallel for schedule(dynamic, 1)
	for (int w = 0; w < m; w++) {
		const float *d = dirs + 6 * w, *r = d + 3, u[3] = {d[1] * r[2] - d[2] * r[1], d[2] * r[0] - d[0] * r[2], d[0] * r[1] - d[1] * r[0]};
		std::vector<float> A(nv), B(nv), Z(nv); float a0 = 1e9f, b0 = 1e9f, a1 = -1e9f, b1 = -1e9f;
		for (int i = 0; i < nv; i++) { const float* p = V + 3 * (size_t)i; A[i] = (p[0] * r[0] + p[1] * r[1] + p[2] * r[2]) / px; B[i] = (p[0] * u[0] + p[1] * u[1] + p[2] * u[2]) / px; Z[i] = p[0] * d[0] + p[1] * d[1] + p[2] * d[2]; a0 = std::min(a0, A[i]); a1 = std::max(a1, A[i]); b0 = std::min(b0, B[i]); b1 = std::max(b1, B[i]); }
		const int W = (int)(a1 - a0) + 3, H = (int)(b1 - b0) + 3; std::vector<float> top((size_t)W * H, -1e9f), mine(nf, 0.0f);
		for (int t = 0; t < nf; t++) {
			int i = F[3 * t], j = F[3 * t + 1], k = F[3 * t + 2]; float ax = A[i] - a0, ay = B[i] - b0, bx = A[j] - a0, by = B[j] - b0, cx = A[k] - a0, cy = B[k] - b0, ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
			if (std::fabs(ar) < 1e-7f) continue;
			int x0 = (int)std::ceil(std::min({ax, bx, cx})), x1 = (int)std::max({ax, bx, cx}), y0 = (int)std::ceil(std::min({ay, by, cy})), y1 = (int)std::max({ay, by, cy});
			for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
				float p = ((bx - x) * (cy - y) - (by - y) * (cx - x)) / ar, q = ((cx - x) * (ay - y) - (cy - y) * (ax - x)) / ar, s = 1 - p - q; if (p < 0 || q < 0 || s < 0) continue;
				float& z = top[(size_t)y * W + x]; z = std::max(z, p * Z[i] + q * Z[j] + s * Z[k]);
			}
		}
		for (int t = 0; t < nf; t++) {
			const float *p = V + 3 * (size_t)F[3 * t], *q = V + 3 * (size_t)F[3 * t + 1], *s = V + 3 * (size_t)F[3 * t + 2]; float e[3], g[3], n[3]; for (int k = 0; k < 3; k++) e[k] = q[k] - p[k], g[k] = s[k] - p[k];
			n[0] = e[1] * g[2] - e[2] * g[1]; n[1] = e[2] * g[0] - e[0] * g[2]; n[2] = e[0] * g[1] - e[1] * g[0]; float l = std::sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]), c = l > 1e-12f ? (n[0] * d[0] + n[1] * d[1] + n[2] * d[2]) / l : 0;
			if (c < -0.30f) continue;
			float a = 0, b = 0, z = -1e9f; for (int k = 0; k < 3; k++) { int i = F[3 * t + k]; a += A[i] / 3; b += B[i] / 3; z = std::max(z, Z[i]); }
			if (z >= top[(size_t)(int)(b - b0 + 0.5f) * W + (int)(a - a0 + 0.5f)] - 1.2f * px) mine[t] = 1 + edgy * std::max(0.0f, 1 - 1.4f * std::fabs(c));
			// 真的露在边上的（两格以内就是天，或者后头差出一大截）：轮廓全靠这几面，看得最重。轮廓是一条线，多花不了几面
			if (rim > 0 && mine[t] > 0) for (int k = 0; k < 3; k++) {
				const int i = F[3 * t + k], x = (int)(A[i] - a0 + 0.5f), y = (int)(B[i] - b0 + 0.5f); float low = 1e9f;
				for (int v = -2; v <= 2; v++) for (int u_ = -2; u_ <= 2; u_++) { const int X = x + u_, Y = y + v; low = std::min(low, X < 0 || Y < 0 || X >= W || Y >= H ? -1e9f : top[(size_t)Y * W + X]); }
				if (Z[i] >= top[(size_t)std::min(y, H - 1) * W + std::min(x, W - 1)] - 2.5f * px && Z[i] - low > gap) { mine[t] = 1 + rim; break; }
			}
		}
		#pragma omp critical
		for (int t = 0; t < nf; t++) best[t] = std::max(best[t], mine[t]);
	}
}

// 前头那张皮减过面，窄缝边上会缺一小块，从那儿望进去正对着粗壳的背面；背面不画，看见的就是一粒亮三角的天。
// 前 split 个三角是皮，后头是粗壳。每个方向上找出皮里头的洞（跟外头的天不连着的），洞里先碰到粗壳的哪一片就记给哪一片，hits 是记了几个像素
extern "C" void lining(int nv, const float* V, int nf, const int32_t* F, int split, int m, const float* dirs, float px, int32_t* hits, int32_t* past) {      // past：从轮廓外头露出来几回，里子不许露到外头去
	std::fill(hits, hits + nf, 0); std::fill(past, past + nf, 0);
	#pragma omp parallel for schedule(dynamic, 1)
	for (int w = 0; w < m; w++) {
		const float *d = dirs + 6 * w, *r = d + 3, u[3] = {d[1] * r[2] - d[2] * r[1], d[2] * r[0] - d[0] * r[2], d[0] * r[1] - d[1] * r[0]};
		std::vector<float> A(nv), B(nv), Z(nv); float a0 = 1e9f, b0 = 1e9f, a1 = -1e9f, b1 = -1e9f;
		for (int i = 0; i < nv; i++) { const float* p = V + 3 * (size_t)i; A[i] = (p[0] * r[0] + p[1] * r[1] + p[2] * r[2]) / px; B[i] = (p[0] * u[0] + p[1] * u[1] + p[2] * u[2]) / px; Z[i] = p[0] * d[0] + p[1] * d[1] + p[2] * d[2]; a0 = std::min(a0, A[i]); a1 = std::max(a1, A[i]); b0 = std::min(b0, B[i]); b1 = std::max(b1, B[i]); }
		a0 -= 1; b0 -= 1; const int W = (int)(a1 - a0) + 4, H = (int)(b1 - b0) + 4;
		std::vector<uint8_t> on((size_t)W * H, 0);                 // 0 空着，1 盖住了，2 外头的天
		auto paint = [&](int t, auto f) {
			const int i = F[3 * t], j = F[3 * t + 1], k = F[3 * t + 2]; const float ax = A[i] - a0, ay = B[i] - b0, bx = A[j] - a0, by = B[j] - b0, cx = A[k] - a0, cy = B[k] - b0, ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
			if (t < split ? ar < 1e-7f : std::fabs(ar) < 1e-7f) return;                       // 皮只算朝前的：朝后的不画
			const int x0 = (int)std::ceil(std::min({ax, bx, cx})), x1 = (int)std::max({ax, bx, cx}), y0 = (int)std::ceil(std::min({ay, by, cy})), y1 = (int)std::max({ay, by, cy});
			for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
				const float p = ((bx - x) * (cy - y) - (by - y) * (cx - x)) / ar, q = ((cx - x) * (ay - y) - (cy - y) * (ax - x)) / ar, s = 1 - p - q; if (p < -1e-3f || q < -1e-3f || s < -1e-3f) continue;
				f((size_t)y * W + x, p * Z[i] + q * Z[j] + s * Z[k]);
			}
		};
		for (int t = 0; t < split; t++) paint(t, [&](size_t e, float) { on[e] = 1; });
		std::vector<int> go; for (int x = 0; x < W; x++) go.push_back(x), go.push_back((H - 1) * W + x); for (int y = 0; y < H; y++) go.push_back(y * W), go.push_back(y * W + W - 1);
		while (!go.empty()) { const int e = go.back(); go.pop_back(); if (on[e]) continue; on[e] = 2; const int x = e % W, y = e / W; if (x) go.push_back(e - 1); if (x < W - 1) go.push_back(e + 1); if (y) go.push_back(e - W); if (y < H - 1) go.push_back(e + W); }
		size_t holes = 0; for (uint8_t v : on) holes += v == 0; if (!holes) continue;
		std::vector<float> top((size_t)W * H, -1e9f); std::vector<int> who((size_t)W * H, -1);
		for (int t = split; t < nf; t++) paint(t, [&](size_t e, float z) { if (on[e] != 1 && z > top[e]) top[e] = z, who[e] = t; });
		#pragma omp critical
		for (size_t e = 0; e < who.size(); e++) if (who[e] >= 0) (on[e] == 0 ? hits : past)[who[e]]++;
	}
}
