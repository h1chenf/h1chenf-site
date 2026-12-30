// 石纹从真石头的扫描里取（scan.hpp 是崖壁那条串的，Poly Haven 的 CC0）：大形、岩层、水磨的窝是自己的函数，半米以下的高低、深浅、糙度照真石头来。
// 用它的 .cpp 在 prepare() 之前先写好：
//   MAIN()  FINE()   两层扫描：大的几米一张、细的一两米一张
//   grit(p)          这儿按几成贴（1 是照扫描；水磨光的地方少些）
//   有掉下来的石块就写 #define OWN_TURN 和自己的 turned(p, n)：石块翻过身，石纹跟着翻（里头叫 follow）
#pragma once
#include "cave.hpp"
#include "erode.hpp"
#include "scan.hpp"
static const coat& MAIN();
static const coat& FINE();
static float grit(v3 p);
// 只从正面看的件（写了 SQUASH 小于 1）：侧面、台面都是斜着瞟过去的，石纹照真尺寸贴会挤成一条条木头似的竖纹。
// 转过去不到七十度的面都照正面那样贴，看着不挤也不拉；再往后转的才从侧面贴，前后压短
#ifndef SQUASH
#define SQUASH 1.0f
#endif
static inline v3 facing(v3 p, v3& n) { if (SQUASH < 1.0f) { p.z *= SQUASH; n.z *= 2.6f; } return p; }
#ifndef OWN_TURN
static inline v3 turned(v3 p, v3& n) { return facing(p, n); }
#else
static v3 turned(v3 p, v3& n);
#endif
static float LOD_G = 99.0f;                                    // 格子里已经贴到多细；剩下更细的烘贴图时再补
template <int N> static v3 follow(const fallen (&F)[N], v3 p, v3& n) {
	int k = -1; float m = 0.03f;
	for (int i = 0; i < N; i++) {
		if (len(p - F[i].at) > F[i].r.x + F[i].r.y + F[i].r.z + 0.05f) continue;
		float d = fallen_d(p, F[i]);
		if (d < m) { m = d; k = i; }
	}
	if (k < 0) return facing(p, n);
	const fallen& f = F[k];
	v3 q = p - f.at;
	if (SQUASH < 1.0f) { q.z *= 0.42f; n.z *= 2.0f; n = norm(n); }                         // 台面、侧面是斜着瞟过去的，前后先压短，不然石纹挤成一条条木头似的细丝
	n = into(n, f.yaw + 0.5f, f.pitch, f.roll + 1.1f);
	return into(q, f.yaw + 0.5f, f.pitch, f.roll + 1.1f) + V(5.3f + 3.1f * k, 2.2f + 1.7f * k, 3.7f);
}
// 离面不远的地方贴上真石头的高低：第二遍填格子时用，near 是头一遍的粗格子，用来认朝向。填之前先写 LOD_G = MAIN().lod(格子多大)
static inline float crust(const field& near, v3 p, float d) {
	if (std::fabs(d) > 0.16f) return d;
	v3 n = near.up(p, 0.045f), q = turned(p, n);
	return d - grit(p) * MAIN().high(q, n, LOD_G);
}
