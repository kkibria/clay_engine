---

title: Draw Manager Vocabulary

---

# {{ page.title }}

## In this chapter

> What are passes, shading groups, batches, and uniforms?

Clay does not talk to the GPU directly. It talks to Blender's **Draw Manager**,
a layer that organizes draw calls, caches geometry, and applies GPU state. To
read Clay's architecture, you need the Draw Manager's nouns.

## The hierarchy

```mermaid
flowchart TD
    VP[Viewport / engine] --> P[Pass]
    P --> SG[Shading group]
    SG --> SH[Shader + uniforms]
    SG --> DC[Draw calls]
    DC --> B["Batch (vertex + index buffers)"]
```

**Batch** (`Gwn_Batch`)
: Geometry on the GPU: vertex buffers, an index buffer, and a description of
  the attributes (position, normal, …). Blender caches batches per object, so
  Clay usually receives one rather than building it.

**Shader** (`GPUShader`)
: A compiled GPU program, plus its uniform locations.

**Uniform buffer object** (UBO, `GPUUniformBuffer`)
: A block of parameters shared by many draws, uploaded once per frame.

**Shading group** (`DRWShadingGroup`)
: A shader, its uniforms, and a list of draw calls. Everything in one group
  shares the same shader configuration.

**Draw call**
: One instruction to draw a batch with the current shader and uniforms.

**Pass** (`DRWPass`)
: A set of shading groups drawn together with a fixed GPU state: depth test,
  blending, culling, and so on.

**Draw engine** (`DrawEngineType`)
: The module that builds passes each frame and replays them. Clay is one.

## Why this hierarchy?

The structure mirrors how GPUs like to work. Changing shader or render state is
expensive; drawing many batches with the same state is cheap. So the engine
sorts work into passes (state) and shading groups (shader + uniforms), then
issues batches inside them.

It also mirrors how *renderers* think. "Draw all opaque geometry with depth
writes" is a pass. "Draw everything using matcap 3" is a shading group. "Draw
this sphere" is a call.

## In Clay

Creating a pass with explicit state, from `clay_cache_init`:

```c
DRWState state = DRW_STATE_WRITE_COLOR | DRW_STATE_WRITE_DEPTH | DRW_STATE_DEPTH_LESS_EQUAL;
psl->clay_ps = DRW_pass_create("Clay", state);
```

Creating a shading group for a shader in that pass:

```c
DRWShadingGroup *grp = DRW_shgroup_create(sh, pass);
DRW_shgroup_uniform_int(grp, "mat_id", &e_data.ubo_mat_idxs[id], 1);
```

Attaching a texture or a UBO:

```c
DRW_shgroup_uniform_texture_persistent(grp, "matcaps", e_data.matcap_array);
DRW_shgroup_uniform_block_persistent(grp, "material_block", sldata->mat_ubo);
```

Adding geometry to the group:

```c
DRW_shgroup_call_object_add(clay_shgrp, geom, ob);
```

or, for a fullscreen pass, a built-in quad:

```c
DRW_shgroup_call_add(grp, DRW_cache_fullscreen_quad_get(), NULL);
```

And finally issuing the pass:

```c
DRW_draw_pass(psl->clay_ps);
```

## The helper layers

Blender's code is organized by prefix, and Clay inherits the convention:

- `BLI_` — Blender utilities: strings, memory, math helpers.
- `BKE_` — Blender kernel: scene data, particles, previews.
- `DRW_` — Draw Manager: passes, groups, caches, viewport data.
- `GPU_` / `Gwn_` — the graphics layer: textures, framebuffers, shaders,
  batches.
- `DNA_` / `DEG_` — data definitions and the dependency graph.

When you read a Clay function and see `DRW_shgroup_uniform_texture_persistent`,
you can decompose it: Draw Manager → shading group → uniform → texture →
persistent binding. The names are verbose but compositional.

## What Clay does not do

Clay never creates a window, compiles a mesh, or manages an event loop. It
receives objects that are already evaluated and culled, and geometry that is
already batched. This division is why the engine fits in a thousand lines: the
Draw Manager owns the plumbing, and Clay owns the rendering decisions.

## Exercise

1. Classify each call: `DRW_pass_create`, `DRW_shgroup_uniform_block`,
   `DRW_shgroup_call_add`, `DRW_draw_pass`, `DRW_cache_object_surface_get`.
2. Why is a fullscreen quad needed for post-processing passes, while objects
   need their own geometry?
3. If two objects use the same shader but different uniforms, can they share a
   shading group? Why or why not?

## Summary

The Draw Manager organizes rendering as passes (GPU state), shading groups
(shader + uniforms), draw calls, and batches (geometry). Clay builds this
hierarchy every frame and replays it. Its own code is small because Blender
handles batching, culling, and state.

## What's next

With the vocabulary in place, we can map Clay's data structures: what lives per
viewport, per view layer, and per frame.
