---

title: Rasterization and the Depth Buffer

---

# {{ page.title }}

## In this chapter

> How do triangles become pixels, and how do we know which one is in front?

Chapter 4 ended with vertices in clip space. What happens between there and a
colored pixel is the heart of the GPU: the rasterizer, the fragment shader, and
the depth test.

## From clip space to the screen

After the vertex shader, the GPU performs the perspective divide and maps the
resulting NDC cube to the window:

$$
x_{screen} = \frac{x_{ndc} + 1}{2} \cdot width, \qquad
y_{screen} = \frac{y_{ndc} + 1}{2} \cdot height
$$

and the depth to a range, usually $[0, 1]$:

$$
z_{window} = \frac{z_{ndc} + 1}{2}
$$

(OpenGL's conventions; other APIs differ slightly.) The formula shifts NDC from
$[-1, 1]$ to $[0, 2]$, halves it to $[0, 1]$, then scales by the window size:
NDC $(-1, -1)$ lands on the bottom-left corner, $(1, 1)$ on the top-right. The
depth equation does the same for $z$: depth $0$ is the near plane and $1$ the
far plane. Window coordinates plus depth are what the rest of the pipeline
works with.

## Triangles to fragments

The GPU groups vertices into triangles and clips away the parts outside the
view volume. Then the **rasterizer** takes over. For each triangle it answers:

> Which pixel centers lie inside this triangle?

Each covered pixel produces a **fragment**: an interpolation of the triangle's
vertex attributes at that pixel's position. If a triangle has a red vertex and
a blue vertex, a fragment halfway between them receives a purple-ish
interpolation of the two.

The interpolation weights are **barycentric coordinates**. For a point $p$
inside a triangle with vertices $a, b, c$:

$$
p = \lambda_a a + \lambda_b b + \lambda_c c, \qquad
\lambda_a + \lambda_b + \lambda_c = 1
$$

Each $\lambda$ says how much of that vertex contributes. Values that vary
across a triangle (colors, normals, texture coordinates) are interpolated the
same way. Because the triangle has been projected, the GPU also divides by $w$
to interpolate **perspective-correctly**; without that, textures on tilted
surfaces would warp.

## The fragment shader

The fragment shader runs once per fragment. It receives the interpolated values
and produces outputs: usually a color, sometimes several channels (Clay's
prepass writes two: an encoded normal and a material id).

Unlike the vertex shader, the fragment shader cannot change *where* the fragment
is. It only decides what it looks like. Its built-in `gl_FragCoord` gives the
window position, including `gl_FragCoord.z`, the current depth. Clay uses
`gl_FragCoord.xy` to compute screen-space coordinates for SSAO and deferred
shading.

## The depth buffer

Here is the problem the depth buffer solves. Two triangles may cover the same
pixel, and the one drawn later is not necessarily the one in front. Without help,
draw order would determine visibility, which is obviously wrong.

The **depth buffer** (or *z-buffer*) is an image-sized array of depth values,
one per pixel. It starts cleared to the far value. When a fragment arrives, the
GPU compares its depth to the stored value:

```mermaid
flowchart TD
    F[Fragment arrives] --> T{is new depth nearer?}
    T -->|yes| W[Write color + depth]
    T -->|no| R[Discard fragment]
```

With the usual `LESS_EQUAL` test, the nearest surface wins regardless of draw
order. The color buffer and depth buffer are updated together.

A fragment that survives the depth test may still combine with the existing
color rather than replace it. That is **blending**, the fixed-function step that
mixes the incoming color with the color already in the buffer using weights
(often alpha). Opaque geometry usually disables it; transparent geometry
depends on it, and must be drawn back to front.

Depth is not linear in view space. Because of the perspective divide, most of
the $[0, 1]$ range is spent close to the camera, and precision collapses toward
the far plane. That is why distant surfaces can flicker and fight for the same
pixel ("z-fighting"), and why engines tune the near plane carefully.

## Depth in Clay

Clay's passes declare exactly which fixed-function state they want. From
`clay_engine.c`:

```c
DRWState state = DRW_STATE_WRITE_COLOR | DRW_STATE_WRITE_DEPTH | DRW_STATE_DEPTH_LESS_EQUAL;
psl->clay_ps =      DRW_pass_create("Clay", state);
psl->clay_cull_ps = DRW_pass_create("Clay Culled", state | DRW_STATE_CULL_BACK);
```

Every flag maps to a concept you now know:

- `WRITE_COLOR`: allow the fragment shader's color output.
- `WRITE_DEPTH`: allow depth writes.
- `DEPTH_LESS_EQUAL`: keep a fragment when its depth is less than or equal to
  what is stored.
- `CULL_BACK`: discard triangles facing away from the camera (Chapter 6).

The depth buffer is also *reused as a texture*. Clay later reads it in the
deferred path and in SSAO, which is why the depth attachment is passed around
explicitly in `clay_draw_scene`:

```c
stl->g_data->depth_tx = dtxl->depth;
```

## Overdraw and ordering

**Overdraw** is when the same pixel is shaded more than once. It is pure waste,
and Clay's draw order is designed to reduce it:

```c
/* Passes are ordered to have less _potential_ overdraw */
DRW_draw_pass(psl->clay_cull_ps);
DRW_draw_pass(psl->clay_flat_cull_ps);
DRW_draw_pass(psl->clay_ps);
DRW_draw_pass(psl->clay_flat_ps);
```

Drawing nearby, closed geometry first means later fragments are more likely to
fail the depth test. Modern GPUs can also run the depth test **before** the
fragment shader ("early-z") when the shader doesn't discard or write depth,
turning hidden fragments into almost free rejects.

## Exercise

1. Two triangles overlap on screen. Triangle A is nearer and drawn second.
   With `LESS_EQUAL`, what does the pixel show? What if the test were `GREATER`?
2. Why does clearing the depth buffer to the far value (not zero) matter?
3. Clay draws culled passes before unculled ones. Suggest a scene where that
   order saves work, and one where it doesn't.

## Summary

The rasterizer turns projected triangles into fragments, interpolating vertex
attributes with barycentric weights. Fragments are shaded and then tested
against a depth buffer, which makes visibility independent of draw order.
Depth precision is concentrated near the camera, and overdraw can be reduced by
ordering passes front to back. Clay configures all of this through pass state
flags.

## What's next

We have been treating triangles as flat, but shading needs to know which way a
surface faces. Next: normals, interpolation, and front versus back faces.
