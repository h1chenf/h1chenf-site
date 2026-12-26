// 新画法共用：湿的东西面上映出来的光。黑石头、铺路石、皮革都从这儿取，场地里换的只是雾和天光的颜色。
uniform vec3 mist_seen = vec3(0.115, 0.138, 0.165); // 远处那片亮雾映在湿面上多亮
uniform vec3 mist_dir = vec3(0.0, 0.0, -1.0); // 亮雾在哪边
uniform vec4 key = vec4(-0.42, 0.66, -0.62, 1.0); // 头顶偏后那片冷光：从哪边来、多亮
uniform vec3 key_col = vec3(0.62, 0.70, 0.82);

// 顺着 r 看出去映到什么。rough：0 像镜子，1 糊成一片
vec3 mirrored(vec3 r, float rough) {
	float w = mix(0.13, 0.55, rough);
	float band = exp(-pow((r.y - 0.05) / w, 2.0));
	float toward = 0.5 + 0.5 * dot(normalize(vec3(r.x, 0.001, r.z)), normalize(vec3(mist_dir.x, 0.0, mist_dir.z)));
	vec3 c = mist_seen * band * (0.06 + 0.94 * toward * toward);
	float g = mix(48.0, 3.0, sqrt(rough));
	c += key_col * key.w * pow(max(dot(r, normalize(key.xyz)), 0.0), g) * (g + 6.0) * 0.022;
	return c;
}
