# What was looked up (24 December 2026), and what was taken from it

**Colour.** Blender's own developers describe AgX as heavily desaturating bright colour and added Khronos PBR Neutral for product colour: projects.blender.org/blender/blender/pulls/118936. Side-by-side tests agree: cgmeerkat.gumroad.com/p/who-needs-a-tonemapper · caprine.company/abstract-orb1 · fxrender.com/blog/blender-color-management-agx · geturna.com/en/guides/product-rendering-blender. Taken: Khronos as the fixed view, confirmed here by rendering the same frame both ways.

**Jelly.** creativebloq.com/3d/how-to-make-a-realistic-jelly-material-in-blender · themorphicstudio.com (gummy guide). Taken: transmission .8 to 1 with a full coat, roughness about .025 to .04, IOR about 1.33 to 1.4.

**Lighting glass.** marszalstudio.pl/en/photographing-glassware · prophotostudio.net · cgiacademyhub.com/blog/iluminacion-producto-blender. Taken: light from behind, strips at the sides, no hard light from the front, gradient backdrop.

**Morph.** blenderartists.org threads 1531962 and 1569852 (SDF nodes, volume grids), academany.fabcloud.io (Blender 5 SDF nodes). Taken: distance fields instead of matching points; written here in numpy because the openvdb package cannot be installed with pip.

**Trends.** aicssanimations.com/guides/motion-design-trends-2026 · blog.mean.ceo (November 2026) · accio.com (liquid 3D). Taken: soft organic matter that turns into the product, tactile sound, one continuous camera, Arabic kinetic type.

**Movement.** rebusfarm.net and learn.toonboom.com (squash keeps the volume) · github.com/matinsizen/ai-3d-animator-skill (overshoot 5 to 8 %, wind-up 4 to 6 frames).

**Render speed.** superrendersfarm.com · blendergrid.com. Taken: persistent data, adaptive sampling, few samples with a denoiser that also sees colour and normals.

**60 frames.** RIFE 4.25 lite, MIT licence: huggingface.co/t9749/rife-4.25-lite-onnx.

**Instagram.** help.instagram.com/1038071743007909: at least 30 frames per second and 720 pixels. Upload tools accept 23 to 60 (ayrshare.com docs). Some sources say the app plays Reels at 30 even when 60 was uploaded (videoconvert.minitool.com), so tell the user: the file is 60, the app may show 30; it is still smoother because every shown frame is sharp and evenly spaced, and other platforms keep 60. Look this up again when more than a few months have passed.
