// 铁花门：一片薄板，颜色和镂空都是用户那张图上的，照合着时候的位置投上去（和 onto 一样）；门转开了，花样跟着门走。
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_always, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D pic : filter_linear_mipmap_anisotropic, repeat_disable; // 第四个数：哪儿有铁条
uniform vec4 box = vec4(0.0, 0.0, 1.0, 1.0); // 这张图占用户图上哪一块（像素）：左、上、宽、高
uniform vec3 from; // 那张图的镜头在哪
uniform vec3 shot; // 焦距、中线在第几列、地平线在第几行
uniform vec3 home; // 合着的时候合页在哪
uniform float range = 3.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 rest;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	rest = VERTEX + home;
}

void fragment() {
	vec3 q = rest - from;
	vec2 at = (vec2(shot.y - shot.x * q.x / q.z, shot.z + shot.x * q.y / q.z) - box.xy) / box.zw;
	vec4 c = texture(pic, at, -0.8);
	if (c.a < 0.02 || (CAMERA_POSITION_WORLD.y < water && world.y < water)) {
		discard;
	}
	ALBEDO = finish(misty(to_linear(c.rgb), world, CAMERA_POSITION_WORLD) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = c.a;
}
