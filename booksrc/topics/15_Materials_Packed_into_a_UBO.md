---

title: Materials Packed into a UBO

---

# {{ page.title }}

## In this chapter

> How do material parameters reach the shader efficiently?

A shader uniform is a named slot; a UBO is a block of slots uploaded together.
Clay uses one UBO to carry every material variant in the scene, and a small
integer, `mat_id`, to select the right entry per draw. This chapter follows that
data from Blender's display settings to the shader's array index.

## Where material parameters come from

Clay's materials are not mesh materials. They come from the viewport's display
settings, read from the evaluated scene:

```c
const int matcap_icon = scene_eval->display.matcap_icon;
const float matcap_rot = scene_eval->display.matcap_rotation;
const float matcap_hue = scene_eval->display.matcap_hue;
const float matcap_sat = scene_eval->display.matcap_saturation;
const float matcap_val = scene_eval->display.matcap_value;
const float ssao_distance = scene_eval->display.matcap_ssao_distance;
...
```

Every object in the viewport shares these settings, so in practice there is
exactly one material. The engine is nevertheless written to support many, which
is why the machinery looks more elaborate than the current use case.

## Building one material

`ubo_mat_from_object` packs the settings into the 48-byte struct:

```c
CLAY_UBO_Material r_ubo = {{0.0f}};

if (((ssao_factor_cavity > 0.0) || (ssao_factor_edge > 0.0)) &&
    (ssao_distance > 0.0))
{
	*r_needs_ao = true;

	r_ubo.ssao_params_var[0] = ssao_distance;
	r_ubo.ssao_params_var[1] = ssao_factor_cavity;
	r_ubo.ssao_params_var[2] = ssao_factor_edge;
	r_ubo.ssao_params_var[3] = ssao_attenuation;
}
else {
	*r_needs_ao = false;
}

r_ubo.matcap_rot[0] = cosf(matcap_rot * 3.14159f * 2.0f);
r_ubo.matcap_rot[1] = sinf(matcap_rot * 3.14159f * 2.0f);

r_ubo.matcap_hsv[0] = matcap_hue + 0.5f;
r_ubo.matcap_hsv[1] = matcap_sat * 2.0f;
r_ubo.matcap_hsv[2] = matcap_val * 2.0f;

r_ubo.matcap_id = matcap_to_index(matcap_icon);

*r_id = mat_in_ubo(storage, &r_ubo);
```

Two outputs: `r_needs_ao` decides whether this object requires the deferred
path, and `r_id` is the material's slot in the UBO.

The initializer `{{0.0f}}` zeroes every byte, including padding. That matters
for the next step.

## Deduplication

`mat_in_ubo` searches the already-stored materials, and appends only if the new
one is different:

```c
static int search_mat_to_ubo(CLAY_Storage *storage, const CLAY_UBO_Material *mat_ubo_test)
{
	/* For now just use a linear search and test all parameters */
	/* TODO make a hash table */
	for (int i = 0; i < storage->ubo_current_id; ++i) {
		CLAY_UBO_Material *ubo = &storage->mat_storage.materials[i];
		if (memcmp(ubo, mat_ubo_test, sizeof(*mat_ubo_test)) == 0) {
			return i;
		}
	}

	return -1;
}
```

`memcmp` compares raw bytes, which is only valid because padding is guaranteed
zero on both sides. The `TODO` is honest: linear search is $O(n^2)$ across
objects, fine for a handful of materials and not fine for thousands. A hash
table keyed on the bytes would be the natural upgrade.

If no match is found, `push_mat_to_ubo` stores the material and returns a fresh
id. `ubo_current_id` is reset every frame by the `memset` in `clay_cache_init`,
so ids are stable within a frame and meaningless across frames.

## A closer look at the clamp

```c
static int push_mat_to_ubo(CLAY_Storage *storage, const CLAY_UBO_Material *mat_ubo_test)
{
	int id = storage->ubo_current_id++;
	id = min_ii(MAX_CLAY_MAT, id);
	storage->mat_storage.materials[id] = *mat_ubo_test;
	return id;
}
```

`materials` has `MAX_CLAY_MAT` entries, valid indices $0 \ldots 511$. Clamping
to `MAX_CLAY_MAT` (512) rather than `MAX_CLAY_MAT - 1` allows index 512, one past
the end. In the current engine this never triggers, because the parameters come
from the scene and there is one material. It is still a good example of a
latent bug that a careful reader can spot: the array bound and the clamp
disagree.

## From id to shader

Each material id owns a shading group per pass variant. `CLAY_object_shgrp_get`
looks up (or creates) the group for this id, and the group's `mat_id` uniform
points at the id's address:

```c
DRW_shgroup_uniform_int(grp, "mat_id", &e_data.ubo_mat_idxs[id], 1);
```

In the shader, the id indexes the material array:

```glsl
layout(std140) uniform material_block {
	Material matcaps_param[MAX_MATERIAL];
};

#define matcap_hsv      matcaps_param[mat_id].matcap_hsv_id.xyz
#define matcap_index    matcaps_param[mat_id].matcap_hsv_id.w
#define matcap_rotation matcaps_param[mat_id].matcap_rot.xy
```

The aliases hide the array indexing in the rest of the shader, so `shade()`
reads like it has plain uniforms.

At the end of the frame, `clay_cache_finish` uploads the whole block:

```c
DRW_uniformbuffer_update(sldata->mat_ubo, &stl->storage->mat_storage);
```

One upload, then every draw reads its slice by index.

## Hair has its own block

Hair needs different parameters (randomness, rotation, HSV), so it has a
separate 32-byte struct and UBO. The pattern is identical: pack, deduplicate,
index.

## Exercise

1. Why does `memcmp` require zeroed padding? What could cause a false mismatch?
2. How many distinct materials can the UBO hold before the clamp becomes a
   problem? What is the correct clamp?
3. Why is the material id uploaded as a pointer to a global int array rather
   than the int value itself?
4. Sketch how you would replace the linear search with a hash table. What is
   the key?

## Summary

Clay packs display settings into a 48-byte material struct, deduplicates them
byte-wise, stores them in a UBO, and indexes them per draw with `mat_id`.
Shading groups are cached per material id, and the shader aliases the array
access. It is a small, readable example of batching parameters.

## What's next

We have seen the pieces of a frame. Next we follow one: the complete lifecycle
from `engine_init` through drawing.
