---

title: The Deferred Prepass

---

# {{ page.title }}

## In this chapter

> What do we store in a G-buffer, and why?

Screen-space ambient occlusion needs to look at neighboring pixels, which means it needs normals and depth as *textures*, not as per-fragment values that vanish when the shader ends. The deferred prepass materializes them. This chapter reads Clay's prepass and the compact normal encoding it uses.

## Forward versus deferred

The solid pass we have seen so far is **forward**: geometry goes in, and each triangle fragment is shaded immediately. That is simple and works well until a fragment needs information about other fragments.

**Deferred** rendering splits the frame in two:

```mermaid
flowchart TD
    G[Objects] --> B[G-buffer]
    B --> F[Fullscreen fragment]
    F --> C[Color]
```

The geometry pass does not compute final color. It stores surface attributes into a **G-buffer** (geometry buffer). The shading pass then runs once per pixel as a fullscreen quad, reading whatever it needs from the G-buffer.

The benefits: shading happens once per pixel instead of once per covered fragment (no overdraw), and any effect can read neighboring pixels because the G-buffer is a texture. The cost: memory and bandwidth for the G-buffer, and difficulty with transparency and anti-aliasing.

## Clay's G-buffer

Clay stores three things:

| Attachment | Format | Contents |
|---|---|---|
| depth | shared with the solid pass | view-space depth |
| `normal_tx` | `GPU_RG8` | encoded view-space normal |
| `id_tx` | `GPU_R16UI` | material id + backface sign |

That is deliberately lean. No albedo, no position: color comes from the matcap and the material id, and position is reconstructed from depth (Chapter 22).

The framebuffer is configured once in `clay_engine_init`:

```c
g_data->normal_tx = DRW_texture_pool_query_2D(size[0], size[1], GPU_RG8, &draw_engine_clay_type);
g_data->id_tx =     DRW_texture_pool_query_2D(size[0], size[1], GPU_R16UI, &draw_engine_clay_type);

GPU_framebuffer_ensure_config(&fbl->prepass_fb, {
	GPU_ATTACHMENT_TEXTURE(dtxl->depth),
	GPU_ATTACHMENT_TEXTURE(g_data->normal_tx),
	GPU_ATTACHMENT_TEXTURE(g_data->id_tx)
});
```

The depth attachment is the *same* depth buffer the solid pass used. This is safe: the prepass redraws the same geometry, so its depth values are equal, and `LESS_EQUAL` lets them through. It is useful: the deferred shading pass needs that depth to reconstruct positions, and it is already bound.

## The prepass fragment shader

The whole shader is 44 lines:

```glsl
uniform int mat_id;

#ifdef USE_FLAT_NORMAL
flat in vec3 normal;
#else
in vec3 normal;
#endif

layout(location = 0) out vec2 outNormals;
layout(location = 1) out int outIndex;

void main() {
	outIndex = (mat_id + 1); /* 0 is clear color */

	vec3 N = (gl_FrontFacing) ? normal : -normal;
	outIndex = (gl_FrontFacing) ? outIndex : -outIndex;

	outNormals = normal_encode(N);

	/* Dither the output to fight low quality. */
	ivec2 tx = ivec2(gl_FragCoord.xy) % 4;
	outNormals += dither_mat[tx.x][tx.y];
}
```

Three jobs:

1. **Write the id** as `mat_id + 1`, so zero can mean "nothing here".
2. **Write the normal**, flipped toward the viewer for back faces, with the flip recorded in the id's sign.
3. **Dither the normal** to hide 8-bit banding.

## Encoding a normal in two channels

A unit normal has three components, but one is redundant:

$$
n_x^2 + n_y^2 + n_z^2 = 1
$$

We can store two and reconstruct the third, but the sign of $n_z$ would be ambiguous. Clay only stores view-space normals for visible surfaces, where the normal has been flipped toward the viewer, so $n_z \ge 0$ and the positive root is correct.

The encoding is a **spheremap transform**:

```glsl
vec2 normal_encode(vec3 n)
{
	float p = sqrt(n.z * 8.0 + 8.0);
	return n.xy / p + 0.5;
}
```

and decoding:

```glsl
vec3 normal_decode(vec2 enc)
{
	vec2 fenc = enc * 4.0 - 2.0;
	float f = dot(fenc, fenc);
	float g = sqrt(1.0 - f / 4.0);
	vec3 n;
	n.xy = fenc*g;
	n.z = 1 - f / 2;
	return n;
}
```

Why does this work? Let $f = 4(e - \tfrac12) = 4 n_{xy}/p$. Then:

$$
|f|^2 = \frac{16\,|n_{xy}|^2}{p^2}
= \frac{16(1-n_z^2)}{8(1+n_z)}
= 2(1-n_z)
$$

using $p^2 = 8(n_z+1)$ and $|n_{xy}|^2 = 1 - n_z^2$. Rearranging gives the decoder's z:

$$
n_z = 1 - \frac{|f|^2}{2}
$$

and the remaining $xy$ is normalized by

$$
g = \sqrt{1 - \frac{|f|^2}{4}} = \sqrt{\frac{1+n_z}{2}}.
$$

The mapping squeezes the sphere into the square $[0,1]^2$, devoting more precision to normals facing the viewer. It is the same trick used for sphere maps in reflection mapping.

One edge case: at $n_z = -1$, $p = 0$ and the encoding divides by zero. The flip-toward-viewer rule is what keeps that from happening in practice.

## Dithering

Eight bits per channel is not a lot. The encoding error would show as banded rings on smooth surfaces. The Bayer matrix adds a small, position-dependent offset before quantization (rounding to 8-bit values):

```glsl
#define P(x) (((x + 0.5) * (1.0 / 16.0) - 0.5) * (1.0 / 255.0))
const vec4 dither_mat[4] = vec4[4](
	vec4( P(0.0),  P(8.0),  P(2.0), P(10.0)),
	...
);
```

Each pixel gets a different rounding nudge smaller than one quantization step. The result is noise instead of bands, and the eye averages the noise away. The id is not dithered: it is an integer, and every value must be exact.

## The backface sign trick

The normal buffer is two channels; the id buffer is an integer with plenty of spare range. Rather than spend a third channel on the normal's front/back flip, Clay negates the id:

```glsl
outIndex = (gl_FrontFacing) ? outIndex : -outIndex;
```

Chapter 22 shows the decode. This is a recurring GPU technique: find the channel with spare bits, and pack the sign there.

## When the deferred path runs

Clay only enables it when a material needs ambient occlusion. The decision is made per object during `cache_populate`:

```c
vedata->stl->g_data->enable_deferred_path = true;
```

If no object needs AO, the prepass and the fullscreen shading pass are skipped entirely. The solid pass has already drawn everything, so the image is complete. Deferred is an *effect path*, not the default.

## Exercise

1. Encode the normals $(0,0,1)$ and $(1,0,0)$ by hand. Decode them back and check.
2. Why is the normal dithered but the id not?
3. What would go wrong if the prepass used a separate depth buffer instead of sharing the solid pass's?
4. Why can $n_z$ be assumed non-negative in the encoding? What code guarantees it?
5. The id buffer is `R16UI` but stores values in $[-512, 512]$. Why can it hold both signs, and what is the shader-side type?

## Summary

The deferred prepass writes a lean G-buffer: depth (shared), a two-channel encoded normal, and an integer material id that also carries the backface sign. The normal is encoded with a spheremap transform and dithered to fight 8-bit banding. This buffer is what makes neighboring-pixel effects like SSAO possible.

## What's next

With the G-buffer written, the fullscreen shading pass must turn it back into color. That requires decoding normals, discarding empty pixels, and reconstructing 3D positions from depth.
