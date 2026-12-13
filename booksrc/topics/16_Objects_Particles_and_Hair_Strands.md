---

title: Objects, Particles, and Hair Strands

---

# {{ page.title }}

## In this chapter

> How does Clay draw ordinary meshes and thin hair strands?

`cache_populate` is where per-object decisions happen. It is also where Clay
handles its most unusual geometry: hair strands, which are ribbons rather than
surfaces and need their own shading model.

## The object decision tree

For every object, `clay_cache_populate` runs a short sequence of checks:

```c
if (!DRW_object_is_renderable(ob))
	return;

const DRWContextState *draw_ctx = DRW_context_state_get();
const bool is_active = (ob == draw_ctx->obact);
if (is_active) {
	if (DRW_object_is_mode_shade(ob) == true) {
		return;
	}
}

/* Handle particles first in case the emitter itself shouldn't be rendered. */
if (ob->type == OB_MESH) {
	clay_cache_populate_particles(vedata, ob);
}

if (DRW_check_object_visible_within_active_context(ob) == false) {
	return;
}

struct Gwn_Batch *geom = DRW_cache_object_surface_get(ob);
if (geom) {
	const bool do_cull = (draw_ctx->v3d && (draw_ctx->v3d->flag2 & V3D_BACKFACE_CULLING));
	const bool is_sculpt_mode = is_active && (draw_ctx->object_mode & OB_MODE_SCULPT) != 0;
	const bool use_flat = is_sculpt_mode && DRW_object_is_flat_normal(ob);

	clay_shgrp = CLAY_object_shgrp_get(vedata, ob, use_flat, do_cull);

	if (is_sculpt_mode) {
		DRW_shgroup_call_sculpt_add(clay_shgrp, ob, ob->obmat);
	}
	else {
		DRW_shgroup_call_object_add(clay_shgrp, geom, ob);
	}
}
```

```mermaid
flowchart TD
    O[Object] --> R{Renderable?}
    R -- no --> X[Skip]
    R -- yes --> M{Active and shading mode?}
    M -- yes --> X
    M -- no --> P[Particles if mesh]
    P --> V{Visible in context?}
    V -- no --> X
    V -- yes --> G{Batch available?}
    G -- no --> X
    G -- yes --> S[Get shading group]
    S --> C[Sculpt or object call]
```

Three decisions deserve comment:

- **Active object in shading mode** is skipped. While you are painting or
  editing, the object may be drawn by a different path, and double-drawing
  would be wrong.
- **Particles are handled before the visibility check** because a particle
  system may be visible even when its emitter is not. The comment says exactly
  that.
- **Sculpt mode** uses a different call (`DRW_shgroup_call_sculpt_add`) because
  sculpt data lives in a specialized batch, and flat normals are chosen when
  the mesh's normals are flat.

Backface culling is a viewport setting, read from `draw_ctx->v3d->flag2`, which
is why the same object can be drawn with or without `DRW_STATE_CULL_BACK`
depending on the user's preferences.

## Particles into hair

`clay_cache_populate_particles` walks the object's particle systems:

```c
for (ParticleSystem *psys = ob->particlesystem.first; psys; psys = psys->next) {
	if (!psys_check_enabled(ob, psys, false)) {
		continue;
	}
	if (!DRW_check_psys_visible_within_active_context(ob, psys)) {
		continue;
	}
	ParticleSettings *part = psys->part;
	const int draw_as = (part->draw_as == PART_DRAW_REND) ? part->ren_as : part->draw_as;
	if (draw_as == PART_DRAW_PATH) {
		struct Gwn_Batch *geom = DRW_cache_particles_get_hair(ob, psys, NULL);
		DRWShadingGroup *hair_shgrp = CLAY_hair_shgrp_get(vedata, ob, stl, psl);
		DRW_shgroup_call_add(hair_shgrp, geom, NULL);
	}
}
```

Only particle systems drawn as paths become hair. Each one gets a batch and is
appended to a hair shading group. The group is selected by a hair material id,
which is deduplicated exactly like the surface materials.

## Shading a strand

A hair strand is not a surface. It has a tangent along its length, but no
well-defined normal, and it is rendered as a thin line. Clay approximates it as
a tiny cylinder.

The vertex shader prepares the frame:

```glsl
gl_Position = ModelViewProjectionMatrix * vec4(pos, 1.0);
tangent = normalize(NormalMatrix * nor);
viewPosition = (ModelViewMatrix * vec4(pos, 1.0)).xyz;
colRand = rand(ind);
```

Note that `nor` here is used as the strand's tangent, and that `colRand` is a
per-strand random value derived from the vertex index by an integer hash.

The fragment shader builds an orthonormal frame around the tangent and samples
the matcap at nine normals around it:

```glsl
vec3 viewvec = (ProjectionMatrix[3][3] == 0.0) ? normalize(viewPosition) : vec3(0.0, 0.0, -1.0);
vec3 ortho = normalize(cross(viewvec, tangent));
vec3 norm = normalize(cross(ortho, tangent));

vec3 col = vec3(0);

vec2 rotY = vec2(-matcap_rotation.y, matcap_rotation.x);

for (int i = 0; i < 9; i++) {
	vec3 rotNorm = rotate(norm, ortho, -0.5 + (i * 0.125));
	vec3 ray = reflect(viewvec, rotNorm);
	vec2 texco = abs(vec2(dot(ray.xy, matcap_rotation), dot(ray.xy, rotY)) * .49 + 0.5);

	col += texture(matcaps, vec3(texco, matcap_index)).rgb / 9.0;
}
```

The nine normals sweep around the tangent from $-0.5$ to $0.5$ radians, each
reflecting the view vector and sampling the matcap. Averaging them fakes the
way light wraps around a cylinder. Finally, hue and per-strand brightness are
applied:

```glsl
hue_sat(matcap_hsv.x, matcap_hsv.y, matcap_hsv.z, col);

float maxChan = max(max(col.r, col.g), col.b);

col += (colRand * maxChan * randomness * 1.5) - (maxChan * randomness * 0.75);
```

The brightness offset is centered: random values push some strands lighter and
others darker, which makes a head of hair read as many fibers rather than one
solid mass.

One caution: if the strand tangent is exactly parallel to the view direction,
`cross(viewvec, tangent)` is zero and the normalize is undefined. In practice
the strand is nearly edge-on at that point and contributes little, but robust
code would guard against it.

## Exercise

1. Why are particles populated before the object visibility check?
2. Why nine matcap samples instead of one? What would a single sample look
   like?
3. What does the `colRand` brightness offset simulate? Why is it centered
   around zero?
4. The hair pass uses `DRW_STATE_WIRE`. What geometry primitive does that
   imply, and why is it appropriate?

## Summary

`cache_populate` turns objects into draw calls: filter, choose a pass variant,
fetch a shading group by material id, append geometry. Hair particles get a
special shader that treats each strand as a cylinder, averaging matcap samples
around its tangent and varying brightness per strand.

## What's next

Part III is complete: we can follow a frame from data to draw calls. Part IV
turns to effects, starting with the idea behind screen-space ambient occlusion.
