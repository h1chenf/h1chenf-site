// 给 ruin_seen.py 用：从好些个方向看过去，每个三角露出来多少。露不出来的（石头缝里头、荆条贴着石头的那一面）不用建，省下的面给看得见的圆条子
#include <algorithm>
#include <cmath>
#include <cstring>
#include <vector>
struct v3 { float x, y, z; };
static v3 V(float x, float y, float z) { return {x, y, z}; }
static float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static v3 cross(v3 a, v3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static v3 norm(v3 a) { float l = std::sqrt(dot(a, a)); return {a.x / l, a.y / l, a.z / l}; }

// nv 个点、nf 个三角、nd 个看过去的方向（从东西指向眼睛），一个像素 px 米。seen[f] 加上这个三角在所有方向里一共占了几个像素
extern "C" void seen(int nv, const float* v, int nf, const int* f, int nd, const float* dirs, float px, int* out) {
	#pragma omp parallel
	{
		std::vector<int> mine(nf, 0), id; std::vector<float> z;
		#pragma omp for schedule(dynamic, 1)
		for (int k = 0; k < nd; k++) {
			const v3 d = norm(V(dirs[k * 3], dirs[k * 3 + 1], dirs[k * 3 + 2])), r = norm(cross(V(0, 1, 0), d)), u = cross(d, r);
			float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f; std::vector<v3> p(nv);
			for (int i = 0; i < nv; i++) { const v3 a = V(v[i * 3], v[i * 3 + 1], v[i * 3 + 2]); p[i] = V(dot(a, r) / px, dot(a, u) / px, dot(a, d)); x0 = std::min(x0, p[i].x); x1 = std::max(x1, p[i].x); y0 = std::min(y0, p[i].y); y1 = std::max(y1, p[i].y); }
			const int w = (int)(x1 - x0) + 3, h = (int)(y1 - y0) + 3; id.assign((size_t)w * h, -1); z.assign((size_t)w * h, -1e9f);
			for (int t = 0; t < nf; t++) {
				v3 a = p[f[t * 3]], b = p[f[t * 3 + 1]], c = p[f[t * 3 + 2]];
				a.x -= x0 - 1; b.x -= x0 - 1; c.x -= x0 - 1; a.y -= y0 - 1; b.y -= y0 - 1; c.y -= y0 - 1;
				const float area = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y);
				if (std::fabs(area) < 1e-6f) continue;
				const int i0 = std::max(0, (int)std::floor(std::min({a.x, b.x, c.x}))), i1 = std::min(w - 1, (int)std::ceil(std::max({a.x, b.x, c.x}))), j0 = std::max(0, (int)std::floor(std::min({a.y, b.y, c.y}))), j1 = std::min(h - 1, (int)std::ceil(std::max({a.y, b.y, c.y})));
				for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) {
					const float X = i + 0.5f, Y = j + 0.5f, wa = ((b.x - X) * (c.y - Y) - (c.x - X) * (b.y - Y)) / area, wb = ((c.x - X) * (a.y - Y) - (a.x - X) * (c.y - Y)) / area, wc = 1.0f - wa - wb;
					if (wa < 0 || wb < 0 || wc < 0) continue;
					const float zz = wa * a.z + wb * b.z + wc * c.z; const size_t q = (size_t)j * w + i;
					if (zz > z[q]) { z[q] = zz; id[q] = area > 0 ? t : -1; }                 // 背对着的挡得住别人，自己不算看见
				}
			}
			for (int t : id) if (t >= 0) mine[t]++;
		}
		#pragma omp critical
		for (int t = 0; t < nf; t++) out[t] += mine[t];
	}
}
