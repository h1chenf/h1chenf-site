shader_type spatial;
render_mode unshaded, shadows_disabled;
void vertex() { VERTEX = vec3(0.0); }
void fragment() { discard; }
