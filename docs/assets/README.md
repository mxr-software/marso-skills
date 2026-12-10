# README artwork

`marso-skills-car.jpg` is the GitHub header: the original Marso symbol and a Blender render of the agent-modelled vintage racing car.

The typeface is Geist Sans, with Geist Mono for labels. The background is black; model and PBR accents use Marso blue and violet. The image is 1280 × 616, with the type rendered into it so it looks the same in every GitHub client.

The car uses the editable model and packed Marso PBR textures from the supplied demonstration. Its components were staged into an exploded-to-assembled composition, with original polygon-edge overlays transitioning to the PBR materials. The source image was rendered in Blender 5.2 Cycles at 3840 × 2160, with a 100 mm camera, an OptiX GPU, a 768-sample cap, adaptive sampling, denoising and subtle compositor sharpening. This is a new presentation of an existing asset, not a new modelling or cloud-generation test. The banner crops excess floor from the 16:9 render without stretching it. Preserve the model and Marso symbol’s proportions.

## Demonstrations

`explain/agent-modelled-props.jpg` shows six agent-modelled Blender props in columns: leather suitcase, guitar case, purple handheld console, vintage camera, dagger and porcelain bowl. The top row uses neutral clay and actual mesh edges; the bottom row shows the corresponding Marso Retexture and PBR results rendered in Blender Cycles. Matching camera views preserve each model's proportions. The strip uses selected presentation views, not reference photographs or generated concept images. The camera's transparent optics remain local Blender materials. Generated artwork and small lettering are illustrative rather than exact reproductions. The dagger uses a subsequent PBR-only pass after a normal-map defect was found in its first result; its final maps are unmodified.

The `demos/` clips are short, silent excerpts of Marso demonstrations. They show the product and example results; they are not recordings of a fresh installation of this skill release. Posters link directly to the corresponding MP4 rather than loading every movie with the README. GitHub serves these repository videos as raw files; a browser may download them for playback. Aspect ratios are preserved.

| Files | What they show |
| --- | --- |
| `agent-car-to-pbr.mp4` | The supplied agent-built vintage racing car demonstration, from Blender construction through its Marso finish. |
| `generated-grinder-cycles.jpg` | A fresh Marso image → Hunyuan 3D 3.1 Pro → Marso PBR result, rendered in Blender 5.2 Cycles at 2400 × 2400 with an OptiX GPU, adaptive sampling, a 512-sample cap and denoising. The lighting, AgX contrast, display gamma and material roughness gamma were adjusted for presentation; the downloaded maps remain unchanged. |
| `modular-ducts.mp4` | The revised-lighting v2 duct-kit film, showing finished parts and assembled layouts. |
| `appearance-states.mp4` | A chair's appearance changing from clean to scorched. This is not a combustion or geometry-damage demonstration. |
| `sim-ready.mp4` | Marso assets in an Isaac Sim demonstration. Numeric metadata overlays in this film are illustrative. |
| `blender-retexture-panel.jpg` | An actual Blender 5.2 / Marso 1.6 panel capture, used to locate the sidebar, not to document every current setting. |

When replacing UI images, capture the supported version, omit credentials, account balances and private paths, and update the caption. Keep demonstration lineage separate from evidence that the current client, add-on and skills have passed an end-to-end test.

## Explanatory graphics

The `explain/` graphics are rendered diagrams, with the type rendered in for consistent typography in GitHub. They combine real source media with captions and workflow arrows. Their images retain the source aspect ratio. They use Geist Sans and Geist Mono. These are explanations, not product-UI screenshots or execution benchmarks.

| Graphic | Evidence and meaning |
| --- | --- |
| `modelled-car-pbr` | Clay and finished PBR frames from the supplied agent-built vintage-car demonstration. Views differ to show the construction and material detail. This is a presentation of an existing asset, not a new modelling or cloud run. |
| `generation-coffee-grinder` | The freshly generated coffee-grinder reference, its actual generated mesh with Marso PBR rendered in Cycles, and four material display passes. This example completed the image, 3D and PBR stages; it is not a blind-agent or fresh-installation benchmark. |
| `grinder-pbr-passes` | The same coffee grinder beside its original base-colour, roughness, metallic and IOR maps displayed on the 3D model. The final beauty image includes presentation adjustments described above. No UV sheets or texture atlases are shown. |
| `usd-data` | A conceptual table pairing USD package contents with their uses. No asset-specific numeric values or automatic application behaviours are claimed. See the USD guide for fields and use cases. |
| `library-monitor-search` | A text query, nine supplied Marso reference images, two highlighted monitor candidates and one selected monitor. Collection membership, result ranking and the import step are illustrative; this is not a live query or UI capture. |
| `banana-looks` | Four fruit appearances from the supplied banana demonstration; the corresponding silent clip is `demos/banana-looks.mp4`. |
| `chair-states` | Clean, worn and scorched frames from the supplied chair transition, with a conceptual state control. Camera angles vary across the original video. |
| `modular-kit-v2` | Six individually cropped PBR masters and an assembled network from the revised-lighting v2 renders. The connected film uses that same version. |
| `office-support-hierarchy` | An office reference photo and object crops from an actual scene-decomposition test. The diagram follows its recorded table, vase, flowers and tabletop-prop support relationships. It depicts the support graph, not Blender mesh parenting or a newly generated scene. |

Earlier leather-chair thumbnails were rendered from supplied Marso meshes and their corresponding colour, roughness and metallic maps. The current library diagram uses supplied reference imagery instead. The layout is explanatory, not a screenshot of the product or a claim about search ranking.

## Keep this folder small

The plugin installs as the whole repository, so everyone who installs the skills downloads this folder, and no skill uses it.

- Keep only files a page shows. Editable sources (SVGs, project files, unused takes) stay out of the repository.
- Images: at most 1280 px wide (1920 for the wide props strip), JPEG at quality 84 for anything with a photograph or render in it; PNG only for flat graphics. No metadata.
- Videos: silent H.264 at 960 px wide or less and 24 frames a second, under 1 MiB.
- `tests/scene/test_docs_media.py` fails on a file no page links, a file over 1 MiB, or a folder over 6 MiB.
