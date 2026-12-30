shader_type spatial;
render_mode cull_disabled;
// 墨点、地上的墨、引线：湿的黑，灯一照有一点油亮。uniform 名字照 look/silhouette.gdshader。

uniform vec3 tint = vec3(0.045, 0.048, 0.060);

void fragment() {
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	ALBEDO = vec3(0.0015);
	ROUGHNESS = 0.16;
	SPECULAR = 0.5;
}
