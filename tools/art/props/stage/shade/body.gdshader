shader_type spatial;
render_mode cull_disabled;
// 试验房里的人和敌人：还是全画面最黑的一块，但表面是真的，灯和逆光照得到，边上那一线亮是光自己打出来的，不是描的边。
// uniform 的名字照 look/silhouette.gdshader，敌人挨刀发白（改 tint）照常管用。

uniform vec3 tint = vec3(0.045, 0.048, 0.060);       // 屏幕上的颜色，和灰模里一样的写法
uniform float rough : hint_range(0.05, 1.0) = 0.62;
uniform float sheen : hint_range(0.0, 1.0) = 0.42;   // 反光多强。0 = 纯黑的影子，只挡光

const vec3 INK = vec3(0.045, 0.048, 0.060);

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

void fragment() {
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	// 底色压得比灰模里还黑：灰模那个数是平涂的，这里还要加上灯照出来的
	ALBEDO = to_linear(INK) * 0.35;
	ROUGHNESS = rough;
	SPECULAR = sheen;
	// 挨刀那几格：比底色亮出来的部分自己发光，周围多黑都看得见
	EMISSION = max(to_linear(tint) - to_linear(INK), vec3(0.0));
}
