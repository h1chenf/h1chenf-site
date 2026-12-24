// 照着样子补图：每个要补的小块去已知的地方找最像的一块（PatchMatch），再把找来的块叠着投票。
// 图是 float[h][w][c]。后几个通道可以放「大样」（两边都已知），补出来的东西就顺着大样走。
#include <math.h>
#include <stdlib.h>

static inline unsigned roll(unsigned *s) { *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5; return *s; }

static inline float cost(const float *A, long w, int c, int r, const float *W, long tx, long ty, long sx, long sy, float best) {
    float e = 0;
    int n = (2 * r + 1) * c;
    for (int j = -r; j <= r; j++) {
        const float *a = A + ((ty + j) * w + tx - r) * c, *b = A + ((sy + j) * w + sx - r) * c;
        float q = 0;
        for (int i = 0; i < n; i++) { float d = a[i] - b[i]; q += d * d * W[i]; }
        e += q;
        if (e >= best) return e;
    }
    return e;
}

// need：这个点的小块要不要找；ok：这个点能不能当样子的块心；span[y]：第 y 行最多往上下多远找。
void match(const float *A, long w, long h, int c, int r, const float *wc, const unsigned char *need, const unsigned char *ok, const int *span, int *N, float *D, int iters, int fresh, int seed) {
    int n = (2 * r + 1) * c;
    float *W = malloc(n * sizeof(float));
    for (int i = 0; i < n; i++) W[i] = wc[i % c];
    int *list = malloc(w * h * sizeof(int));
    long *at = malloc((h + 1) * sizeof(long)), m = 0;
    for (long y = 0; y < h; y++) { at[y] = m; for (long x = 0; x < w; x++) if (ok[y * w + x]) list[m++] = x; }
    at[h] = m;
#define TRY(X, Y) do { long X_ = (X), Y_ = (Y); if (X_ >= r && X_ < w - r && Y_ >= r && Y_ < h - r && labs(Y_ - y) <= span[y] && ok[Y_ * w + X_]) { float e = cost(A, w, c, r, W, x, y, X_, Y_, D[k]); if (e < D[k]) { D[k] = e; N[2 * k] = X_; N[2 * k + 1] = Y_; } } } while (0)
#pragma omp parallel for schedule(dynamic, 4)
    for (long y = r; y < h - r; y++) {
        unsigned s = 2463534242u ^ (unsigned)(y * 7919 + seed * 104729 + 1);
        for (long x = r; x < w - r; x++) {
            long k = y * w + x;
            if (!need[k]) continue;
            D[k] = 1e30f;
            if (!fresh) TRY(N[2 * k], N[2 * k + 1]);
            for (int q = 0; q < 40 && (D[k] > 1e29f || q < (fresh ? 6 : 0)); q++) {
                long yy = y - span[y] + roll(&s) % (2 * span[y] + 1);
                if (yy < r || yy >= h - r || at[yy + 1] == at[yy]) continue;
                TRY(list[at[yy] + roll(&s) % (at[yy + 1] - at[yy])], yy);
            }
        }
    }
    for (int it = 0; it < iters; it++) {
        int s1 = it & 1 ? -1 : 1;
#pragma omp parallel for schedule(static)
        for (long b = 0; b < 16; b++) {
            long y0 = r + (h - 2 * r) * b / 16, y1 = r + (h - 2 * r) * (b + 1) / 16;
            unsigned s = 88675123u ^ (unsigned)(b * 6151 + it * 3079 + seed * 24593 + 1);
            for (long j = 0; j < y1 - y0; j++) for (long i = 0; i < w - 2 * r; i++) {
                long y = s1 > 0 ? y0 + j : y1 - 1 - j, x = s1 > 0 ? r + i : w - r - 1 - i, k = y * w + x;
                if (!need[k]) continue;
                long a = k - s1, q = k - s1 * w;
                if (need[a]) TRY(N[2 * a] + s1, N[2 * a + 1]);
                if (need[q]) TRY(N[2 * q], N[2 * q + 1] + s1);
                for (long R = w / 3; R >= 1; R /= 2) {
                    long ry = R < span[y] ? R : span[y];
                    TRY(N[2 * k] - R + roll(&s) % (2 * R + 1), N[2 * k + 1] - ry + roll(&s) % (2 * ry + 1));
                }
            }
        }
    }
    free(W); free(list); free(at);
}

// 投票：每个要补的点，把盖着它的小块找来的颜色加权平均。soft 越小越只听最像的那块。只写前 cc 个通道。
void vote(const float *A, long w, long h, int c, int cc, int r, const unsigned char *need, const unsigned char *hole, const int *N, const float *D, float soft, float *O) {
#pragma omp parallel for schedule(dynamic, 8)
    for (long y = 0; y < h; y++) for (long x = 0; x < w; x++) {
        long k = y * w + x;
        if (!hole[k]) continue;
        float o[8] = {0}, sum = 0, lo = 1e30f;
        for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
            long X = x + i, Y = y + j;
            if (X < 0 || Y < 0 || X >= w || Y >= h || !need[Y * w + X]) continue;
            if (D[Y * w + X] < lo) lo = D[Y * w + X];
        }
        for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
            long X = x + i, Y = y + j, q = Y * w + X;
            if (X < 0 || Y < 0 || X >= w || Y >= h || !need[q] || D[q] > 1e29f) continue;
            float g = expf(-(D[q] - lo) / soft) * (1.0f - 0.08f * (abs(i) + abs(j)));
            if (g <= 0) continue;
            const float *b = A + ((N[2 * q + 1] - j) * w + N[2 * q] - i) * c;
            for (int m = 0; m < cc; m++) o[m] += g * b[m];
            sum += g;
        }
        if (sum > 0) for (int m = 0; m < cc; m++) O[k * c + m] = o[m] / sum;
    }
}
