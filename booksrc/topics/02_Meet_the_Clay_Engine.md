---

title: Meet the Clay Engine

---

# {{ page.title }}

## In this chapter

> What is Clay, and why is it a good engine to learn rendering from?

Now that we know what a renderer does in general, let's look at the specific one
this book is about: the Clay engine that ships inside Blender.

## Blender, viewports, and draw engines

Blender is a large 3D application. Its main window contains editors, and the
most important editor for us is the **3D viewport**: the region where you orbit
around a scene and see your objects.

The viewport can shade the scene in several modes:

- **Wireframe** — just edges.
- **Solid** — fast, readable shading with a uniform studio look.
- **Material Preview** — approximate materials and lighting.
- **Rendered** — the final renderer (EEVEE or Cycles).

Clay is the engine behind **Solid** mode. It draws objects with a matcap, adds
optional screen-space ambient occlusion, and finishes with anti-aliasing. It is
not trying to be photorealistic. It is trying to be fast and legible while you
model.

In Blender's architecture, a **draw engine** is a module that the Draw Manager
calls once per viewport per frame. The engine does not own the scene, the
window, or the event loop. It is handed a prepared viewport and asked to draw.
This narrow contract is exactly why Clay is a good teaching example: almost all
of the book's material fits in one C file and a handful of shaders.

## Why Clay is a good teacher

Many renderers are either too small to be real or too large to read. Clay sits
in a useful middle:

- **It is complete.** It handles meshes, sculpt data, hair particles, matcaps,
  ambient occlusion, a deferred path, and anti-aliasing.
- **It is real.** This is shipping code used by artists, with real performance
  constraints.
- **It is compact.** About a thousand lines of C plus roughly seven hundred
  lines of GLSL.
- **It delegates.** Blender's Draw Manager handles batching, culling and GPU
  state, so Clay's code is mostly *decisions*, not plumbing.

That last point matters. You will not learn how to open a window or parse an OBJ
file here. You will learn how a renderer decides what to draw, in what order,
with which data, and why.

## What Clay draws

```mermaid
flowchart TD
    S[Blender scene] --> D[Draw Manager]
    D --> C[Clay engine]
    C --> M[Solid objects]
    C --> H[Hair strands]
    M --> P[Matcap shading]
    H --> P
    P --> A{SSAO needed?}
    A -- yes --> G[Deferred prepass + shading]
    A -- no --> F[FXAA]
    G --> F
    F --> I[Viewport image]
```

Two kinds of geometry go through Clay:

- **Surface geometry** from objects: triangles with positions and normals.
- **Hair strands** from particle systems: thin ribbons drawn as wire geometry.

Everything is shaded with matcaps, which we will study in detail in Part II.
When ambient occlusion is enabled, Clay switches to a deferred path: it first
writes normals and material ids into a buffer, then shades the full screen from
that buffer. Finally, FXAA smooths the result.

## A tour of the source

The material lives in two directories:

```
clay/
├── clay_engine.c          the engine: data, passes, draw logic
├── clay_engine.h          the public registration symbols
└── shaders/
    ├── clay_vert.glsl
    ├── clay_frag.glsl
    ├── clay_prepass_frag.glsl
    ├── ssao_alchemy.glsl
    ├── ssao_groundtruth.glsl
    ├── clay_fxaa.glsl
    ├── clay_copy.glsl
    ├── clay_particle_vert.glsl
    └── clay_particle_strand_frag.glsl
```

Inside `clay_engine.c`, the code follows a consistent order:

1. **Defines and shader variants** — `MAX_CLAY_MAT`, the shader `#define` blocks.
2. **GPU data layouts** — the uniform buffer objects (UBOs): shared blocks of
   parameters that the CPU fills and the shader reads.
3. **Storage** — per-viewport and per-view-layer data.
4. **Framebuffers and passes** — the render targets and the ordered passes
   (groups of draw calls that share GPU state).
5. **Engine data** — shaders, matcap textures, cached ids.
6. **Lifecycle functions** — initialization, per-frame preparation, drawing.
7. **Registration** — the tables that tell Blender what Clay can do.

Blender's code style will look unfamiliar at first. Names are prefixed by
subsystem (`BLI_` for Blender utilities, `DRW_` for the Draw Manager, `GPU_` for
graphics wrappers), and tabs are used for indentation. Do not let that distract
you. Most lines translate directly to a graphics concept you already know or
will know by the end of the book.

## The engine lifecycle

Every draw engine in Blender implements the same handful of callbacks. Clay's
lifecycle looks like this:

```mermaid
sequenceDiagram
    participant DM as Draw Manager
    participant E as Clay
    DM->>E: engine_init
    DM->>E: cache_init
    loop each object
        DM->>E: cache_populate(object)
    end
    DM->>E: cache_finish
    DM->>E: draw_scene
    DM->>E: engine_free (when the viewport changes)
```

- `clay_engine_init` creates shaders, matcaps, UBOs, and framebuffers.
- `clay_cache_init` builds the passes and resets per-frame state.
- `clay_cache_populate` is called for every visible object and adds draw calls.
- `clay_cache_finish` uploads the collected material data.
- `clay_draw_scene` issues the passes in order.

We will walk through each of these in Part III. For now, notice the shape: a
slow setup, a fast per-frame collection phase, and a draw phase that only
replays what was collected.

## Exercise

Open `clay/clay_engine.c` and find the five lifecycle functions listed above.
For each one, write down one thing it does. Then open `clay/shaders/` and match
each shader file to the stage of the pipeline it serves.

## Summary

Clay is Blender's Solid-mode viewport engine: a compact, real, rasterizing
renderer that draws matcap-shaded surfaces and hair, optionally adds SSAO, and
finishes with FXAA. Blender's Draw Manager gives it a narrow lifecycle, which
makes it small enough to read and complete enough to be interesting.

## What's next

Before we can read the engine's draw logic, we need the language it speaks:
vertices, matrices, and coordinate spaces.
