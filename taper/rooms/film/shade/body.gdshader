shader_type spatial;
render_mode cull_disabled;
// 试验房里的人和敌人：还是全画面最黑的一块，但表面是真的，灯和逆光照得到，边上那一线亮是光自己打出来的，不是描的边。
// uniform 的名字照 look/silhouette.gdshader。灰模里敌人挨刀是发白（改 tint）；这间身后就是一片亮雾，一发白就化进雾里看不见了，
// 所以身子一直是黑的，挨刀那几格轮廓往外炸开一圈毛边，再收回来，像墨洇开（主美定的）。推多远由 skin.gd 看着 tint 给。

uniform vec3 tint = vec3(0.045, 0.048, 0.060);       // 这里只当“正在挨刀”的记号，颜色不用它
uniform float burst = 0.0;                           // 轮廓顺着法线推几米，0 = 平常；法线朝里的网格给负数
uniform float roll = 0.0;                            // 每一格换一副毛边
uniform float rough : hint_range(0.05, 1.0) = 0.62;
uniform float sheen : hint_range(0.0, 1.0) = 0.42;   // 反光多强。0 = 纯黑的影子，只挡光

const vec3 INK = vec3(0.045, 0.048, 0.060);

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

float dice(vec3 p) {
	return fract(sin(dot(floor(p), vec3(12.9898, 78.233, 37.719)) + roll) * 43758.5453);
}

void vertex() {
	if (burst != 0.0) {
		float r = dice(VERTEX * 41.0);
		VERTEX += NORMAL * burst * (0.15 + 1.35 * r * r);
	}
}

void fragment() {
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	// 底色压得比灰模里还黑：灰模那个数是平涂的，这里还要加上灯照出来的
	ALBEDO = to_linear(INK) * 0.35;
	ROUGHNESS = rough;
	SPECULAR = sheen;
}
