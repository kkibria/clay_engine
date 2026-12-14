---

title: Glossary

---

# {{ page.title }}

Terms are defined where they first appear in the book; this appendix is a quick
reference. Entries are alphabetical.

**AA (anti-aliasing)**
: Techniques that reduce stair-step edges and other sampling artifacts.

**AO (ambient occlusion)**
: How much of the hemisphere above a point is blocked by nearby geometry; a
  measure of enclosure, used to darken creases and corners.

**Attenuation**
: In SSAO, the distance-based falloff applied to an occluder's contribution.

**Backface**
: The side of a triangle facing away from the viewer, by winding convention.
  Backfaces may be culled or shaded with a flipped normal.

**Barycentric coordinates**
: Weights that express a point inside a triangle as a combination of its
  vertices; used to interpolate attributes across the triangle.

**Batch**
: A GPU geometry resource: vertex buffers, an index buffer, and an attribute
  layout.

**Bias**
: A small offset that avoids self-occlusion artifacts when comparing depths.

**Blending**
: Combining a fragment's color with the color already in the buffer, usually by
  alpha.

**Blue noise**
: Noise with energy concentrated at high frequencies; fine-grained and easy for
  the eye to average away.

**Cavity**
: In SSAO, a concave region where neighbors surround the point above its
  tangent plane; darkens the image.

**Clip space**
: The coordinate space after the vertex shader, before the perspective divide.
  `gl_Position` lives here.

**Deferred rendering**
: A strategy that first stores surface attributes in a G-buffer, then shades
  full-screen once per pixel.

**Depth buffer (z-buffer)**
: A per-pixel array of depth values used to decide which surface is visible.

**Dithering**
: Adding small patterned noise before quantization so error reads as noise
  rather than banding.

**Draw call**
: One instruction to draw a batch with the current shader and uniforms.

**Early-z**
: A GPU optimization that runs the depth test before the fragment shader when
  possible, skipping hidden fragments.

**Edge**
: In SSAO, a convex region where neighbors fall below the tangent plane;
  brightens the image.

**Flat shading**
: One normal per triangle (from the provoking vertex) instead of interpolated
  per-vertex normals.

**Fragment**
: A candidate pixel produced by rasterization, carrying interpolated vertex
  attributes. It becomes a pixel if it survives the depth test.

**Framebuffer**
: A set of attachments (color, depth, …) that a draw writes into.

**Frustum**
: The pyramid-shaped volume visible to a camera, defined by field of view and
  near/far planes.

**FXAA**
: Fast approximate anti-aliasing; a post-process that detects edges in the
  final image and blends across them.

**G-buffer**
: The set of textures a deferred prepass writes: here, encoded normals,
  material ids, and depth.

**GTAO**
: Ground-truth ambient occlusion; a horizon-based screen-space AO algorithm.

**Hair strand**
: A thin ribbon of geometry from a particle system, shaded as a tiny cylinder.

**Homogeneous coordinates**
: Representing a 3D point as $(x,y,z,1)$ and a direction as $(x,y,z,0)$, which
  lets matrices express translation and perspective.

**Horizon**
: Along a direction across a surface, the highest elevation angle of nearby
  geometry. Everything below it is occluded.

**HSV**
: Hue, saturation, value; a color model that matches intuitive adjustments.

**Jitter**
: Randomly perturbing sample positions per pixel, trading banding for noise.

**Luma**
: Perceived brightness, a weighted combination of RGB; used for edge
  detection.

**Matcap**
: A pre-rendered lit sphere used as a normal-indexed lookup table for shading
  ("material capture").

**Material id**
: An integer identifying which material parameter block a draw uses; also
  stored per pixel in the deferred prepass.

**MVP**
: Model-view-projection; the matrix product taking object space to clip space.

**NDC (normalized device coordinates)**
: Clip space after the perspective divide; a standard cube.

**Normal**
: A unit vector perpendicular to a surface.

**Normal matrix**
: The inverse transpose of the model matrix's upper $3 \times 3$, used to
  transform normals correctly.

**Orthographic projection**
: A projection without perspective foreshortening.

**Overdraw**
: Shading the same pixel more than once.

**Pass**
: A group of shading groups drawn with fixed GPU state (depth test, culling,
  blending).

**Perspective divide**
: Dividing clip-space coordinates by $w$ to obtain NDC.

**Perspective projection**
: A projection that makes distant objects appear smaller.

**Ping-pong**
: Alternating between two buffers when a pass must read one and write the
  other.

**Pixel**
: A picture element in the final image.

**Post-processing**
: Effects applied to the finished image: ambient occlusion, anti-aliasing,
  color transforms.

**Prepass**
: The geometry pass of deferred rendering; it fills the G-buffer.

**Primitive**
: The basic shape assembled from vertices, such as a triangle or a line.

**Provoking vertex**
: The vertex whose attributes feed a `flat` output.

**Rasterization**
: Converting projected triangles into fragments covering pixels.

**Ray tracing**
: Rendering by following rays from the camera into the scene.

**RGB**
: Red, green, blue; additive color channels.

**Shading group**
: A shader plus its uniforms and a list of draw calls.

**Screen space**
: Working in the 2D image (UV coordinates) rather than in 3D.

**Solid angle**
: The area a shape covers on the unit sphere; the natural measure for
  directions.

**SSAO**
: Screen-space ambient occlusion; estimating AO from depth and normal
  textures.

**SSAA / MSAA**
: Supersampling / multisampling anti-aliasing.

**std140**
: The UBO layout rules that, among other things, align `vec4` members to
  16 bytes.

**Texel**
: A texture element.

**Texture array**
: Several same-sized textures behind one sampler, selected by a layer
  coordinate.

**UBO (uniform buffer object)**
: A block of shader parameters uploaded together.

**UV**
: Texture coordinates; 2D coordinates into an image.

**Vertex**
: A bundle of per-corner attributes: position, normal, texture coordinate, and
  so on.

**View space**
: Camera space: the camera at the origin, looking down its own axis.

**Viewport**
: The rectangular on-screen region a renderer draws into.

**Winding order**
: The order of a triangle's vertices on screen; it determines which side is the
  front face.

**World space**
: A shared scene space where all objects are placed.

**Z-fighting**
: Flickering where two surfaces have nearly equal depth.
