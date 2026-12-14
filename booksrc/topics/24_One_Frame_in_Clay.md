---

title: One Frame in Clay

---

# {{ page.title }}

## In this chapter

> Can we follow a single pixel through every pass?

We have studied the pieces in isolation: geometry, shading, data, passes,
effects. Now we assemble them. This chapter traces one frame from the Draw
Manager's first callback to the final pixel, with no new concepts.

## The shape of a frame

```mermaid
flowchart TD
    A[Objects] --> B[Solid passes]
    B --> C[Hair pass]
    C --> D{AO needed?}
    D -->|no| H[FXAA]
    D -->|yes| E[Prepass into G-buffer]
    E --> F[Deferred shading]
    F --> H
    H --> I[Copy resolve]
```

With AO off, Clay is a forward renderer plus anti-aliasing. With AO on, it
becomes a deferred renderer for the shaded surfaces, then anti-aliases.

## Before the frame

`clay_engine_init` has already run once for this viewport: shaders compiled,
the matcap array uploaded, UBOs allocated, framebuffers configured, SSAO
samples generated. None of that repeats per frame.

## Frame start

`clay_cache_init`:

```c
stl->g_data->enable_deferred_path = false;
memset(stl->storage, 0, sizeof(*stl->storage));
e_data.first_shgrp = true;
```

Then it creates all twelve passes and the fullscreen deferred shading group.
The material UBO staging area is now empty; the material id counter restarts.

## Per object

For each visible object, `clay_cache_populate`:

1. Filters by renderability, active-object mode, and visibility.
2. Populates its particle systems into the hair pass.
3. Fetches the object's batch.
4. Packs the material parameters, deduplicates, and gets a `mat_id`.
5. Chooses a shading group based on `mat_id`, flat/smooth, culled/unculled,
   and forward/prepass.
6. Appends the geometry call.

The crucial branch is in `CLAY_object_shgrp_get`. If the material needs AO,
the object joins a **prepass** group, not a solid one. The `enable_deferred_path`
flag is set at the same time. So the solid passes and the prepass are
alternatives for the same object, selected per material.

## Upload

`clay_cache_finish` copies the material staging arrays into the UBOs:

```c
DRW_uniformbuffer_update(sldata->mat_ubo, &stl->storage->mat_storage);
DRW_uniformbuffer_update(sldata->hair_mat_ubo, &stl->storage->hair_mat_storage);
```

Everything the shaders need is now on the GPU.

## The passes, in order

`clay_draw_scene` issues them:

| # | Pass | Reads | Writes | Purpose |
|---|---|---|---|---|
| 1 | `clay_cull_ps` | geometry | color + depth | solid, backface culled |
| 2 | `clay_flat_cull_ps` | geometry | color + depth | flat normals |
| 3 | `clay_ps` | geometry | color + depth | solid, two-sided |
| 4 | `clay_flat_ps` | geometry | color + depth | flat, two-sided |
| 5 | `hair_pass` | hair strands | color + depth | strand shading |
| 6 | `clay_pre_cull_ps` … | geometry | normal + id + depth | G-buffer |
| 7 | `clay_deferred_ps` | G-buffer + depth | color | fullscreen shading |
| 8 | `fxaa_ps` | color | color copy | anti-aliasing |
| 9 | `copy_ps` | color copy | color | resolve |

Passes 1–4 run always; 6–7 only when AO is needed; 8–9 always (the code says
`if (true)` for now).

The solid passes are ordered culled-first, then unculled, to reduce overdraw.
The prepass mirrors that order. The hair pass sits between them because hair is
always forward-shaded.

## A pixel's journey

Take a pixel covered by a sphere, with AO enabled.

1. **Populate.** The sphere's material needs AO, so a prepass shading group is
   created for its `mat_id` and the sphere's batch is added to it. The deferred
   flag is set.
2. **Solid passes.** The sphere is not drawn here. Nothing else covers the
   pixel, so its depth stays at the far value.
3. **Prepass.** The sphere is rasterized. The fragment shader writes
   `mat_id + 1` into the id texture, an encoded normal into the normal texture,
   and depth into the shared depth buffer. The id is not zero anymore.
4. **Deferred shading.** A fullscreen quad covers the pixel. It fetches the id,
   sees a nonzero value, fetches depth and normal, flips the normal if the id
   was negative, and reconstructs the view-space position. It computes SSAO by
   sampling neighboring depth and normal texels, shades the matcap, applies
   the cavity tint and hue shift, and writes color.
5. **FXAA.** The color texture is read, edges are detected, and a blended color
   is written to the copy texture.
6. **Copy.** The copy texture is read and written to the default color buffer.

With AO off, steps 2–4 collapse: the sphere is shaded forward in pass 1–4, and
steps 5–6 still run.

## Why the order matters

- Depth is written before anything reads it as a texture.
- The deferred pass must come after the prepass that fills its inputs.
- FXAA must come after all color is final, and the copy after FXAA.
- Hair is forward-shaded, so it must be drawn into the color buffer before
  FXAA, but it does not participate in the G-buffer.

Each dependency is a buffer or a texture, and the pass order is a
topological sort of that graph: an ordering where every pass comes after the
passes it depends on.

## Exercise

1. Trace a pixel covered by hair, with AO enabled elsewhere in the scene. Which
   passes touch it?
2. What breaks if `clay_deferred_ps` is drawn before the prepass?
3. What breaks if the copy pass is skipped?
4. Why is it safe for the prepass and the solid pass to share the depth buffer?
5. Suppose two objects overlap and both need AO. How many times is the
   deferred shading pass run?

## Summary

A Clay frame is a pipeline of alternatives: forward or prepass per material,
then optional deferred shading, then FXAA and a copy resolve. Objects are
collected into shading groups during populate, materials are uploaded once, and
drawing replays the passes in dependency order.

## What's next

The frame works. But why is it built this way? The next chapter collects the performance decisions that shaped Clay's design.
