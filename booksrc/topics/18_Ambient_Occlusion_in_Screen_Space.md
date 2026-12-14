---

title: Ambient Occlusion in Screen Space

---

# {{ page.title }}

## In this chapter

> How can we darken creases using only what is already on screen?

Clay's matcaps fake lighting, but they cannot know that a chair leg is close to
the floor. The contact between surfaces is what makes an image feel grounded,
and ambient occlusion is the cheapest way to approximate it. This chapter
builds the idea; the next two read the two algorithms Clay ships.

## What ambient occlusion is

Imagine the point $p$ on a surface with normal $n$. Ambient light arrives from
every direction of the hemisphere above the surface. If nearby geometry blocks
much of that hemisphere, $p$ receives less light and should look darker.

The fraction of the hemisphere that is visible, weighted by the cosine falloff,
is the **ambient occlusion**:

$$
A(p) = \frac{1}{\pi} \int_{\Omega} V(\omega)\,(n \cdot \omega)\, d\omega
$$

where $\Omega$ is the hemisphere around $n$, $\omega$ is a direction, and
$V(\omega)$ is $1$ if that direction is unblocked and $0$ if it hits something.
$A = 1$ means fully open; $A = 0$ means fully enclosed. The term
$n \cdot \omega$ is the dot product of the normal and the direction: it equals
the cosine of the angle between them, so directions straight above the surface
count fully and grazing directions count little. The integral sign is just a sum
over all directions in the hemisphere; we never evaluate it by hand.

```mermaid
flowchart TD
    P[Surface point p] --> H[Upper hemisphere]
    H --> O1[Occluder near]
    H --> O2[Open sky]
    O1 --> D[More occlusion, darker]
    O2 --> L[Less occlusion, lighter]
```

Real AO is a global problem: any object in the scene can block the hemisphere.
That is expensive. Screen-space AO makes a bold approximation: only consider
occluders that are *visible in the depth buffer around this pixel*.

## The screen-space approximation

We have, per pixel, a depth value and (often) a normal. From depth and the camera
matrices we can reconstruct the 3D position of every visible surface point. For
a pixel $p$, we can then:

1. Pick a direction in the image plane around $p$.
2. Find a nearby pixel in that direction.
3. Reconstruct its position.
4. Ask whether that neighbor lies in the hemisphere above $p$'s tangent plane.

If a neighbor is above the plane and close, it occludes part of the hemisphere.
Summing over many neighbors estimates the integral.

This is why the technique is "screen-space": the depth buffer is our whole
world. Anything off-screen, behind the camera, or hidden behind another surface
cannot contribute. The result is a local, plausible darkening rather than a
physically correct one. For viewport shading, that is exactly the trade we want.

## Key ingredients

**Samples.** We cannot afford thousands of directions per pixel. A few dozen
samples, distributed over a disk, approximate the hemisphere.

**Noise.** With few samples, using the same directions for every pixel creates
banding or repeating patterns. Rotating the sample pattern per pixel, using a
small noise texture, turns the pattern into high-frequency noise that the eye
averages out.

**Bias.** A surface can occlude itself because of depth precision and the
discrete sampling. A small bias, growing with distance, avoids this
"self-shadowing" while keeping real contacts.

**Attenuation.** A neighbor one centimeter away occludes much more than one a
meter away. Occlusion is weighted by distance, usually with a falloff that
drops faster than $1/r$.

**Range.** `ssao_distance` limits how far we look. Beyond it, a neighbor is
treated as not occluding, which also bounds the cost.

## Cavity versus edge

The same neighborhood comparison produces two useful signals:

- If neighbors are *above* the tangent plane and surrounding the point, the
  point sits in a **cavity** (a crease or corner). Darken it.
- If the point is on a protruding ridge, the neighbors fall away. The point is
  on an **edge**. Brighten it slightly.

Clay computes both at once. In the Alchemy shader, `f_cavities = dot(dir, normal)`
is positive when the neighbor is on the viewer's side of the tangent plane, and
`f_edge = -f_cavities` is its complement. Each is accumulated separately with
its own weight and later scaled by its own user setting.

## Why AO needs the deferred path in Clay

In the forward path, the fragment shader knows its own normal and depth, but it
cannot read the depth of arbitrary neighboring pixels: the depth buffer is not
bound as a texture there. The deferred prepass (Chapter 21) writes normals and
material ids into textures, and the depth texture is available, so the SSAO
shader can sample anywhere on screen.

That is why `enable_deferred_path` is turned on precisely when a material needs
AO: AO is the feature that forces the G-buffer.

## The two implementations

The material contains two SSAO shaders:

- `ssao_alchemy.glsl` — the fast, disk-sampling version Clay actually compiles.
- `ssao_groundtruth.glsl` — a horizon-based, higher-quality alternative present
  in the source tree but not wired into this engine snapshot.

We will read both, because they teach different lessons: Alchemy is a clever
approximation with cheap samples, and ground-truth AO is what happens when you
take the integral seriously.

## Exercise

1. Why does AO make a matcap-shaded image look more three-dimensional, even
   though the matcap itself never changes?
2. Name one situation where screen-space AO is clearly wrong, and explain why
   the error comes from the approximation rather than the algorithm.
3. Why is a bias needed? What artifact appears if it is too small, and what
   disappears if it is too large?

## Summary

Ambient occlusion estimates how much of the hemisphere above a point is
blocked. Screen-space AO approximates it from depth and normal buffers by testing
neighboring pixels, with noise, bias, attenuation, and a distance limit to make
it practical. It produces separate cavity and edge signals, and in Clay it is
the reason the deferred path exists.

## What's next

The first concrete algorithm: Alchemy's disk-sampling SSAO, line by line.
