---

title: Geometry, Matrices, and Spaces

---

# {{ page.title }}

## In this chapter

> How does a vertex go from object space to the screen?

This is the chapter where 3D stops being vague. We will learn what a vertex
really is, why graphics programmers carry a fourth coordinate around, and how
one matrix multiplication moves a point from an object's local world all the way
to your screen.

## Points, directions, and spaces

A **vertex** is a bundle of attributes attached to a position: at minimum a
location, often a normal, a texture coordinate, and more. For now, focus on the
location.

A location is three numbers, $(x, y, z)$, interpreted in some **coordinate
space**. A space is just a convention: an origin, three axes, and a unit. The
same physical point has different numbers in different spaces. The corner of
your desk might be $(0, 0, 0)$ in the desk's space and $(1.2, 0.4, -0.8)$ in the
room's space.

Graphics uses a chain of spaces:

```mermaid
flowchart TD
    O[Object space] --> W[World space]
    W --> V[View space]
    V --> C[Clip space]
    C --> N[NDC]
    N --> S[Screen space]
```

- **Object space** (also *local* or *model* space): coordinates relative to the
  object's own origin.
- **World space**: everything placed in one shared scene.
- **View space** (also *camera* or *eye* space): the camera at the origin,
  looking down its own axis.
- **Clip space**: the camera's frustum (the pyramid-shaped region it can see)
  reshaped into a standard box.
- **Normalized device coordinates (NDC)**: clip space after division by $w$.
- **Screen space**: pixels.

Each arrow is a transformation, and transformations are matrices.

## Matrices are transformations

A matrix is a compact way to write a linear function. In 3D graphics we use
$4 \times 4$ matrices because they can represent rotation, scaling, *and*
translation in one operation.

For example, translating a point by $(t_x, t_y, t_z)$ is:

$$
T = \begin{pmatrix}
1 & 0 & 0 & t_x \\
0 & 1 & 0 & t_y \\
0 & 0 & 1 & t_z \\
0 & 0 & 0 & 1
\end{pmatrix}
$$

The upper-left $3 \times 3$ block is the identity, so $x$, $y$ and $z$ are
untouched; the last column holds the translation; the bottom row keeps the
fourth coordinate at $1$.

Applying it to a point is a matrix-vector product:

$$
T \begin{pmatrix} x \\ y \\ z \\ 1 \end{pmatrix}
= \begin{pmatrix} x + t_x \\ y + t_y \\ z + t_z \\ 1 \end{pmatrix}
$$

Each output component is the dot product of a row of $T$ with the input vector:
the first row gives $1\cdot x + 0\cdot y + 0\cdot z + t_x\cdot 1 = x + t_x$, and
similarly for the others.

Rotations and scales have no translation column. A scale by $(s_x, s_y, s_z)$:

$$
S = \begin{pmatrix}
s_x & 0 & 0 & 0 \\
0 & s_y & 0 & 0 \\
0 & 0 & s_z & 0 \\
0 & 0 & 0 & 1
\end{pmatrix}
$$

Each diagonal entry scales one axis independently; the zeros elsewhere mean the
axes do not mix. Setting $s_x = s_y = s_z = 1$ gives the identity matrix, which
changes nothing.

The power of matrices is **composition**: if you want to scale, then rotate,
then translate, you multiply the matrices once and apply the product to every
vertex. Order matters, because matrix multiplication is not commutative:
$T R \neq R T$ in general.

## Why four coordinates?

That trailing $1$ is the trick that makes translation expressible as a matrix.
In **homogeneous coordinates**, a point is $(x, y, z, 1)$ and a direction is
$(x, y, z, 0)$.

Try the translation matrix on a direction:

$$
T \begin{pmatrix} d_x \\ d_y \\ d_z \\ 0 \end{pmatrix}
= \begin{pmatrix} d_x \\ d_y \\ d_z \\ 0 \end{pmatrix}
$$

The translation is ignored, which is exactly right: moving the origin does not
change which way a direction points. This distinction will come back when we
talk about normals.

The fourth component, $w$, has a second job: **perspective**. A projection
matrix puts something proportional to depth into $w$, and the hardware later
divides by it. More on that below.

## The model-view-projection (MVP) chain

For each vertex, the GPU typically computes:

$$
\mathbf{p}_{clip} = P \, V \, M \, \mathbf{p}_{object}
$$

where

- $M$ is the **model** matrix: object space → world space.
- $V$ is the **view** matrix: world space → view space.
- $P$ is the **projection** matrix: view space → clip space.

The product $P V M$ is often precomputed once per object and uploaded as a
single uniform matrix. That is exactly what Clay's vertex shader receives:
`ModelViewProjectionMatrix`.

The projection is what makes a 3D scene look 3D. A **perspective** projection
makes distant objects smaller by placing depth in $w$:

$$
\mathbf{p}_{ndc} = \begin{pmatrix}
p_{clip,x} / w \\[2pt]
p_{clip,y} / w \\[2pt]
p_{clip,z} / w
\end{pmatrix}
$$

This **perspective divide** is done by the GPU after the vertex shader, not by
your code. An **orthographic** projection, by contrast, keeps sizes constant
with depth; it is useful for CAD and for UI. Clay's shaders check which one is
active in a few places, because the math for reconstructing positions differs.

After the divide, NDC lives in a standard cube (in OpenGL-style APIs,
$x, y \in [-1, 1]$ and $z \in [-1, 1]$). The viewport transform then maps that
cube onto the screen's pixels and depth range.

## Normals need a different matrix

A normal is a direction, perpendicular to a surface. It transforms like a
direction, but with a subtlety: under a non-uniform scale, the naive matrix
$M$ does not preserve perpendicularity. If a surface stretches, its normal must
stretch *inversely*. The correct transform is the **normal matrix**:

$$
N = \left( M_{3 \times 3}^{-1} \right)^{T}
$$

the inverse transpose of the upper-left $3 \times 3$ of the model matrix. For
pure rotations and uniform scales, it happens to equal the rotation part, which
is why many demos get away with the wrong matrix. Clay uses the right one.

And why normalize the result? Interpolation and scaling can change a vector's
length, and shading formulas assume unit-length normals.

## In Clay

Here is Clay's entire vertex shader, from `clay_vert.glsl`:

```glsl
uniform mat4 ModelViewProjectionMatrix;
uniform mat3 NormalMatrix;

in vec3 pos;
in vec3 nor;

#ifdef USE_FLAT_NORMAL
flat out vec3 normal;
#else
out vec3 normal;
#endif

void main()
{
	normal = normalize(NormalMatrix * nor);
	gl_Position = ModelViewProjectionMatrix * vec4(pos, 1.0);
}
```

Read it line by line:

- `uniform` values are inputs shared by every vertex in the draw call. Blender's
  Draw Manager fills them in.
- `in` values arrive with each vertex from the mesh buffers.
- `vec4(pos, 1.0)` promotes the position to a homogeneous point.
- `gl_Position` is the built-in output: clip-space position. Everything after
  this line is the GPU's job.
- The normal is treated as a direction (`mat3`, no translation) and normalized.

The `#ifdef` block is about flat versus smooth shading, which is the subject of
Chapter 6. For now, note that the vertex shader's output `normal` will be
interpolated across the triangle by the rasterizer.

## Exercise

1. Write the $4 \times 4$ translation matrix for moving a point by $(2, -1, 0)$
   and apply it to $(1, 1, 1, 1)$.
2. Apply the same matrix to the direction $(1, 1, 1, 0)$. What changes?
3. Suppose an object is scaled by $(2, 1, 1)$. Why would using the model matrix
   directly on a normal give the wrong answer? What does the inverse transpose
   do differently?

## Summary

Vertices live in spaces, and matrices move them between spaces. Homogeneous
coordinates let one matrix express rotation, scale, and translation, while the
$w$ component enables perspective. The MVP product takes a vertex to clip space;
the GPU divides by $w$ and maps the result to pixels. Normals transform with the
inverse transpose and must be renormalized. Clay's vertex shader is the smallest
possible expression of all this.

## What's next

Once vertices reach clip space, the GPU must decide which pixels their
triangles cover. That is rasterization, and the depth buffer is what keeps the
result in the right order.
