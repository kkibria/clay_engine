---

title: Deferred Shading and Depth

---

# {{ page.title }}

## In this chapter

> How do we shade from a G-buffer and rebuild 3D position from depth?

The prepass left us a normal, a material id, and a depth value per pixel. Now a single fullscreen pass must turn that back into color. The hard part is position: we have no vertex data anymore, only depth.

## The fullscreen pass

```glsl
void main()
{
	vec2 screenco = vec2(gl_FragCoord.xy) * invscreenres;

#ifdef DEFERRED_SHADING
	ivec2 texel = ivec2(gl_FragCoord.xy);
	mat_id = texelFetch(idtex, texel, 0).r;

	/* early out (manual stencil test) */
	if (mat_id == 0)
		discard;

	float depth = texelFetch(depthtex, texel, 0).r;
	vec3 N = normal_decode(texelFetch(normaltex, texel, 0).rg);
	if (mat_id < 0) {
		N = -N;
	}
	mat_id = abs(mat_id) - 1;
#else
	float depth = gl_FragCoord.z;
	vec3 N = normal;
#endif

	vec3 position = get_view_space_from_depth(screenco, depth);

	vec3 col = shade(N, position, depth, screenco);

	fragColor = vec4(col, 1.0);
}
```

Four steps: read the G-buffer, discard empty pixels, decode the normal, reconstruct position.

`texelFetch` rather than `texture`: we want the exact texel at integer coordinates, with no filtering. A bilinear sample across a material boundary would mix two unrelated normals or ids.

The `discard` is a manual stencil test (a per-pixel mask: the id buffer decides which pixels are shaded). Background pixels have id zero; there is no point shading them, and skipping them saves real work.

## Decoding the normal

`normal_decode` inverts the spheremap transform from Chapter 21. Then the sign trick is undone:

```glsl
if (mat_id < 0) {
	N = -N;
}
mat_id = abs(mat_id) - 1;
```

A negative id meant the fragment was back-facing, and its normal was flipped before storage. Flipping it back restores the true surface orientation for shading. After that, the id is made positive and decremented, recovering the original material index.

## Reconstructing position

This is the centerpiece. Given a UV coordinate and a depth-buffer value, find the view-space position of the surface.

```glsl
vec3 get_view_space_from_depth(in vec2 uvcoords, in float depth)
{
	if (WinMatrix[3][3] == 0.0) {
		/* Perspective */
		float d = 2.0 * depth - 1.0;

		float zview = -WinMatrix[3][2] / (d + WinMatrix[2][2]);

		return zview * (viewvecs[0].xyz + vec3(uvcoords, 0.0) * viewvecs[1].xyz);
	}
	else {
		/* Orthographic */
		vec3 offset = vec3(uvcoords, depth);

		return viewvecs[0].xyz + offset * viewvecs[1].xyz;
	}
}
```

### Why the perspective formula works

Let $z$ be view-space depth (negative in front of the camera). A standard perspective projection produces:

$$
z_{clip} = A z + B, \qquad w_{clip} = -z
$$

with $A = -\frac{f+n}{f-n}$ and $B = -\frac{2fn}{f-n}$ for near $n$ and far $f$. NDC depth is

$$
d = \frac{z_{clip}}{w_{clip}} = \frac{A z + B}{-z} = -A - \frac{B}{z}.
$$

Solving for $z$:

$$
z = \frac{-B}{d + A}
$$

In GLSL, `WinMatrix[2][2]` is $A$ and `WinMatrix[3][2]` is $B$ (matrix indexing is column-major, so the shader's `[2][2]` corresponds to the C matrix's row 2, column 2). The code is exactly $-B/(d + A)$, with $d = 2\,\text{depth} - 1$.

The `WinMatrix[3][3] == 0.0` test distinguishes perspective from orthographic: a perspective projection's bottom-right entry is zero, an orthographic one's is one.

### The view vectors

The second half of the expression, `viewvecs[0].xyz + vec3(uv,0) * viewvecs[1].xyz`, is the view-space ray through the pixel. It is prepared once in `clay_engine_init`:

```c
float viewvecs[3][4] = {
    {-1.0f, -1.0f, -1.0f, 1.0f},
    {1.0f, -1.0f, -1.0f, 1.0f},
    {-1.0f, 1.0f, -1.0f, 1.0f}
};
...
invert_m4_m4(invproj, g_data->winmat);

for (i = 0; i < 3; i++) {
	mul_m4_v4(invproj, viewvecs[i]);
	mul_v3_fl(viewvecs[i], 1.0f / viewvecs[i][3]);
	if (is_persp)
		mul_v3_fl(viewvecs[i], 1.0f / viewvecs[i][2]);
	viewvecs[i][3] = 1.0;
	copy_v4_v4(g_data->viewvecs[i], viewvecs[i]);
}

g_data->viewvecs[1][0] -= g_data->viewvecs[0][0];
g_data->viewvecs[1][1] = g_data->viewvecs[2][1] - g_data->viewvecs[0][1];
```

Three corners of the near plane in clip space are unprojected by the inverse projection. Dividing by $w$ gives points on the near plane. For perspective, dividing by $z$ normalizes each ray to $z = 1$, so that multiplying by a view-space depth lands exactly on the surface. Finally the code stores the bottom-left corner in `viewvecs[0]` and the $x$/$y$ spans in `viewvecs[1]`.

For any UV, the ray is `viewvecs[0] + (u, v, 0) * viewvecs[1]`, and for perspective, `zview * ray` is the point at that depth. For orthographic, rays are parallel, so the code interpolates the near-plane corner by `(u, v, depth)` instead, with `viewvecs[1].z` holding the near-to-far span.

## The bandwidth trade

The deferred path writes normal, id, and depth, then reads them back. That is real memory traffic. It pays for itself when:

- AO needs neighbor access, which the forward path cannot provide.
- Shading is expensive enough that running it once per pixel beats once per fragment.

In Clay, the first reason is decisive. The deferred path exists because of AO, not because of overdraw.

## Exercise

1. With near $= 0.1$ and far $= 100$, compute the view-space depth for a buffer depth of $0.5$. What does the answer say about depth precision?
2. Why divide by $z$ when building the view rays for a perspective projection, but not for orthographic?
3. What artifact appears if the shading pass uses `texture` instead of `texelFetch` on the id buffer?
4. Why must the normal be decoded and the id made positive before calling `shade`?
5. In the orthographic branch, why does `offset` use the raw depth rather than $2\,\text{depth}-1$?

## Summary

The deferred shading pass is a fullscreen quad that reads the G-buffer, discards empty pixels, decodes the normal (undoing the backface sign), and reconstructs view-space position by inverting the projection's depth mapping and scaling precomputed view rays. It then reuses the same matcap shading function as the forward path.

## What's next

The deferred path gives us AO. The last effect in the frame is anti-aliasing: smoothing the stair-stepped edges that the pixel grid inevitably produces.
