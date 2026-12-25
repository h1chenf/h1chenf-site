// 直接用用户那张图的一层：颜色就是图上的，照他那个镜头投到立着的网格上。停在图上那个镜头，和原图一个点对一个点；镜头往两边挪，远近才错开。
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D pic : filter_linear_mipmap, repeat_disable;
uniform vec4 box = vec4(0.0, 0.0, 1.0, 1.0); // 这一层占图上哪一块：左、上、宽、高，都是图的几成
uniform vec3 from; // 画这张图的镜头在哪
uniform vec3 shot = vec3(0.5952, 1.75, 0.6576); // 焦距 ÷ 图宽，图宽 ÷ 图高，天边在图上几成高
uniform sampler2D puff : filter_linear_mipmap, repeat_enable; // 光在蜡里慢慢走动用的花
uniform float alive = 0.0; // 光在里头走动多明显
uniform vec4 beat = vec4(7.0, 0.0, 0.0, 0.0); // 几秒亮一下；针尖的 x、z；亮多少
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (world.y < water && CAMERA_POSITION_WORLD.y < water) { // 拍倒影的镜头在水底下：伸到水里的那一截别挡着它
		discard;
	}
	vec3 q = world - from;
	vec2 at = vec2(0.5 + shot.x * q.x / -q.z, shot.z - shot.x * shot.y * q.y / -q.z);
	vec4 c = texture(pic, (at - box.xy) / box.zw, -0.7);
	vec3 lit = to_linear(c.rgb);
	if (alive > 0.0) {
		float t = clock < 0.0 ? TIME : clock;
		float n = texture(puff, vec2(world.x / 9.0, world.y / 26.0 + t * 0.021)).r + texture(puff, vec2(world.x / 5.0 + 0.4, world.y / 13.0 + t * 0.034)).r - 0.9; // 往下淌
		float tip = exp(-max(world.y, 0.0) / 1.5) * exp(-3.0 * fract(t / beat.x)) * beat.w; // 针尖隔几秒亮一下，水上那圈圈跟着荡开
		lit *= 1.0 + alive * n * smoothstep(0.05, 0.45, lit.g) + tip;
	}
	ALBEDO = finish(airy(lit, world, CAMERA_POSITION_WORLD) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = c.a;
}
