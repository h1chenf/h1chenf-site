// 先看一眼，照看样台现在这套光画（kernels.hpp 里的 look 还是老光，正面有补光，看着比进场面亮一倍多）。
// 天光贴着地平线亮、头顶暗，逆光从右后上方来，正面没有灯；最后照胶片那条弯显影，量出来的明暗跟看样台差半格以内。
// 每个 .cpp 最后一行 #include "kernels.hpp" 之后包它。
#pragma once
static v3 SUN = {0.4501f, 0.5501f, -0.7002f};
static float SKY_LOW = 0.114f, SKY_HIGH = 0.030f, SKY_GLOW = 0.097f, AMBIENT = 0.86f, SUNNY = 1.7f;      // 台子上写的是 1.7，屏幕空间的暗和雾吃掉一半，这里照拍出来的对过
static inline float sky_of(v3 d) {
	float up = clampf(d.y, -0.3f, 1.0f), c = mix(SKY_LOW, SKY_HIGH, step01(0.10f, 0.75f, up)) * (1.0f - 0.2f * step01(0.0f, 0.14f, up));
	return c + SKY_GLOW * sqr(sqr(std::fmax(dot(d, SUN), 0.0f)));
}
// 换一套光看：太阳从哪儿来、多亮、天光剩几成。地底的件用一柱从头顶斜着下来的光看
extern "C" void look_light(float x, float y, float z, float power, float amb) { SUN = V(x, y, z); SUNNY = power; AMBIENT = amb; if (amb < 0.5f) SKY_GLOW = 0; }
static float AMB[9];                                      // 天光照在一个朝向上有多亮，先算成九个数
static void amb_fit() {
	SUN = norm(SUN);
	float c[9] = {0};
	const int N = 4096;
	for (int i = 0; i < N; i++) {
		float y = 1 - 2 * (i + 0.5f) / N, r = std::sqrt(1 - y * y), a = i * 2.39996323f;
		v3 d = V(r * std::cos(a), y, r * std::sin(a));
		float L = sky_of(d), b[9] = {0.282095f, 0.488603f * d.y, 0.488603f * d.z, 0.488603f * d.x, 1.092548f * d.x * d.y, 1.092548f * d.y * d.z, 0.315392f * (3 * d.z * d.z - 1), 1.092548f * d.x * d.z, 0.546274f * (d.x * d.x - d.y * d.y)};
		for (int k = 0; k < 9; k++) c[k] += L * b[k] * 12.5663706f / N;
	}
	const float A[9] = {3.141593f, 2.094395f, 2.094395f, 2.094395f, 0.785398f, 0.785398f, 0.785398f, 0.785398f, 0.785398f};
	for (int k = 0; k < 9; k++) AMB[k] = c[k] * A[k] / 3.14159265f;
}
static inline float amb_at(v3 d) {
	return 0.282095f * AMB[0] + 0.488603f * (AMB[1] * d.y + AMB[2] * d.z + AMB[3] * d.x) + 1.092548f * (AMB[4] * d.x * d.y + AMB[5] * d.y * d.z + AMB[7] * d.x * d.z) + 0.315392f * AMB[6] * (3 * d.z * d.z - 1) + 0.546274f * AMB[8] * (d.x * d.x - d.y * d.y);
}
static inline float develop(float x) {                    // 引擎的 AgX，再过胶片那条弯；出来是屏幕上的数（0 到 1）
	float e = (clampf(std::log2(std::fmax(x, 1e-6f)), -12.47393f, 4.026069f) + 12.47393f) / 16.5f, e2 = e * e, e4 = e2 * e2;
	float y = std::fmax(0.021f * e + 4.0111f * e2 - 25.682f * e2 * e + 70.359f * e4 - 74.778f * e4 * e + 27.069f * e4 * e2, 0.0f);
	y = std::pow(y, 2.4f);
	y = y <= 0.0031308f ? y * 12.92f : 1.055f * std::pow(y, 1 / 2.4f) - 0.055f;
	return mix(y, y * y * (3 - 2 * y), 0.35f) * 0.988f + 0.012f;
}
static float man_d(v3 p) {                                // 主角站在那儿比大小：1.75 米
	float d = seg(p, V(-0.09f, 0.06f, 0), V(-0.05f, 0.86f, 0), 0.055f, 0.085f);
	d = std::fmin(d, seg(p, V(0.10f, 0.06f, 0.03f), V(0.05f, 0.86f, 0), 0.055f, 0.085f));
	d = std::fmin(d, seg(p, V(0, 0.84f, 0), V(0.01f, 1.36f, 0), 0.15f, 0.17f));
	d = std::fmin(d, seg(p, V(0.0f, 1.40f, 0), V(0.05f, 0.80f, 0.12f), 0.06f, 0.04f));
	return std::fmin(d, len((p - V(0.03f, 1.62f, 0)) * V(1, 0.85f, 1)) - 0.105f);
}
// mode：0 = 带颜色，1 = 灰模（一个颜色，只看形），2 = 涂黑。man = 人在哪（x、z），man[1] 小于 -90 就没有人。ground：地面多高，-99 = 没有地
extern "C" void look2(int w, int h, const float* at, float view, float turn, float tilt, int fine, int mode, int rays, float reach, const float* man, float ground, int samples, float* out) {
	amb_fit();
	v3 fw = V(-std::sin(turn) * std::cos(tilt), -std::sin(tilt), -std::cos(turn) * std::cos(tilt)), rt = V(std::cos(turn), 0, -std::sin(turn)), up = cross(rt, fw);
	float dist = view * 0.5f / 0.17632698f, rad = len(BOX.hi - BOX.lo) * 0.5f;
	v3 c = V(at[0], at[1], at[2]), eye = c - fw * dist, mid = (BOX.hi + BOX.lo) * 0.5f;
	float (*f)(v3) = fine ? skin : body;
	const float grow = view / h;                               // 一个像素多大：离得远就不用走那么细
	#pragma omp parallel for schedule(dynamic, 1)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		float acc = 0;
		for (int s = 0; s < samples; s++) {
			float px = (x + (s + 0.5f) / samples - w * 0.5f) / h * view, py = (h * 0.5f - y - std::fmod(0.5f + s * 0.618f, 1.0f)) / h * view;
			v3 d = norm(fw * dist + rt * px + up * py), om = eye - mid;
			float b = dot(om, d), q = b * b - dot(om, om) + rad * rad, t = -1;
			if (q > 0) { q = std::sqrt(q); t = march(eye, d, std::max(-b - q, 0.0f), -b + q, f, std::fmax(0.0006f, grow * 0.15f)); }
			float tg = d.y < 0 && ground > -90 ? (ground - eye.y) / d.y : -1, col, tm = -1;
			if (man[1] > -90) {                                    // 人
				v3 o = eye - V(man[0], 0, man[1]);
				float t0 = (-man[1] + eye.z) / -d.z;
				v3 e = o + d * t0;
				if (std::fabs(e.x) < 0.6f && e.y > -0.2f && e.y < 2.1f) { float u = t0 - 0.8f; for (int i = 0; i < 40 && u < t0 + 0.8f; i++) { float g = man_d(o + d * u); if (g < 0.003f) { tm = u; break; } u += g * 0.9f; } }
			}
			if (tm > 0 && (t < 0 || tm < t)) col = 0.004f;
			else if (t > 0 && (tg < 0 || t < tg)) {
				if (mode == 2) { acc += 0; continue; }
				v3 p = eye + d * t, n = slope(f, p, std::fmax(0.0009f, grow * 0.25f)), nb = slope(body, p, 0.02f);
				float ao = open_sky(p + n * (0.0015f + 1.25f * std::max(0.0f, 0.005f - body(p))), n, rays, reach, mixh(x * 9973 + y * 131 + s), body, 0.008f), cave = 0, edge = 0;
				relief(p, n, cave, edge);
				Paint m = mode == 1 ? Paint{V(0.5f, 0.5f, 0.5f), 0.8f, 0.3f} : paint(p, n, FLOW.at(p + n * (FLOW.h * 0.3f)), ao, cave, edge);
				float damp = 0.45f * m.damp, alb = (m.alb.x * 0.2126f + m.alb.y * 0.7152f + m.alb.z * 0.0722f) * mix(1.0f, 0.55f, damp), rough = mix(m.rough, m.rough * 0.45f, damp);
				float dark = sat(ao * mix(1.0f, 0.45f, cave)), near_ = open_sky(p + nb * 0.02f, nb, 8, 0.7f, mixh(x * 31 + y * 977 + s), body, 0.03f);
				float sh = dot(n, SUN) > 0 ? (march(p + nb * 0.02f, SUN, 0.01f, 9.0f, body, 0.002f) < 0 ? 1.0f : 0.0f) : 0.0f;
				v3 hv = norm(SUN - d);
				float a2 = rough * rough; a2 *= a2;
				float nh = std::max(dot(n, hv), 0.0f), dd = nh * nh * (a2 - 1) + 1, nl = std::max(dot(n, SUN), 0.0f), nv = std::max(-dot(n, d), 0.05f);
				float F = 0.04f + 0.96f * std::pow(1 - std::max(dot(hv, SUN), 0.0f), 5.0f), spec = a2 / (dd * dd) * F * nl * sh * SUNNY * 0.25f / std::max(nl * nv * 2 + 0.2f, 0.2f);
				float Fa = 0.04f + 0.5f * std::pow(1 - nv, 5.0f) * (1 - rough);
				col = alb * (AMBIENT * amb_at(n) * dark * mix(0.35f, 1.0f, near_) + SUNNY * nl * sh) + std::fmin(spec, 2.0f) + Fa * AMBIENT * sky_of(d - n * (2 * dot(n, d))) * dark;
			} else if (tg > 0) {
				if (mode == 2) { acc += 0.62f; continue; }
				v3 p = eye + d * tg;
				float ao = open_sky(p + V(0, 0.004f, 0), V(0, 1, 0), 6, 1.0f, mixh(x * 7 + y * 31337 + s), body, 0.02f), sh = march(p + V(0, 0.004f, 0), SUN, 0.01f, 9.0f, body, 0.003f) < 0 ? 1.0f : 0.0f;
				col = mix(0.075f * (0.85f * sh + 0.15f * ao), 0.10f, sat((-p.z - 3.0f) * 0.05f));
			} else { if (mode == 2) { acc += 0.62f; continue; } float yy = c.y + py; col = mix(0.40f, 0.145f, step01(0.0f, 3.0f, yy)) * (AMBIENT < 0.5f ? 0.02f : 1.0f); }
			acc += develop(col);
		}
		out[(size_t)y * w + x] = acc / samples;
	}
}
