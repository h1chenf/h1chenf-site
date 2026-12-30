// 高低图快看：不走网格，直接一条线一条线打到坡面上，按片子里的光（右后上方来）上灰，带影子、带洼处的暗。用法 land 出图 中心x 中心y 中心t 视野 宽 高 偏转度
// 大东西先 #define LAND_HALF 半宽、LAND_T0/T1 前后、LAND_K 放大几倍（步子跟着放大）
// 水边的件底在水面底下，跑的时候前头写 LOW=1
#include <cstdio>
#include <cstdlib>
#ifndef LAND_HALF
#define LAND_HALF 8.38f
#define LAND_T0 -1.05f
#define LAND_T1 9.4f
#define LAND_K 1.0f
#endif
#ifndef LAND_LOW
#define LAND_LOW 0.0f
#endif
int main(int c, char** v) {
	const float cx = atof(v[2]), cy = atof(v[3]), ct = atof(v[4]), view = atof(v[5]); const int W = atoi(v[6]), H = atoi(v[7]); const float yaw = c > 8 ? atof(v[8]) * 0.0174533f : 0, D = view / 2 / 0.17633f, K = LAND_K;
	std::vector<unsigned char> im(W * H * 3); LAND();
	const v3 at = V(cx, cy, -ct), fwd = V(-std::sin(yaw), 0, -std::cos(yaw)), rt = V(std::cos(yaw), 0, -std::sin(yaw)), eye = at - fwd * D;
	auto top = [](v3 p) { return std::fabs(p.x) > LAND_HALF || -p.z > LAND_T1 || -p.z < LAND_T0 ? LAND_LOW : std::fmax(land(p.x, -p.z), LAND_LOW); };
	#pragma omp parallel for schedule(dynamic, 4)
	for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
		const v3 d = norm(fwd + rt * ((x + 0.5f - W * 0.5f) / H * 2 * 0.17633f) + V(0, 1, 0) * (-(y + 0.5f - H * 0.5f) / H * 2 * 0.17633f)); float s = D - (LAND_T1 - LAND_T0) * 1.3f, g = 0.42f; bool hit = false;
		for (; s < D + (LAND_T1 - LAND_T0) * 1.1f;) { const v3 p = eye + d * s; if (p.y < LAND_LOW - 0.05f * K) break; const float e = p.y - top(p); if (e < 0.004f * K) { hit = true; break; } s += std::fmax(0.010f * K, std::fmin(e * 0.42f, 0.5f * K)); }
		if (hit) { const v3 p = eye + d * s; const float e = 0.022f * K; const v3 n = norm(V(top(p - V(e, 0, 0)) - top(p + V(e, 0, 0)), 2 * e, top(p - V(0, 0, e)) - top(p + V(0, 0, e))));
			float ao = 0; for (int k = 0; k < 16; k++) { const float a = k * 0.3927f, r = (0.12f + 0.14f * (k % 4)) * K; ao += sat((top(p + V(std::cos(a) * r, 0, std::sin(a) * r)) - p.y) / r * 0.8f); } ao = 1 - ao / 16;
			float sh = 1; for (float q = 0.05f * K; q < 8 * K; q += 0.05f * K) { const v3 o = p + n * (0.02f * K) + SUN * q; if (o.y < top(o)) { sh = 0; break; } }
			const float a = 0.33f; g = a * (0.30f * (0.55f + 0.45f * n.y) * ao * ao + 2.1f * std::fmax(0.0f, dot(n, SUN)) * sh); }
		const int o = (int)(255 * std::pow(sat(g), 1 / 2.2f)); unsigned char* q = &im[(y * W + x) * 3]; q[0] = q[1] = q[2] = o;
	}
	FILE* f = fopen(v[1], "wb"); fprintf(f, "P6\n%d %d\n255\n", W, H); fwrite(im.data(), 1, im.size(), f); fclose(f);
}
