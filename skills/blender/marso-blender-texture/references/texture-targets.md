# Texture targets

A texture target is the group of parts that one Retexture run paints. Use this before UVs and before any cloud job, for any asset of more than a few parts.

Contents: [Why split](#why-split) · [When to split](#when-to-split) · [Write the list](#write-the-list) · [Repeats](#repeats) · [UVs for each target](#uvs-for-each-target) · [Send the targets](#send-the-targets) · [Put the asset back together](#put-the-asset-back-together) · [Example: a covered wagon](#example-a-covered-wagon)

## Why split

Everything sent in one run shares three things:

- **One frame.** Each view frames the whole target. A wheel sent with three others and a wagon body fills a small corner of every view.
- **One texture.** Every part's charts share one image, so each part gets a fraction of its pixels.
- **One set of views.** A part in front hides the part behind it, and its finish can print onto that surface.

Repeated parts sent together also come back different from each other: four wheels in one run are four different paintings of a wheel.

## When to split

A compact asset stays **one target**: every part is fixed, seen from outside, and reads clearly when the whole asset fills the frame. A chair, a crate, a lamp and a stool are each one target. Their legs, rails, planks and spindles are members of one frame, not targets.

Give a part, or a group of parts, its own target when any of these holds:

| The part | Examples | What to do |
| --- | --- | --- |
| **Repeats** as a piece with its own detail | wheels, drawers, doors, shutters, wagon bows, chair cushions of one size | One target for each distinct size or shape; the others are linked copies ([Repeats](#repeats)) |
| **Is a loose prop** that could be lifted off | a keg, lantern, bedroll, toolbox, coil of rope | One target each. Very small ones of one kind can share a target |
| **Moves or animates** | wheels, a lid, a door, a tailgate, a wagon tongue, a crank | Its own target, so the faces it hides when closed are painted |
| **Hides other surfaces, or is hidden** | a canvas cover over an interior, cargo in a box, running gear under a body | Put the cover and what it covers in different targets |
| **Frames badly with the rest** | a long pole on a compact body; parts with gaps wider than the parts | Its own target, so each fills its frame |

These are not reasons to split:

- **Different materials.** One target can hold wood, iron and leather; the prompt says which surface takes which.
- **Small fixed fittings** such as bolts, straps, hinges and nails. They stay with the part they are fixed to.
- **Part count alone.** Fifty planks nailed into one box are one target.

After the split, the parts left over form the asset's main target. If the main target still holds two large groups that hide each other, such as a body and the gear under it, split those too.

More targets cost more runs and give the asset more materials. A target for every plank is as wrong as one target for a wagon: split where the table says, and no further.

## Write the list

1. List every target: its name, its parts, its linked copies and the reason from the table.
2. Record the target on its parts. With `marso-blender-uv` installed, `uv_atlas.set_target(parts, "front wheel")` writes the `marso_texture_target` property; without it, set `obj["marso_texture_target"]` yourself. Parts with no name form the target `main`.
3. Show the list to the user before UVs, unless an earlier stage already showed this same list. With nobody to answer, continue with the list and report it as not reviewed.

When the user names the split ("texture each wheel separately", "one run for the whole thing"), their split wins: record it and say what quality it costs, if any.

## Repeats

- **Default: one master, linked copies,** for a piece that is its own target. Repeated members of a compact frame, such as chair legs, keep their own meshes and stay in their target. Texture one part for each distinct size or shape. Every other occurrence is a linked copy: another object using the same mesh. The material sits on the mesh, so every copy shows it. A wagon with two small front wheels and two large rear wheels has two wheel targets, not four.
- **Different wear on request.** When the user wants each occurrence to look different, give each its own mesh and its own target, and use the same prompt with one sentence changed.
- **Build them linked.** Make the copy with Duplicate Linked (`object.copy()` without copying its data). To turn separate identical meshes into copies, point each object's `data` at the master's mesh after checking they match in vertex count and size.
- **Mirrored occurrences** (a negative scale) take their own mesh: a linked copy would show lettering and relief reversed. Parts that are the same shape turned round, such as wheels on opposite sides, are plain copies.
- **Hide the repeat.** Turn or place the copies so the same mark does not sit in the same spot on each: give each wheel a different rotation about its axle.
- A copy's object-linked material slot does not follow the mesh. Keep material slots on the mesh data.

## UVs for each target

Each target has its own atlas: its parts fill one 0-1 tile on `MarsoUV`, and the next target starts a new tile.

- With `marso-blender-uv` installed, it unwraps and packs each target and measures them in one report. Hand it the asset with the targets recorded.
- Without it, the only route is the add-on's automatic one, which lays one atlas over the whole asset. The split is then not possible: texture the asset as one target, say in the handoff that its quality is limited by that, and name `marso-blender-uv` as the skill that makes the split.
- Give the largest or most looked-at target 4096 when the brief needs it; the others take 2048 unless the brief names a size.
- Linked copies are not unwrapped or packed. They read the master's layout.

## Send the targets

1. **One working copy for each target.** Build it from that target's parts only, leaving out linked copies: `prepare_asset.working_copy(parts, name="Wagon_FrontWheel_Texture_v1", frame=root.matrix_world, addon_module=addon)`. With `marso-blender-uv`, `uv_atlas.targets(root)[name]["parts"]` is that list. Nothing else is uploaded, so nothing else blocks the views or shares the frame.
2. **Leave the asset assembled.** A target is sent alone because only its parts are in the working copy. Do not move parts apart in the scene.
3. **Write each prompt for what Marso sees.** It sees the target alone, so name it: "An old wagon wheel of weathered oak with a rusted iron tyre." Then:
   - open every prompt with the same one or two sentences for the materials the targets share, word for word, so the oak on the wheel matches the oak on the box;
   - add one sentence for what only this target has;
   - end with "Lots of detail, photorealistic."
4. **Send every target in one batch,** each as its own `retexture` item with `object_name` (the target's working copy), its `prompt`, `mode: "blank"`, `workflow: "multiview"`, `enhance: ""`, `reference_path: ""`, `auto_uv: false` and `review: []`. Each runs straight from Retexture into PBR. The targets of one asset are not kit parts: do not hold their paint to compare it.
5. **Keep one row for each target** in the run record: target, working copy, prompt, batch item, PBR asset.

## Put the asset back together

1. Each returned material lands on its working copy. Assign it to that target's parts; linked copies show it through the shared mesh. Name it for the asset and the target.
2. Inspect the whole asset, assembled, in one lit preview. Check that shared materials match across targets: the same wood tone, the same iron.
3. If one target drifts, change its own sentence, keep the shared sentences, and send that target again alone. The others stay as they are.
4. In the handoff, list the targets, which are masters with copies, and the number of materials on the asset. Say that a game engine draws one material for each target.

## Example: a covered wagon

A covered wagon about four metres long: a plank box with a seat, a canvas cover on five bows, four wheels in two sizes, running gear and a tongue under the box, and a keg, chuck box, lantern, bedroll and lariat.

| Target | Parts | Reason |
| --- | --- | --- |
| `front wheel` | one front wheel; the other is a linked copy | repeats, moves |
| `rear wheel` | one rear wheel; the other is a linked copy | repeats, moves |
| `canvas` | the cover | hides the interior |
| `bow` | one bow; four linked copies | repeats, hidden by the canvas |
| `running gear` | axles, bolsters, hounds, reach | hidden under the box |
| `tongue` | tongue and doubletree | moves, frames badly |
| `keg`, `chuck box`, `lantern`, `bedroll`, `lariat` | one each | loose props |
| `main` | box, seat, brake lever and their iron fittings | what is left |

Twelve runs in one batch, each with the shared sentences "Weathered grey oak, dry and cracked, with rusted black iron fittings. Trail dust in every corner." Sent as three targets instead, the four wheels shared one frame and one texture, and the box, bows, gear and props shared another.
