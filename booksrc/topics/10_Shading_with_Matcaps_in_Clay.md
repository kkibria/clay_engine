---

title: Shading with Matcaps in Clay

---

# {{ page.title }}

## In this chapter

> How does Clay turn a surface normal into a matcap lookup?

Chapter 9 explained the idea. Now we read the code. Clay's entire surface
shading function is about twenty lines of GLSL, and every line has a reason.

## The shading function

From `clay_frag.glsl`:

```glsl
vec3 shade(vec3 N, vec3 position, float depth, vec2 screenco)
{
#ifdef USE_ROTATION
	/* Rotate texture coordinates */
	vec2 rotY = vec2(-matcap_rotation.y, matcap_rotation.x);
	vec2 texco = abs(vec2(dot(N.xy, matcap_rotation), dot(N.xy, rotY)) * .49 + 0.5);
#else
	vec2 texco = abs(N.xy * .49 + 0.5);
#endif
	vec3 col = texture(matcaps, vec3(texco, matcap_index)).rgb;

#ifdef USE_AO
	float cavity = 0.0, edges = 0.0;
	ssao_factors(depth, N, position, screenco, cavity, edges);

	col *= mix(vec3(1.0), matcaps_color[int(matcap_index)].rgb, cavity);
#endif

#ifdef USE_HSV
	hue_sat(matcap_hsv.x, matcap_hsv.y, matcap_hsv.z, col);
#endif

#ifdef USE_AO
	/* Apply highlights after hue shift */
	col *= edges + 1.0;
#endif

	return col;
}
```

Let's take it piece by piece.

## Rotating the lookup

`matcap_rotation` is a 2D unit vector: $(\cos \theta, \sin \theta)$, computed on
the CPU from the user's rotation slider. `rotY` is that vector turned 90°:
$(-\sin \theta, \cos \theta)$. Together they form an orthonormal basis (two
perpendicular unit vectors) of the 2D plane.

The two dot products project the normal's $xy$ onto that basis. In matrix form:

$$
\begin{pmatrix} u' \\ v' \end{pmatrix}
=
\begin{pmatrix} \cos\theta & \sin\theta \\ -\sin\theta & \cos\theta \end{pmatrix}
\begin{pmatrix} n_x \\ n_y \end{pmatrix}
$$

The matrix is a rotation: its two rows are the basis vectors, and multiplying by
it re-expresses the normal in the rotated frame. So rotation is just a change of
coordinates: the matcap is sampled as if the normal had been rotated by
$-\theta$. This lets the user spin the lighting
around the object without editing the matcap.

Then `* .49 + .5` maps $[-1, 1]$ to $[0.01, 0.99]$.

A small note on `abs`: for a unit normal, each dot product is at most $1$ in
magnitude, so the argument is already between $0.01$ and $0.99$. The `abs` is
defensive rather than load-bearing.

## The lookup

```glsl
vec3 col = texture(matcaps, vec3(texco, matcap_index)).rgb;
```

The third coordinate selects the array layer: which of the 24 matcaps. The
result is the pre-lit color for this normal.

## Ambient occlusion tint

When SSAO is enabled, `ssao_factors` returns two numbers per fragment:

- `cavity`: how enclosed this point is, in $[0, 1]$.
- `edges`: how much this point sits on a convex edge.

Cavities are darkened toward the matcap's average color:

```glsl
col *= mix(vec3(1.0), matcaps_color[int(matcap_index)].rgb, cavity);
```

`mix(a, b, t)` is $a(1-t) + bt$. With `cavity = 0` the color is unchanged; with
`cavity = 1` it becomes the average tint. This approximates light being blocked
in creases without any actual light.

Edges are handled separately, *after* the hue shift:

```glsl
col *= edges + 1.0;
```

An edge brightens the color. The ordering comment is deliberate: hue shifting a
highlight would change its tint, so highlights go last and stay neutral.

## Hue and saturation

```glsl
hue_sat(matcap_hsv.x, matcap_hsv.y, matcap_hsv.z, col);
```

Chapter 8 covered the math. In the UBO, the hue is offset by $0.5$ and
saturation/value are doubled, so the UI's neutral values map to "no change".

## The main function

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

There are two paths:

- **Forward path** (the `#else`): the fragment shader runs on the triangle
  itself. `N` is the interpolated normal, `depth` comes from `gl_FragCoord.z`.
- **Deferred path**: the fragment is a fullscreen quad. There is no triangle
  normal; instead we fetch the normal and material id (the index that selects
  this pixel's material parameters) that the prepass wrote into the G-buffer
  (the set of textures a deferred renderer fills). `texelFetch` reads exact
  texels, no filtering. Material id zero means "nothing was drawn here", so the
  pixel is discarded. Negative ids
  encode back faces, which are flipped back.

`get_view_space_from_depth` reconstructs a 3D position from the 2D screen
coordinate and depth; we will derive it in Chapter 22.

```mermaid
flowchart TD
    N[Normal] --> R[Rotate] --> M[Map to disc] --> T[Matcap fetch]
    A[Cavity tint] --> H[Hue / saturation] --> E[Edge highlight] --> O[Output color]
    T --> A
```

## Exercise

1. What changes visually when the matcap rotation is 90°, and what stays the
   same?
2. Why is the cavity tint applied before the hue shift, but the edge highlight
   after?
3. In the deferred path, why must `mat_id == 0` be discarded instead of shaded?
4. Suppose `N` were not normalized. What could go wrong with the disc mapping?

## Summary

Clay's shading is a matcap lookup: rotate the normal's $xy$, remap to the disc,
fetch from the layer, tint cavities toward the matcap's average color, apply
hue/saturation, then brighten edges. The same function serves both the forward
and deferred paths, because both produce a normal per fragment.

## What's next

We keep referring to "the matcap array" and "the UBO". Time to see how those
resources are created and fed: matcaps as GPU data.
