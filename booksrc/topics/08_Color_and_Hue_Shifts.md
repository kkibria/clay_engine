---

title: Color and Hue Shifts

---

# {{ page.title }}

## In this chapter

> How do we change a color's hue, saturation, and brightness?

Rendering is ultimately about choosing colors, and color has more than one
useful representation. This chapter covers RGB, the HSV alternative, and the
small block of Clay code that recolors matcaps.

## RGB: color as a vector

An RGB color is three numbers: how much red, green, and blue light. With 8 bits
per channel they range from 0 to 255; in shaders they are normalized to
$[0, 1]$ floats.

RGB is convenient for hardware because displays are additive: red, green, and
blue pixels mix to make the rest. It is less convenient for humans. If someone
asks you to make a color "warmer" or "less vivid", editing RGB by hand is
awkward.

One important caveat: numbers in a framebuffer are not always perceptually
uniform. **sRGB** encoding allocates more precision to dark values to match
human vision, while lighting math is usually done in **linear** space. Blender
manages this with color management. For this chapter we stay in the arithmetic
layer Clay works in, and note the distinction when it matters.

## HSV: hue, saturation, value

HSV re-describes a color as:

- **Hue** $h \in [0, 1)$: which color around the wheel (red, yellow, green,
  cyan, blue, magenta).
- **Saturation** $s \in [0, 1]$: how far from gray.
- **Value** $v \in [0, 1]$: how bright.

Geometrically, RGB is a cube and HSV is a hexcone inside it (a cone with a
hexagonal cross-section): value is height, saturation is distance from the gray
axis, hue is angle.

This parameterization matches how people think about color adjustments:

- Rotate hue → shift the whole palette around the wheel.
- Scale saturation → make it more or less vivid.
- Scale value → lighten or darken.

Clay exposes exactly these three controls in Blender's Solid-mode settings
(plus a rotation of the matcap itself).

## Converting between them

RGB to HSV is a matter of finding the largest and smallest channels. Let
$c_{max} = \max(r,g,b)$, $c_{min} = \min(r,g,b)$, and $\Delta = c_{max} - c_{min}$.
Then:

$$
v = c_{max}, \qquad
s = \begin{cases} \Delta / c_{max} & c_{max} \neq 0 \\ 0 & \text{otherwise} \end{cases}
$$

In words: value is the brightest channel; saturation is how far the brightest
channel is above the dimmest, relative to brightness ($\Delta / c_{max}$); and
for black, where $c_{max} = 0$, saturation is defined as $0$. Hue is a
piecewise function of which channel is largest; it identifies the sector of
the color wheel. The inverse conversion reconstructs RGB from the
sector and the interpolation between its two neighboring primaries.

You do not need to memorize these formulas. You need to know that the conversion
is lossless (for $v > 0$), and that modifying HSV then converting back applies a
well-defined color transform.

## In Clay: the hue shift

Clay implements both directions in `clay_frag.glsl`, then wraps them in one
helper:

```glsl
void hue_sat(float hue, float sat, float value, inout vec3 col)
{
	vec3 hsv;

	rgb_to_hsv(col, hsv);

	hsv.x += hue;
	hsv.x -= floor(hsv.x);
	hsv.y *= sat;
	hsv.y = clamp(hsv.y, 0.0, 1.0);
	hsv.z *= value;
	hsv.z = clamp(hsv.z, 0.0, 1.0);

	hsv_to_rgb(hsv, col);
}
```

Line by line:

- `rgb_to_hsv(col, hsv)` converts the sampled matcap color.
- `hsv.x += hue; hsv.x -= floor(hsv.x);` rotates hue and wraps it into
  $[0, 1)$ without an `if`.
- `hsv.y *= sat` scales vividness, then clamps.
- `hsv.z *= value` scales brightness, then clamps.
- `hsv_to_rgb` converts back.

The CPU side prepares the parameters. From `ubo_mat_from_object`:

```c
r_ubo.matcap_hsv[0] = matcap_hue + 0.5f;
r_ubo.matcap_hsv[1] = matcap_sat * 2.0f;
r_ubo.matcap_hsv[2] = matcap_val * 2.0f;
```

Why the offsets? Blender's UI sliders are centered: hue $0$ means "no shift", so
$+0.5$ maps the UI range to a full rotation around the wheel. Saturation and
value default to $1$, and multiplying by $2$ lets the UI reach boosts up to
$2\times$ before the shader clamps. These are small conventions that make the
controls feel right.

## Average color for occlusion

Color also appears in Clay's ambient occlusion. When matcaps are loaded, Clay
averages a $4 \times 4$ grid of samples from each icon:

```c
e_data.matcap_colors[layer][0] /= 16.0f * 2.0f; /* the * 2 is to darken for shadows */
```

That average is the matcap's overall tint. In the shader, cavities multiply the
color toward it:

```glsl
col *= mix(vec3(1.0), matcaps_color[int(matcap_index)].rgb, cavity);
```

Where there is no occlusion, the color is unchanged; in a crease, it drifts
toward the darker average. It is a cheap approximation of light being blocked,
built entirely from color math.

## Exercise

1. Compute HSV for $(1, 0, 0)$, $(0.5, 0.5, 0.5)$, and $(0, 0, 1)$.
2. What does a hue shift do to pure gray? Why?
3. If `sat` is $0.5$ and the input saturation is $0.8$, what is the output?
   What if `sat` is $3$?
4. Why does the hue wrap use `floor` instead of an `if` statement? Does it
   matter for negative hue?

## Summary

RGB stores color as three light channels; HSV re-expresses it as hue,
saturation, and value, which matches human adjustments. Clay converts to HSV,
applies the user's hue/saturation/value controls, and converts back. It also
averages matcap colors to tint ambient occlusion. With color understood, we are
ready for the matcap itself.

## What's next

We have all the foundations: geometry, rasterization, normals, textures, and
color. Part II puts them together into Clay's signature shading technique: the
matcap.
