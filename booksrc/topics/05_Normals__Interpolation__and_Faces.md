---

title: Normals, Interpolation, and Faces

---

# {{ page.title }}

## In this chapter

> How does a triangle know which way it faces, and why does that matter?

Shading needs more than a position: it needs an orientation. A surface facing
the light looks different from one facing away. This chapter explains where
that orientation comes from, how it survives interpolation, and what happens
when we can see the back side of a surface.

## The geometric normal

A triangle has a plane, and a plane has a perpendicular direction: the
**normal**. Given vertices $a$, $b$, $c$ in counter-clockwise order, the normal
is proportional to:

$$
\mathbf{n} = (b - a) \times (c - a)
$$

For vectors $\mathbf{u}$ and $\mathbf{v}$, the cross product is:

$$
\mathbf{u} \times \mathbf{v} =
\begin{pmatrix}
u_y v_z - u_z v_y \\
u_z v_x - u_x v_z \\
u_x v_y - u_y v_x
\end{pmatrix}
$$

It is perpendicular to both inputs. Normalize it and you have a unit normal.

The sign depends on the **winding order**. Flip two vertices and the normal
points the other way. This is why graphics APIs care about clockwise versus
counter-clockwise front faces: winding is the only information the rasterizer
has about which side of a triangle is "outside".

## Per-vertex normals and smooth shading

If every triangle used its geometric normal, a sphere would look faceted, like
a disco ball. Real meshes usually store a normal **per vertex**, averaged from
the surrounding faces. When the rasterizer interpolates those normals across a
triangle, neighboring triangles share the same values at shared vertices, and
the surface shades as if it were smooth.

Two details matter:

- Interpolation shortens vectors, so the fragment shader should
  `normalize()` the interpolated normal before use.
- The normal must be transformed by the normal matrix (Chapter 3), not by the
  model matrix.

Clay's vertex shader does exactly this:

```glsl
normal = normalize(NormalMatrix * nor);
```

The `normal` output is then interpolated by the rasterizer, and the fragment
shader receives it.

## Flat shading

Sometimes you *want* facets. Sculpting is the classic case: artists need to see
the actual polygons, not a smoothed illusion. The GPU shading language has a
qualifier for this: `flat`.

```glsl
#ifdef USE_FLAT_NORMAL
flat out vec3 normal;
#else
out vec3 normal;
#endif
```

A `flat` output is not interpolated. Every fragment of the triangle receives
the value from a single **provoking vertex**. Clay enables this variant when the
object is being sculpted and its normals are flat:

```c
const bool is_sculpt_mode = is_active && (draw_ctx->object_mode & OB_MODE_SCULPT) != 0;
const bool use_flat = is_sculpt_mode && DRW_object_is_flat_normal(ob);
```

## Front faces and back faces

A triangle has two sides. By convention, the side you see when the vertices
wind counter-clockwise is the **front face**. The other side is the **back
face**.

There are two ways to deal with back faces:

- **Cull them.** If the object is closed, back faces are hidden anyway. This is
  the default for opaque geometry and saves shading work
  (`DRW_STATE_CULL_BACK`).
- **Shade them.** Open surfaces, thin shells, and two-sided materials need both
  sides drawn.

When back faces are drawn, their normals point *away* from the viewer, and
lighting them naively produces black or wrong shading. The fix is to flip the
normal for back-facing fragments. GLSL gives you `gl_FrontFacing` for exactly
this decision.

## The backface trick in Clay

Clay's deferred prepass needs to store normals compactly, and it uses the sign
of the material id to remember whether a fragment was back-facing. From
`clay_prepass_frag.glsl`:

```glsl
vec3 N = (gl_FrontFacing) ? normal : -normal;
outIndex = (gl_FrontFacing) ? outIndex : -outIndex;

outNormals = normal_encode(N);
```

The normal is flipped so it always points toward the viewer, and the index is
made negative to record that a flip happened. Later, the deferred shading pass
undoes it:

```glsl
if (mat_id < 0) {
	N = -N;
}
mat_id = abs(mat_id) - 1;
```

Why bother? Because the normal buffer only has two channels (`GPU_RG8`), and
the sign bit is free in the id buffer. It is a nice example of packing
information into whatever space is available.

## Normal encoding

Storing a full 3D normal takes three floats. Clay stores two 8-bit channels
using a **spheremap transform**:

```glsl
vec2 normal_encode(vec3 n)
{
	float p = sqrt(n.z * 8.0 + 8.0);
	return n.xy / p + 0.5;
}
```

and decodes with:

```glsl
vec3 normal_decode(vec2 enc)
{
	vec2 fenc = enc * 4.0 - 2.0;
	float f = dot(fenc, fenc);
	float g = sqrt(1.0 - f / 4.0);
	vec3 n;
	n.xy = fenc * g;
	n.z = 1 - f / 2;
	return n;
}
```

We will unpack the math in Chapter 20. For now, notice the trade: half the
memory, some precision loss, and a dithering step (adding tiny patterned noise
to hide banding).

## Exercise

1. Take a triangle with vertices $(0,0,0)$, $(1,0,0)$, $(0,1,0)$ in
   counter-clockwise order. Compute its normal. What happens if you swap the
   last two vertices?
2. Why is `flat` useful in sculpt mode? What visual cue would be lost with
   smooth shading?
3. If back faces are culled, is the `gl_FrontFacing` check ever false? Why
   might Clay still need it?

## Summary

Normals describe surface orientation and are computed from cross products whose
sign depends on winding order. Per-vertex normals are interpolated for smooth
shading; `flat` disables interpolation for faceted looks. Back faces can be
culled or shaded, and when shaded their normals must be flipped.
Clay records that flip in the sign of the material id and stores normals in a
compact two-channel encoding.

## What's next

We can now orient a surface, but it still has a single flat color. Next we learn
how images are mapped onto geometry: textures and sampling.
