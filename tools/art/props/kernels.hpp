// 每件东西都用得上的几步：在格子上问形状、把点挪到表面、淋雨、量缝里多暗、烘贴图、先看一眼的小图。
// 用它的 .cpp 要先写好四样：
//   float body(v3 p)          大形和中形，网格照它建
//   float skin(v3 p)          body 加上细的，只进贴图
//   Paint paint(v3 p, v3 n, float flow, float ao, float cave)     那一点是什么颜色、多糙、多湿
//   box BOX                   放得下它的盒子
#pragma once
#include "core.hpp"
#include <cstdio>
#include <omp.h>
#ifndef FLOOR_Y
#define FLOOR_Y 0.0f                 // 地面在哪个高度：淋雨淋到这儿为止，往底下看的天光也到这儿为止。东西长在 y = 0 底下的（路底下的崖、水边）一定要自己先写，不然整块烘成死黑、一道水痕也没有
#endif

static inline v3 slope(float (*f)(v3), v3 p, float e) {
	const v3 a = V(1, -1, -1), b = V(-1, -1, 1), c = V(-1, 1, -1), d = V(1, 1, 1);
	return norm(a * f(p + a * e) + b * f(p + b * e) + c * f(p + c * e) + d * f(p + d * e));
}

// ---------------- 雨水流过的地方 ----------------
// 雨从天上落到表面，顺着面往下淌，淌过多少次记在一个格子里。沟里汇得多，檐底下淋不着。

extern "C" void rain(int drops, float cellsize, int steps, float stick, int seed) {
	FLOW.o = BOX.lo; FLOW.h = cellsize;
	FLOW.nx = (int)std::ceil((BOX.hi.x - BOX.lo.x) / cellsize); FLOW.ny = (int)std::ceil((BOX.hi.y - BOX.lo.y) / cellsize); FLOW.nz = (int)std::ceil((BOX.hi.z - BOX.lo.z) / cellsize);
	size_t n = (size_t)FLOW.nx * FLOW.ny * FLOW.nz;
	FLOW.a.assign(n, 0.0f);
	#pragma omp parallel for schedule(dynamic, 256)
	for (int i = 0; i < drops; i++) {
		uint32_t h = mixh(i * 7919 + seed);
		v3 p = V(mix(BOX.lo.x, BOX.hi.x, rnd(h)), BOX.hi.y, mix(BOX.lo.z, BOX.hi.z, rnd(mixh(h + 9))));
		v3 fall = norm(V(-0.16f + 0.10f * (rnd(mixh(h + 3)) - 0.5f), -1.0f, 0.10f * (rnd(mixh(h + 4)) - 0.5f)));
		float d = 1.0f;
		for (int s = 0; s < 160 && p.y > BOX.lo.y; s++) { d = body(p); if (d < cellsize * 0.35f) break; p = p + fall * std::max(d * 0.8f, cellsize * 0.3f); }
		if (d >= cellsize * 0.35f) continue;
		v3 vel = V(0, 0, 0);
		float load = 1.0f;
		for (int s = 0; s < steps; s++) {
			v3 g = slope(body, p, cellsize * 0.6f);
			d = body(p);
			p = p - g * d;                                    // 贴回面上
			v3 down = V(0, -1, 0) - g * (-g.y);              // 重力顺着面的那一份
			float steep = len(down);
			if (g.y < -0.55f) break;                         // 翻到檐底下，滴下去了
			if (steep < 0.03f) break;                        // 平地上汪住了
			vel = vel * 0.55f + down * 0.45f;
			vel = vel - g * dot(vel, g);
			float l = len(vel);
			if (l < 1e-5f) break;
			p = p + vel * (cellsize * 0.7f / l);
			if (p.y < FLOOR_Y) break;
			load *= stick;
			int x = (int)((p.x - FLOW.o.x) / cellsize), y = (int)((p.y - FLOW.o.y) / cellsize), z = (int)((p.z - FLOW.o.z) / cellsize);
			if (x < 0 || y < 0 || z < 0 || x >= FLOW.nx || y >= FLOW.ny || z >= FLOW.nz) break;
			float& c = FLOW.a[((size_t)z * FLOW.ny + y) * FLOW.nx + x];
			#pragma omp atomic
			c += load;
		}
	}
	// 揉一下，再按多数地方的量折成 0 到 1 上下
	std::vector<float> t(n);
	for (int pass = 0; pass < 2; pass++) {
		#pragma omp parallel for
		for (int z = 0; z < FLOW.nz; z++) for (int y = 0; y < FLOW.ny; y++) for (int x = 0; x < FLOW.nx; x++) {
			float s = 0, w = 0;
			for (int c = -1; c <= 1; c++) for (int b = -1; b <= 1; b++) for (int a = -1; a <= 1; a++) {
				int X = x + a, Y = y + b, Z = z + c;
				if (X < 0 || Y < 0 || Z < 0 || X >= FLOW.nx || Y >= FLOW.ny || Z >= FLOW.nz) continue;
				float k = (a ? 0.5f : 1.0f) * (b ? 0.8f : 1.0f) * (c ? 0.5f : 1.0f);
				s += k * FLOW.a[((size_t)Z * FLOW.ny + Y) * FLOW.nx + X]; w += k;
			}
			t[((size_t)z * FLOW.ny + y) * FLOW.nx + x] = s / w;
		}
		FLOW.a.swap(t);
	}
	std::vector<float> some;
	for (size_t i = 0; i < n; i += 3) if (FLOW.a[i] > 0.5f) some.push_back(FLOW.a[i]);
	float top = 1.0f;
	if (!some.empty()) { size_t k = some.size() * 9 / 10; std::nth_element(some.begin(), some.begin() + k, some.end()); top = some[k]; }
	for (float& f : FLOW.a) f /= top;
}

extern "C" int keep_flow(const char* path) {
	FILE* f = std::fopen(path, "wb"); if (!f) return 0;
	std::fwrite(&FLOW.o, sizeof(v3), 1, f); std::fwrite(&FLOW.h, sizeof(float), 1, f); std::fwrite(&FLOW.nx, sizeof(int), 3, f);
	size_t n = std::fwrite(FLOW.a.data(), sizeof(float), FLOW.a.size(), f); std::fclose(f); return n == FLOW.a.size();
}
extern "C" int recall_flow(const char* path) {
	FILE* f = std::fopen(path, "rb"); if (!f) return 0;
	size_t ok = std::fread(&FLOW.o, sizeof(v3), 1, f) + std::fread(&FLOW.h, sizeof(float), 1, f) + std::fread(&FLOW.nx, sizeof(int), 3, f);
	FLOW.a.resize((size_t)FLOW.nx * FLOW.ny * FLOW.nz);
	size_t n = std::fread(FLOW.a.data(), sizeof(float), FLOW.a.size(), f); std::fclose(f); return ok == 5 && n == FLOW.a.size();
}

// ---------------- 网格要用的 ----------------

extern "C" void bounds(float* out) { float b[6] = {BOX.lo.x, BOX.lo.y, BOX.lo.z, BOX.hi.x, BOX.hi.y, BOX.hi.z}; std::memcpy(out, b, sizeof b); }

extern "C" void grid(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++)
		out[((size_t)k * ny + j) * nx + i] = body(V(ox + i * h, oy + j * h, oz + k * h));
}

extern "C" void ask(int n, const float* p, float* out) {      // 随便几个点，各离表面多远
	#pragma omp parallel for schedule(static, 256)
	for (int i = 0; i < n; i++) out[i] = body(V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]));
}

// 把点挪到表面上；n3 给表面朝哪边
extern "C" void settle(int n, float* p, float* nrm, float e, int rounds) {
	#pragma omp parallel for schedule(static, 512)
	for (int i = 0; i < n; i++) {
		v3 q = V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), g{};
		for (int r = 0; r < rounds; r++) { g = slope(body, q, e); q = q - g * (body(q) * 0.9f); }
		g = slope(body, q, e);
		p[i * 3] = q.x; p[i * 3 + 1] = q.y; p[i * 3 + 2] = q.z;
		nrm[i * 3] = g.x; nrm[i * 3 + 1] = g.y; nrm[i * 3 + 2] = g.z;
	}
}

// ---------------- 烘贴图 ----------------

// 把展开好的三角形铺到贴图上：每个像素落在哪个三角里、离三个角各多近。grow = 往外多铺几个像素
extern "C" int raster(int nt, const float* uv, int W, int H, float grow, int* tri, float* bary) {
	std::vector<float> best((size_t)W * H, -1e9f);
	std::fill(tri, tri + (size_t)W * H, -1);
	int count = 0;
	for (int t = 0; t < nt; t++) {
		const float* q = uv + t * 6;
		float ax = q[0] * W, ay = q[1] * H, bx = q[2] * W, by = q[3] * H, cx = q[4] * W, cy = q[5] * H;
		float A = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay);
		if (std::fabs(A) < 1e-8f) continue;
		float la = std::hypot(cx - bx, cy - by), lb = std::hypot(ax - cx, ay - cy), lc = std::hypot(bx - ax, by - ay), S = std::fabs(A);
		int x0 = std::max(0, (int)(std::min({ax, bx, cx}) - grow)), x1 = std::min(W - 1, (int)(std::max({ax, bx, cx}) + grow));
		int y0 = std::max(0, (int)(std::min({ay, by, cy}) - grow)), y1 = std::min(H - 1, (int)(std::max({ay, by, cy}) + grow));
		for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
			float px = x + 0.5f, py = y + 0.5f;
			float a = ((bx - px) * (cy - py) - (cx - px) * (by - py)) / A, b = ((cx - px) * (ay - py) - (ax - px) * (cy - py)) / A, c = 1 - a - b;
			float m = std::min({a * S / la, b * S / lb, c * S / lc});
			if (m < -grow) continue;
			if (m >= 0) m = 1e3f;
			size_t i = (size_t)y * W + x;
			if (m > best[i]) { if (tri[i] < 0) count++; best[i] = m; tri[i] = t; bary[i * 2] = a; bary[i * 2 + 1] = b; }
		}
	}
	return count;
}

// 缝里多暗：朝四面八方看出去，看得见多少天。地是湿的、黑的，朝下看只还回来两成：背光的正面上，往上仰的亮一点，往下翻的暗一点，形就出来了。
static float open_sky(v3 p, v3 n, int rays, float reach, uint32_t seed, float (*f)(v3), float start) {
	v3 t = norm(std::fabs(n.y) < 0.9f ? cross(n, V(0, 1, 0)) : cross(n, V(1, 0, 0))), b = cross(n, t);
	float sum = 0;
	for (int i = 0; i < rays; i++) {
		float u = (i + rnd(mixh(seed + i * 31))) / rays, v = std::fmod(i * 0.61803399f + rnd(seed), 1.0f);
		float r = std::sqrt(u), a = 6.2831853f * v;
		v3 d = t * (r * std::cos(a)) + b * (r * std::sin(a)) + n * std::sqrt(std::max(0.0f, 1 - u));
		float s = start; float vis = 1.0f;
		for (int k = 0; k < 24 && s < reach; k++) {
			v3 q = p + d * s;
			if (q.y < FLOOR_Y) { vis = 0.22f; break; }
			float h = f(q);
			if (h < start * 0.15f) { vis = sat(s / reach) * 0.6f; break; }
			s += std::max(h * 0.85f, start * 0.6f);
		}
		sum += vis;
	}
	return sum / rays;
}

// 凹还是凸：往旁边挪 r 米，表面是落下去了（凸，正的）还是升上来了（凹，负的）
static inline float bulge(v3 q, v3 g, float r) {
	v3 t = norm(std::fabs(g.y) < 0.9f ? cross(g, V(0, 1, 0)) : cross(g, V(1, 0, 0))), b = cross(g, t);
	return (skin(q + t * r) + skin(q - t * r) + skin(q + b * r) + skin(q - b * r)) * 0.25f / r;
}
// 三档合起来：cave 凹进去几成，edge 凸出来几成
static inline void relief(v3 q, v3 g, float& cave, float& edge) {
	float a = bulge(q, g, 0.004f), b = bulge(q, g, 0.012f), c = bulge(q, g, 0.036f);
	cave = sat(sat(-a * 2.2f) * 0.35f + sat(-b * 2.6f) * 0.45f + sat(-c * 2.4f) * 0.40f);
	edge = sat(sat(a * 1.6f) * 0.40f + sat(b * 1.7f) * 0.45f + sat(c * 1.2f) * 0.35f);
}

// 每个像素：从低面往外往里找到真正的表面，记下朝向、高低、缝暗、颜色、糙度、湿痕。
// p、n 低面上的位置和朝向；out 每个像素 12 个数：位置差、朝向 3、缝暗、颜色 3、糙、湿、水流、凹凸
// run：最后要缩成一个像素的那几个排在一起，第 j 伙是 run[j] 到 run[j+1]。朝向、颜色一个一个算；看天、量凹凸一伙算一回（这两样最慢，又本来就是平缓的）
extern "C" void bake(int m, const int* run, const float* p, const float* nn, float reach, float eps, int rays, float ao_reach, float* out) {
	#pragma omp parallel for schedule(dynamic, 64)
	for (int j = 0; j < m; j++) {
		float ao = 0, cave = 0, edge = 0;
		RAINED = -1;
		for (int i = run[j]; i < run[j + 1]; i++) {
			v3 a = V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), d = norm(V(nn[i * 3], nn[i * 3 + 1], nn[i * 3 + 2]));
			// 从外头往里走，碰到的第一个面
			float t = reach, t0 = reach, h0 = -1; bool hit = false;
			for (int s = 0; s < 40; s++) {
				float h = skin(a + d * t);
				if (h < eps * 0.25f) {
					hit = true;
					// 细处的深浅跟着厚薄走（木纹就是），一步会跨过头，停在面底下一两毫米，烘出来是一块块黑斑：在上一步和这一步当中把真正的面找回来
					for (int k = 0; k < 7 && h0 > 0 && h < -eps * 0.25f; k++) {
						float m = mix(t0, t, clampf(h0 / (h0 - h), 0.1f, 0.9f)), hm = skin(a + d * m);
						if (hm > eps * 0.25f) { t0 = m; h0 = hm; } else { t = m; h = hm; }
					}
					break;
				}
				t0 = t; h0 = h;
				t -= std::max(h * 0.8f, eps * 0.4f);
				if (t < -reach) break;
			}
			if (!hit) t = -clampf(body(a), -reach, reach);
			v3 q = a + d * t;
			v3 g = slope(skin, q, eps);
			if (dot(g, d) < 0.05f) { v3 c = g + d * (0.05f - dot(g, d)); g = norm(c); }      // 翻到背面去的收回来，不然法线图里装不下
			if (i == run[j]) {
				ao = open_sky(q + g * (eps + std::max(0.0f, 0.002f - body(q))), g, rays, ao_reach, mixh(j), body, 0.006f);      // 坑底比大形还低几毫米，先抬到大形外头再看，不然头一步就算撞上，烘成一块死黑
				relief(q, g, cave, edge);
			}
			float flow = FLOW.at(q + g * (FLOW.h * 0.3f));
			LEANING = ASLANT = WATERY = DIMMED = SHY = 0;
			Paint c = paint(q, g, flow, ao, cave, edge);
			if (WATERY > 0) { const float t = WATERY * step01(0.9985f, 0.9850f, g.y); c.rough = mix(c.rough, 0.72f, t); c.damp = mix(c.damp, 0.25f, t); }
			g = lean_lit(g); if (dot(g, d) < 0.05f) g = norm(g + d * (0.05f - dot(g, d)));
			if (SHY > 0) { g = norm(g - SUN * (std::fmax(dot(g, SUN) + 0.05f, 0.0f) * SHY)); if (dot(g, d) < 0.05f) g = norm(g + d * (0.05f - dot(g, d))); }
			float* o = out + (size_t)i * 12;
			o[0] = t; o[1] = g.x; o[2] = g.y; o[3] = g.z; o[4] = sat(ao * mix(1.0f, 0.45f, cave) * (1.0f - DIMMED)); o[5] = c.alb.x; o[6] = c.alb.y; o[7] = c.alb.z; o[8] = c.rough; o[9] = c.damp; o[10] = flow; o[11] = cave;
		}
	}
}

// ---------------- 先看一眼 ----------------
// 不建网格、不烘贴图，直接照函数画一张小图，光照看样台现在那版：右后上方一道逆光，剩下只有天光。用来定形，定了再烘。
static float march(v3 o, v3 d, float t0, float t1, float (*f)(v3), float eps) {
	float t = t0;
	for (int i = 0; i < 220 && t < t1; i++) { float h = f(o + d * t); if (h < eps) return t; t += h * 0.7f; }
	return -1.0f;
}
extern "C" void look(int w, int h, float cx, float cy, float cz, float view, float turn, float tilt, int fine, int samples, float* out) {
	v3 key = norm(V(0.45f, 0.55f, -0.70f));
	v3 fw = V(-std::sin(turn) * std::cos(tilt), -std::sin(tilt), -std::cos(turn) * std::cos(tilt)), rt = V(std::cos(turn), 0, -std::sin(turn)), up = cross(rt, fw);
	// 光跟着镜头转：转着看等于转东西，光不动
	key = rt * key.x + V(0, 1, 0) * key.y - norm(V(fw.x, 0, fw.z)) * key.z;
	float dist = view * 0.5f / 0.17632698f;
	v3 c = V(cx, cy, cz), eye = c - fw * dist;
	float rad = len(BOX.hi - BOX.lo) * 0.5f;
	v3 mid = (BOX.hi + BOX.lo) * 0.5f;
	float (*f)(v3) = fine ? skin : body;
	#pragma omp parallel for schedule(dynamic, 1)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		float acc = 0;
		for (int s = 0; s < samples; s++) {
			float px = (x + (s + 0.5f) / samples - w * 0.5f) / h * view, py = (h * 0.5f - y - (s * 0.618f - std::floor(s * 0.618f))) / h * view;
			v3 d = norm(fw * dist + rt * px + up * py);
			// 盒子外头先跳过去
			v3 om = eye - mid; float b = dot(om, d), q = b * b - dot(om, om) + rad * rad;
			float t = -1;
			if (q > 0) { q = std::sqrt(q); t = march(eye, d, std::max(-b - q, 0.0f), -b + q, f, 0.0006f); }
			float tg = d.y < 0 ? (FLOOR_Y - eye.y) / d.y : -1;
			float col;
			if (t > 0 && (tg < 0 || t < tg)) {
				v3 p = eye + d * t, n = slope(f, p, 0.0009f);
				float ao = open_sky(p + n * std::max(0.002f, 0.002f - body(p)), n, 14, 0.5f, mixh(x * 9973 + y * 131 + s), body, 0.006f);
				float cave, edge; relief(p, n, cave, edge);
				RAINED = -1; LEANING = ASLANT = WATERY = DIMMED = 0;
				Paint m = paint(p, n, FLOW.at(p + n * (FLOW.h * 0.3f)), ao, cave, edge);
				if (WATERY > 0) { const float k = WATERY * step01(0.9985f, 0.9850f, n.y); m.rough = mix(m.rough, 0.72f, k); m.damp = mix(m.damp, 0.25f, k); }
				n = lean_lit(n);
				float alb = (m.alb.x * 0.2126f + m.alb.y * 0.7152f + m.alb.z * 0.0722f) * mix(1.0f, 0.52f, m.damp * 0.45f);
				float sh = dot(n, key) > 0 ? (march(p + n * std::max(0.004f, 0.004f - body(p)), key, 0.004f, 2.6f, body, 0.0008f) < 0 ? 1.0f : 0.0f) : 0.0f;
				float lit = 1.7f * std::max(dot(n, key), 0.0f) * sh * mix(0.65f, 1.0f, ao) + (0.115f + 0.045f * n.y + 0.030f * dot(n, rt)) * ao;
				v3 hv = norm(key - d);
				float rough = mix(m.rough, m.rough * 0.42f, m.damp * 0.45f), a2 = rough * rough; a2 *= a2;
				float nh = std::max(dot(n, hv), 0.0f), dd = nh * nh * (a2 - 1) + 1, nl = std::max(dot(n, key), 0.0f), nv = std::max(-dot(n, d), 0.0001f), aa = rough * rough;
				float spec = nl * sh * a2 / (3.14159f * dd * dd) * 0.5f / mix(2 * nl * nv, nl + nv, aa) * (0.04f + 0.62f * std::pow(1 - std::max(dot(hv, key), 0.0f), 5.0f)) * 1.7f * 3.14159f;       // 跟看样台的着色器一个算法
				if (!(spec >= 0)) spec = 0;
				spec = std::min(spec, 3.0f);
				col = alb * lit + spec;
			} else if (tg > 0) {
				v3 p = eye + d * tg;
				float ao = open_sky(p + V(0, 0.004f, 0), V(0, 1, 0), 6, 0.6f, mixh(x * 7 + y * 31337 + s), body, 0.01f);
				float sh = march(p + V(0, 0.004f, 0), key, 0.004f, 3.0f, body, 0.001f) < 0 ? 1.0f : 0.0f;
				col = mix(0.050f * (0.9f * sh + 0.14f) * ao, 0.24f, sat((-p.z - 1.0f) * 0.05f));
			} else col = 0.24f;
			acc += col;
		}
		out[(size_t)y * w + x] = acc / samples;
	}
}
