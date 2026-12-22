/* 小光栅化器：softraster.rasterize 的 C 版（同样的取样点、同样的深度规则），给 bake3.py 用。
 * 一招一百多帧、每帧两套图，纯 numpy 的那个逐个三角形画要十几分钟，这个几秒。
 * bake3.py 第一次用时自己编译（gcc / clang），编译不了就退回 softraster。 */
#include <math.h>
#include <string.h>

/* P: 每面三个角 (x, y, z)，x y 已经是像素（y 向下），z 越大越靠近镜头；N: 每角法线（画面空间）；
 * ids 要先清零，dep 要先填 -1e30。 */
void raster(int nt, const double *P, const float *N, const short *id, int W, int H, short *ids, float *nrm, float *dep)
{
    for (int i = 0; i < nt; i++) {
        const double *p = P + i * 9;
        const float *n = N + i * 9;
        double x0 = p[0], y0 = p[1], x1 = p[3], y1 = p[4], x2 = p[6], y2 = p[7];
        double a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);
        if (fabs(a) < 1e-12) continue;
        int xa = (int)floor(fmin(fmin(x0, x1), x2)), xb = (int)ceil(fmax(fmax(x0, x1), x2));
        int ya = (int)floor(fmin(fmin(y0, y1), y2)), yb = (int)ceil(fmax(fmax(y0, y1), y2));
        if (xb < 0 || yb < 0 || xa >= W || ya >= H) continue;
        if (xa < 0) xa = 0;
        if (ya < 0) ya = 0;
        if (xb >= W) xb = W - 1;
        if (yb >= H) yb = H - 1;
        for (int y = ya; y <= yb; y++) {
            double py = y + 0.5;
            for (int x = xa; x <= xb; x++) {
                double px = x + 0.5;
                double w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / a;
                if (w0 < 0) continue;
                double w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / a;
                if (w1 < 0) continue;
                double w2 = 1.0 - w0 - w1;
                if (w2 < 0) continue;
                float z = (float)(w0 * p[2] + w1 * p[5] + w2 * p[8]);
                int k = y * W + x;
                if (z <= dep[k]) continue;
                dep[k] = z;
                ids[k] = id[i];
                float nx = (float)(w0 * n[0] + w1 * n[3] + w2 * n[6]);
                float ny = (float)(w0 * n[1] + w1 * n[4] + w2 * n[7]);
                float nz = (float)(w0 * n[2] + w1 * n[5] + w2 * n[8]);
                if (nz < 0) { nx = -nx; ny = -ny; nz = -nz; }      /* 薄布的背面翻向镜头 */
                float l = sqrtf(nx * nx + ny * ny + nz * nz);
                if (l > 1e-8f) { nx /= l; ny /= l; nz /= l; }
                nrm[k * 3] = nx; nrm[k * 3 + 1] = ny; nrm[k * 3 + 2] = nz;
            }
        }
    }
}

/* 超采样结果缩回 1 倍（油画那套用）：覆盖率、平均法线、几种材质各占多少（kind[id]：0 普通 1 引线 2 刀）。 */
void shrink(int W, int H, int ss, const short *ids, const float *nrm, const unsigned char *kind,
            float *cov, float *n3, float *thread, float *blade)
{
    int w = W / ss, h = H / ss;
    float inv = 1.0f / (ss * ss);
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            int c = 0, t = 0, b = 0;
            float sx = 0, sy = 0, sz = 0;
            for (int j = 0; j < ss; j++)
                for (int i = 0; i < ss; i++) {
                    int k = (y * ss + j) * W + x * ss + i;
                    if (!ids[k]) continue;
                    c++;
                    if (kind[ids[k]] == 1) t++;
                    else if (kind[ids[k]] == 2) b++;
                    sx += nrm[k * 3]; sy += nrm[k * 3 + 1]; sz += nrm[k * 3 + 2];
                }
            int o = y * w + x;
            float l = sqrtf(sx * sx + sy * sy + sz * sz);
            if (l < 1e-6f) l = 1e-6f;
            cov[o] = c * inv; thread[o] = t * inv; blade[o] = b * inv;
            n3[o * 3] = sx / l; n3[o * 3 + 1] = sy / l; n3[o * 3 + 2] = sz / l;
        }
}

/* 每个实心像素离轮廓几格（八邻域，封顶 cap）：等于一圈一圈往里腐蚀能撑几圈。 */
void inner(int W, int H, const unsigned char *on, int cap, unsigned char *d)
{
#define D(X, Y) (((X) < 0 || (Y) < 0 || (X) >= W || (Y) >= H) ? 0 : d[(Y) * W + (X)])
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            if (!on[y * W + x]) { d[y * W + x] = 0; continue; }
            int m = D(x - 1, y), a = D(x - 1, y - 1), b = D(x, y - 1), c = D(x + 1, y - 1);
            if (a < m) m = a;
            if (b < m) m = b;
            if (c < m) m = c;
            m++;
            d[y * W + x] = m > cap ? cap : m;
        }
    for (int y = H - 1; y >= 0; y--)
        for (int x = W - 1; x >= 0; x--) {
            if (!on[y * W + x]) continue;
            int m = D(x + 1, y), a = D(x + 1, y + 1), b = D(x, y + 1), c = D(x - 1, y + 1);
            if (a < m) m = a;
            if (b < m) m = b;
            if (c < m) m = c;
            m++;
            if (m < d[y * W + x]) d[y * W + x] = m;
        }
#undef D
}
