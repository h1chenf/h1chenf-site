// 石阶底下的崖身（八米宽）：石阶四米一截、两截一块，崖跟着升四米，或者降四米。原点在八米正中、左头的路面上：左头 x -4、y 0，右头 x 4、y ±4。
// 台面比石阶的底边高一拃，藏在石阶肚子里；z 到 1.2 为止压在石阶底下，再往前是崖口，一截一截崩掉，高高低低，有的地方还包上来盖住石阶的脚：石阶是嵌在山石里的，不是架在一条直坡上。
// 用法：先 #define FLOOR_Y、BOX，包 core/cliff/scan，再包这份；接着写 LAY、SEED、TURN_、form()、broken()，包 rise_mid.hpp，写 MAIN()、FINE()，最后包 rise_end.hpp
#pragma once
#ifndef RISE
#define RISE 0.5f                                         // 每往右一米，路高多少；往下走的写 -0.5
#endif
static inline float deck(v3 p) { return -0.50f + RISE * (p.x + 4.0f); }
static inline float under(v3 p) { return deck(p) - p.y; }      // 在路底下多深
static inline float tops(v3 p) { return std::fmax(step01(-0.10f, -0.55f, p.y - deck(p)), step01(1.34f, 1.62f, p.z)); }      // 台面压路的那一片不许起伏；石阶前头露出来的那一溜照真石头来
// 两头往里折成缝，边上一级一级进进出出，跟旁边一块插得上
static float ends(v3 p, const plane& L, const plane& R, int s) {
	const float y = p.y - RISE * p.x;
	return std::fmax(std::fmax(out(p, L) + 0.42f * (notches(y, 1.75f, s) - 0.4f), out(p, R) + 0.40f * (notches(y + 0.6f, 1.45f, s + 4) - 0.4f)), std::fabs(p.x) - 4.12f - 0.34f * notches(y + (p.x > 0 ? 3.1f : 0.0f), 1.3f, s + 10));
}
// 一道竖缝、斜缝：at 是缝上一点，n 是缝朝哪边，half 半个宽，bend 弯多少（米），再错几个小台阶
static float slit(v3 p, v3 at, v3 n, float half, float bend, int s) {
	n = norm(n); const float a = dot(p - at, n) + bend * gn(V(p.y * 0.55f, p.z * 0.25f, (float)s), s) + 0.6f * bend * (notches(p.y + 40.0f, 1.05f, s + 1) - 0.5f);
	return std::fabs(a) - half;
}
