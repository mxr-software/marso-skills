# Find an asset in the library

Use this before generating an object the user's Marso library might already hold, and whenever the user asks to find, reuse or import something they have made before. Reusing the intended source keeps a set consistent and avoids unnecessary generation. Skip it when the user asks for a new asset, a different version, or a hand-modelled one.

If the user has supplied an exact asset id or already selected a candidate, resolve it directly and continue with the authorized import. Do not ask them to select it again.

## Search

Inspect the tools actually available, as for generation.

- **Blender add-on route.** Builds with a `find_in_library` bridge command search the whole library by meaning and appearance: `query` (a few words), `image_path` (a picture of the object), or both. Each result is one asset with its name, `verdict` (`match`, `possible` or `weak`), image and text scores, `pbr_asset_id` and a downloaded `thumbnail_path`. `show_in_library: true` also shows the results in the Library panel's Find mode, where `import_assets` imports them. `search_library` is a different command: it matches names, tags and materials in the projects already cached on this machine, and finds nothing it has not cached.
- **Without the add-on's search.** Say that the library cannot be searched from here, and browse the user's projects only if they ask. Do not invent a search call.

### What to look for

Look for 3D assets with PBR unless the user names another kind:

- **Keep a result only when it has both a `mesh_asset_id` and a `pbr_asset_id`.** `find_in_library` also returns material swatches made from an image (a `pbr_asset_id` with no mesh) and raw meshes (no `pbr_asset_id`). Leave those out of the candidates and the report.
- **The `kinds` parameter does not do this.** It keeps any asset with one row of a listed kind, so `PBR_MATERIAL` still returns swatches. Filter the results instead.
- **When the user asks for another kind by name** (a material, a raw mesh), search for that kind: pass it in `kinds` and keep the results that fit it.
- **On another search tool that takes a media or asset type,** set it to 3D assets. Search images, video or all media only when the user asks for them.

### What to search with

Search with both a description and an image:

- **Make the image when none was given.** Crop the object from the user's photograph or reference image. Search by description alone only when no picture of the object exists, and say so in the report.
- **The image is the object alone.** Crop it tight to the object's own bounds, with no drawn outline. A search finds whatever fills the picture: a crop of glasses on their case finds the glasses.
- **The description is the object's name**, a few words. Long descriptions score lower, not higher.
- **With both, a result counts only where the two agree.** An image alone rates lookalikes and neighbours highly and is never a match by itself; a description alone cannot tell this kettle from any kettle.

## Read the results

- A `match` is a strong candidate, not a decision. Below the first result there is often noise: other kettles as `possible`, or the whole of an object when its part was searched for. Show every `match` and `possible`.
- **An object that others sit on or in** (a table, a tray, a bowl of fruit) is found by its description: what it holds fills its picture. Expect `possible` or `weak`, and read the description's results.
- **A library asset can carry the wrong name.** Minting names an asset from what it looks like, and can be wrong. The image can still find it when the picture shows the object alone; otherwise it comes back `weak` at best. When nothing better came back, show the best `weak` thumbnail; the user may recognise it.
- The verdict thresholds were set on one library: defaults to review, not calibrated constants.

## Decide with the user

Show plausible candidates with thumbnails, names, verdicts and material differences. Ask for a choice unless the user already chose or delegated it; distinguish an agent decision from user approval. Never reuse on a score alone: a library asset can differ in size, style or material from what the user wants. When the user chooses one, import it through the route's import command by the id it takes (`pbr_asset_id` in Blender), and inspect its scale as for any imported asset. When the user declines, or nothing came back, continue with generation or modelling and say the library was checked.

For scenes, shortlist only actual 3D PBR candidates, verify completed mint state through the available status operation, and import the USD with the minted requirement enabled. Search results or a `PBR_MATERIAL` kind do not establish a usable minted 3D asset; exclude material-only swatches and assets without geometry. Unknown/pending/failed mint status stays unresolved, not approved for scene import. Check mint state again at import rather than relying on a stale search result. Compare shape and construction first: a close geometry match with the wrong finish can use a separate Retexture → PBR style, but different proportions or missing functional parts need a better source or a recorded modelling/generation route. Report a failed search as unavailable, not as proof of no matches.

Report what was searched (the description, the picture), what came back, and what the user chose.
