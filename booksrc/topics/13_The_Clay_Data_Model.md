---

title: The Clay Data Model

---

# {{ page.title }}

## In this chapter

> Which Clay data lives per viewport, per view layer, and per frame?

A renderer is a memory hierarchy as much as an algorithm. Shaders are expensive
to compile, textures are expensive to upload, and per-frame data changes
constantly. Clay's structs encode three different lifetimes, and understanding
them explains a lot of the code's shape.

## The three lifetimes

```mermaid
flowchart TD
    G[Engine-global e_data] -->|shared by all viewports| V1[Viewport A]
    G --> V2[Viewport B]
    VL[View layer data] -->|persists across viewports| V1
    VL --> V2
    V1 --> F1[Per-frame storage]
    V2 --> F2[Per-frame storage]
```

- **Engine-global** (`e_data`): shaders, the matcap array, average colors. These
  are the same for every viewport, so they live in a file-static struct and are
  created once.
- **View-layer data** (`CLAY_ViewLayerData`): UBOs and the SSAO sampling
  resources. These belong to a view layer and survive viewport changes, but are
  invalidated when the view layer is freed.
- **Per-viewport** (`CLAY_Data` and its lists): passes, framebuffers, storage,
  and transient frame state. Blender frees these when the viewport's engine
  changes.

## Engine-global data

```c
static struct {
	/* Shading Pass */
	struct GPUShader *clay_sh;
	struct GPUShader *clay_flat_sh;
	...
	/* Matcap textures */
	struct GPUTexture *matcap_array;
	float matcap_colors[24][4];
	/* Just a serie of int from 0 to MAX_CLAY_MAT-1 */
	int ubo_mat_idxs[MAX_CLAY_MAT];
	/* To avoid useless texture and ubo binds. */
	bool first_shgrp;
} e_data = {NULL}; /* Engine data */
```

Nothing here is per-frame except `first_shgrp`, which is a small piece of
bookkeeping reset each frame. The `ubo_mat_idxs` array deserves a note: it is
just the integers $0, 1, 2, \ldots$ stored in memory, so Clay can hand the
shader a *stable pointer* to a material index:

```c
DRW_shgroup_uniform_int(grp, "mat_id", &e_data.ubo_mat_idxs[id], 1);
```

The uniform stores a pointer, not a value; the array exists to give each index
an address that outlives the call.

## View-layer data

```c
typedef struct CLAY_ViewLayerData {
	struct GPUTexture *jitter_tx;
	struct GPUUniformBuffer *mat_ubo;
	struct GPUUniformBuffer *matcaps_ubo;
	struct GPUUniformBuffer *hair_mat_ubo;
	struct GPUUniformBuffer *sampling_ubo;
	int cached_sample_num;
} CLAY_ViewLayerData;
```

Why here and not in `e_data`? Because UBO contents depend on the view layer's
scene settings, and because Blender's engine-data mechanism gives them a
well-defined teardown:

```c
static CLAY_ViewLayerData *CLAY_view_layer_data_get(void)
{
	CLAY_ViewLayerData **sldata = (CLAY_ViewLayerData **)DRW_view_layer_engine_data_ensure(
	        &draw_engine_clay_type, &clay_view_layer_data_free);
	...
}
```

`cached_sample_num` is a tiny optimization: the SSAO sample UBO and jitter
texture only need rebuilding when the user changes the sample count.

## Per-viewport data

`CLAY_Data` is the root of everything allocated for one viewport:

```c
typedef struct CLAY_Data {
	void *engine_type;
	CLAY_FramebufferList *fbl;
	DRWViewportEmptyList *txl;
	CLAY_PassList *psl;
	CLAY_StorageList *stl;
} CLAY_Data;
```

`DRW_VIEWPORT_DATA_SIZE(CLAY_Data)` allocates these lists together. The four
pointers correspond to the pieces Blender expects every engine to expose:
framebuffers, textures (empty here), passes, and storage.

`CLAY_Storage` is the biggest allocation:

```c
typedef struct CLAY_Storage {
	/* Materials Parameter UBO */
	CLAY_UBO_Storage mat_storage;
	CLAY_HAIR_UBO_Storage hair_mat_storage;
	int ubo_current_id;
	int hair_ubo_current_id;
	DRWShadingGroup *shgrps[MAX_CLAY_MAT];
	DRWShadingGroup *shgrps_flat[MAX_CLAY_MAT];
	DRWShadingGroup *shgrps_pre[MAX_CLAY_MAT];
	DRWShadingGroup *shgrps_pre_flat[MAX_CLAY_MAT];
	DRWShadingGroup *hair_shgrps[MAX_CLAY_MAT];
} CLAY_Storage;
```

Five arrays of 512 shading-group pointers, plus two material arrays. On a
64-bit machine that is roughly 20 KB of pointers and 40 KB of UBO staging per
viewport, which is why this is per-viewport and not global.

## Packing materials

The material UBO layout is worth reading closely:

```c
typedef struct CLAY_UBO_Material {
	float ssao_params_var[4];
	float matcap_hsv[3];
	float matcap_id;
	float matcap_rot[2];
	float pad[2]; /* ensure 16 bytes alignement */
} CLAY_UBO_Material; /* 48 bytes */
```

Three `vec4`-sized groups:

| Offset | C field | Shader field |
|---|---|---|
| 0 | `ssao_params_var[4]` | `vec4 ssao_params_var` |
| 16 | `matcap_hsv[3]`, `matcap_id` | `vec4 matcap_hsv_id` |
| 32 | `matcap_rot[2]`, `pad[2]` | `vec4 matcap_rot` |

The shader groups fields by `vec4` because of **std140**: UBO members are
aligned to 16 bytes, and a `vec3` followed by a `float` packs into one `vec4`.
The C struct mirrors that layout exactly, with explicit padding, and a static
assert checks the alignment:

```c
BLI_STATIC_ASSERT_ALIGN(CLAY_UBO_Material, 16)
```

The full storage is 512 of these, about 24 KB, plus about 16 KB for hair.

## Transient state

`CLAY_PrivateData` mixes two kinds of state: frame-dependent values (the current
depth texture reference, G-buffer texture references, whether the deferred path
is needed) and viewport-dependent values (the window matrix, reconstructed view
vectors, SSAO parameters) computed once in `engine_init`. The frame-dependent
fields are reset or overwritten each frame; the rest persist until the viewport
changes.

Note the comments on the texture fields: `/* ref only, not alloced */`. These
are borrowed handles to textures owned by the Draw Manager's texture pool, not
resources Clay must free.

## Exercise

1. Compute the size of `CLAY_UBO_Storage` and `CLAY_HAIR_UBO_Storage` in bytes.
2. Why must `CLAY_UBO_Material` be 16-byte aligned? What would break otherwise?
3. Why are shading-group pointers per viewport, while matcap textures are
   global?
4. What does "ref only, not alloced" imply about who frees `depth_tx`?

## Summary

Clay separates engine-global resources (shaders, matcaps), view-layer resources
(UBOs, sampling data), and per-viewport frame data (passes, storage, transient
state). The material UBO mirrors the shader's std140 layout with explicit
padding. This hierarchy is what keeps expensive resources cached while cheap
ones are rebuilt freely.

## What's next

We have the data. Now the passes and shaders that consume it: how Clay creates
program variants and configures GPU state.
