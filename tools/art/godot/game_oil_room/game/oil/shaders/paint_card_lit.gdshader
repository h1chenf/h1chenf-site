// 近层画（亭子、石台、石堆）专用：和 paint_card 一样把画原样贴在板上，多一样：残烛的暖光照到石头上（12-17）。
// 远景板和针塔还用 paint_card（烛光照不到那么远）。
//
// geo_tex 是 3D 结构在同一取景下的朝向和纵深（tools/art/godot/game_oil_room/make_geo_map.py），画上的石块缝和模型对得上。
// 每支烛火是一个点光：照度 = 强度 × (朝向 · 光的方向) ÷ 距离²（真实的平方反比，离远了很快就没），
// 几支加起来以后压一下高光（贴着火的那一小块不烧白），再乘到画的颜色上（线性空间）：
// 朝着火的石面、倒角亮，背着火的面和石缝不亮，画上石头的纹理留着。
// 画上近乎死黑的地方（石缝、墙洞深处）只按极暗的石头受一点光：缝还是黑的，像真的缝。
// 烛光照不到的像素走的是和 paint_card 同一条算式，和没有蜡烛时逐像素一样。
//
// Compatibility 渲染器会把 unshaded 的颜色先用一条近似公式转成线性、最后再用精确公式转回来，
// 两条公式在暗端对不上（8/255 出来只剩 2/255，暗部会糊成一片黑）。这里先反着算一遍，出来就和原图一样。
shader_type spatial;
render_mode unshaded, cull_disabled;

const int MAX_LIGHTS = 6;

uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D geo_tex : filter_linear, repeat_disable;
uniform vec2 tan_xy = vec2(0.157, 0.088);    // 游戏镜头半宽、半高的正切（画布 = 游戏镜头取景）
uniform vec2 geo_depth = vec2(40.0, 70.0);   // geo_tex.a 的量程（米）
uniform int light_count = 0;
uniform vec3 light_pos[MAX_LIGHTS];          // 烛火在游戏镜头空间里的位置（米）
uniform float light_i[MAX_LIGHTS];           // 强度（已经带上火苗的微晃）
uniform vec3 light_tint = vec3(1.0, 0.66, 0.36);   // 烛火的暖色（线性空间里三个通道各乘多少）
uniform float light_r = 2.4;                 // 再远就当照不到（米）
uniform float e_max = 5.0;                   // 高光压到最多乘 1 + 这么多
uniform float dark_floor = 0.002;            // 画上比这还黑的地方，按这么亮受光（线性，V≈0.2）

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
	ALBEDO = undo_toe(c.rgb);          // 烛光照不到时和 paint_card 完全同一条算式
	ALPHA = c.a;
	if (light_count > 0) {
		vec4 g = texture(geo_tex, UV);
		if (g.a > 0.0) {
			vec3 n = normalize(g.rgb * 2.0 - 1.0);
			float dep = mix(geo_depth.x, geo_depth.y, (g.a * 255.0 - 1.0) / 254.0);
			vec3 p = vec3((UV.x * 2.0 - 1.0) * tan_xy.x * dep, (1.0 - UV.y * 2.0) * tan_xy.y * dep, -dep);
			float e = 0.0;
			for (int i = 0; i < light_count; i++) {
				vec3 l = light_pos[i] - p;
				float d2 = dot(l, l);
				float win = clamp(1.0 - d2 / (light_r * light_r), 0.0, 1.0);
				float ndl = clamp(dot(n, l * inversesqrt(max(d2, 1e-6))), 0.0, 1.0);
				e += light_i[i] / (d2 + 0.02) * win * win * ndl;
			}
			if (e > 0.0) {
				e = e_max * (1.0 - exp(-e / e_max));
				vec3 lin = lin_of(c.rgb);
				lin += max(lin, vec3(dark_floor)) * e * light_tint;
				ALBEDO = undo_toe(srgb_of(min(lin, vec3(1.0))));
			}
		}
	}
}
