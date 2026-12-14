---

title: Ground-Truth Ambient Occlusion

---

# {{ page.title }}

## In this chapter

> How does GTAO compute a more accurate occlusion integral?

Alchemy estimated occlusion by scattering points on a disk. Ground-truth
ambient occlusion (GTAO) takes the integral seriously: for each direction
around the pixel, find the horizon of the surrounding geometry, then integrate
the visible arc analytically. This chapter reads `ssao_groundtruth.glsl`.

A note before we start: this file is present in the Clay source tree, but the
engine snapshot we have only compiles `ssao_alchemy.glsl`. Treat GTAO as an
alternative implementation worth studying, not as the code path you see in the
viewport.

## The horizon idea

Stand at a point on a surface. Look in one azimuth direction (a direction
around the surface) across the surface. Nearby geometry rises above the surface at various angles; the highest
angle you can see before the surface is blocked is the **horizon** in that
direction.

If the horizon is at elevation $\theta$, everything between the surface and
$\theta$ is occluded, and everything above $\theta$ is visible. For each
azimuth, we need two horizons: one to the left, one to the right.

```mermaid
flowchart TD
    X[Surface point] --> P[Pick azimuth phi]
    P --> M[March outward in pixels]
    M --> H[Track max elevation]
    H --> A[Integrate visible arc]
    A --> S[Sum over azimuths]
    S --> O[Occlusion]
```

Compared with Alchemy's point samples, this is a fundamentally different
estimator: it uses the *shape* of the depth buffer along a line rather than the
positions of scattered samples.

## Marching for the horizon

For a given azimuth, the shader steps outward in both directions:

```glsl
for (float j = 0.0; j < theta_step; j++) {
	vec2 s_ = t_phi * pixel_ratio * n * ((j + noise_offset) / theta_step);
	vec2 co;

	co = x_ + s_;
	theta1 = get_max_horizon(co, x, omega_o, theta1);

	co = x_ - s_;
	theta2 = get_max_horizon(co, x, omega_o, theta2);
}
```

`n` is the search radius in UV units, computed as the larger of a minimum
pixel stride and the screen-space size of `ssao_distance` at this depth.
`pixel_ratio` corrects for non-square pixels so the search is circular.

`get_max_horizon` does the real work:

```glsl
float get_max_horizon(in vec2 co, in vec3 x, in vec3 omega_o, in float h)
{
	if (co.x > 1.0 || co.x < 0.0 || co.y > 1.0 || co.y < 0.0)
		return h;

	float depth = texture(depthtex, co).r;
	if (depth == 1.0)
		return h;

	vec3 s = get_view_space_from_depth(co, depth);
	vec3 omega_s = s - x;
	float len = length(omega_s);

	if (len < ssao_distance) {
		omega_s /= len;
		h = max(h, dot(omega_s, omega_o));
	}
	return h;
}
```

It reconstructs the neighbor position $s$, forms the direction from our point,
normalizes it, and keeps the maximum of $\omega_s \cdot \omega_o$: the cosine of
the elevation angle relative to the view direction. Starting at $-1$
(elevation $-\pi$) guarantees any real geometry raises the horizon.

## From horizons to an integral

After the march, the cosine values are converted to angles:

```glsl
theta1 = -acos(theta1);
theta2 = acos(theta2);
```

The left horizon becomes negative, the right positive, measured from the view
direction. Then the normal is projected into the integration plane:

```glsl
vec3 h = normalize(cross(vec3(t_phi, 0.0), omega_o));
vec3 t = cross(h, omega_o);
vec3 n_proj = normal - h * dot(normal, h);
float n_proj_len = length(n_proj);
vec3 n_proj_norm = normalize(n_proj);

float gamma = sign(dot(n_proj_norm, t)) * acos(dot(normal, omega_o));
theta1 = gamma + max(theta1 - gamma, -m_pi * 0.5);
theta2 = gamma + min(theta2 - gamma, m_pi * 0.5);

A += integrate_arc(theta1, theta2, gamma, n_proj_len);
```

`gamma` is the angle between the normal and the view vector, signed by which
side of the plane the projected normal falls on. The clamping keeps the arc
within the hemisphere. `n_proj_len` says how much of the normal lies in this
integration plane; a normal perpendicular to the plane contributes nothing.

The arc integral itself:

```glsl
float integrate_arc(in float h1, in float h2, in float gamma, in float n_proj_len)
{
	float a = 0.0;
#ifdef COSINE_WEIGHTING
	float cos_gamma = cos(gamma);
	float sin_gamma_2 = 2.0 * sin(gamma);
	a += -cos(2.0 * h1 - gamma) + cos_gamma + h1 * sin_gamma_2;
	a += -cos(2.0 * h2 - gamma) + cos_gamma + h2 * sin_gamma_2;
	a *= 0.25;
	a *= n_proj_len;
#else
	a += 1 - cos(h1);
	a += 1 - cos(h2);
#endif
	return a;
}
```

The unweighted branch is the easiest to read: its two terms sum to

$$
(1-\cos h_1) + (1-\cos h_2) = \int_{h_1}^{h_2} \sin\theta\, d\theta
$$

the solid-angle measure (area on the sphere) of the visible arc, where
$\theta$ is elevation measured from the view direction and $h_1, h_2$ are the
left and right horizon angles. The cosine-weighted branch
integrates $\sin\theta\cos(\theta-\gamma)$ instead: the same measure, weighted by
the cosine between the direction and the normal's projection. Differentiating
the weighted expression with respect to a horizon gives exactly that integrand,
which is why it can be evaluated in closed form rather than sampled.

Finally the result is averaged over the azimuths:

```glsl
A /= phi_step;
cavities = 1.0 - A;
edges = 0.0;
```

`A` is the visible fraction, so occlusion is its complement.

## Noise, steps, and cost

`phi_step` and `theta_step` are both 16: 16 azimuth directions, 16 steps each,
for 512 depth samples per pixel. The noise rotates the azimuth per pixel and
offsets the step distances, trading banding for high-frequency noise. With
`SPATIAL_DENOISE` defined, the noise patterns change, preparing for a later
blur.

GTAO is usually more accurate per sample than Alchemy, because each direction
uses the actual depth silhouette rather than isolated points. It is also more
sensitive to depth discontinuities: a foreground object across the search line
can create a horizon that occludes far too much, producing dark halos.

## Exercise

1. Why does `get_max_horizon` ignore background pixels (`depth == 1.0`) instead
   of treating them as a very distant occluder?
2. What does the initial value $h = -1$ mean geometrically?
3. Why is the normal projected into the integration plane before computing
   `gamma`? What is lost if `n_proj_len` is ignored?
4. The search radius grows with `ssao_distance`. What visual difference do you
   expect between a small and a large radius, and what is the cost trade-off?
5. Explain the halo artifact at a depth discontinuity in terms of horizons.

## Summary

GTAO marches along azimuth directions to find the maximum horizon on each
side, projects the normal into the integration plane, clamps the arc to the
hemisphere, and integrates the visible solid angle analytically. It is a more
faithful estimator than disk sampling, at a higher implementation complexity.

## What's next

Every SSAO technique in this part depends on having normals and depth available
as textures. That is the deferred prepass's job, and it is next.
