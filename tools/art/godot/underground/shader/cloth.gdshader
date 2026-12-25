// 布：幕布和裙子。颜色和细褶在一张大图上（用户那张图除掉照在上面的光，开方存），大褶子是真的面，光是算出来的。
// 幕布能拉：CUSTOM2 是拉上以后每个点在哪，CUSTOM3 是那时照到的光。裙子能转：光按朝向现算（turning.gdshaderinc）。
// 点上带的：COLOR 光（开方存）+ 挤不挤；CUSTOM0 的第四个数是深浅；CUSTOM1 离台中央多近、离顶多远、背面照到几成。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "turning.gdshaderinc"
uniform sampler2D atlas : filter_linear_mipmap_anisotropic, repeat_disable, hint_default_white;
uniform float drawn = 1.0; // 1：颜色照那张大图，0：一块素布
uniform vec3 body = vec3(0.7); // 素布什么颜色；图上画的褶子一拉就抻花了，所以一走动就换成它
uniform float gain = 1.0; // 大图和点上的深浅合起来还不够亮的，在这儿补
uniform float through = 0.25; // 背后的光透过来几成
uniform float hollow = 0.35; // 裙子里头剩几成亮
uniform float range = 3.0;
uniform float pull = 0.0; // 幕布拉上几成
uniform float clock = -1.0;
uniform float sway = 1.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying vec4 lit;
varying vec3 behind; // 背面照到的光
varying float tone;
varying float shut;

void vertex() {
	vec3 at = VERTEX;
	vec4 sort = unpack(CUSTOM1.x);
	float tight = COLOR.a;
	lit = vec4(COLOR.rgb * COLOR.rgb * range, tight);
	tone = unpack(CUSTOM0.x).a * 2.0;
	shut = 0.0;
	if (pull > 0.0) { // 靠台中央、靠上头的先走，拖在地上的最后到
		float lag = 0.55 * (1.0 - sort.r) + 0.45 * sort.g;
		shut = smoothstep(0.0, 1.0, clamp(pull * 1.5 - 0.5 * lag, 0.0, 1.0));
		float t = clock < 0.0 ? TIME : clock;
		at = mix(at, CUSTOM2.xyz, shut);
		at.z += 4.0 * shut * (1.0 - shut) * 0.30 * sort.g * sin(sort.r * 9.0 + sort.g * 4.0 - t * 2.6);
		at.y += 4.0 * shut * (1.0 - shut) * 0.10 * sort.g;
		vec3 late = unpack(CUSTOM3.x).rgb;
		lit.rgb = mix(lit.rgb, late * late * range, smoothstep(0.0, 0.7, shut));
	}
	VERTEX = at;
	world = (MODEL_MATRIX * vec4(at, 1.0)).xyz;
	facing = normalize(mat3(MODEL_MATRIX) * NORMAL);
	behind = lit.rgb * sort.b;
	if (turns > 0.5) {
		vec3 a = around(facing, world.y), b = around(-facing, world.y);
		lit.rgb *= (a + through * b) / range;
		behind = b * tight * hollow;
	}
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	if (eye.y < water && world.y < water) {
		discard;
	}
	vec3 dye = texture(atlas, UV, min(shut * 12.0, 3.0)).rgb; // 一走动就糊开，抻花的褶子不会一块块地露出来
	vec3 base = mix(body, dye * dye * tone * gain, drawn * smoothstep(0.42, 0.03, shut));
	float front = smoothstep(-0.15, 0.15, dot(normalize(facing), normalize(eye - world))); // 正面还是背面按圆滑的朝向算：侧着的褶子上一个个小三角一会儿正一会儿反，会花成网点
	front = mix(front, 1.0, shut); // 拉上以后的光是照拉上的样子算好的，朝向还是收着时候的，不能再用
	vec3 c = base * max(mix(behind, lit.rgb, front), vec3(0.0));
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
