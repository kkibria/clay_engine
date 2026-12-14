---

title: Anti-Aliasing with FXAA

---

# {{ page.title }}

## In this chapter

> How do we smooth jagged edges after rendering?

Every image so far has been assembled from fragments, one sample per pixel. That sampling has a price: straight edges become staircases, and fine detail shimmers. This chapter explains aliasing and reads Clay's anti-aliasing pass, FXAA.

## Why edges become jagged

An image is a continuous field of color sampled at pixel centers. If an edge passes diagonally through a pixel, the pixel gets either the foreground or the background color, never a mixture. The result is a staircase whose step size is one pixel.

The same sampling problem appears with fine patterns: a checkerboard at a distance can alias into moiré. In signal terms, sampling introduces high frequencies that the pixel grid cannot represent, and they fold back as artifacts.

Three families of anti-aliasing (AA) fixes:

- **Supersampling (SSAA)**: render at higher resolution and average down. Correct but expensive.
- **Multisampling (MSAA)**: more samples per pixel, but only for geometry coverage, not for the whole shader. Good at edges, still costly and limited.
- **Post-process AA**: analyze the finished image and smooth detected edges. Cheapest, least correct.

FXAA belongs to the third family.

## The FXAA idea

Fast Approximate Anti-Aliasing works on the final color image, knowing nothing about geometry.

```mermaid
flowchart TD
    C[Color] --> L[Luma]
    L --> G[Contrast in a neighborhood]
    G --> D[Edge direction]
    D --> O[Offset along edge]
    O --> B[Blend neighbor colors]
    B --> R[Result]
```

The core heuristics:

1. **Luma.** Convert the pixel and its neighbors to brightness. Edges are mostly changes in brightness, and luma is a cheap proxy.
2. **Contrast test.** Compute the minimum and maximum luma in a small neighborhood. If the contrast is below a threshold, the area is flat or noisy, not an edge: skip it. This is what makes FXAA cheap on average.
3. **Edge orientation.** Compare horizontal and vertical luma changes to guess whether the edge runs horizontally or vertically.
4. **Blend.** Shift the sample along the edge and average the two colors. The blend amount depends on how far the pixel is from the edge center.

The details are a nest of thresholds and early exits, but the shape is always: detect, orient, blend.

## In Clay

`clay_fxaa.glsl` is tiny:

```glsl
in vec4 uvcoordsvar;
out vec4 fragColor;

uniform vec2 invscreenres;
uniform sampler2D colortex;

void main()
{
	fragColor = vec4(FxaaPixelShader(
		uvcoordsvar.st,
		colortex,
		invscreenres,
		1.0,
		0.166,
		0.0833
	).rgb, 1.0);
}
```

`FxaaPixelShader` comes from Blender's shared FXAA library, concatenated into the shader source at runtime:

```c
char *fxaa_str = BLI_string_joinN(
        datatoc_common_fxaa_lib_glsl,
        datatoc_clay_fxaa_glsl);
e_data.fxaa_sh = DRW_shader_create_fullscreen(fxaa_str, NULL);
```

The three numeric arguments are quality and threshold settings: a subpixel quality term, a relative edge threshold, and a minimum edge threshold. Lower thresholds smooth more edges but risk blurring detail; higher thresholds leave some edges jagged.

## The ping-pong

FXAA cannot read and write the same texture in one pass, and the default framebuffer is not a texture. Clay solves this with two passes and two targets:

```c
GPU_framebuffer_bind(fbl->antialias_fb);   /* writes color_copy */
DRW_draw_pass(psl->fxaa_ps);               /* reads dtxl->color */

GPU_framebuffer_bind(dfbl->color_only_fb);
DRW_draw_pass(psl->copy_ps);               /* reads color_copy */
```

The `antialias_fb` has `color_copy` as its only attachment. FXAA samples the viewport's color texture and writes the smoothed result there. The copy pass then blits it back into the default color buffer with a trivial shader:

```glsl
void main()
{
	fragColor = texture(colortex, uvcoordsvar.st);
}
```

It is a small dance, but it is the standard way to post-process into the same framebuffer you started from.

## What FXAA can and cannot do

FXAA is good at long, clear edges. It cannot recover information that sampling already destroyed: a one-pixel-wide wire will be blurred, not restored, and text may soften. It also has no depth or geometry information, so it can blend across unrelated objects.

For a modeling viewport, the trade is excellent: nearly free anti-aliasing that makes the image calmer while you work. For a final render, MSAA or temporal AA would be preferable.

## Exercise

1. Why does the contrast test make FXAA cheap on most pixels?
2. Why can FXAA not fix the aliasing of a subpixel-thin object?
3. Why is a copy pass needed after FXAA? Could FXAA write directly to the default framebuffer?
4. What does `invscreenres` provide, and how is it used in neighbor lookups?
5. Compare FXAA and MSAA for an edge between a red object and a blue one. Which produces the more accurate intermediate color, and why?

## Summary

Aliasing comes from sampling a continuous image on a pixel grid. FXAA is a post-process that detects luma edges, estimates their orientation, and blends across them. Clay runs it into an offscreen color copy and then resolves back. It is cheap, approximate, and well suited to a viewport.

## What's next

Part IV is complete. In Part V we assemble everything: one frame in Clay, end to end, followed by the performance lessons and a closing look at what "easy rendering" really means.
