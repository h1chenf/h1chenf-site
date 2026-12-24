// 吊着的裙子。网格照 Blender 的坐标存（颈口是原点，x 右、y 往里、z 上），裙摆怎么撑开、怎么拖在后面在这里算。
//   颜色 rgb = 料的颜色开过方，a = 正面被挡住多少；UV.x = 反面被挡住多少
shader_type spatial;
render_mode unshaded, cull_disabled, skip_vertex_transform, depth_draw_always;
#include "stage_light.gdshaderinc"

uniform float flare = 0.0;                // 裙摆撑开几成
uniform float twist = 0.9;                // 撑开时底下比上面多拧多少（弧度）
uniform float seed = 0.0;                 // 每件的褶子不一样
uniform vec3 lag = vec3(0.0);             // 底下落在上面后头多少米（世界方向）
uniform float wave = 0.0;                 // 裙摆晃到哪儿了
uniform float mirror = 1.0;               // 她朝左时整张图翻过来贴，光先反着打
uniform vec3 origin = vec3(0.0);          // 画在她那块小画布里的裙子：小画布的原点在台上哪儿
uniform float glow = 0.0;                 // 要扫到人之前，裙摆边上亮起来
uniform vec3 glow_col = vec3(1.0, 0.72, 0.18);
uniform float farther = 1.0;              // 真该在多远（比摆的地方远几倍）：雾照真的算
uniform float ghost = 0.0;                // 隐到黑里去几成
uniform float lit = 1.0;                  // 这一件自己几成亮（后厅最边上那件本来就在暗处）
uniform vec4 rig = vec4(0.62, 0.85, 0.45, 0.34);   // 台前、头顶、背后、四周，各打多亮

varying vec3 wpos;
varying vec3 wnor;
varying float hem;
varying float behind;
varying float bust;

vec3 shape(vec3 v) {
	float h = -v.z;
	float r = length(v.xy);
	float a = atan(v.y, v.x);
	float u = clamp((h - 0.85) / 1.75, 0.0, 1.0);
	float e = max(h - 2.6, 0.0);
	float core = min(h, 2.6);
	float ph = sin(a * 3.0 + seed) * 0.5 + sin(a * 5.0 + seed * 2.1) * 0.5;
	float open = min(1.0, flare * 1.3);
	float R = r * (1.0 + 0.25 * flare * u) + flare * pow(u, 1.25) * (0.78 + 0.13 * ph) + e * 0.85 * open;
	float Z = -(core - flare * pow(u, 1.6) * (0.62 + 0.10 * ph)) - e * (1.0 - 0.85 * open);
	a -= twist * flare * pow(u, 1.2);
	Z += flare * u * 0.05 * sin(a * 4.0 + wave * 2.0);
	return vec3(R * cos(a), R * sin(a), Z);
}

vec3 place(vec3 v, mat4 m, out float low) {
	vec3 q = shape(v);
	float u = clamp((-v.z - 0.35) / 2.4, 0.0, 1.6);
	vec3 w = (m * vec4(q.x, q.z, -q.y, 1.0)).xyz;
	w += lag * u * u;
	w.x += 0.035 * u * u * sin(wave + seed + w.y * 1.3);
	low = max(0.02 - w.y, 0.0);
	if (low > 0.0) {                      // 拖到地上的布条压平、往外摊
		vec2 out_ = w.xz - m[3].xz;
		w.xz += normalize(out_ + 1e-4) * low * 0.45;
		w.y = 0.02 + 0.02 * abs(sin(v.x * 19.0 + v.y * 13.0));
	}
	return w;
}

void vertex() {
	vec3 n = normalize(NORMAL);
	vec3 t = normalize(abs(n.z) < 0.9 ? cross(n, vec3(0.0, 0.0, 1.0)) : cross(n, vec3(1.0, 0.0, 0.0)));
	vec3 b = cross(n, t);
	float l0;
	float l1;
	vec3 p = place(VERTEX, MODEL_MATRIX, l0);
	vec3 pt = place(VERTEX + t * 0.01, MODEL_MATRIX, l1);
	vec3 pb = place(VERTEX + b * 0.01, MODEL_MATRIX, l1);
	vec3 nn = cross(pt - p, pb - p);
	wnor = normalize(nn + vec3(0.0, 1e-7, 0.0));
	behind = UV.x;
	bust = 1.0 - smoothstep(0.52, 0.66, -VERTEX.z);
	wpos = p;
	hem = clamp((-VERTEX.z - 1.4) / 1.2, 0.0, 1.0);
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	NORMAL = normalize((VIEW_MATRIX * vec4(wnor, 0.0)).xyz);
}

void fragment() {
	vec3 n = normalize(wnor);
	vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 flat_n = normalize(cross(dFdx(wpos), dFdy(wpos)));
	flat_n *= dot(flat_n, v) < 0.0 ? -1.0 : 1.0;
	bool front = dot(n, flat_n) > 0.0;    // 照这一小片真朝哪边判正反；拿揉圆的法线判，轮廓上会勒出一圈黑线
	if (!front) {
		n = -n;
	}
	n.x *= mirror;
	v.x *= mirror;
	// 侧着只剩一两个像素宽的布条，抗锯齿会把“被挡住多少”往外推过头，边上亮出一串小点：变得太急的地方往暗里收
	vec2 seen = vec2(COLOR.a, behind);
	seen = clamp(seen - max(fwidth(seen) * 1.5 - 0.10, 0.0), 0.0, 1.0);
	float ao = front ? seen.x : seen.y;
	ao = mix(ao, 1.0, bust * 0.75);           // 人台身上贴着一层布，算出来的遮挡太重
	float away = smoothstep(6.0, 14.0, (origin.z + wpos.z) * -1.0);
	ao = mix(mix(0.14, 0.34, away), 1.0, pow(ao, 1.6));       // 远的那几件只有几十个像素宽，缝里别黑得发花
	vec3 c = pow(COLOR.rgb, vec3(1.62)) * (1.0 + 0.25 * bust);
	vec3 here = vec3(wpos.x * mirror, wpos.yz) + origin;
	// 照搬 Blender 那套灯（look.py）：台前上方对着裙子的几盏、头顶那一束、台里往外勾边的背光、四周一点天光
	float deep = -here.z;
	float hall = smoothstep(7.0, 15.0, deep);                    // 后厅里的每件自己带一盏，从前上方斜着照
	vec3 to_f = normalize(mix(vec3(0.5 - here.x * 0.35, 7.6 - here.y, 4.2 + deep), vec3(-here.x * 0.5, 7.6, 7.0), hall));
	vec3 to_t = normalize(vec3(-here.x, 16.0 - here.y, deep - 2.8));
	vec3 to_b = normalize(mix(vec3(-here.x * 0.6, 10.5 - here.y, deep - 12.0), vec3(-here.x, 9.0, deep - 44.0), hall));
	float front_on = clamp(dot(n, to_f), 0.0, 1.0);
	float top_on = clamp((dot(n, to_t) + 0.10) / 1.10, 0.0, 1.0);
	float back_on = clamp((dot(n, to_b) + 0.25) / 1.25, 0.0, 1.0);
	float edge = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 3.0);
	vec3 light = vec3(1.0, 0.966, 0.960) * (front_on * rig.x + top_on * rig.y) + vec3(0.74, 0.85, 1.0) * (back_on + edge * 0.35) * rig.z + vec3(0.80, 0.87, 1.0) * mix(0.35, 1.0, 0.5 + 0.5 * n.y) * rig.w;
	light *= mix(1.0, 0.62 * lit, hall);
	vec2 at = vec2(here.x, -here.z);
	float s = spot_at(spot, at) + spot_at(spot_b, at);
	vec3 y = c * light * ao * (house + s * 1.3);
	vec3 to = LAMP_AT - here;
	float dl = length(to);
	y += c * LAMP_COL * lamp * ao * clamp(dot(n, to / dl), 0.0, 1.0) * 9.0 / (dl * dl + 1.0);
	y = min(y, vec3(0.42)) + 0.24 * (1.0 - exp(-max(y - 0.42, 0.0) / 0.24));      // 亮的地方压住：最亮的一档留给火和预警
	y = mix(y, glow_col * (0.35 + 0.65 * edge), glow * smoothstep(0.80, 1.0, hem) * 0.75);      // 只亮裙边那一圈，不把整块料染黄
	float f = fog_at((CAM_Z - here.z) * farther);
	y = mix(y, FOG_COL * house, f);
	y *= 1.0 - ghost;
	ALBEDO = show(y);
	ALPHA = 1.0;                          // 不走“先画一遍深浅再上色”：两遍算出来差一丝，碎布条边上会漏出一串灰白点（见 curtain.gdshader）
}
