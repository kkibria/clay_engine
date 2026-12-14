---

title: What a Renderer Does

---

# {{ page.title }}

## In this chapter

> What actually happens between a 3D scene and the pixels on screen?

Before we read a single line of engine code, we need the big picture. This
chapter builds the mental model the rest of the book hangs on: a renderer is a
machine that turns a description of a scene into an image, and everything else
is detail about *how*.

## A scene is just data

A 3D scene is a collection of numbers:

- **Geometry** — vertices in space, grouped into triangles, positioned by
  transforms.
- **A camera** — where the viewer is, which way they look, and how wide the
  view is.
- **Appearance** — materials, textures, and lighting that decide the color of a
  surface.
- **Settings** — image resolution, background color, and effects.

None of these numbers *look* like anything. A sphere is not round in memory; it
is a list of points and triangles. The renderer's job is to make the numbers
look like a picture.

In Clay, the scene is whatever Blender is showing in a 3D viewport, the camera
is the viewport's view, and the appearance settings are the Solid-mode display
options: matcap, hue, ambient occlusion, and so on. Clay never touches the
scene's actual lights or materials. It draws a fast, readable preview.

## The question behind every renderer

Imagine the screen as a grid of pixels. For each pixel, ask one question:

> If I looked through this pixel into the scene, what would I see?

That is the whole problem. A renderer is an answer to it, repeated a few
million times per frame.

There are two classic ways to answer it.

**Ray tracing** follows the question literally. For each pixel, shoot a ray
into the scene, find what it hits, and compute the color at that hit. If the
surface is shiny, shoot more rays. This is easy to explain and hard to make
fast, because rays scatter unpredictably through memory.

**Rasterization** flips the loop. Instead of starting from pixels, start from
triangles: project each triangle onto the screen, find the pixels it covers, and
color them. GPUs are built for this. Thousands of triangles can be processed in
parallel, and memory access is regular.

Clay uses rasterization, like every real-time viewport renderer.

## The pipeline

The rasterization pipeline has a few stages, and it is worth knowing their
names because Clay's code is organized around them.

```mermaid
flowchart TD
    A[Scene data]
    B[Vertex processing] --> C[Primitive assembly] --> D[Rasterization]
    D --> E[Fragment shading] --> F[Depth test and blending]
    G[Image-space effects] --> H[Image]
    A --> B
    F --> G
```

1. **Vertex processing** takes each vertex and transforms it from its own
   little coordinate system into the camera's. This is where matrices live
   (Chapter 4).
2. **Primitive assembly** groups vertices into triangles and clips away the
   parts outside the view.
3. **Rasterization** turns each triangle into *fragments*: candidate pixels,
   with interpolated values (Chapter 5).
4. **Fragment shading** runs a small program per fragment to decide its color
   (Chapters 6–10).
5. **Depth test and blending** decide whether the fragment is visible and how
   it combines with what is already there (Chapter 5).
6. **Post-processing** works on the finished image: ambient occlusion,
   anti-aliasing, color transforms (Chapters 18–23).

In Clay, the C file owns stage 1, the shaders (written in GLSL, the OpenGL
Shading Language) own stages 4 and 6, and the GPU handles the fixed-function
stages in between. That division is the map for
the whole book.

## Real time changes the rules

An offline renderer can spend an hour on a frame. A viewport has roughly
16 milliseconds. That budget forces approximations, and the approximations are
where the interesting design lives:

- Instead of real lights, Clay uses **matcaps** — pre-lit sphere images that
  fake lighting with a texture lookup (Chapters 9–11).
- Instead of true ambient occlusion (AO: the soft shadowing where surfaces
  crowd together), it estimates **screen-space ambient occlusion (SSAO)** from
  the depth buffer (Chapters 18–20).
- Instead of rendering at higher resolution, it applies **fast approximate
  anti-aliasing (FXAA)** to the finished image, finding stair-stepped edges and
  blending them smooth (Chapter 23).

None of these are cheats in the pejorative sense. They are the engineering that
makes interactivity possible, and understanding them is the point of this book.

## The image at the end

However complicated the scene, the output is mundane: a rectangle of pixels,
each with a red, green, blue, and alpha value. Once geometry has been turned
into fragments, the renderer can forget 3D entirely and work in 2D. That shift
from object space to screen space is what makes screen-space effects possible
at all: once depth and color are just images, we can process them like any
other picture.

## Exercise

Think of a sphere on screen.

1. Which pixels does it cover? What shape is that region?
2. What information would you need, per pixel, to decide whether a cube behind
   the sphere should be visible?
3. Why might a renderer draw the sphere before the cube, or after? Does the
   answer change the final image?

## Summary

A renderer converts a scene description into an image. Rasterization does it by
projecting triangles and filling pixels, which suits parallel hardware. The
pipeline moves from vertices to fragments to pixels, and real-time renderers
substitute cheap approximations for expensive truth at nearly every step.
Clay is a small, complete example of that trade-off.

## What's next

Next we meet Clay itself: what it is, what it draws, and how its files are
organized.
