shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
#include "res://look/fog.gdshaderinc"

// 主角碎开的黑片子。body 是他碎的那一格从镜头那儿拍下来的身影，印在一张裂好了的平面上：每一片带着自己那一块，飞到哪儿都是那一块。
// 裂缝从心口往外走，走到哪一片，哪一片先松开一道缝，再飞出去、打着转落下来，越来越小。
uniform vec3 tint = vec3(0.045, 0.048, 0.060);       // 跟 look/silhouette.gdshader 一个颜色
uniform sampler2D body : filter_linear, repeat_disable;
uniform float wide = 3.2;            // 拍下来的那一块多大（米）
uniform vec3 heart;                  // 心口在哪，片子都在这个平面上
uniform float lean = 0.0;            // 这一回的裂纹转了多少，回回不一样
uniform float t = 0.0;               // 碎了几格
uniform vec2 shove;                  // 挨的那一下往哪边推，人原来往哪边走（米每秒，已经合在一起）
uniform vec2 ground = vec2(-100.0, 0.0);             // 心口底下的地多高、往右一米升多少

const float SLOW = 4.2;              // 裂缝走一米要几格
const float GAP = 0.15;              // 松开的时候缩掉几成
const float DRAG = 2.4;              // 空气拖着：越大停得越快
const float FALL = 14.0;             // 往下掉多快
varying vec2 where;

void vertex() {
	mat2 turned = mat2(vec2(cos(lean), sin(lean)), vec2(-sin(lean), cos(lean)));
	vec2 from = turned * UV;         // 这一片的正中，离心口多少米
	vec2 edge = turned * VERTEX.xy - from;
	where = vec2(0.5, 0.5) + (from + edge) * vec2(1.0, -1.0) / wide;
	float far = length(from);
	float start = 1.0 + far * SLOW + COLOR.r * 1.4;
	float dt = max(t - start, 0.0) / 60.0;

	// 近心口的往四面迸，离得远的只是散了架往下掉
	vec2 v = from / max(far, 0.04) * mix(0.4, 2.4, COLOR.g * COLOR.g) / (0.6 + far) + shove * mix(0.35, 1.25, COLOR.b) + vec2(0.0, mix(-0.4, 1.2, COLOR.a));
	float air = (1.0 - exp(-DRAG * dt)) / DRAG;
	vec2 at = heart.xy + from + v * air - vec2(0.0, FALL / DRAG * (dt - air));

	// 自己打转，也翻着落：翻到侧面就只剩一条线
	float spin = (UV2.x - 0.5) * 16.0 * dt;
	float flip = mix(1.0, 11.0, UV2.y) * dt;
	vec2 axis = vec2(cos(COLOR.a * 6.283), sin(COLOR.a * 6.283));
	vec2 across = vec2(-axis.y, axis.x);
	edge = axis * dot(edge, axis) + across * dot(edge, across) * cos(flip);
	edge = mat2(vec2(cos(spin), sin(spin)), vec2(-sin(spin), cos(spin))) * edge;
	float life = mix(22.0, 38.0, COLOR.b);
	edge *= (1.0 - GAP * smoothstep(start - 3.0, start + 0.5, t)) * (1.0 - smoothstep(0.4, 1.0, (t - start) / life));

	at += edge;
	at.y = max(at.y, ground.x + (at.x - heart.x) * ground.y + 0.004);             // 落到地上就贴着地
	VERTEX = vec3(at, heart.z);
}

void fragment() {
	ALBEDO = into_mist(tint, heart.z, SCREEN_UV);
	ALPHA = smoothstep(0.3, 0.7, texture(body, where).a);
}
