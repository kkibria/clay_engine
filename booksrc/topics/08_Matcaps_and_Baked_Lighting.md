---

title: Matcaps and Baked Lighting

---

# {{ page.title }}

## In this chapter

> How can a single image fake a whole lighting setup?

Part I gave us geometry, rasterization, normals, textures, and color. Now we
put them together. The **matcap** is Clay's entire shading model, and it is a
beautifully simple idea.

## A lit sphere is a lookup table

Imagine a perfectly smooth sphere of some material, lit by a studio setup:
key light, fill light, rim light. Render it once, offline, from the front. The
result is a circular image.

Now stare at that image. Every pixel on the visible hemisphere corresponds to
exactly one surface normal. The center pixel has normal $(0,0,1)$ pointing at
you; the top edge has $(0,1,0)$; the right edge has $(1,0,0)$. The image is
therefore a function:

$$
L(n_x, n_y) \rightarrow \text{color}
$$

For a *sphere*, under an orthographic view, the screen position of a point
equals its normal's $xy$. So the image is literally a table mapping normal
direction to shaded color.

That is a **matcap** ("material capture"). Instead of computing lighting per
fragment, the renderer looks up the color that the pre-rendered sphere would
have at that normal.

```mermaid
flowchart LR
    N[Normal N] --> D[Disc coordinate N.xy]
    D --> T[Matcap texture]
    T --> C[Shaded color]
```

## Why this works so well

Matcaps are cheap: one texture fetch replaces every light, shadow, and BRDF
calculation. They are also **art-directable**: a matcap is an image, so an
artist can paint the exact look they want, and the viewport reproduces it
faithfully.

They are perfect for a modeling viewport, where the goal is legibility rather
than physical accuracy. A matcap gives consistent, readable shading from every
angle without depending on scene lights that the user may not have set up.

The catch is that the lighting is frozen. Rotate an object and the highlight
does not move relative to the world; it sticks to the object's surface
orientation. There are no cast shadows and no interaction between objects. A
matcap is a costume, not a simulation.

## The disc mapping

A matcap image is usually square. The inscribed circle holds the sphere; the
corners are unused (often filled with the background color).

To sample it, map the normal's $xy$ from $[-1, 1]$ to $[0, 1]$:

$$
u = 0.5 + 0.49 \, n_x, \qquad v = 0.5 + 0.49 \, n_y
$$

The $0.49$ rather than $0.5$ keeps the coordinate just inside the circle, away
from the edge where filtering would bleed in background pixels.

Because only $n_{xy}$ matter, the matcap cannot distinguish a normal pointing
up-left from one pointing down-right; both map into the disc, and the image is
radially symmetric by construction. A normal pointing away from the viewer
($n_z < 0$) is treated the same as its mirror, which is why back faces must be
flipped first (Chapter 5).

## Matcap versus environment map

It helps to contrast a matcap with an **environment map**. An environment map
stores incoming light in every direction, and shading computes a reflection
vector to look it up. A matcap folds the reflection *and* the material response
into one image indexed directly by the normal. It is less flexible and far
cheaper.

Clay's hair shader actually uses a reflection-like computation, because a hair
strand has no surface normal in the usual sense. We will see that in Chapter 16.

## In Clay

Clay uses Blender's 24 built-in matcaps, stored as one texture array
(Chapter 10 will dig into the GPU side). The shading lookup itself is one line
of GLSL:

```glsl
vec3 col = texture(matcaps, vec3(texco, matcap_index)).rgb;
```

The next chapter unpacks how `texco` is computed, rotated, and post-processed.

## Exercise

1. For a unit sphere, what normal corresponds to the center of the matcap
   image? To the leftmost point of the disc?
2. Why is the matcap's lighting independent of the camera's orientation?
   (Hint: think about which space the normal lives in.)
3. Name one artifact you would expect when a matcap designed for a sphere is
   applied to a flat plane. What about a sharp cube edge?

## Summary

A matcap is a pre-rendered lit sphere used as a normal-indexed lookup table.
It replaces real lighting with a texture fetch, which is cheap and
art-directable but completely static. The normal's $xy$ maps onto the disc,
scaled slightly inward to avoid the edge.

## What's next

We know what a matcap is. Now let's read the exact shading path Clay uses:
rotation, lookup, ambient occlusion tint, hue shift, and edge highlight.
