// 探石层的公共部分（栈道后头）：一层一层的硬石头，往右下斜八度（下坡、压顶的几件自己改）。厚的一层是整块，中间只有一两道竖缝；薄的几层像石板，一片比一片短，断成台阶。
// 顶面往后往下斜，镜头里看不见，只剩前沿一条细亮边；底下往后往上收。每件自己列有哪几层、各从哪儿断到哪儿。
// 用法：先 #define FLOOR_Y、BOX，包 core/cliff/scan，再包这份；接着写 T、GONE 两张表和 SEED，最后包 ledge_end.hpp
#pragma once
#ifndef DIP_
#define DIP_ 0.140f                                       // 层往哪边斜的：正数往右低。下坡那一件往左低，自己先写 DIP_
#endif
#ifndef BACKFALL_
#define BACKFALL_ 0.26f
#endif
#ifndef ENDS_
#define ENDS_ 0.38f                                       // 两头断面上，真崖的起伏留几成：给足了，朝着光的那片断面上一道道竖着流下来，像木头、像蜡；压平了才像石头裂开的面
#endif
#ifndef LULL
#define LULL(p) V(ENDS_, 1, 1)
#endif
static const float DIP = DIP_, BACKFALL = BACKFALL_;          // 每米往右低多少；顶面往后每米低多少（比镜头低头的角度陡，就看不见）
static const v3 LAY = norm(V(DIP, 1.0f, -BACKFALL));
static inline float level(v3 p) { return p.y + DIP * p.x - BACKFALL * (p.z + 1.30f); }      // 在第几层：顺着层走，这个数不变
// 一层里的一块：左右断在哪儿、底和顶在第几层、前脸在哪儿、两头的断面往哪边歪（每高一米往左多少）、断面斜着进去多少（每往前一米往左多少）、
// 棱磨得多圆、另外再翘多少（每米往右低多少）、右上角磕掉多大
struct bed { float x0, x1, s0, s1, z, lean0, lean1, skew0, skew1, round, tip, knock; };
struct bite { v3 at, half; float turn, rise; };             // 掉了的一块：在哪儿、半个多大、两边歪多少、顶上那道裂面每米往右低多少（斜着崩的，不是方方正正一个门洞）
