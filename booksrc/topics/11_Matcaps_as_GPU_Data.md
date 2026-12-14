---

title: Matcaps as GPU Data

---

# {{ page.title }}

## In this chapter

> How do many matcaps live on the GPU at once?

In Chapter 10 we saw the shader side: `texture(matcaps, vec3(texco, matcap_index))`.
This chapter follows the matcaps from Blender's icon system to that lookup: how
they are packed, how their average colors are computed, and how the engine
avoids rebinding the same resources for every material.

## From icons to images

Blender ships 24 built-in matcaps as preview icons. Clay asks for them by enum:

```c
for (int i = 0; i < num_matcap; ++i) {
	prv[i] = UI_icon_to_preview((int)ICON_MATCAP_01 + i);
}
e_data.matcap_array = load_matcaps(prv, num_matcap);
```

`UI_icon_to_preview` returns a `PreviewImage`: raw bytes plus dimensions. The
icon enum starts at 1, which is why the shader-facing index is computed as:

```c
static int matcap_to_index(int matcap)
{
	return matcap - 1;
}
```

Layer 0 of the array is the first matcap, and `matcap_id` in the UBO stores that
zero-based index.

## Packing the layers

`load_matcaps` builds one contiguous float buffer for all layers:

```c
float *final_rect = MEM_callocN(sizeof(float) * 4 * w * h * nbr, "Clay Matcap array rect");

for (int i = 0; i < nbr; ++i) {
	add_icon_to_rect(prv[i], final_rect, i);
	BKE_previewimg_free(&prv[i]);
}

tex = DRW_texture_create_2D_array(w, h, nbr, GPU_RGBA8, DRW_TEX_FILTER, final_rect);
```

The buffer is `4 * w * h * 24` floats: RGBA for every pixel of every layer.
Each icon is copied into its slice by `add_icon_to_rect`, and the CPU-side
preview is freed immediately afterwards. Only the GPU texture remains.

The texture format is `GPU_RGBA8`: four 8-bit channels per texel. Matcaps are
display-referred images, so 8 bits is plenty, and the memory saving over floats
is significant: at $512 \times 512$, the array is about 25 MB instead of 100 MB.

## The average color

Ambient occlusion needs to darken cavities toward *something*. Clay uses each
matcap's average color, computed while copying:

```c
for (int y = 0; y < 4; ++y) {
	for (int x = 0; x < 4; ++x) {
		e_data.matcap_colors[layer][0] += new_rect[y * 512 * 128 * 4 + x * 128 * 4 + 0];
		...
	}
}

e_data.matcap_colors[layer][0] /= 16.0f * 2.0f; /* the * 2 is to darken for shadows */
```

Sixteen samples are taken on a $4 \times 4$ grid, spaced 128 pixels apart, and
averaged. The extra division by 2 darkens the result, because a cavity should
read as shadowed rather than as a flat average.

Those 24 colors are uploaded once as a small UBO:

```c
sldata->matcaps_ubo = DRW_uniformbuffer_create(sizeof(e_data.matcap_colors), e_data.matcap_colors);
```

and read in the shader as:

```glsl
layout(std140) uniform matcaps_block {
	vec4 matcaps_color[24];
};
```

## Binding once per pass

Every material id gets its own shading group, and each group needs the matcap
texture and the two UBOs. Binding them for every group would be wasteful. Clay
binds them once, on the first group:

```c
if (e_data.first_shgrp) {
	DRW_shgroup_uniform_texture_persistent(grp, "matcaps", e_data.matcap_array);
	DRW_shgroup_uniform_block_persistent(grp, "material_block", sldata->mat_ubo);
	DRW_shgroup_uniform_block_persistent(grp, "matcaps_block", sldata->matcaps_ubo);
}
```

The `_persistent` suffix tells the Draw Manager that these bindings survive
across subsequent groups in the pass. `first_shgrp` is reset to `true` in
`clay_cache_init` and cleared after the first group is created.

This is a recurring theme in Clay: do the expensive thing once, then index into
it. One texture array, one UBO, many materials.

## Lifetime

`e_data.matcap_array` is static engine data shared by all viewports. It is
created lazily in `clay_engine_init` and released only in `clay_engine_free`:

```c
DRW_TEXTURE_FREE_SAFE(e_data.matcap_array);
```

Shaders and matcaps outlive individual frames; per-frame material data does
not. Chapter 13 maps that ownership in detail.

## Exercise

1. A matcap array is $512 \times 512$, RGBA8, 24 layers. Compute its size in
   bytes. How does it compare with the float buffer used to upload it?
2. Why is the average color computed on the CPU instead of in the shader?
3. What would happen if `first_shgrp` were never cleared? What if it were
   cleared before the first group?
4. Why does the shader select a layer with an integer, while the disc
   coordinate is a float?

## Summary

The 24 matcap images are packed into one RGBA8 texture array, with a parallel
UBO of average colors for occlusion tinting. A zero-based layer index selects a
matcap, and persistent uniforms bind the shared resources once per pass. This
is texture-array thinking applied to a whole lighting model.

## What's next

We now leave shading and enter architecture. To understand how Clay organizes
all of this, we first need the vocabulary of Blender's Draw Manager: passes,
shading groups, batches, uniforms.
