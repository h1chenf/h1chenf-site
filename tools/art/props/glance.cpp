// 快看：把成品（或粗烘）的件直接画出来，不开引擎。g++ -O3 -march=native -fopenmp -shared -fPIC
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cstring>
struct v3 { float x, y, z; };
static v3 operator+(v3 a, v3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static v3 operator-(v3 a, v3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static v3 operator*(v3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static v3 cross(v3 a, v3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static v3 norm(v3 a) { float l = std::sqrt(dot(a, a)); return a * (1.0f / std::max(l, 1e-12f)); }
struct tex { const uint8_t* p; int w, h; };
static v3 pick(const tex& t, float u, float v) {              // 双线性
	float x = u * t.w - 0.5f, y = v * t.h - 0.5f; int x0 = (int)std::floor(x), y0 = (int)std::floor(y); float fx = x - x0, fy = y - y0; v3 s = {0, 0, 0};
	for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) { int a = std::clamp(x0 + i, 0, t.w - 1), b = std::clamp(y0 + j, 0, t.h - 1); const uint8_t* q = t.p + 3 * ((size_t)b * t.w + a); float w = (i ? fx : 1 - fx) * (j ? fy : 1 - fy) / 255.0f; s = s + v3{(float)q[0], (float)q[1], (float)q[2]} * w; }
	return s;
}
// 画一遍：每个像素记深度、三角、重心
static void raster(const std::vector<v3>& S, const int* F, int nf, int W, int H, std::vector<float>& Z, std::vector<int>& I, bool cull) {
	Z.assign((size_t)W * H, 1e30f); I.assign((size_t)W * H, -1);
	#pragma omp parallel for schedule(static)
	for (int band = 0; band < 64; band++) {
		int y0b = H * band / 64, y1b = H * (band + 1) / 64;
		for (int f = 0; f < nf; f++) {
			v3 a = S[F[3 * f]], b = S[F[3 * f + 1]], c = S[F[3 * f + 2]]; if (a.z <= 0 || b.z <= 0 || c.z <= 0) continue;
			float A = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x); if (std::fabs(A) < 1e-9f) continue; if (cull && A > 0) continue;
			int x0 = std::max(0, (int)std::floor(std::min({a.x, b.x, c.x}))), x1 = std::min(W - 1, (int)std::ceil(std::max({a.x, b.x, c.x}))), y0 = std::max(y0b, (int)std::floor(std::min({a.y, b.y, c.y}))), y1 = std::min(y1b - 1, (int)std::ceil(std::max({a.y, b.y, c.y})));
			for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
				float px = x + 0.5f, py = y + 0.5f, w1 = ((px - a.x) * (c.y - a.y) - (py - a.y) * (c.x - a.x)) / A, w2 = ((b.x - a.x) * (py - a.y) - (b.y - a.y) * (px - a.x)) / A, w0 = 1 - w1 - w2;
				if (w0 < 0 || w1 < 0 || w2 < 0) continue;
				float z = w0 * a.z + w1 * b.z + w2 * c.z; size_t k = (size_t)y * W + x; if (z < Z[k]) Z[k] = z, I[k] = f;
			}
		}
	}
}
extern "C" void look(int nv, const float* V_, const float* N_, const float* T_, const float* U, int nf, const int* F, const uint8_t* alb, const uint8_t* nor, const uint8_t* arm, int tw, int th,
	const float* eye_, const float* right_, const float* up_, const float* fwd_, float half, int W, int H, const float* L_, float sun, float amb, int mode, float* out) {
	const v3 *V = (const v3*)V_, *N = (const v3*)N_; const v3 eye = *(v3*)eye_, R = *(v3*)right_, P = *(v3*)up_, D = *(v3*)fwd_, L = norm(*(v3*)L_);
	std::vector<v3> S(nv); const float f = H * 0.5f / half;
	for (int i = 0; i < nv; i++) { v3 q = V[i] - eye; float z = dot(q, D); S[i] = {W * 0.5f + dot(q, R) / z * f, H * 0.5f - dot(q, P) / z * f, z}; }
	std::vector<float> Z; std::vector<int> I; raster(S, F, nf, W, H, Z, I, false);
	// 影子：从光那头正着画一遍
	const v3 a = norm(cross(L, std::fabs(L.y) > 0.9f ? v3{1, 0, 0} : v3{0, 1, 0})), b = cross(a, L); std::vector<v3> Q(nv); float lo[3] = {1e9f, 1e9f, 1e9f}, hi[3] = {-1e9f, -1e9f, -1e9f};
	for (int i = 0; i < nv; i++) { Q[i] = {dot(V[i], a), dot(V[i], b), -dot(V[i], L)}; const float* q = &Q[i].x; for (int k = 0; k < 3; k++) lo[k] = std::min(lo[k], q[k]), hi[k] = std::max(hi[k], q[k]); }
	const int M = 3072; const float s = M / (1.02f * std::max(hi[0] - lo[0], hi[1] - lo[1])); for (v3& q : Q) q = {(q.x - lo[0]) * s + 4, (q.y - lo[1]) * s + 4, q.z - lo[2] + 1.0f};
	std::vector<float> SZ; std::vector<int> SI; raster(Q, F, nf, M, M, SZ, SI, false);
	const tex A = {alb, tw, th}, B = {nor, tw, th}, C = {arm, tw, th};
	#pragma omp parallel for schedule(dynamic, 8)
	for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
		size_t k = (size_t)y * W + x; int t = I[k]; if (t < 0) { out[k] = -1; continue; }
		const int *q = F + 3 * t; v3 d = norm(D + R * ((x + 0.5f - W * 0.5f) / f) - P * ((y + 0.5f - H * 0.5f) / f)); v3 p0 = V[q[0]], e1 = V[q[1]] - p0, e2 = V[q[2]] - p0, h = cross(d, e2), o = eye - p0; float det = dot(e1, h); if (std::fabs(det) < 1e-14f) { out[k] = 0; continue; }
		float u = dot(o, h) / det; v3 r = cross(o, e1); float v = dot(d, r) / det, w = 1 - u - v, tt = dot(e2, r) / det; v3 p = eye + d * tt;
		float tu = U[2 * q[0]] * w + U[2 * q[1]] * u + U[2 * q[2]] * v, tv = U[2 * q[0] + 1] * w + U[2 * q[1] + 1] * u + U[2 * q[2] + 1] * v;
		v3 n = norm(N[q[0]] * w + N[q[1]] * u + N[q[2]] * v), tn = pick(B, tu, tv) * 2.0f - v3{1, 1, 1}; const float* T0 = T_ + 4 * q[0]; const float *T1 = T_ + 4 * q[1], *T2 = T_ + 4 * q[2];
		v3 tg = {T0[0] * w + T1[0] * u + T2[0] * v, T0[1] * w + T1[1] * u + T2[1] * v, T0[2] * w + T1[2] * u + T2[2] * v}; tg = norm(tg - n * dot(tg, n)); v3 bt = cross(n, tg) * T0[3];
		if (mode != 3) n = norm(tg * tn.x + bt * tn.y + n * std::max(tn.z, 0.05f));
		v3 c = pick(A, tu, tv), m = pick(C, tu, tv); float al = c.x * 0.299f + c.y * 0.587f + c.z * 0.114f; al = std::pow(al, 2.2f);
		v3 sp = {(dot(p, a) - lo[0]) * s + 4, (dot(p, b) - lo[1]) * s + 4, -dot(p, L) - lo[2] + 1.0f}; float lit = 0; int cnt = 0;
		for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { int X = (int)sp.x + i, Y = (int)sp.y + j; if (X < 0 || Y < 0 || X >= M || Y >= M) { lit += 1; cnt++; continue; } lit += SZ[(size_t)Y * M + X] > sp.z - 0.03f ? 1.0f : 0.0f; cnt++; }
		lit /= cnt; float nl = std::max(dot(n, L), 0.0f), sky = 0.55f + 0.45f * n.y;
		if (mode == 1) out[k] = al; else if (mode == 2) out[k] = 0.5f + 0.5f * dot(n, norm(L + R * 0.0f)); else if (mode == 4) out[k] = m.z; else if (mode == 5) out[k] = m.x;
		else { v3 hv = norm(L - d); float ro = std::max(m.y, 0.08f), a2 = ro * ro * ro * ro, nh = std::max(dot(n, hv), 0.0f), dn = nh * nh * (a2 - 1) + 1, sp_ = a2 / (3.1416f * dn * dn) * 0.04f / std::max(4 * std::max(dot(n, hv * 1.0f), 0.2f) * 0.5f, 0.05f); out[k] = (al * nl + sp_ * nl) * sun * lit + al * amb * sky * m.x; }
	}
}
