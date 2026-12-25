// 裁缝戏台的大理石台面：一道道亮纹、暗纹是从用户那张图上取的，照他那个镜头投到地上；凑近了再加一层自己的细筋。
// 亮在哪儿看 lightmap（从上往下看的一张图）；倒影是真的镜子，贴着地看过去竖着拖开。远处没进后厅的雾里。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable; // R 宽的深纹、G 细筋、B 深浅、A 磨得多亮
uniform sampler2D lightmap : filter_linear, repeat_disable, hint_default_white; // 光（开方存）
uniform vec4 chart = vec4(0.0, 0.0, 1.0, 1.0); // lightmap 盖住哪一块：左、远边（Godot 的 z）、宽、长
uniform sampler2D drawn : filter_linear_mipmap, repeat_disable; // 图上的花纹：0.5 是不变，每加 1/6 亮一倍
uniform vec4 drawn_box = vec4(0.0, 0.0, 1.0, 1.0); // 占用户图上哪一块（像素）：左、上、宽、高
uniform float drawn_on = 1.0;
uniform sampler2D behind : filter_linear_mipmap, repeat_disable; // 后厅那张图：台面往里走，化进它里头
uniform vec4 behind_box = vec4(0.0, 0.0, 1.0, 1.0);
uniform vec2 melt = vec2(26.0, 32.0); // 离镜头几米开始化、到几米化完
uniform vec2 walls = vec2(1000.0, -1000.0); // 后厅的侧墙离中线几米、尽头那面墙在哪（Godot 的 z）
uniform vec3 from; // 那张图的镜头在哪
uniform vec3 shot; // 焦距、中线在第几列、地平线在第几行
uniform vec3 body = vec3(0.60, 0.61, 0.65);
uniform vec3 vein_col = vec3(0.10, 0.10, 0.13);
uniform vec2 span = vec2(11.0, 6.4); // 那张细纹一铺横几米、深几米
uniform float own = 0.35; // 自己的细纹有多明显
uniform float range = 3.0;
uniform float gain = 1.0;
uniform float shine = 1.0; // 倒影多亮
uniform float least = 0.05; // 正着看也照得见几成
uniform bool use_mirror = false;
uniform sampler2D mirror : filter_linear_mipmap, repeat_disable, hint_default_black;
uniform mat4 mirror_view;
uniform float mirror_on = 1.0;
uniform float smear = 1.0; // 倒影竖着拖多长
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;

void vertex() {
	world = VERTEX;
	facing = NORMAL;
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 v = eye - world;
	float far = length(v);
	v /= far;
	vec4 t = texture(tex, world.xz / span);
	float dark = clamp(t.r * 0.86 * own + t.g * 0.6 * own, 0.0, 1.0);
	vec3 base = mix(body * mix(1.0, 0.60 + 0.80 * t.b, 0.4 + own), vein_col, dark);
	vec3 lm = texture(lightmap, (world.xz - chart.xy) / chart.zw).rgb;
	vec3 c = base * lm * lm * range * gain;

	float f = least + (1.0 - least) * pow(1.0 - max(dot(v, facing), 0.0), 5.0);
	f *= shine * (0.72 + 0.28 * t.a) * (1.0 - 0.45 * dark) * smoothstep(0.5, 0.95, facing.y);
	if (use_mirror && mirror_on > 0.0) {
		vec4 h = mirror_view * vec4(world, 1.0);
		vec2 uv = h.xy / h.w * 0.5 + 0.5;
		uv.y = 1.0 - uv.y;
		uv += vec2((t.a - 0.5) * 0.010, 0.0);
		vec3 sum = vec3(0.0);
		float all = 0.0;
		float jump = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))) - 0.5;
		for (int i = 0; i < 16; i++) { // 竖着拖开；每个像素错开一点，不然横的窗格会重成好几道
			float o = float(i) - 7.5 + jump;
			float k = exp(-o * o * 0.035);
			vec2 z = clamp(uv + vec2(0.0, o * 0.0058 * smear), vec2(0.002), vec2(0.998));
			sum += to_linear(textureLod(mirror, z, 0.0).rgb) * k;
			all += k;
		}
		c = c * (1.0 - 0.6 * f) + sum / all * f * mirror_on;
	}
	vec3 q = world - from;
	vec2 px = vec2(shot.y + shot.x * q.x / -q.z, shot.z - shot.x * q.y / -q.z);
	vec3 band = texture(drawn, (px - drawn_box.xy) / drawn_box.zw, -0.5).rgb;
	c *= mix(vec3(1.0), exp2((band - 0.5) * 6.0), drawn_on);
	c = airy(c, world, eye);
	// 化进去的那一段当成墙接着往下长：顺着视线找到墙上那一点，再问它在图上哪儿。直接拿地上这一点去问，镜头一挪，墙根的竖线会歪着倒下来
	float reach = min((walls.y - eye.z) / min(-v.z, -1e-4), (sign(-v.x) * walls.x - eye.x) / (abs(v.x) < 1e-4 ? 1e-4 : -v.x));
	vec3 w = eye - v * max(reach, far) - from;
	vec2 at = (vec2(shot.y + shot.x * w.x / -w.z, shot.z - shot.x * w.y / -w.z) - behind_box.xy) / behind_box.zw;
	c = mix(c, misty(to_linear(texture(behind, min(at, vec2(1.0, 0.990))).rgb), world, eye), smoothstep(melt.x, melt.y, -q.z) * 0.94 + smoothstep(melt.y, melt.y + 16.0, -q.z) * 0.06); // 到头全化进去，不然台面的尽头是一道横线
	ALBEDO = finish(c * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
