// 烛火（12-17）：一小片水滴形的火苗，立在烛芯尖上。底下圆、上面尖，芯子近白、外面橙、尖上发暗；
// sway 让火苗尖左右偏一点、stretch 让它高矮一点（oil_room.gd 每帧给，很慢很小的晃：风雨里的残烛）。
// 规范 docs/08 §2.2：极亮值只给火和灯，这里只有几个像素大。塔顶那盏火绝对不晃，路边的残烛会晃，正好分得开。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

uniform float sway = 0.0;
uniform float stretch = 1.0;
uniform float strength = 1.0;
uniform vec3 core_color = vec3(1.0, 0.95, 0.80);
uniform vec3 body_color = vec3(1.0, 0.72, 0.32);
uniform vec3 tip_color = vec3(0.92, 0.40, 0.12);

vec3 undo_toe(vec3 c) {
	vec3 y = mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
	vec3 x = c + 0.03;
	for (int i = 0; i < 4; i++) {
		vec3 f = x * (x * (x * 0.305306011 + 0.682171111) + 0.012522878) - y;
		vec3 d = x * (x * 0.915918033 + 1.364342222) + 0.012522878;
		x -= f / d;
	}
	return x;
}

void fragment() {
	float y = (1.0 - UV.y) / stretch;                 // 0 = 烛芯，1 = 火苗尖
	float x = (UV.x - 0.5) * 2.0 - sway * y * y * 0.6;
	float yy = clamp(y, 0.0, 1.0);
	float w = 1.1 * pow(yy, 0.35) * pow(1.0 - yy, 0.8);          // 半宽：约三分之一高处最胖
	float d = abs(x) / max(w, 1e-3);
	// 镜头拉远时火苗只有两三个像素宽：边至少揉开一个多像素，不然晃起来是一格一格跳的
	float soft = max(0.45, 1.3 * fwidth(x) / max(w, 0.08));
	float a = (1.0 - smoothstep(1.0 - soft, 1.0, d)) * (1.0 - smoothstep(1.0 - 1.5 * fwidth(y), 1.0, y));
	float k = (1.0 - smoothstep(0.15, 0.75, d)) * smoothstep(0.03, 0.2, yy) * (1.0 - smoothstep(0.45, 0.85, yy));
	vec3 col = mix(tip_color, body_color, 1.0 - smoothstep(0.4, 1.0, yy));
	col = mix(col, core_color, k);
	a *= mix(0.45, 1.0, smoothstep(0.0, 0.14, yy));          // 贴着烛芯那一点是透的
	ALBEDO = undo_toe(col);
	ALPHA = a * strength;
}
