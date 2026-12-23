// 把烘出来的光抹匀：同一块上的邻居，朝向越像、离得越近、亮度差得越少，分量越重。走几遍，步子一遍比一遍大。
// 编译：gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o spread.so spread.c -lm （smooth.py 会自己编）
#include <math.h>
#include <stdlib.h>
#include <string.h>

static float lum(const float *c) { return .2126f * c[0] + .7152f * c[1] + .0722f * c[2]; }
static float dot(const float *a, const float *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

// 冒尖的亮点压下来：同一块上周围 7x7（不算自己）的平均，加 over 倍的起伏，再亮就压到这里。
// 自己不能算进去：49 格里孤零零一个亮点，算进去最多只压得掉一半，抹开就是黑处的一颗星星。
void calm(const float *light, const int *island, int h, int w, float over, float *out) {
	memcpy(out, light, (long)h * w * 12);
#pragma omp parallel for schedule(dynamic, 16)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		const long i = (long)y * w + x;
		if (island[i] < 0) continue;
		double m = 0, s = 0;
		int c = 0;
		for (int v = y - 3; v <= y + 3; v++) for (int u = x - 3; u <= x + 3; u++) {
			if (u < 0 || v < 0 || u >= w || v >= h || (u == x && v == y)) continue;
			const long j = (long)v * w + u;
			if (island[j] != island[i]) continue;
			const double l = lum(light + 3 * j);
			m += l; s += l * l; c++;
		}
		if (c < 5) continue;
		m /= c;
		const double top = m + over * sqrt(fmax(s / c - m * m, 0)), l = lum(light + 3 * i);
		if (l > top) for (int k = 0; k < 3; k++) out[3 * i + k] *= (float)(top / l);
	}
}

// light：高*宽*3，已经除掉底色   normal：朝向   place：在模型上的位置，一格是 1   island：哪一块，-1 是空的
// sharp：朝向差多少就不算数   reach：多远   keep：亮度差几倍噪点就不算数
void spread(const float *light, const float *normal, const float *place, const int *island, int h, int w, int turns, float sharp, float reach, float keep, float *out) {
	const long n = (long)h * w;
	static const float K[3] = {.375f, .25f, .0625f};
	float *a = malloc(n * 12), *b = malloc(n * 12), *va = malloc(n * 4), *vb = malloc(n * 4);
	memcpy(a, light, n * 12);
#pragma omp parallel for schedule(dynamic, 16)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { // 先量每处噪点有多大
		const long i = (long)y * w + x;
		double m = 0, s = 0, c = 0;
		va[i] = 0;
		if (island[i] < 0) continue;
		for (int v = y - 3; v <= y + 3; v++) for (int u = x - 3; u <= x + 3; u++) {
			if (u < 0 || v < 0 || u >= w || v >= h) continue;
			const long j = (long)v * w + u;
			if (island[j] != island[i] || dot(normal + 3 * i, normal + 3 * j) < .8f) continue;
			const float l = lum(light + 3 * j);
			m += l; s += l * l; c += 1;
		}
		if (c > 0) { m /= c; s /= c; va[i] = (float)fmax(s - m * m, 1e-8); }
	}
	for (int t = 0; t < turns; t++) {
		const int step = 1 << t;
#pragma omp parallel for schedule(dynamic, 16)
		for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
			const long i = (long)y * w + x;
			memcpy(b + 3 * i, a + 3 * i, 12);
			vb[i] = 0;
			if (island[i] < 0) continue;
			float s = 0, c = 0;
			for (int v = -1; v <= 1; v++) for (int u = -1; u <= 1; u++) {
				if (x + u < 0 || y + v < 0 || x + u >= w || y + v >= h) continue;
				const long j = i + (long)v * w + u;
				if (island[j] != island[i]) continue;
				const float k = (u ? 1 : 2) * (v ? 1 : 2);
				s += k * va[j]; c += k;
			}
			const float noise = sqrtf(s / c) * keep + 1e-4f, here = lum(a + 3 * i);
			double r[3] = {0, 0, 0}, sum = 0, var = 0;
			for (int v = -2; v <= 2; v++) for (int u = -2; u <= 2; u++) {
				const int xx = x + u * step, yy = y + v * step;
				if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue;
				const long j = (long)yy * w + xx;
				if (island[j] != island[i]) continue;
				const float facing = dot(normal + 3 * i, normal + 3 * j);
				if (facing <= 0) continue;
				float d = 0;
				for (int k = 0; k < 3; k++) { const float e = place[3 * i + k] - place[3 * j + k]; d += e * e; }
				const float k = K[abs(u)] * K[abs(v)] * powf(facing, sharp) * expf(-d / (2 * reach * reach * step * step) - (t ? fabsf(lum(a + 3 * j) - here) / noise : 0));
				for (int q = 0; q < 3; q++) r[q] += k * a[3 * j + q];
				sum += k; var += (double)k * k * va[j];
			}
			if (sum > 0) { for (int q = 0; q < 3; q++) b[3 * i + q] = r[q] / sum; vb[i] = var / (sum * sum); }
		}
		float *q = a; a = b; b = q;
		q = va; va = vb; vb = q;
	}
	memcpy(out, a, n * 12);
	free(a); free(b); free(va); free(vb);
}
