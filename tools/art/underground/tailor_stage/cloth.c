// 一块布怎么垂、怎么甩：点和点之间拉着线，一小步一小步往前推（XPBD）。cloth.py 编译、调用。
// 一次推一格画面，里头分成 subs 小步。单位：米、秒；Z 朝上。
#include <math.h>
#include <omp.h>
#include <stdlib.h>
#include <string.h>
typedef float f;
#define PAR _Pragma("omp parallel for schedule(static)")

typedef struct {
	int n, nc, ncol, npin, subs, nx, nz, nb;
	f dt, floor, rub, thick, reach, fast, cling, air, slip, g;            // thick：两层布隔多远；reach：多近算邻居；fast：最快每秒几米
	f fx0, fz0, fcell;            // 前后不许过的两张高度图：左下角、一格几米
	f ring[10];                   // 绑带：这一格开头的 x y z 横半径 纵半径，结尾的五个；横半径 <= 0 就是没有
	f band, bite, grip, now, twist;            // 绳子上下多宽的布归它勒、一小步收回几成、一小步往绳子的高度拉几成、绳子收到几成、勒住的这一把一秒拧几弧度
	f turn[2], axis[2], lift[2];  // 身子转到多少度、绕着哪儿转、提起几米（开头、结尾）
	f wall;                       // 台中央那条线：过不去
	f gust[3];
} Set;

static inline f lerp(f a, f b, f t) { return a + (b - a) * t; }
static inline f field(const f *H, const Set *s, f x, f z) {
	f u = (x - s->fx0) / s->fcell, v = (z - s->fz0) / s->fcell;
	u = u < 0 ? 0 : u > s->nx - 1.001f ? s->nx - 1.001f : u;
	v = v < 0 ? 0 : v > s->nz - 1.001f ? s->nz - 1.001f : v;
	int i = (int)u, j = (int)v;
	u -= i, v -= j;
	const f *q = H + j * s->nx + i;
	return lerp(lerp(q[0], q[1], u), lerp(q[s->nx], q[s->nx + 1], u), v);
}

// 谁挨着谁：格子一格 = cell。每个点最多记 K 个邻居
#define K 40
static void near_(int n, const f *x, f cell, f reach, const int *island, int *cnt, int *who) {
	int T = 1; while (T < n * 2) T <<= 1;
	int *head = malloc(sizeof(int) * (T + 1)), *item = malloc(sizeof(int) * n), *key = malloc(sizeof(int) * n);
	memset(head, 0, sizeof(int) * (T + 1));
#define H(a, b, c) (((unsigned)((a) * 92837111) ^ (unsigned)((b) * 689287499) ^ (unsigned)((c) * 283923481)) & (T - 1))
	for (int i = 0; i < n; i++) { key[i] = H((int)floorf(x[i * 3] / cell), (int)floorf(x[i * 3 + 1] / cell), (int)floorf(x[i * 3 + 2] / cell)); head[key[i] + 1]++; }
	for (int i = 0; i < T; i++) head[i + 1] += head[i];
	int *at = malloc(sizeof(int) * T); memcpy(at, head, sizeof(int) * T);
	for (int i = 0; i < n; i++) item[at[key[i]]++] = i;
	f r2 = reach * reach;
	PAR for (int i = 0; i < n; i++) {
		int c = 0, X = (int)floorf(x[i * 3] / cell), Y = (int)floorf(x[i * 3 + 1] / cell), Z = (int)floorf(x[i * 3 + 2] / cell);
		int seen[27], ns = 0;
		for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) for (int d = -1; d <= 1; d++) {
			int h = H(X + a, Y + b, Z + d), dup = 0;
			for (int q = 0; q < ns; q++) dup |= seen[q] == h;
			if (dup) continue;
			seen[ns++] = h;
			for (int q = head[h]; q < head[h + 1] && c < K; q++) {
				int j = item[q];
				if (j == i || island[i] < 0 || island[j] < 0) continue;            // 撕掉了的点（-1）不算
				f dx = x[j * 3] - x[i * 3], dy = x[j * 3 + 1] - x[i * 3 + 1], dz = x[j * 3 + 2] - x[i * 3 + 2];
				if (dx * dx + dy * dy + dz * dz < r2) who[i * K + c++] = j;
			}
		}
		cnt[i] = c;
	}
	free(head), free(item), free(key), free(at);
}

// body：身子一圈圈的椭圆，每圈 z cx cy a b，从低到高；home：摊平的时候每个点在哪，本来就挨着的不互相推；hug：一小步往捏好的样子 shape（跟着身子转）收回几成，0 就是随它；cord：每个点在穿绳的那条线下头几米，when：绳子收到几成轮到它；ij：一根线连着哪两个点，按颜色排好，同色的互不相干
void frame(const Set *s, f *x, f *v, const f *w, const int *col, const int *ij, const f *rest, const f *soft, const int *pin, const f *pa, const f *pb, const int *side, const int *island, const f *lo, const f *hi, const f *body, const f *home, const f *hug, const f *shape, const f *cord, const f *when) {
	int n = s->n; f h = s->dt / s->subs, ih = 1 / h, top = s->fast;
	f *p = malloc(sizeof(f) * n * 3), *nrm = calloc(n * 3, sizeof(f)), *fix = malloc(sizeof(f) * n * 3);
	int *cnt = malloc(sizeof(int) * n), *who = malloc(sizeof(int) * n * K);
	int ring = s->ring[3] > 0;
	f *tight = malloc(sizeof(f) * n);            // 勒着的地方布挤得更紧
	PAR for (int i = 0; i < n; i++) { f e = cord[i] / s->band; tight[i] = ring && s->now > when[i] && fabsf(e) < 1 ? 1 - .55f * (1 - e * e) : 1; }
	if (s->thick > 0) near_(n, x, s->reach * 1.05f, s->reach, island, cnt, who);
	PAR for (int i = 0; i < n; i++) {
		const int *q = side + i * 4; f a[3], b[3];
		for (int k = 0; k < 3; k++) a[k] = x[q[1] * 3 + k] - x[q[0] * 3 + k], b[k] = x[q[3] * 3 + k] - x[q[2] * 3 + k];
		f c[3] = {a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]}, l = sqrtf(c[0] * c[0] + c[1] * c[1] + c[2] * c[2]) + 1e-9f;
		for (int k = 0; k < 3; k++) nrm[i * 3 + k] = c[k] / l;
	}
	f kn = expf(-s->air * h), kt = expf(-s->slip * h);
	for (int t = 0; t < s->subs; t++) {
		f u = (t + 1.f) / s->subs, u0 = (f)t / s->subs;
		PAR for (int i = 0; i < n; i++) {
			f *q = v + i * 3, *m = nrm + i * 3;
			if (w[i] > 0) {
				f r[3]; for (int k = 0; k < 3; k++) r[k] = q[k] - s->gust[k];
				f d = r[0] * m[0] + r[1] * m[1] + r[2] * m[2];
				for (int k = 0; k < 3; k++) q[k] = s->gust[k] + (r[k] - d * m[k]) * kt + d * m[k] * kn;
				q[2] -= s->g * h;
				f l = sqrtf(q[0] * q[0] + q[1] * q[1] + q[2] * q[2]); if (l > top) for (int k = 0; k < 3; k++) q[k] *= top / l;
			}
			for (int k = 0; k < 3; k++) { p[i * 3 + k] = x[i * 3 + k]; if (w[i] > 0) x[i * 3 + k] += q[k] * h; }
		}
		for (int i = 0; i < s->npin; i++) for (int k = 0; k < 3; k++) x[pin[i] * 3 + k] = lerp(pa[i * 3 + k], pb[i * 3 + k], u), p[pin[i] * 3 + k] = lerp(pa[i * 3 + k], pb[i * 3 + k], u0);
		for (int c = 0; c < s->ncol; c++) {
			PAR for (int q = col[c]; q < col[c + 1]; q++) {
				int i = ij[q * 2], j = ij[q * 2 + 1]; f *a = x + i * 3, *b = x + j * 3, d[3] = {b[0] - a[0], b[1] - a[1], b[2] - a[2]}, l = sqrtf(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]) + 1e-9f, ww = w[i] + w[j];
				if (ww == 0 || (soft[q] < 0 && l < rest[q])) continue;            // 负的：只管不许拉长，挤到一起随它
				f k = (l - rest[q]) / ((ww + fabsf(soft[q]) * ih * ih) * l);
				for (int e = 0; e < 3; e++) a[e] += w[i] * k * d[e], b[e] -= w[j] * k * d[e];
			}
		}
		if (s->thick > 0) {            // 布和布不穿：太近的推开，顺带互相蹭着
			PAR for (int i = 0; i < n; i++) {
				f o[3] = {0, 0, 0}; int hit = 0;
				if (w[i] > 0) for (int q = 0; q < cnt[i]; q++) {
					int j = who[i * K + q]; f d[3] = {x[i * 3] - x[j * 3], x[i * 3 + 1] - x[j * 3 + 1], x[i * 3 + 2] - x[j * 3 + 2]}, l2 = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
					if (l2 >= s->thick * s->thick || l2 < 1e-12f) continue;
					f l = sqrtf(l2), want = s->thick * (tight[i] < tight[j] ? tight[i] : tight[j]); if (l >= want) continue;
					if (island[i] == island[j]) { const f *a = home + i * 3, *b = home + j * 3; f m = .95f * sqrtf((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2])); if (m < want) want = m; if (l >= want) continue; }
					f k = (want - l) / l * w[i] / (w[i] + w[j]);
					for (int e = 0; e < 3; e++) o[e] += k * d[e] + s->cling * .5f * ((x[j * 3 + e] - p[j * 3 + e]) - (x[i * 3 + e] - p[i * 3 + e]));
					hit++;
				}
				f k = hit > 2 ? 2.f / hit : 1; for (int e = 0; e < 3; e++) fix[i * 3 + e] = o[e] * k;
			}
			PAR for (int i = 0; i < n * 3; i++) x[i] += fix[i];
		}
		f cx = 0, cy = 0, cz = 0, ra = 0, rb = 0;
		if (ring) cx = lerp(s->ring[0], s->ring[5], u), cy = lerp(s->ring[1], s->ring[6], u), cz = lerp(s->ring[2], s->ring[7], u), ra = lerp(s->ring[3], s->ring[8], u), rb = lerp(s->ring[4], s->ring[9], u);
		f an = lerp(s->turn[0], s->turn[1], u), an0 = lerp(s->turn[0], s->turn[1], u0), ca = cosf(an), sa = sinf(an), da = an - an0, up = lerp(s->lift[0], s->lift[1], u);
		PAR for (int i = 0; i < n; i++) if (w[i] > 0) {
			f *q = x + i * 3, *o = p + i * 3;
			if (ring && s->now > when[i]) {
				f e = cord[i] / s->band;
				if (fabsf(e) < 1) {
					f in = (1 - e * e) * fminf((s->now - when[i]) * 14, 1), grow = 1 + .6f * e * e, X = (q[0] - cx) / (ra * grow), Y = (q[1] - cy) / (rb * grow), l = sqrtf(X * X + Y * Y), most = 3 * h;
					if (l > 1) { f k = 1 - s->bite * in * (1 - 1 / l); q[0] = cx + (q[0] - cx) * k; q[1] = cy + (q[1] - cy) * k; }
					f w = s->twist * h * in, X0 = q[0] - cx, Y0 = q[1] - cy; q[0] -= w * Y0; q[1] += w * X0;
					f d = s->grip * in * (cz - .92f * cord[i] - q[2]); q[2] += d > most ? most : d < -most ? -most : d;
				}
			}
			if (hug[i] > 0) {
				const f *g = shape + i * 3; f a = hug[i];
				q[0] += a * (s->axis[0] + ca * g[0] - sa * g[1] - q[0]); q[1] += a * (s->axis[1] + sa * g[0] + ca * g[1] - q[1]); q[2] += a * (g[2] + up - q[2]);
			}
			if (s->nb > 1) {            // 身子：转到它自己那边去，看这一圈有多粗
				f z = q[2] - up; const f *B = body; int m = s->nb;
				if (z > B[0] && z < B[(m - 1) * 5]) {
					int a = 0, b = m - 1; while (b - a > 1) { int c = (a + b) / 2; if (B[c * 5] <= z) a = c; else b = c; }
					f e = (z - B[a * 5]) / (B[b * 5] - B[a * 5]), R[4]; for (int k = 0; k < 4; k++) R[k] = lerp(B[a * 5 + 1 + k], B[b * 5 + 1 + k], e);
					f dx = q[0] - s->axis[0], dy = q[1] - s->axis[1], X = ca * dx + sa * dy - R[0], Y = -sa * dx + ca * dy - R[1], l = sqrtf(X * X / (R[2] * R[2]) + Y * Y / (R[3] * R[3]));
					if (l < 1) {
						if (l < 1e-4f) X = R[2], l = 1;
						X = X / l + R[0], Y = Y / l + R[1]; q[0] = s->axis[0] + ca * X - sa * Y; q[1] = s->axis[1] + sa * X + ca * Y;
						f mx = -(q[1] - s->axis[1]) * da, my = (q[0] - s->axis[0]) * da;            // 贴着身子的地方跟着身子走
						o[0] += .35f * (q[0] - o[0] - mx); o[1] += .35f * (q[1] - o[1] - my); o[2] += .35f * (q[2] - o[2]);
					}
				}
			}
			if (s->nx > 1) {            // 前后的墙：慢慢推回来，不弹
				f a = field(lo, s, q[0], q[2]), b = field(hi, s, q[0], q[2]), c = q[1] < a ? a : q[1] > b ? b : q[1], d = c - q[1], most = .6f * h;
				if (d != 0) { f k = d > most ? most : d < -most ? -most : d; q[1] += k; o[1] = q[1] - k * .2f; o[0] += .05f * (q[0] - o[0]); }
			}
			if (q[0] < s->wall) { q[0] = s->wall; o[1] += .2f * (q[1] - o[1]); o[2] += .2f * (q[2] - o[2]); }
			if (q[2] < s->floor) { q[2] = s->floor; o[0] += s->rub * (q[0] - o[0]); o[1] += s->rub * (q[1] - o[1]); }
		}
		PAR for (int i = 0; i < n * 3; i++) v[i] = (x[i] - p[i]) * ih;
	}
	free(p), free(nrm), free(fix), free(cnt), free(who), free(tight);
}
