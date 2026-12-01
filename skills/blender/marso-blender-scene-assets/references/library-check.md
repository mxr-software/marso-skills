# Check the library first

Search when reuse fits the brief and no exact source has already been chosen. Explicit new generation and identified local meshes skip this search. A candidate is reused only when selected by the user or within delegated reuse authority; then check mint state and import instead of generating a new image/mesh. The add-on's `find_in_library` command searches Marso's own index by meaning (text) and by appearance (an image), and returns each library asset once, with a thumbnail.

## The search

For each asset `manifest.py pending runs/<job>/assets.json --stage library` lists, send its `library_searches` row as is:

```
find_in_library {query: <label>, image_path: <absolute path to search.png>, limit: 5}
```

- **Search with both.** Agreement helps reject lookalikes, but a strong text-only candidate can still be `possible` when it is absent from the image result set. A missing `image_score` on a candidate does not prove image search was skipped. Check the recorded request, response's `image` field and any error before diagnosing a search failure.
- **Keep only 3D assets with PBR.** A candidate needs both a `mesh_asset_id` and a `pbr_asset_id`. Leave out material swatches (no mesh) and raw meshes (no PBR) before reading verdicts.
- **Use `search.png`, never `crop.png`.** The search finds whatever fills the picture. A padded crop of glasses lying on their case finds the glasses; the red outline on `crop.png` adds noise. `search.png` is the subject's own box with no marking.
- **The label is the query.** Do not add the description: long queries score lower, not higher. A better word for the object, where the label is vague, is fine.
- The path is read by Blender, so pass it absolute.
- The command reads only and answers at once (no job). Several can run one after another; there is no cap to keep.
- At checkpoint 1, `show_in_library: true` also shows the results in Marso's Library panel, so the user can browse the candidates there.

Record each answer: `manifest.py record runs/<job>/assets.json --stage library <asset_id> --json '<result>'`. On an error, record it with `--error`; a failed search never blocks the asset, it is made instead if the user says so.

## Reading the results

Each result has `name`, `verdict`, `image_score`, `text_score`, `pbr_asset_id`, `project_ids` and `thumbnail_path` (a downloaded file; the link in `thumbnail_url` lasts five minutes). The verdict, with the thresholds returned alongside it:

| Verdict | Searched with both | Image only | Text only |
| --- | --- | --- | --- |
| `match` | image at or above `match_image`, text at or above `text_agrees` | never | never |
| `possible` | image at or above `possible_image`, text agreeing; or text at or above `text_only` where the image never returned it | image at or above `image_only` | text at or above `text_only` |
| `weak` | anything else | anything else | anything else |

Results come back by verdict, and within a verdict those the text agrees with come first. The thresholds were set on one library and are defaults to review, not calibrated constants. They are behind what the user sees, never a decision on the user's behalf.

Interpret candidates in context:

- Objects that hold other objects can have misleading search images. Check text results for tables, trays, shelves and bowls, whose crops may be dominated by their contents.
- Image similarity can rank neighbours and lookalikes highly. Scores guide review; they are not identity guarantees.
- Check whether a result is the intended part or its whole assembly.
- Library names may be inaccurate. Inspect thumbnails before presenting them. Show a weak candidate only when its appearance is plausibly relevant; do not turn unrelated search results into a compulsory review gallery.
- Compare silhouette, proportions, required parts, size and intended view. Distinguish suitable unchanged, suitable geometry needing Retexture/PBR, and unsuitable geometry; a new finish does not fix a different shape. Verify completed mint state for plausible 3D PBR candidates before offering them as ready scene sources. A PBR id, search kind or high score does not prove a usable minted USD; material-only swatches and raw meshes do not qualify.

## The decision is the user's

At the plan checkpoint, group plausible candidates into a compact comparison: `search.png`, candidate thumbnail, name and relevant differences. Keep verdicts and scores available as evidence. Summarise the remaining assets as having no useful candidate, retaining their full search results in the run record. Then record what the user chose:

```
manifest.py choose runs/<job>/assets.json --reuse a079=<pbr_asset_id> a088=<pbr_asset_id> --make a015 a018
```

- `--reuse` takes a `pbr_asset_id` from that asset's own candidates; anything else is refused.
- Reuse a selected asset or act within explicit delegated reuse authority; otherwise ask, however high the score. A library asset may be a different size, style or material than the photograph shows.
- A reused asset skips the reference image and the mesh. It still goes through `mint_status`: only `minted` qualifies for scene import. Pending, failed or unknown states remain unresolved; choose another eligible candidate or follow the agreed creation route. Import through `import_scene_asset` with `require_minted: true`, keeping its import-time check even after a successful shortlist check. Never bypass this with a generic import or label an unminted result scene-ready.
- Changing one's mind later is `choose --make <asset_id>`, which sends the asset back to the start of the chain.
- Nothing in the library is changed: reuse imports the asset, it does not move or copy it into the run's project.

## When to skip it

`manifest.py init --skip-library` skips search for the whole run: generation rows become eligible for reference creation while model/instance/kit rows go to specialist handoffs. Use it when all rows have explicit new/local creation choices or the installed add-on lacks `find_in_library` (disclose that limitation). For a mixed plan, preserve viewer search choices or mark only the explicit new/local rows with `manifest.py choose --make <ids> --note "explicit new/local source choice"` before searching the remaining pending rows. Do not change unresolved submitted jobs or convert local sources into generation.
