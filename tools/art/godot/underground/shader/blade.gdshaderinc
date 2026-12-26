// 光刀：一束边很利的冷光，房间里最多两束。站在光那边正着看过来，最先挡住光的东西有多远，烘成一张图（../../underground/style/blade.py）。
// 墙、瓦、水、走动的人、雨、光里的雾，都从这一张图上问“照没照到”，所以光的边和影子处处对得上，人走进去身上也有一道明暗的界。
uniform sampler2D blade_a : filter_nearest, repeat_disable, hint_default_black; // RG 挡在多远（16 位），B 这一处放不放光
uniform sampler2D blade_b : filter_nearest, repeat_disable, hint_default_black;
uniform vec4 blade_a_x = vec4(0.0); // 场地里的一点 → 图上的横、竖、深，都是 0 到 1
uniform vec4 blade_a_y = vec4(0.0);
uniform vec4 blade_a_z = vec4(0.0);
uniform vec4 blade_b_x = vec4(0.0);
uniform vec4 blade_b_y = vec4(0.0);
uniform vec4 blade_b_z = vec4(0.0);
uniform vec3 blade_a_to = vec3(0.0, 1.0, 0.0); // 往光那边看
uniform vec3 blade_b_to = vec3(0.0, 1.0, 0.0);
uniform vec3 blade_a_col = vec3(0.0); // 正对着光、底色 1 的东西有多亮；0 是没有这束光
uniform vec3 blade_b_col = vec3(0.0);
// 人也挡光：stage.gd 每帧从光那边给人拍一张小剪影，落在人后头的东西查一下在不在剪影里。人自己身上不查
uniform sampler2D blade_a_man : filter_linear, repeat_disable, hint_default_transparent;
uniform sampler2D blade_b_man : filter_linear, repeat_disable, hint_default_transparent;
uniform vec4 blade_a_man_x = vec4(0.0); // 场地里的一点 → 剪影上的横、竖（0 到 1），离人多远（米，顺着光往后）
uniform vec4 blade_a_man_y = vec4(0.0);
uniform vec4 blade_a_man_z = vec4(0.0);
uniform vec4 blade_b_man_x = vec4(0.0);
uniform vec4 blade_b_man_y = vec4(0.0);
uniform vec4 blade_b_man_z = vec4(0.0);

float past_man(sampler2D t, vec4 x, vec4 y, vec4 z, vec3 p) {
	vec4 w = vec4(p, 1.0);
	vec2 q = vec2(dot(x, w), dot(y, w));
	if (dot(z, w) < 0.0 || min(q.x, q.y) < 0.0 || max(q.x, q.y) > 1.0 || x == vec4(0.0)) {
		return 1.0;
	}
	return 1.0 - textureLod(t, q, 0.0).a;
}

float blade_hit(sampler2D t, vec4 x, vec4 y, vec4 z, vec3 p, float slack) {
	vec4 w = vec4(p, 1.0);
	vec3 q = vec3(dot(x, w), dot(y, w), dot(z, w) - slack * length(z.xyz));
	if (min(q.x, q.y) < 0.0 || max(q.x, q.y) > 1.0) {
		return 0.0;
	}
	ivec2 size = textureSize(t, 0);
	vec2 at = q.xy * vec2(size) - 0.5;
	ivec2 i = ivec2(floor(at));
	vec2 f = at - vec2(i);
	float sum = 0.0;
	for (int k = 0; k < 4; k++) {
		ivec2 o = ivec2(k & 1, k >> 1);
		vec4 d = texelFetch(t, clamp(i + o, ivec2(0), size - 1), 0);
		float lit = q.z <= dot(d.rg, vec2(255.0 * 256.0, 255.0)) / 65535.0 ? d.b : 0.0;
		sum += lit * (o.x == 1 ? f.x : 1.0 - f.x) * (o.y == 1 ? f.y : 1.0 - f.y);
	}
	return sum;
}

// 照到几成。slack：往光那边让出几米，纸、布自己挡不住自己
float in_a(vec3 p, float slack) {
	return blade_a_col.g > 0.0 ? blade_hit(blade_a, blade_a_x, blade_a_y, blade_a_z, p, slack) * past_man(blade_a_man, blade_a_man_x, blade_a_man_y, blade_a_man_z, p) : 0.0;
}

float in_b(vec3 p, float slack) {
	return blade_b_col.g > 0.0 ? blade_hit(blade_b, blade_b_x, blade_b_y, blade_b_z, p, slack) * past_man(blade_b_man, blade_b_man_x, blade_b_man_y, blade_b_man_z, p) : 0.0;
}

// 湿的东西被光刀照到：底子吃进去的一份，加上水膜上映出来的一份。m 是带细纹的朝向，n 是大面的
vec3 blade_on(vec3 p, vec3 n, vec3 m, vec3 v, vec3 skin, float rough, float film, float slack) {
	vec3 c = vec3(0.0);
	for (int i = 0; i < 2; i++) {
		vec3 to = i == 0 ? blade_a_to : blade_b_to;
		vec3 col = i == 0 ? blade_a_col : blade_b_col;
		float face = dot(n, to);
		if (col.g <= 0.0 || face <= 0.0) {
			continue;
		}
		float s = i == 0 ? in_a(p + n * 0.02, slack) : in_b(p + n * 0.02, slack);
		if (s <= 0.0) {
			continue;
		}
		float nl = max(dot(m, to), 0.0);
		vec3 h = normalize(to + v);
		float g = mix(260.0, 9.0, sqrt(rough));
		float f = 0.045 + 0.95 * pow(1.0 - max(dot(h, v), 0.0), 5.0);
		c += col * s * smoothstep(0.0, 0.10, face) * (skin * nl + film * f * pow(max(dot(m, h), 0.0), g) * (g + 2.0) * 0.125 * nl);
	}
	return c;
}
