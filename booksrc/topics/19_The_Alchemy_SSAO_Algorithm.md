---

title: The Alchemy SSAO Algorithm

---

# {{ page.title }}

## In this chapter

> How does disk sampling estimate occlusion?

Chapter 18 gave us the idea of screen-space ambient occlusion. Now we read a
concrete implementation: the Alchemy algorithm, which Clay compiles for its
deferred shading pass. It is short, and every line has a geometric meaning.

## The setup

The shader receives, for the current fragment:

- `depth` and `position` (view space, reconstructed from depth),
- `normal` (view space),
- `screenco` (the pixel's UV coordinate).

It also reads per-material parameters from the UBO and a small noise texture.
The aliases at the top of `ssao_alchemy.glsl` name them:

```glsl
#define ssao_distance		matcaps_param[mat_id].ssao_params_var.x
#define ssao_factor_cavity	matcaps_param[mat_id].ssao_params_var.y
#define ssao_factor_edge	matcaps_param[mat_id].ssao_params_var.z
#define ssao_attenuation	matcaps_param[mat_id].ssao_params_var.w
```

## Sizing a world-space step in screen space

The core trick is converting a world-space distance into a screen-space offset.
Consider a step of length `ssao_distance` in the camera plane at our point's
depth. How many pixels is that?

```glsl
vec2 offset;
float homcoord = WinMatrix[2][3] * position.z + WinMatrix[3][3];
offset.x = WinMatrix[0][0] * ssao_distance / homcoord;
offset.y = WinMatrix[1][1] * ssao_distance / homcoord;
offset *= 0.5;
```

`homcoord` is the clip-space $w$ of the point. For a perspective projection it
equals the distance in front of the camera; for orthographic it is $1$. The
projection matrix scales view-space $x$ by `WinMatrix[0][0]` and then divides by
$w$. The final `0.5` converts from NDC (range $[-1,1]$) to UV (range $[0,1]$).

The result: `offset` is the UV size of a `ssao_distance`-long step at this
depth. It shrinks for distant points, which is exactly what perspective requires.

## The sampling loop

```glsl
vec3 noise = texture(ssao_jitter, screenco.xy * jitter_tilling).rgb;
...
vec2 rotX = noise.rg;
vec2 rotY = vec2(-rotX.y, rotX.x);

for (int x = 0; x < num_samples && x < 500; x++) {
	vec2 dir_jittered = vec2(dot(ssao_samples[x].xy, rotX), dot(ssao_samples[x].xy, rotY));
	dir_jittered.xy *= ssao_samples[x].z + noise.b;

	vec2 uvcoords = screenco.xy + dir_jittered * offset;
	...
	float depth_new = texture(depthtex, uvcoords).r;
```

The sample UBO stores, for each sample, a 2D direction on the unit circle and a
radius. The noise's red-green channels form a random rotation basis, so the
whole disk is spun differently at each pixel. The blue channel adds a small
radial offset, breaking up rings that a fixed sample set would produce.

Each sample is placed at `uvcoords`, and the depth buffer tells us what surface
is there.

## Comparing the neighbor

```glsl
bool is_background = (depth_new == 1.0);

vec3 pos_new = get_view_space_from_depth(uvcoords, (is_background) ? depth : depth_new);

if (is_background)
	pos_new.z -= ssao_distance;

vec3 dir = pos_new - position;
float len = length(dir);
float f_cavities = dot(dir, normal);
float f_edge = -f_cavities;
float f_bias = 0.05 * len + 0.0001;

float attenuation = 1.0 / (len * (1.0 + len * len * ssao_attenuation));

if (f_cavities > -f_bias)
	cavities += f_cavities * attenuation;

if (f_edge > f_bias)
	edges += f_edge * attenuation;
```

This is the heart of the algorithm.

- `pos_new` is the neighbor's 3D position. If the depth buffer says
  "background", there is no surface there; the code pretends the neighbor is at
  our own depth but pushed away from the camera. That produces a clean edge
  response at silhouettes instead of a hole.
- `dir` points from us to the neighbor. `dot(dir, normal)` is positive when the
  neighbor lies above our tangent plane: a potential occluder. That is the
  cavity term.
- The edge term is its negation: geometry that falls *below* the tangent plane
  suggests we are on a ridge.
- The bias grows with distance, suppressing self-occlusion where depth
  precision is weakest.
- Attenuation falls off with distance, so far neighbors count less. The
  `ssao_attenuation` parameter controls how sharply.

Finally the sums are normalized and scaled:

```glsl
cavities /= ssao_samples_num;
edges /= ssao_samples_num;

cavities = clamp(cavities * ssao_factor_cavity, 0.0, 1.0);
edges = edges * ssao_factor_edge;
```

Dividing by the full sample count (not the number of valid samples) means
out-of-bounds or rejected samples simply contribute less. The cavity is clamped
because it multiplies color; the edge is left unbounded and used additively.

## Where the samples come from

The disk directions are generated once on the CPU with a Hammersley sequence:

```c
for (int i = 0; i < num_samples; i++) {
	float r = (i + 0.5f) * num_samples_inv;
	double dphi;
	BLI_hammersley_1D(i, &dphi);

	float phi = (float)dphi * 2.0f * M_PI;
	texels[i][0] = cosf(phi);
	texels[i][1] = sinf(phi);
	texels[i][2] = r;
}
```

Uniform random directions would clump. Hammersley points are low-discrepancy:
they cover the disk evenly, so fewer samples suffice. The radius is uniform,
which (by area) concentrates samples near the center, exactly where occlusion
is most likely.

The jitter texture is $64 \times 64$ RGB16F, built from Blender's blue-noise
table: one random rotation and radial offset per pixel. Blue noise has its
energy at high frequencies, so the residual noise looks fine-grained and is
easy for the eye to ignore.

## Why it looks like AO

The algorithm never integrates the hemisphere. It samples a disk in screen
space, reconstructs the neighbors' positions, and rewards geometry that sits
above the tangent plane and close by. That is a crude but effective stand-in
for the occlusion integral: creases have neighbors on both sides above the
plane, while open surfaces have few.

## Exercise

1. Why is `offset` divided by `homcoord`? What would happen in a perspective
   view if it were not?
2. Why divide by `ssao_samples_num` rather than by the number of samples that
   passed the bounds and bias tests?
3. Explain the background trick: why is `pos_new.z` made *more negative* in
   view space? What term does the background then contribute?
4. What artifact appears if the bias is zero? If it is very large?
5. Why does the loop stop at `x < 500` as well as `x < num_samples`?

## Summary

Alchemy SSAO sizes a world-space disk in screen space, places jittered
low-discrepancy samples around each pixel, reconstructs neighbor positions from
depth, and accumulates distance-weighted cavity and edge terms. Bias,
attenuation, normalization, and clamping turn the estimate into a usable
shading signal.

## What's next

Alchemy is a sampling approximation. The ground-truth shader takes a different
route: find the horizon in each direction and integrate the visible arc
analytically.
