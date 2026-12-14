---

title: Textures and Sampling

---

# {{ page.title }}

## In this chapter

> How does an image get wrapped onto a surface?

A triangle can carry more than positions and normals. It can carry coordinates
that index into an image, which is how renderers add detail without adding
geometry. This chapter explains what a texture is, how the GPU reads from one,
and how Clay organizes 24 matcap images into a single GPU resource.

## Images as data

A **texture** is an image living on the GPU: a grid of **texels**, each holding
one or more numbers. The most familiar format is RGBA8: four channels, eight
bits each, red-green-blue-alpha. But a texture can hold anything: depth values,
encoded normals, material ids, random noise.

Along with the image, a texture has a **sampler**: the rules for reading it.
The two rules that matter most are:

- **Filtering**: nearest picks the closest texel; linear blends the four
  surrounding texels.
- **Wrapping**: what happens outside the $[0, 1]$ range. Repeat tiles the
  image; clamp stretches the edge.

## Texture coordinates

To map an image onto geometry, each vertex carries a **texture coordinate**
(usually called UV, or $u, v$ / $s, t$). The rasterizer interpolates it across the
triangle, and the fragment shader uses it to look up a texel:

```glsl
vec4 color = texture(myTexture, uv);
```

The coordinate is normalized: $(0,0)$ is one corner, $(1,1)$ the opposite one.
How the coordinates are assigned is a modeling decision; a sphere might use
longitude and latitude, a character might be unwrapped by hand.

With **linear filtering**, a sample at $(u, v)$ blends the four texels around it:

$$
c = (1-f_x)(1-f_y)c_{00} + f_x(1-f_y)c_{10} + (1-f_x)f_y c_{01} + f_x f_y c_{11}
$$

where $c_{00}, c_{10}, c_{01}, c_{11}$ are the four texels around the sample and
$f_x, f_y$ are the fractional parts of the coordinate. The four weights sum to
$1$, so a region of constant color samples exactly that color. That blend is why
textures look smooth instead of blocky when magnified.

## Texture arrays

A shader often needs many textures of the same size and format: material
variants, animation frames, matcaps. Binding each one separately is expensive
and limited by the number of sampler slots.

A **texture array** solves this. All layers share one size, one format, and one
sampler; a third coordinate selects the layer:

```glsl
uniform sampler2DArray matcaps;
vec3 color = texture(matcaps, vec3(uv, layer)).rgb;
```

One bind, one sampler, 24 images. This is exactly what Clay does for its
matcaps.

## In Clay

Clay loads Blender's 24 built-in matcap icons into one array texture. From
`clay_engine.c`:

```c
static struct GPUTexture *load_matcaps(PreviewImage *prv[24], int nbr)
{
	struct GPUTexture *tex;
	int w = prv[0]->w[0];
	int h = prv[0]->h[0];
	float *final_rect = MEM_callocN(sizeof(float) * 4 * w * h * nbr, "Clay Matcap array rect");

	for (int i = 0; i < nbr; ++i) {
		add_icon_to_rect(prv[i], final_rect, i);
		BKE_previewimg_free(&prv[i]);
	}

	tex = DRW_texture_create_2D_array(w, h, nbr, GPU_RGBA8, DRW_TEX_FILTER, final_rect);
	MEM_freeN(final_rect);

	return tex;
}
```

Three things to notice:

- `final_rect` is one contiguous buffer holding all layers. The helper
  `add_icon_to_rect` copies each icon into its slice.
- `GPU_RGBA8` is the format: four 8-bit channels, normalized to $[0, 1]$ when
  sampled.
- `DRW_TEX_FILTER` asks for linear filtering.

In the fragment shader, the lookup is a single line:

```glsl
vec3 col = texture(matcaps, vec3(texco, matcap_index)).rgb;
```

`texco` is a 2D coordinate computed from the surface normal (Chapter 10), and
`matcap_index` selects which of the 24 spheres to read.

Clay also uses textures for less visual purposes. The SSAO jitter texture is a
$64 \times 64$ noise image:

```c
return DRW_texture_create_2D(64, 64, GPU_RGB16F, DRW_TEX_FILTER | DRW_TEX_WRAP, &jitter[0][0]);
```

Here `DRW_TEX_WRAP` is important: the shader samples it with tiling coordinates
to rotate SSAO samples differently at every pixel. And in the deferred path
Clay samples the depth buffer and an integer texture of material ids, using
`texelFetch` when it wants exact texels rather than filtered samples.

## Exercise

1. A $256 \times 256$ RGBA8 texture array has 24 layers. How much memory does it
   use, ignoring padding?
2. Why does the SSAO jitter texture need wrap mode, while the matcap array is
   happy with clamp?
3. What would go wrong if `matcap_index` were interpolated across a triangle
   instead of being constant?
4. `texelFetch` takes integer coordinates and skips filtering. When is that the
   right choice?

## Summary

Textures are GPU images with samplers controlling filtering and wrapping.
Texture arrays pack many same-sized images behind one sampler, selected by a
layer coordinate. Clay uses a 24-layer array for matcaps, a small noise texture
for SSAO jitter, and reads depth and id buffers in its deferred path.

## What's next

We can map images onto surfaces, but the images themselves are colors. Before
we go further, let's understand color: RGB, HSV, and the hue shifts Clay applies
to its matcaps.
