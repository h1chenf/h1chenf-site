// 绳子上搭着的布，在风里一步一步算。点、绳子、布、夹子怎么摆由 drying.py 送进来，这里只管算，隔几步记一格。
// 布照真的来：织得紧，横竖拉不长；斜着能拽歪；不愿意打死弯；自己不穿自己。风照迎面多大使多大的劲，布往风里鼓、又带着自己的分量往回沉。
#include "core.hpp"
#include <algorithm>
#include <cstring>

struct sheet_ { int o, nx, ny; float s; };
static inline float rest_of(const sheet_& c, int a, int b) { return c.s * std::sqrt((float)(a * a + b * b)); }
// 裁过的布：披在人身上那样的，越往下越收。每个点四个数，往右、往上、两道斜的各该多长；不裁就空着，照格子算
static std::vector<float> CUT;
extern "C" void tailor(int n, const float* L) { CUT.assign(L, L + (size_t)n * 4); }
// 碰着木头、地面的时候蹭掉几成快慢，一根木桩一个数；不给就都是 0.05
static std::vector<float> GRIP;
extern "C" void grip(int n, const float* g) { GRIP.assign(g, g + n); }
// 开了线的一道缝：第 J 行和 J+1 行之间，从第 I 列往后是断开的。J 写负的就没有
static int SLIT_J = -1, SLIT_I = 0;
extern "C" void slit(int j, int i) { SLIT_J = j; SLIT_I = i; }
static inline bool torn(int i, int j, int n) { return SLIT_J >= 0 && i >= SLIT_I && j <= SLIT_J && j + n > SLIT_J; }      // 从第 j 行往上 n 行，跨没跨过去
// 两点之间拉着：push = 压短了也往外顶
static inline void link(v3* x, const float* w, int a, int b, float L, float give, bool push) {
	if (w[a] < 0 || w[b] < 0) return;                                  // 剪掉的地方（重量写负的）：没有布
	v3 e = x[b] - x[a]; float l = std::sqrt(dot(e, e)), W = w[a] + w[b]; if (W <= 0.0f || l < 1e-7f || (!push && l < L)) return;
	v3 g = e * ((l - L) / (l * (W + give))); x[a] = x[a] + g * w[a]; x[b] = x[b] - g * w[b];
}
// 三点弯：当中那点往两头的正中拉
static inline void bend(v3* x, const float* w, int a, int b, int c, float give) {
	if (w[a] < 0 || w[b] < 0 || w[c] < 0) return;
	v3 e = (x[a] + x[c]) * 0.5f - x[b]; float W = 0.25f * (w[a] + w[c]) + w[b]; if (W <= 0.0f) return;
	v3 g = e * (1.0f / (W + give)); x[a] = x[a] - g * (0.5f * w[a]); x[c] = x[c] - g * (0.5f * w[c]); x[b] = x[b] + g * w[b];
}

// SH: 每块布 起点、横几点、竖几点；SP: 格子多大、斜拉多软、弯多软（都是 米/牛）、吃风多少
// RO: 每根绳 起点、几点；RL: 每段多长。TI: 布上两点、绳上两点；TF: 布上偏多少、绳上偏多少、高出绳心多少、前后能挪多少
// DI/DL: 夹子夹着的两点最多离多远。CA: 木桩（两头、粗细）。GU: 阵风，每 gdt 秒一个数（米每秒）。WD: 风往哪边(3)、风头走多快、从哪儿起(x)、乱多少
extern "C" int sway(int n, float* X, const float* w, int ns, const int* SH, const float* SP, int nr, const int* RO, const float* RL, int nt, const int* TI, const float* TF, int nd, const int* DI, const float* DL,
	int nc, const float* CA, const float* GU, int ng, float gdt, const float* WD, float thick, float dt, float drag, int steps, int every, float* OUT) {
	std::vector<v3> x((v3*)X, (v3*)X + n), q = x, wv(n, V(0, 0, 0)), nrm(n, V(0, 0, 0)), fix(n, V(0, 0, 0)); std::vector<sheet_> S; std::vector<int> who(n, -1), pi_, pj_; std::vector<uint8_t> hits(n, 0);
	for (int s = 0; s < ns; s++) { S.push_back({SH[s * 3], SH[s * 3 + 1], SH[s * 3 + 2], SP[s * 4]}); for (int i = 0; i < S[s].nx * S[s].ny; i++) if (w[S[s].o + i] >= 0) who[S[s].o + i] = s; }
	const float k2 = 1.0f / (dt * dt), rho = 1.2f; v3 dir = V(WD[0], WD[1], WD[2]); const float front = WD[3], x0 = WD[4], messy = WD[5]; int rec = 0;
	const int H = 1 << 16; std::vector<int> head(H), next(n);
	for (int t = 0; t < steps; t++) {
		float T = t * dt;
		if (t % 10 == 0) for (int i = 0; i < n; i++) {                       // 每个点这会儿吹到多大的风
			v3 p = x[i]; float late = std::fabs(front) > 0.01f ? (p.x - x0) / front : 0.0f, u = (T - late) / gdt; u = clampf(u, 0.0f, ng - 1.001f); int k = (int)u; float U = mix(GU[k], GU[k + 1], u - k);
			v3 a = p - dir * (T * 2.6f); float g1 = gn(a * 1.15f, 911), g2 = gn(a * 2.4f + V(7, 0, 0), 912), g3 = gn(a * 2.4f + V(0, 9, 0), 913), g4 = gn(a * 1.7f + V(0, 0, 5), 914), g5 = gn(a * 5.0f, 915);
			wv[i] = dir * (U * (1.0f + messy * (1.1f * g1 + 0.5f * g5))) + V(g2, 0.7f * g3 + 0.25f, g4) * (U * messy * 0.9f);
		}
		for (const sheet_& c : S) {                                        // 吃风
			const float Cn = SP[(&c - &S[0]) * 4 + 3], A = c.s * c.s;
			for (int j = 0; j < c.ny; j++) for (int i = 0; i < c.nx; i++) {
				int m = c.o + j * c.nx + i, l = i ? m - 1 : m, r = i < c.nx - 1 ? m + 1 : m, d = j ? m - c.nx : m, u = j < c.ny - 1 ? m + c.nx : m; if (w[m] < 0) { nrm[m] = V(0, 0, 0); continue; } if (w[l] < 0) l = m; if (w[r] < 0) r = m; if (w[d] < 0 || torn(i, j - 1, 1)) d = m; if (w[u] < 0 || torn(i, j, 1)) u = m; v3 g = cross(x[r] - x[l], x[u] - x[d]); g = norm(g);
				float a = A * (i && i < c.nx - 1 ? 1.0f : 0.5f) * (j && j < c.ny - 1 ? 1.0f : 0.5f); v3 v = (x[m] - q[m]) * (1.0f / dt), e = wv[m] - v; float en = dot(e, g), el = len(e); v3 F = (g * (Cn * std::fabs(en) * en) + (e - g * en) * (0.06f * el)) * (0.5f * rho * a);
				nrm[m] = F * (w[m] * dt * dt);
			}
		}
		const float keep = 1.0f - drag * dt;
		for (int i = 0; i < n; i++) {
			v3 v = (x[i] - q[i]) * keep; float l = len(v), cap = thick * 0.5f; if (l > cap) v = v * (cap / l);
			q[i] = x[i]; if (w[i] > 0) x[i] = x[i] + v + V(0, -9.81f * dt * dt, 0) + (who[i] >= 0 ? nrm[i] : V(0, 0, 0));
		}
		bool back = t & 1;                                              // 来回换着方向走，布才不会往一边偏
		for (const sheet_& c : S) {
			const float* P = SP + (&c - &S[0]) * 4; const float sg = P[1] * k2, bg = P[2] * k2, L1 = c.s, L2 = rest_of(c, 1, 1); v3* X_ = x.data(); const float* W_ = w;
			for (int jj = 0; jj < c.ny; jj++) {
				int j = back ? c.ny - 1 - jj : jj;
				for (int ii = 0; ii < c.nx; ii++) {
					int i = back ? c.nx - 1 - ii : ii, m = c.o + j * c.nx + i; bool r = i + 1 < c.nx, u = j + 1 < c.ny;
					const float* E = CUT.empty() ? nullptr : &CUT[(size_t)m * 4];
					if (r) link(X_, W_, m, m + 1, E ? E[0] : L1, 0.0f, true);
					if (u && !torn(i, j, 1)) link(X_, W_, m, m + c.nx, E ? E[1] : L1, 0.0f, true);
					if (r && u && !torn(i, j, 1)) { link(X_, W_, m, m + c.nx + 1, E ? E[2] : L2, sg, true); link(X_, W_, m + 1, m + c.nx, E ? E[3] : L2, sg, true); }
					if (i + 2 < c.nx) bend(X_, W_, m, m + 1, m + 2, bg);
					if (j + 2 < c.ny && !torn(i, j, 2)) bend(X_, W_, m, m + c.nx, m + 2 * c.nx, bg);
					if (!(t & 1)) { if (i + 6 < c.nx) bend(X_, W_, m, m + 3, m + 6, bg * 81.0f); if (j + 6 < c.ny && !torn(i, j, 6)) bend(X_, W_, m, m + 3 * c.nx, m + 6 * c.nx, bg * 81.0f); }
				}
			}
		}
		for (int r = 0; r < nr; r++) { int o = RO[r * 2], c = RO[r * 2 + 1]; for (int it = 0; it < 3; it++) for (int k = 0; k + 1 < c; k++) { int a = o + ((it + t) & 1 ? c - 2 - k : k); link(x.data(), w, a, a + 1, RL[r], 0.0f, false); } for (int k = 0; k + 2 < c; k++) bend(x.data(), w, o + k, o + k + 1, o + k + 2, 0.02f * k2); }
		for (int i = 0; i < nt; i++) {                                     // 搭在绳上的那一道
			const int* a = TI + i * 4; const float* f = TF + i * 4; float ca = 1 - f[0], cb = f[0], cc = 1 - f[1], cd = f[1]; v3 e = x[a[0]] * ca + x[a[1]] * cb - (x[a[2]] * cc + x[a[3]] * cd) - V(0, f[2], 0), u = norm(x[a[3]] - x[a[2]]), h = norm(cross(u, V(0, 1, 0)));
			float z = dot(e, h); e = e - h * clampf(z, -f[3], f[3]); float W = w[a[0]] * ca * ca + w[a[1]] * cb * cb + w[a[2]] * cc * cc + w[a[3]] * cd * cd; if (W <= 0) continue; e = e * (1.0f / W);
			x[a[0]] = x[a[0]] - e * (w[a[0]] * ca); x[a[1]] = x[a[1]] - e * (w[a[1]] * cb); x[a[2]] = x[a[2]] + e * (w[a[2]] * cc); x[a[3]] = x[a[3]] + e * (w[a[3]] * cd);
		}
		for (int i = 0; i < nd; i++) link(x.data(), w, DI[i * 2], DI[i * 2 + 1], DL[i], 0.0f, false);
		const float reach = thick * 1.7f;                                  // 自己碰自己
		if (t % 10 == 0) {
			std::fill(head.begin(), head.end(), -1); pi_.clear(); pj_.clear(); auto key = [&](int a, int b, int c) { return (int)(hsh(a, b, c, 5) & (H - 1)); }; const float ir = 1.0f / reach;
			for (int i = 0; i < n; i++) if (who[i] >= 0) {
				int a = (int)std::floor(x[i].x * ir), b = (int)std::floor(x[i].y * ir), c = (int)std::floor(x[i].z * ir), seen[27], sn = 0; const sheet_& C = S[who[i]]; int ii = (i - C.o) % C.nx, ij = (i - C.o) / C.nx;
				for (int dz = -1; dz <= 1; dz++) for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
					int k = key(a + dx, b + dy, c + dz); bool dup = false; for (int z = 0; z < sn; z++) if (seen[z] == k) dup = true;
					if (dup) continue;
					seen[sn++] = k; for (int e = head[k]; e >= 0; e = next[e]) { if (who[e] == who[i]) { int ei = (e - C.o) % C.nx, ej = (e - C.o) / C.nx; if (std::abs(ei - ii) <= 3 && std::abs(ej - ij) <= 3) continue; } v3 g = x[e] - x[i]; if (dot(g, g) < reach * reach) { pi_.push_back(i); pj_.push_back(e); } }
				}
				int k = key(a, b, c); next[i] = head[k]; head[k] = i;
			}
		}
		if (!pi_.empty()) {
			for (size_t k = 0; k < pi_.size(); k++) { int a = pi_[k], b = pj_[k]; v3 e = x[b] - x[a]; float l2 = dot(e, e); if (l2 >= thick * thick || l2 < 1e-12f) continue; float l = std::sqrt(l2), W = w[a] + w[b]; if (W <= 0) continue; v3 g = e * ((thick - l) / (l * W)); fix[a] = fix[a] - g * w[a]; fix[b] = fix[b] + g * w[b]; if (hits[a] < 200) hits[a]++; if (hits[b] < 200) hits[b]++; }
			for (size_t k = 0; k < pi_.size(); k++) for (int m : {pi_[k], pj_[k]}) if (hits[m]) { v3 mv = fix[m] * (1.0f / std::fmax(1.0f, 0.55f * hits[m])); x[m] = x[m] + mv; v3 rel = x[m] - q[m]; float g2 = dot(mv, mv); if (g2 > 1e-16f) { v3 slide = rel - mv * (dot(rel, mv) / g2); q[m] = q[m] + slide * 0.04f; } fix[m] = V(0, 0, 0); hits[m] = 0; }
		}
		if (t % 2 == 0) {
			#pragma omp parallel for schedule(static) if (nc > 8)
			for (int i = 0; i < n; i++) if (who[i] >= 0 && w[i] > 0) for (int c = 0; c < nc; c++) {
				const float* C = CA + c * 8; v3 a = V(C[0], C[1], C[2]), b = V(C[4], C[5], C[6]), ab = b - a, e = x[i] - a; float L = dot(ab, ab), s = L > 1e-12f ? sat(dot(e, ab) / L) : 0.0f; e = e - ab * s; float R = mix(C[3], C[7], s) + thick * 0.5f, l2 = dot(e, e);
				if (l2 < R * R && l2 > 1e-10f) { float l = std::sqrt(l2); x[i] = x[i] + e * ((R - l) / l); q[i] = mix(q[i], x[i], c < (int)GRIP.size() ? GRIP[c] : 0.05f); }
			}
		}
		if (t % 3 == 0) for (const sheet_& c : S) for (int j = 0; j < c.ny; j++) for (int i = 0; i < c.nx; i++) {      // 布自己的筋骨：两个挨着的点快慢别差太多，才不抖
			int m = c.o + j * c.nx + i; for (int e : {i + 1 < c.nx ? m + 1 : -1, j + 1 < c.ny && !torn(i, j, 1) ? m + c.nx : -1}) if (e >= 0 && w[m] >= 0 && w[e] >= 0) { v3 d = ((x[e] - q[e]) - (x[m] - q[m])) * 0.045f; q[m] = q[m] - d; q[e] = q[e] + d; }
		}
		if ((t + 1) % every == 0) { std::memcpy(OUT + (size_t)rec * n * 3, x.data(), sizeof(v3) * n); rec++; }
	}
	std::memcpy(X, x.data(), sizeof(v3) * n); return rec;
}

// 把三角画到一张小图上看褶子：P 屏幕上的 x、y 和离镜头多远，A 每个点带的 k 个数，近的盖住远的
extern "C" void paint(int nt, const int* T, const float* P, const float* A, int k, int w, int h, float* Z, float* O) {
	for (int t = 0; t < nt; t++) {
		const float *a = P + T[t * 3] * 3, *b = P + T[t * 3 + 1] * 3, *c = P + T[t * 3 + 2] * 3; float ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); if (std::fabs(ar) < 1e-6f) continue;
		int x0 = std::max(0, (int)std::floor(std::min({a[0], b[0], c[0]}))), x1 = std::min(w - 1, (int)std::ceil(std::max({a[0], b[0], c[0]}))), y0 = std::max(0, (int)std::floor(std::min({a[1], b[1], c[1]}))), y1 = std::min(h - 1, (int)std::ceil(std::max({a[1], b[1], c[1]})));
		for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
			float px = x + 0.5f, py = y + 0.5f, u = ((px - a[0]) * (c[1] - a[1]) - (py - a[1]) * (c[0] - a[0])) / ar, v = ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])) / ar; if (u < -1e-4f || v < -1e-4f || u + v > 1.0001f) continue;
			float z = a[2] + (b[2] - a[2]) * u + (c[2] - a[2]) * v; size_t i = (size_t)y * w + x; if (z >= Z[i]) continue; Z[i] = z; for (int e = 0; e < k; e++) { float A0 = A[T[t * 3] * k + e]; O[i * k + e] = A0 + (A[T[t * 3 + 1] * k + e] - A0) * u + (A[T[t * 3 + 2] * k + e] - A0) * v; }
		}
	}
}

// 画贴图用的碎噪声：G 是一层层 64×64 的乱数格子，off 是每层错开多少
extern "C" void noise2(long n, const float* x, const float* y, int oct, const float* G, const float* off, float gain, float scale, float* out) {
	#pragma omp parallel for schedule(static)
	for (long i = 0; i < n; i++) {
		float s = 0, amp = 1, f = 1;
		for (int o = 0; o < oct; o++, amp *= gain, f *= 2) {
			float a = x[i] * f + off[o * 2], b = y[i] * f + off[o * 2 + 1], fa = std::floor(a), fb = std::floor(b), p = a - fa, q = b - fb; int c = (int)fa & 63, d = (int)fb & 63, c1 = (c + 1) & 63, d1 = (d + 1) & 63; const float* g = G + o * 4096;
			p = p * p * (3 - 2 * p); q = q * q * (3 - 2 * q); s += amp * ((g[d * 64 + c] * (1 - p) + g[d * 64 + c1] * p) * (1 - q) + (g[d1 * 64 + c] * (1 - p) + g[d1 * 64 + c1] * p) * q);
		}
		out[i] = s * scale;
	}
}
