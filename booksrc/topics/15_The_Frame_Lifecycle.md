---

title: The Frame Lifecycle

---

# {{ page.title }}

## In this chapter

> What happens, in order, during one Clay frame?

We have met the data, the passes, and the shaders. Now we connect them: one
frame from initialization to final pixel, following the five lifecycle
functions we first saw in Chapter 2.

## The five phases

```mermaid
sequenceDiagram
    participant DM as Draw Manager
    participant E as Clay
    DM->>E: engine_init (when engine changes)
    DM->>E: cache_init (every frame)
    loop each object
        DM->>E: cache_populate(object)
    end
    DM->>E: cache_finish
    DM->>E: draw_scene
```

`engine_init` is the slow, occasional phase. `cache_init`, `cache_populate`,
`cache_finish`, and `draw_scene` run every frame.

## engine_init: build once

`clay_engine_init` does four jobs:

1. **Create the matcap array** if it does not exist (Chapter 10).
2. **Compile the shader variants** if they do not exist (Chapter 13).
3. **Allocate storage and UBOs**, including the material blocks and the
   integer array used for `mat_id` uniforms (Chapter 12).
4. **Configure framebuffers and SSAO resources** for the current viewport size.

The framebuffer setup is worth reading:

```c
g_data->normal_tx = DRW_texture_pool_query_2D(size[0], size[1], GPU_RG8, &draw_engine_clay_type);
g_data->id_tx =     DRW_texture_pool_query_2D(size[0], size[1], GPU_R16UI, &draw_engine_clay_type);

GPU_framebuffer_ensure_config(&fbl->prepass_fb, {
	GPU_ATTACHMENT_TEXTURE(dtxl->depth),
	GPU_ATTACHMENT_TEXTURE(g_data->normal_tx),
	GPU_ATTACHMENT_TEXTURE(g_data->id_tx)
});

g_data->color_copy = DRW_texture_pool_query_2D(size[0], size[1], GPU_RGBA8, &draw_engine_clay_type);

GPU_framebuffer_ensure_config(&fbl->antialias_fb, {
	GPU_ATTACHMENT_NONE,
	GPU_ATTACHMENT_TEXTURE(g_data->color_copy)
});
```

Two framebuffers:

- **Prepass**: the viewport's depth buffer plus two new textures: an RG8 normal
  buffer and an R16UI id buffer.
- **Antialias**: no depth, one RGBA8 color texture.

The textures come from the Draw Manager's texture pool, keyed by engine type, so
they are resized and recycled with the viewport.

The SSAO setup computes the view-space corner vectors of the frustum from the
inverse projection matrix, and rebuilds the sample UBO and jitter texture only
if the sample count changed. We will unpack that math in Chapters 17–19.

## cache_init: start a frame

```c
/* Disable AO unless a material needs it. */
stl->g_data->enable_deferred_path = false;

/* Reset UBO datas, shgrp pointers and material id counters. */
memset(stl->storage, 0, sizeof(*stl->storage));
e_data.first_shgrp = true;
```

Then it creates every pass and the fullscreen deferred shading group. Nothing
from the previous frame survives except the cached shaders, textures, and UBO
handles.

## cache_populate: collect objects

For each visible object, Clay decides how to draw it and adds a call to the
right shading group. The details are Chapter 16, but the key outcomes are:

- A material is packed and deduplicated, producing `mat_id`.
- A shading group is fetched or created for that id and pass variant.
- The object's batch is appended to the group.
- If the material needs AO, `enable_deferred_path` becomes true.

## cache_finish: upload

```c
DRW_uniformbuffer_update(sldata->mat_ubo, &stl->storage->mat_storage);
DRW_uniformbuffer_update(sldata->hair_mat_ubo, &stl->storage->hair_mat_storage);
```

Two uploads. All the per-object work has been reduced to a couple of memcpys
and a list of draw calls.

## draw_scene: replay

```c
stl->g_data->depth_tx = dtxl->depth;

/* Passes are ordered to have less _potential_ overdraw */
DRW_draw_pass(psl->clay_cull_ps);
DRW_draw_pass(psl->clay_flat_cull_ps);
DRW_draw_pass(psl->clay_ps);
DRW_draw_pass(psl->clay_flat_ps);
DRW_draw_pass(psl->hair_pass);

if (stl->g_data->enable_deferred_path) {
	GPU_framebuffer_bind(fbl->prepass_fb);
	const float clear_col[4] = {0.0f, 0.0f, 0.0f, 0.0f};
	GPU_framebuffer_clear_color(fbl->prepass_fb, clear_col);

	DRW_draw_pass(psl->clay_pre_cull_ps);
	DRW_draw_pass(psl->clay_flat_pre_cull_ps);
	DRW_draw_pass(psl->clay_pre_ps);
	DRW_draw_pass(psl->clay_flat_pre_ps);

	GPU_framebuffer_bind(dfbl->color_only_fb);
	DRW_draw_pass(psl->clay_deferred_ps);
}

if (true) { /* Always on for now. We might want a parameter for this. */
	GPU_framebuffer_bind(fbl->antialias_fb);
	DRW_draw_pass(psl->fxaa_ps);

	GPU_framebuffer_bind(dfbl->color_only_fb);
	DRW_draw_pass(psl->copy_ps);
}
```

Read it as three acts:

1. **Solid.** Draw opaque geometry into the default color and depth buffers,
   culled first, then unculled.
2. **Deferred (optional).** Bind the prepass framebuffer, clear the id texture,
   redraw the objects that need AO into normals/ids/depth, then bind the color
   buffer and run one fullscreen shading pass.
3. **Anti-alias.** Bind the offscreen color copy, run FXAA reading the default
   color texture, then copy the result back to the default color buffer.

That last step is a ping-pong: FXAA cannot read and write the same texture, so
it reads `dtxl->color`, writes `color_copy`, and the copy pass reads
`color_copy` and writes the default framebuffer.

## engine_free

When the viewport's engine changes, `clay_engine_free` releases the shaders and
the matcap array. UBOs and per-viewport storage are freed by their own owners.
Nothing leaks, and nothing is kept longer than its lifetime allows.

## Exercise

1. Trace an object with AO enabled through all five phases. Which functions
   touch it, and in which buffer does it end up?
2. The clear call zeroes both prepass color attachments. Why does the id
   texture depend on being zeroed, while the normal texture's clear value does
   not matter?
3. Why can't FXAA read and write the same color texture in one pass?
4. What would happen if `enable_deferred_path` were set after `draw_scene`
   instead of during `cache_populate`?
5. The prepass shares the depth attachment with the solid pass. Why is that
   safe, and why is it useful?

## Summary

A Clay frame begins with cached global resources, rebuilds passes and storage,
collects objects into shading groups, uploads material UBOs, and then replays
passes: solid, optional deferred, and anti-aliasing with a copy resolve. Every
expensive resource is created once; every frame does only the work that
depends on the scene.

## What's next

We have been treating `cache_populate` as a black box. Next we open it: how
Clay handles objects, particles, and hair strands.
