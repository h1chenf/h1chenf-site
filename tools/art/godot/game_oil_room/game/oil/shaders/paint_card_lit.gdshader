// 近层画（亭子、石台、石堆）专用：和 paint_card 一样把画原样贴在板上，多一个“石面接光”。
// 不加笔触：画上是什么就显示什么。远景板和针塔还用 paint_card（不受这团光）。
// 石面接光（12-17）：geo_tex 是 3D 结构在同一取景下的朝向和纵深（make_geo_map.py），
// 主角背后那团光按“朝向 · 光的方向”和离光的远近，把画的颜色在线性空间里乘亮一点：
// 朝着光的石面、倒角、台面亮，背着光的不亮；乘法保留画上石头本来的纹理（不像加一层雾那样发灰）。
//
// Compatibility 渲染器会把 unshaded 的颜色先用一条近似公式转成线性、最后再用精确公式转回来，
// 两条公式在暗端对不上（8/255 出来只剩 2/255，暗部会糊成一片黑）。这里先反着算一遍，出来就和原图一样。
shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D geo_tex : filter_linear, repeat_disable;
uniform vec2 tan_xy = vec2(0.28, 0.157);     // 游戏镜头半宽、半高的正切（画布 = 游戏镜头取景）
uniform vec2 geo_depth = vec2(40.0, 70.0);   // geo_tex.a 的量程（米）
uniform vec3 light_v = vec3(0.0, 0.0, -60.0);  // 光在游戏镜头空间里的位置（米）
uniform float light_gain = 0.0;              // 正对着光、贴着光时乘几（0 = 不亮）
uniform float light_r = 2.0;                 // 离光多远收到 0（米）；四分之一以内满强度
uniform float light_wrap = 0.25;             // 侧着光的面也留一点（软一点，不硬切）

vec3 lin_of(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

vec3 srgb_of(vec3 y) {
	return mix(1.055 * pow(y, vec3(1.0 / 2.4)) - 0.055, y * 12.92, lessThan(y, vec3(0.0031308)));
}

vec3 undo_toe(vec3 c) {
	vec3 y = mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));   // 精确的 sRGB → 线性
	vec3 x = c + 0.03;
	for (int i = 0; i < 4; i++) {                 // 牛顿法解 引擎那条近似公式(x) = y
		vec3 f = x * (x * (x * 0.305306011 + 0.682171111) + 0.012522878) - y;
		vec3 d = x * (x * 0.915918033 + 1.364342222) + 0.012522878;
		x -= f / d;
	}
	return x;
}

void fragment() {
	vec4 c = texture(tex, UV);
	ALBEDO = undo_toe(c.rgb);          // 不受光时和 paint_card 完全同一条算式（关光后逐像素不变）
	ALPHA = c.a;
	if (light_gain > 0.0) {
		vec4 g = texture(geo_tex, UV);
		if (g.a > 0.0) {
			vec3 n = normalize(g.rgb * 2.0 - 1.0);
			float dep = mix(geo_depth.x, geo_depth.y, (g.a * 255.0 - 1.0) / 254.0);
			vec3 p = vec3((UV.x * 2.0 - 1.0) * tan_xy.x * dep, (1.0 - UV.y * 2.0) * tan_xy.y * dep, -dep);
			vec3 l = light_v - p;
			float dist = length(l);
			float ndl = clamp((dot(n, l / max(dist, 1e-3)) + light_wrap) / (1.0 + light_wrap), 0.0, 1.0);
			float fall = 1.0 - smoothstep(light_r * 0.25, light_r, dist);
			ALBEDO = undo_toe(srgb_of(min(lin_of(c.rgb) * (1.0 + light_gain * ndl * fall), vec3(1.0))));
		}
	}
}
