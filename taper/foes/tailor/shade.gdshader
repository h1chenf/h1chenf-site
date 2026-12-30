shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://look/fog.gdshaderinc"

// 裁缝的灰模：黑剪影化进雾里，和主角一个办法。最黑的是主角，她浅一点，银发、白衬、脸再浅一档，两个人叠在一起才分得开
uniform sampler2D cloth : filter_linear_mipmap;      // 红 = 浅的：银发、白衬、脸
uniform vec3 dark = vec3(0.078, 0.083, 0.098);
uniform vec3 pale = vec3(0.185, 0.196, 0.215);
uniform float steel = 0.0;                           // 1 = 这是剪刃
uniform float lit = 0.0;                             // 整条刃亮到几成：架不住的重手
uniform vec3 lit_col = vec3(0.88, 0.34, 0.30);
uniform float flash = 0.0;                           // 挨了刀，亮一下
varying float world_z;

void vertex() {
	world_z = (MODEL_MATRIX * vec4(VERTEX, 1.0)).z;
}

void fragment() {
	vec3 c = mix(dark, pale, smoothstep(0.30, 0.60, texture(cloth, UV).r) * (1.0 - steel));
	c = mix(c, vec3(0.26, 0.27, 0.30), flash);
	c = mix(c, lit_col, lit);
	ALBEDO = into_mist(c, world_z, SCREEN_UV);
}
