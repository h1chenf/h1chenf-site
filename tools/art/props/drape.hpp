// 布：真的让它落下来。一张网格布，拉得住、弯得了、压得着东西、自己不穿自己，落定了再量成形状函数，跟别的料拼在一起。
// 包袱、铺盖、油布、渔网都用它。用法（写在 .cpp 的 prepare() 里，cast() 前头）：
//   sheet s; s.flat(140, 140, 0.0076f, 左下角, 往右, 往上);          一张平的，多少点、隔多远
//   s.stiff = …; s.fall(步数, 实心东西的形状函数, [&](int 第几步) { 这一步要拽哪儿 });
//   CLOTH_.add(s); CLOTH_.take(0.0022f, 0.0026f);                   量成形状；半个布厚、格子多密。扎了口的先塞住口子：CLOTH_.cork = {口子正中}; CLOTH_.cork_r = 0.04f;
// 然后 build() 里 put(h, CLOTH_.at(p, 号)); hit 的 t、a 是布上的位置（米），顺着布纹走。
#pragma once
#include "core.hpp"
#include <omp.h>

struct sheet {
	int nx = 0, ny = 0;
	float s = 0.008f, stiff = 0.35f, stretch = 0.0f, thick = 0.0065f, rub = 0.45f, damp = 0.995f, grav = 9.8f, floor_y = 0.0035f, dt = 1.0f / 900.0f;
	std::vector<v3> x, q;
	std::vector<float> w;                                          // 1 能动，0 钉住
	std::vector<uint8_t> hole;                                      // 1 = 这一格没有布（破洞）
	std::vector<float> fat;                                         // 自己碰自己的时候算多厚：1 照 thick，扎紧的地方写小些，不然挤不进去
	int id(int i, int j) const { return j * nx + i; }
	void flat(int nx_, int ny_, float s_, v3 o, v3 ex, v3 ey) {
		nx = nx_; ny = ny_; s = s_; x.resize(nx * ny); w.assign(nx * ny, 1.0f); hole.assign(nx * ny, 0); fat.assign(nx * ny, 1.0f);
		for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) x[id(i, j)] = o + ex * (i * s) + ey * (j * s);
		q = x;
	}
	// 一种连线：每个点和右边 a 格、上边 b 格的那个点拉着，差多少还多少。give 越大越软
	void pull(int a, int b, float give, bool push) {
		float L = s * std::sqrt((float)(a * a + b * b)), c = give / (dt * dt);
		int step = std::max(std::abs(a), 1);
		for (int color = 0; color < 2; color++) {
			#pragma omp for schedule(static)
			for (int j = 0; j < ny; j++) {
				if (a == 0 && (j / b) % 2 != color) continue;
				if (j + b < 0 || j + b >= ny) continue;
				for (int i = 0; i < nx; i++) {
					if (a != 0 && (i / step) % 2 != color) continue;
					if (i + a < 0 || i + a >= nx) continue;
					int m = id(i, j), n = id(i + a, j + b);
					if (hole[m] || hole[n]) continue;
					v3 e = x[n] - x[m]; float l = len(e), W = w[m] + w[n];
					if (W <= 0 || l < 1e-7f) continue;
					if (!push && l < L) continue;
					v3 g = e * ((l - L) / (l * (W + c)));
					x[m] = x[m] + g * w[m]; x[n] = x[n] - g * w[n];
				}
			}
		}
	}
	std::vector<int> near_, start_;
	void who_is_near(float reach) {                                 // 每个点附近有哪些不相干的点
		int n = nx * ny; const int H = 1 << 17;
		std::vector<int> head(H, -1), next(n);
		auto key = [&](int a, int b, int c) { return (int)(hsh(a, b, c, 5) & (H - 1)); };
		for (int i = 0; i < n; i++) if (!hole[i]) { int k = key((int)std::floor(x[i].x / reach), (int)std::floor(x[i].y / reach), (int)std::floor(x[i].z / reach)); next[i] = head[k]; head[k] = i; }
		std::vector<std::vector<int>> part(ny);
		#pragma omp parallel for schedule(dynamic, 2)
		for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
			int m = id(i, j); auto& o = part[j]; size_t at = o.size(); o.push_back(0);
			if (!hole[m]) {
				int a = (int)std::floor(x[m].x / reach), b = (int)std::floor(x[m].y / reach), c = (int)std::floor(x[m].z / reach);
				int seen[27], ns = 0;
				for (int dz = -1; dz <= 1; dz++) for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
					int k = key(a + dx, b + dy, c + dz); bool dup = false; for (int z = 0; z < ns; z++) if (seen[z] == k) dup = true;
					if (dup) continue;
					seen[ns++] = k;
					for (int e = head[k]; e >= 0; e = next[e]) {
						int di = std::abs(e % nx - i), dj = std::abs(e / nx - j);
						if (di <= 2 && dj <= 2) continue;
						v3 g = x[e] - x[m]; if (dot(g, g) < reach * reach && o.size() - at < 28) o.push_back(e);
					}
				}
			}
			o[at] = (int)(o.size() - at - 1);
		}
		start_.assign(n + 1, 0); near_.clear();
		for (int j = 0; j < ny; j++) { size_t z = 0; for (int i = 0; i < nx; i++) { int c = part[j][z++]; start_[id(i, j)] = (int)near_.size(); for (int k = 0; k < c; k++) near_.push_back(part[j][z++]); } }
		start_[n] = (int)near_.size();
	}
	template <class S, class D> void fall(int steps, S solid, D drive) {
		int n = nx * ny;
		std::vector<v3> fix(n);
		for (int t = 0; t < steps; t++) {
			drive(t);
			if (t % 12 == 0) who_is_near(thick * 1.8f);
			#pragma omp parallel
			{
				#pragma omp for schedule(static)
				for (int i = 0; i < n; i++) { v3 v = (x[i] - q[i]) * damp; float l = len(v); if (l > thick * 0.45f) v = v * (thick * 0.45f / l); q[i] = x[i]; if (w[i] > 0) x[i] = x[i] + v + V(0, -grav * dt * dt, 0); }
				pull(1, 0, stretch * 1e-7f, true); pull(0, 1, stretch * 1e-7f, true);
				pull(1, 1, 2e-6f, true); pull(1, -1, 2e-6f, true);
				if (t % 2 == 0) { pull(2, 0, 1e-5f / stiff, true); pull(0, 2, 1e-5f / stiff, true); pull(3, 0, 6e-5f / stiff, true); pull(0, 3, 6e-5f / stiff, true); }
				pull(1, 0, stretch * 1e-7f, true); pull(0, 1, stretch * 1e-7f, true);
				#pragma omp for schedule(dynamic, 256)
				for (int i = 0; i < n; i++) {                              // 自己碰自己
					v3 g = V(0, 0, 0); int c = 0;
					if (!hole[i]) for (int k = start_[i]; k < start_[i + 1]; k++) { v3 e = x[i] - x[near_[k]]; float l2 = dot(e, e), T_ = thick * 0.5f * (fat[i] + fat[near_[k]]); if (l2 < T_ * T_ && l2 > 1e-12f) { float l = std::sqrt(l2); g = g + e * (0.5f * (T_ - l) / l); c++; } }
					fix[i] = c ? g * (1.0f / std::max(1.0f, 0.6f * c)) : g;
				}
				#pragma omp for schedule(static)
				for (int i = 0; i < n; i++) if (w[i] > 0) x[i] = x[i] + fix[i];
				#pragma omp for schedule(dynamic, 256)
				for (int i = 0; i < n; i++) {                              // 碰东西、碰地
					if (hole[i]) continue;
					float r = thick * 0.5f, d = solid(x[i]) - r;
					if (d < 0) {
						const float e = 0.002f;
						v3 g = norm(V(solid(x[i] + V(e, 0, 0)) - solid(x[i] - V(e, 0, 0)), solid(x[i] + V(0, e, 0)) - solid(x[i] - V(0, e, 0)), solid(x[i] + V(0, 0, e)) - solid(x[i] - V(0, 0, e))));
						if (w[i] > 0) { x[i] = x[i] - g * d; v3 m = x[i] - q[i]; m = m - g * dot(m, g); float l = len(m); if (l > 1e-9f) x[i] = x[i] - m * std::min(1.0f, rub * (-d + 2e-5f) / l + 0.02f); }
					}
					if (x[i].y < floor_y && w[i] > 0) { float dd = floor_y - x[i].y; x[i].y = floor_y; v3 m = x[i] - q[i]; m.y = 0; float l = len(m); if (l > 1e-9f) x[i] = x[i] - m * std::min(1.0f, rub * (dd + 2e-5f) / l + 0.02f); }
				}
			}
		}
	}
};

struct woven {                                                       // 落定的布，量成形状
	v3 o{}; float h = 0.0026f, th = 0.0022f; int nx = 0, ny = 0, nz = 0;
	struct tri { v3 a, b, c; float ua, va, ub, vb, uc, vc; };
	std::vector<tri> T; std::vector<int> who; std::vector<float> F;         // 每格最近的那片三角、离表面多远
	bool soft = false;                                              // 格子粗的大布写 true：在各件自己的 .cpp 里写一句 static const bool SOFT_ = (CLOTH_.soft = true);
	std::vector<v3> cork; float cork_r = 0;                              // 塞子：扎口中间会漏一个洞，球从那儿滚进去里头就空了；在洞里塞几个球
	static float gap(v3 p, const tri& t, float* u, float* v) {                  // 点到三角多远（平方），落在布上哪儿
		v3 ab = t.b - t.a, ac = t.c - t.a, ap = p - t.a;
		float d1 = dot(ab, ap), d2 = dot(ac, ap), s, r;
		v3 bp = p - t.b, cp = p - t.c; float d3 = dot(ab, bp), d4 = dot(ac, bp), d5 = dot(ab, cp), d6 = dot(ac, cp), vc_ = d1 * d4 - d3 * d2, vb_ = d5 * d2 - d1 * d6, va_ = d3 * d6 - d5 * d4;
		if (d1 <= 0 && d2 <= 0) { s = r = 0; } else if (d3 >= 0 && d4 <= d3) { s = 1; r = 0; } else if (vc_ <= 0 && d1 >= 0 && d3 <= 0) { s = d1 / (d1 - d3); r = 0; } else if (d6 >= 0 && d5 <= d6) { s = 0; r = 1; }
		else if (vb_ <= 0 && d2 >= 0 && d6 <= 0) { s = 0; r = d2 / (d2 - d6); } else if (va_ <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { r = (d4 - d3) / ((d4 - d3) + (d5 - d6)); s = 1 - r; } else { float k = 1.0f / (va_ + vb_ + vc_); s = vb_ * k; r = vc_ * k; }
		v3 e = p - (t.a + ab * s + ac * r);
		*u = t.ua + (t.ub - t.ua) * s + (t.uc - t.ua) * r; *v = t.va + (t.vb - t.va) * s + (t.vc - t.va) * r;
		return dot(e, e);
	}
	size_t at_(int i, int j, int k) const { return ((size_t)k * ny + j) * nx + i; }
	// 收一张布进来：先揉一遍，再加密一倍，折子才圆。ou、ov 是这张布的位置从哪儿数起；times = 加密几回、knead = 揉几遍：格子粗（两厘米往上）的大布写 2、4，不然让光一擦看得见一格一格的
	void add(const sheet& s, float ou = 0, float ov = 0, int times = 1, int knead = 1) {
		std::vector<v3> p = s.x, t = p; std::vector<uint8_t> no = s.hole; int W = s.nx, H_ = s.ny; float z = s.s;
		for (int k_ = 0; k_ < knead; k_++) {
			t = p;
			for (int j = 0; j < s.ny; j++) for (int i = 0; i < s.nx; i++) {
				int m = s.id(i, j); if (s.hole[m]) continue;
				v3 g = V(0, 0, 0); int c = 0;
				for (int e = 0; e < 4; e++) { int a = i + (e == 0) - (e == 1), b = j + (e == 2) - (e == 3); if (a < 0 || b < 0 || a >= s.nx || b >= s.ny || s.hole[s.id(a, b)]) continue; g = g + p[s.id(a, b)]; c++; }
				if (c == 4) t[m] = mix(p[m], g * 0.25f, 0.55f);
			}
			p.swap(t);
		}
		for (int r_ = 0; r_ < times; r_++) {
			const int w = W, h_ = H_; auto id = [&](int i, int j) { return j * w + i; };
			auto P = [&](int i, int j, int a, int b) { int m = id(std::min(std::max(i, 0), w - 1), std::min(std::max(j, 0), h_ - 1)); return no[m] ? p[id(a, b)] : p[m]; };
			W = w * 2 - 1; H_ = h_ * 2 - 1; z *= 0.5f;
			std::vector<v3> f(W * H_); std::vector<uint8_t> n2(W * H_, 0);
			for (int j = 0; j < H_; j++) for (int i = 0; i < W; i++) {
				int a = i / 2, b = j / 2; bool x = i & 1, y = j & 1;
				bool gone = no[id(a, b)] || (x && no[id(a + 1, b)]) || (y && no[id(a, b + 1)]) || (x && y && no[id(a + 1, b + 1)]);
				n2[j * W + i] = gone; if (gone) continue;
				auto row = [&](int r) { return x ? (P(a, r, a, b) + P(a + 1, r, a, b)) * 0.5625f - (P(a - 1, r, a, b) + P(a + 2, r, a + 1, b)) * 0.0625f : P(a, r, a, b); };
				f[j * W + i] = y ? (row(b) + row(b + 1)) * 0.5625f - (row(b - 1) + row(b + 2)) * 0.0625f : row(b);
			}
			p.swap(f); no.swap(n2);
		}
		for (int j = 0; j + 1 < H_; j++) for (int i = 0; i + 1 < W; i++) {
			int a = j * W + i, b = a + 1, c = a + W, d = c + 1;
			if (no[a] || no[b] || no[c] || no[d]) continue;
			float u = ou + i * z, v = ov + j * z;
			if ((i + j) & 1) { T.push_back({p[a], p[b], p[c], u, v, u + z, v, u, v + z}); T.push_back({p[b], p[d], p[c], u + z, v, u + z, v + z, u, v + z}); }
			else { T.push_back({p[a], p[b], p[d], u, v, u + z, v, u + z, v + z}); T.push_back({p[a], p[d], p[c], u, v, u + z, v + z, u, v + z}); }
		}
	}
	// 量成格子。half 是半个布厚，cell 格子多密；窄过 ball 的缝拿一个球滚一遍填平（里头封死的空也当实心），折子之间就不会留下见不着底的黑缝
	void take(float half, float cell, float ball = 0.0040f) {
		th = half; h = cell;
		v3 lo = T[0].a, hi = lo;
		for (const tri& t : T) for (v3 p : {t.a, t.b, t.c}) { lo = V(std::fmin(lo.x, p.x), std::fmin(lo.y, p.y), std::fmin(lo.z, p.z)); hi = V(std::fmax(hi.x, p.x), std::fmax(hi.y, p.y), std::fmax(hi.z, p.z)); }
		const float R = th + ball, reach = R + 3.0f * h, pad = reach + 3 * h; o = lo - V(pad, pad, pad);
		nx = (int)((hi.x - o.x + pad) / h) + 2; ny = (int)((hi.y - o.y + pad) / h) + 2; nz = (int)((hi.z - o.z + pad) / h) + 2;
		size_t N = (size_t)nx * ny * nz;
		who.assign(N, -1); std::vector<float> D(N, 1e9f);
		std::vector<std::vector<int>> row(nz);
		for (int t = 0; t < (int)T.size(); t++) { float a = std::fmin(T[t].a.z, std::fmin(T[t].b.z, T[t].c.z)) - reach, b = std::fmax(T[t].a.z, std::fmax(T[t].b.z, T[t].c.z)) + reach; for (int k = std::max(0, (int)((a - o.z) / h)); k <= std::min(nz - 1, (int)((b - o.z) / h) + 1); k++) row[k].push_back(t); }
		#pragma omp parallel for schedule(dynamic, 1)
		for (int k = 0; k < nz; k++) for (int t : row[k]) {
			const tri& q = T[t]; float u, v;
			int i0 = std::max(0, (int)((std::fmin(q.a.x, std::fmin(q.b.x, q.c.x)) - reach - o.x) / h)), i1 = std::min(nx - 1, (int)((std::fmax(q.a.x, std::fmax(q.b.x, q.c.x)) + reach - o.x) / h) + 1);
			int j0 = std::max(0, (int)((std::fmin(q.a.y, std::fmin(q.b.y, q.c.y)) - reach - o.y) / h)), j1 = std::min(ny - 1, (int)((std::fmax(q.a.y, std::fmax(q.b.y, q.c.y)) + reach - o.y) / h) + 1);
			for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { float d = gap(o + V(i * h, j * h, k * h), q, &u, &v); size_t z = at_(i, j, k); if (d < D[z] && d < reach * reach) { D[z] = d; who[z] = t; } }
		}
		#pragma omp parallel for
		for (size_t z = 0; z < N; z++) D[z] = D[z] < 1e8f ? std::sqrt(D[z]) : reach;
		std::vector<uint8_t> out(N, 0); std::vector<size_t> go;               // 从外头往里灌一个个球，灌不进去的就是里头
		auto push = [&](int i, int j, int k) { size_t z = at_(i, j, k); if (out[z] || D[z] <= R) return; for (v3 c : cork) if (len(o + V((float)i, (float)j, (float)k) * h - c) < cork_r) return; out[z] = 1; go.push_back(z); };
		for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) if (!i || !j || !k || i == nx - 1 || j == ny - 1 || k == nz - 1) push(i, j, k);
		const size_t Y = nx, Z = (size_t)nx * ny;
		for (size_t z = 0; z < go.size(); z++) {
			int i = go[z] % Y, j = (go[z] / Y) % ny, k = (int)(go[z] / Z);
			if (i) push(i - 1, j, k);
			if (i < nx - 1) push(i + 1, j, k);
			if (j) push(i, j - 1, k);
			if (j < ny - 1) push(i, j + 1, k);
			if (k) push(i, j, k - 1);
			if (k < nz - 1) push(i, j, k + 1);
		}
		// 球心能到的地方有一层边，离这层边 ball 远的就是布面
		std::vector<v3> rim;
		for (size_t z : go) {
			int i = z % Y, j = (z / Y) % ny, k = (int)(z / Z);
			if (!i || !j || !k || i == nx - 1 || j == ny - 1 || k == nz - 1) continue;
			if (out[z - 1] && out[z + 1] && out[z - Y] && out[z + Y] && out[z - Z] && out[z + Z]) continue;
			v3 g = V(D[z + 1] - D[z - 1], D[z + Y] - D[z - Y], D[z + Z] - D[z - Z]); float l = len(g);
			v3 p = o + V((float)i, (float)j, (float)k) * h;
			if (l > 1e-6f) p = p - g * (clampf(D[z] - R, 0.0f, h) / l);
			rim.push_back(p);
		}
		F.assign(N, 1e9f);
		const float see = ball + 2.0f * h;
		std::vector<std::vector<int>> slab_(nz);
		for (int t = 0; t < (int)rim.size(); t++) for (int k = std::max(0, (int)((rim[t].z - see - o.z) / h)); k <= std::min(nz - 1, (int)((rim[t].z + see - o.z) / h) + 1); k++) slab_[k].push_back(t);
		#pragma omp parallel for schedule(dynamic, 1)
		for (int k = 0; k < nz; k++) {
			for (int t : slab_[k]) {
				v3 p = rim[t];
				int i0 = std::max(0, (int)((p.x - see - o.x) / h)), i1 = std::min(nx - 1, (int)((p.x + see - o.x) / h) + 1), j0 = std::max(0, (int)((p.y - see - o.y) / h)), j1 = std::min(ny - 1, (int)((p.y + see - o.y) / h) + 1);
				for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { v3 e = o + V(i * h, j * h, k * h) - p; float d = dot(e, e); float& f = F[at_(i, j, k)]; if (d < f) f = d; }
			}
			for (size_t z = at_(0, 0, k); z < at_(0, 0, k) + Z; z++) F[z] = out[z] ? D[z] - th : ball - std::min(F[z] < 1e8f ? std::sqrt(F[z]) : see, see);
		}
	}
	// 离布面多远；u、v 是落在布上哪儿
	float at(v3 p, float* u, float* v) const {
		v3 e = (p - o) * (1.0f / h);
		int i = (int)std::floor(e.x), j = (int)std::floor(e.y), k = (int)std::floor(e.z);
		*u = *v = 0;
		if (i < 0 || j < 0 || k < 0 || i + 1 >= nx || j + 1 >= ny || k + 1 >= nz) {                    // 盒子外头：至少离盒子这么远
			v3 q = V(std::fmax(std::fmax(o.x - p.x, p.x - o.x - (nx - 1) * h), 0.0f), std::fmax(std::fmax(o.y - p.y, p.y - o.y - (ny - 1) * h), 0.0f), std::fmax(std::fmax(o.z - p.z, p.z - o.z - (nz - 1) * h), 0.0f));
			return len(q) + 0.008f;
		}
		float x = e.x - i, y = e.y - j, z = e.z - k;
		const float* q = &F[at_(i, j, k)]; const size_t Y = nx, Z = (size_t)nx * ny;
		float d = mix(mix(mix(q[0], q[1], x), mix(q[Y], q[Y + 1], x), y), mix(mix(q[Z], q[Z + 1], x), mix(q[Z + Y], q[Z + Y + 1], x), y), z);
		if (d > 0.008f || d < -0.008f) return d;
		if (soft) {                                                    // 直着连格子，光一擦一鳞一鳞的；换成二次的曲线，面就顺了
			int a = (int)std::floor(e.x + 0.5f), b = (int)std::floor(e.y + 0.5f), c = (int)std::floor(e.z + 0.5f);
			if (a > 0 && b > 0 && c > 0 && a + 1 < nx && b + 1 < ny && c + 1 < nz) {
				auto w = [](float t, float* o_) { o_[0] = 0.5f * sqr(0.5f - t); o_[1] = 0.75f - t * t; o_[2] = 0.5f * sqr(0.5f + t); };
				float X[3], Y_[3], Z_[3]; w(e.x - a, X); w(e.y - b, Y_); w(e.z - c, Z_); d = 0;
				for (int r = 0; r < 3; r++) for (int m = 0; m < 3; m++) { const float* l = &F[at_(a - 1, b + m - 1, c + r - 1)]; d += Z_[r] * Y_[m] * (X[0] * l[0] + X[1] * l[1] + X[2] * l[2]); }
			}
		}
		int seen[8], ns = 0; float best = 1e9f;
		for (int c = 0; c < 8; c++) {
			int t = who[at_(i + (c & 1), j + (c >> 1 & 1), k + (c >> 2))];
			bool dup = t < 0; for (int m = 0; m < ns; m++) if (seen[m] == t) dup = true;
			if (dup) continue;
			seen[ns++] = t;
			float a, b, g = gap(p, T[t], &a, &b);
			if (g < best) { best = g; *u = a; *v = b; }
		}
		return d;
	}
	bool put_in(FILE* f) const { size_t n[2] = {T.size(), who.size()}; std::fwrite(&o, sizeof o, 1, f); std::fwrite(&h, 4, 2, f); std::fwrite(&nx, 4, 3, f); std::fwrite(n, sizeof n[0], 2, f); std::fwrite(T.data(), sizeof(tri), n[0], f); std::fwrite(who.data(), 4, n[1], f); return std::fwrite(F.data(), 4, n[1], f) == n[1]; }
	bool take_out(FILE* f) { size_t n[2] = {0, 0}, ok = std::fread(&o, sizeof o, 1, f) + std::fread(&h, 4, 2, f) + std::fread(&nx, 4, 3, f) + std::fread(n, sizeof n[0], 2, f); if (ok != 8) return false; T.resize(n[0]); who.resize(n[1]); F.resize(n[1]); return std::fread(T.data(), sizeof(tri), n[0], f) == n[0] && std::fread(who.data(), 4, n[1], f) == n[1] && std::fread(F.data(), 4, n[1], f) == n[1]; }
};
static woven CLOTH_;
