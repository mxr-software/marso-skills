"""Check one Blender mesh object for faults Unreal shows, and export it as an FBX that Unreal reads as Blender shows it.

Run inside Blender: add this folder to sys.path, then `import export_asset`.

    preflight(name, max_texture=4096)            -> {"errors", "warnings", "info", "sampled_uv", ...}   reads only
    export(name, filepath, overwrite=False)      -> {"filepath", "manifest", "slots", "uv0", "triangles", "dimensions_m", ...}

`export` works on a temporary copy and removes it: the live object, its UV layer order, its selection lock and the
scene's selection stay as they were. The copy has its modifiers and its object scale applied, the UV layer the image
maps read moved to the front (Unreal reads the first layer, not the active one), each slot's effective material on
the mesh (object-linked slots included), and sits at the origin unrotated, so the asset's pivot is the object's origin
and its axes are the object's own: the object's place and turn in the scene are not exported.
FBX settings: unit scale applied with FBX_SCALE_NONE (FBX_SCALE_UNITS arrives 100 times too small), -Z forward, Y up,
face smoothing, no leaf bones, no animation, no custom properties, textures not copied.

Beside the FBX it writes `<stem>.json` and a `<stem>_textures/` folder for `import_unreal.py`: per material slot the
Principled BSDF's maps and values. Colour and normal maps are copied as they are; every single-channel input
(roughness, metallic, specular, opacity) is written as its own greyscale linear PNG from the channel the shader reads,
so an alpha kept in a colour map's alpha channel becomes a map of its own. Marso's ior map, wired to Specular IOR
Level, goes over unchanged as Unreal's Specular (both are F0 / 0.08).

`export` writes over files only from an earlier export of its own (an FBX with this script's manifest beside it).
Any other file at that path stops it unless `overwrite=True`.
"""

import json
import math
import os
import re
import shutil

import bpy
from mathutils import Matrix

SAFE = re.compile(r"^[A-Za-z0-9_]+$")
# Nodes that may sit between an image map and the shader without changing what Unreal sees.
PASS_NODES = {"TEX_IMAGE", "NORMAL_MAP", "SEPARATE_COLOR", "SEPRGB", "SEPARATE_RGB", "REROUTE", "MAPPING",
              "TEX_COORD", "UVMAP", "DISPLACEMENT"}
MAX_TEXTURE = 4096      # default size above which preflight warns; pass max_texture to change it
SCHEMA = "marso-blender-to-unreal@1"


def _object(name):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise ValueError(f"no object named {name!r}")
    if obj.type != "MESH":
        raise ValueError(f"{name!r} is a {obj.type}, not a mesh")
    return obj


def _shader_outputs(mat):
    """The nodes that feed the material output's Surface and Displacement."""
    if not mat or not mat.use_nodes or not mat.node_tree:
        return []
    outs = [n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output]
    roots = []
    for out in outs:
        for sock in out.inputs:
            for link in sock.links:
                roots.append(link.from_node)
    return roots


def _object_scale(obj):
    """World scale per axis with the sign of the object's own scale. Blender's to_scale() may move a mirror into a
    180 degree turn (-2, 1, 1 reads -2, -1, -1), which would export the mesh upside down."""
    world = obj.matrix_world.to_scale()
    return [abs(w) * (-1.0 if s < 0 else 1.0) for w, s in zip(world, obj.scale)]


def _marso_ior_decode(node):
    """The multiply-add by 0.79 and 1 that a Marso asset's USD import puts on its ior map: Marso's own, it travels."""
    if node.type not in {"VECT_MATH", "MATH"} or node.operation != "MULTIPLY_ADD":
        return False
    vals = []
    for sock in list(node.inputs)[1:3]:
        if sock.is_linked:
            return False
        v = sock.default_value
        vals.append(v[0] if hasattr(v, "__len__") else v)
    return len(vals) == 2 and abs(vals[0] - 0.79) < 1e-3 and abs(vals[1] - 1.0) < 1e-3


def _upstream(node, seen=None):
    seen = set() if seen is None else seen
    if node.name in seen:
        return seen
    seen.add(node.name)
    for sock in node.inputs:
        for link in sock.links:
            _upstream(link.from_node, seen)
    return seen


def _uv_source(img_node, mesh):
    """Name of the UV layer an Image Texture node reads, or ('projection', kind) when it reads none."""
    if img_node.projection == "BOX":
        return ("projection", "box")
    vec = img_node.inputs.get("Vector")
    node, sock = img_node, None
    while vec is not None and vec.is_linked:
        link = vec.links[0]
        node, sock = link.from_node, link.from_socket
        if node.type in {"MAPPING", "REROUTE"}:
            vec = node.inputs.get("Vector") if node.type == "MAPPING" else node.inputs[0]
            continue
        break
    if node is img_node or node.type in {"MAPPING", "REROUTE"}:
        layer = mesh.uv_layers.active_render or mesh.uv_layers.active
        return layer.name if layer else None
    if node.type == "UVMAP":
        return node.uv_map or (mesh.uv_layers.active_render.name if mesh.uv_layers.active_render else None)
    if node.type == "TEX_COORD":
        if sock is not None and sock.name == "UV":
            layer = mesh.uv_layers.active_render or mesh.uv_layers.active
            return layer.name if layer else None
        return ("projection", sock.name.lower() if sock is not None else "coordinates")
    return ("projection", node.type.lower())


def _closed_volume(mesh, matrix):
    """Signed volume of a closed mesh after matrix, or None when the mesh is open."""
    users = {}
    for poly in mesh.polygons:
        for key in poly.edge_keys:
            users[key] = users.get(key, 0) + 1
    if not users or any(n != 2 for n in users.values()):
        return None
    mesh.calc_loop_triangles()
    co = [matrix @ v.co for v in mesh.vertices]
    vol = 0.0
    for tri in mesh.loop_triangles:
        a, b, c = (co[i] for i in tri.vertices)
        vol += a.dot(b.cross(c)) / 6.0
    return vol


def preflight(name, max_texture=MAX_TEXTURE):
    """Read-only check of one mesh object. Fix every error before export; read every warning against catches.md."""
    obj = _object(name)
    mesh = obj.data
    errors, warnings, info = [], [], []

    for slot in obj.material_slots:
        if slot.material and not SAFE.match(slot.material.name):
            warnings.append(f"material name {slot.material.name!r} is not Unreal-safe: Unreal renames the slot")
    if obj.hide_select:
        warnings.append("selection is locked: a plain 'export selected' writes an empty file (export() handles it)")
    if not obj.material_slots or not any(s.material for s in obj.material_slots):
        errors.append("no material: nothing for Unreal to show")
    if not mesh.uv_layers:
        errors.append("no UV layer")
    if not mesh.polygons:
        errors.append("the mesh has no faces")
    empty = sorted({p.material_index for p in mesh.polygons
                    if p.material_index >= len(obj.material_slots) or obj.material_slots[p.material_index].material is None})
    if empty and any(s.material for s in obj.material_slots):
        errors.append(f"faces use material slot(s) {empty} with no material: give each a material")

    scale = _object_scale(obj)
    if obj.matrix_world.to_3x3().determinant() < 0:
        warnings.append("negative scale (mirrored): export() applies it and flips the faces back")
    if any(abs(s - 1.0) > 1e-4 for s in scale):
        info.append(f"object scale {tuple(round(s, 4) for s in scale)} is applied on export")
    if any(abs(a) > 1e-4 for a in obj.matrix_world.to_euler()):
        info.append("the object is turned in the scene: the asset keeps the object's own axes, not that turn")
    if obj.modifiers:
        info.append("modifiers applied on export: " + ", ".join(m.type for m in obj.modifiers if m.show_render))

    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    emesh = ev.to_mesh()
    try:
        # the mesh's own winding: a mirror is handled by export(), so judge without its sign
        vol = _closed_volume(emesh, Matrix.Diagonal([abs(s) for s in scale]).to_4x4())
        if vol is not None and vol < 0:
            errors.append("closed mesh is inside out (negative volume): faces point inward, Unreal shows holes")
        if vol is None:
            info.append("mesh is open: check it with back-face culling on (Unreal culls back faces)")
        tris = sum(len(p.vertices) - 2 for p in emesh.polygons)
    finally:
        ev.to_mesh_clear()

    sampled = set()
    for i, slot in enumerate(obj.material_slots):
        mat = slot.material
        if mat is None:
            continue
        if slot.link == "OBJECT":
            warnings.append(f"slot {i} ({mat.name}) is object-linked: export() puts it on the mesh, "
                            "so every actor of this mesh takes it")
        roots = _shader_outputs(mat)
        if not roots:
            warnings.append(f"{mat.name}: no node tree feeding the output")
            continue
        nodes = mat.node_tree.nodes
        for root in roots:
            if root.type == "BSDF_PRINCIPLED":
                alpha = root.inputs.get("Alpha")
                if alpha and alpha.is_linked and alpha.links[0].from_socket.name == "Alpha" \
                        and alpha.links[0].from_node.type == "TEX_IMAGE":
                    info.append(f"{mat.name}: alpha comes from the colour map's alpha channel, which can vanish "
                                "in Unreal: export() writes it as a greyscale map of its own")
                upstream = set()
                for sock in root.inputs:
                    for link in sock.links:
                        upstream |= _upstream(link.from_node)
            elif root.type in {"DISPLACEMENT"}:
                upstream = _upstream(root)
            else:
                warnings.append(f"{mat.name}: the output is fed by {root.type}, not a Principled BSDF: "
                                "Unreal gets only the image maps")
                upstream = _upstream(root)
            odd = sorted({nodes[n].type for n in upstream if not _marso_ior_decode(nodes[n])} - PASS_NODES)
            if odd:
                warnings.append(f"{mat.name}: {', '.join(odd)} between the maps and the shader do not reach "
                                "Unreal: make a new PBR asset from the look, or bake it")
            for n in upstream:
                node = nodes[n]
                if node.type != "TEX_IMAGE":
                    continue
                src = _uv_source(node, mesh)
                if isinstance(src, tuple):
                    warnings.append(f"{mat.name}: {node.name} reads {src[1]} coordinates, which Unreal has no "
                                    "equivalent for: write them into a UV layer or bake")
                elif src:
                    sampled.add(src)
                img = node.image
                if img and max(img.size[:]) > max_texture:
                    warnings.append(f"{img.name} is {img.size[0]}x{img.size[1]}: over {max_texture} px")

    layers = [uv.name for uv in mesh.uv_layers]
    sampled_uv = None
    if len(sampled) > 1:
        warnings.append(f"the maps read several UV layers {sorted(sampled)}: Unreal reads only the first")
    if sampled:
        sampled_uv = sorted(sampled)[0] if len(sampled) > 1 else next(iter(sampled))
        if layers and layers[0] != sampled_uv:
            info.append(f"maps read UV layer {sampled_uv!r}, not the first ({layers[0]!r}): export() moves it first")
    return {"object": obj.name, "mesh": mesh.name, "errors": errors, "warnings": warnings, "info": info,
            "sampled_uv": sampled_uv, "uv_layers": layers, "triangles": tris}


# Principled BSDF input -> manifest role; scalar roles go over as greyscale maps.
ROLES = {"Base Color": "base_color", "Roughness": "roughness", "Metallic": "metallic",
         "Specular IOR Level": "specular", "Alpha": "opacity", "Emission Color": "emissive", "Normal": "normal"}
SCALAR_ROLES = {"roughness", "metallic", "specular", "opacity"}
CHANNEL = {"Red": 0, "R": 0, "Green": 1, "G": 1, "Blue": 2, "B": 2, "Alpha": 3, "A": 3}


def _trace_image(sock):
    """Follow a shader input back to the image map behind it: (image node, channel index or None, note)."""
    channel, note = None, None
    while sock is not None and sock.is_linked:
        link = sock.links[0]
        node, out = link.from_node, link.from_socket
        if node.type == "TEX_IMAGE":
            if out.name == "Alpha":
                channel = 3
            return node, channel, note
        if node.type in {"SEPARATE_COLOR", "SEPRGB", "SEPARATE_RGB"}:
            channel = CHANNEL.get(out.name, 0)
            sock = node.inputs[0]
        elif node.type == "NORMAL_MAP":
            if node.space != "TANGENT":
                return None, None, f"normal map in {node.space} space"
            sock = node.inputs.get("Color")
        elif node.type == "REROUTE" or _marso_ior_decode(node):
            sock = node.inputs[0]
        else:
            return None, None, f"{node.type} between the map and the shader"
    return None, None, note


def _image_file(img):
    """The image's file on disk, or None when it is packed, generated or missing."""
    if img.packed_file or img.source != "FILE":
        return None
    path = bpy.path.abspath(img.filepath, library=img.library)
    return path if path and os.path.isfile(path) else None


def _write_map(img, channel, dst, linear):
    """Write one map for Unreal. channel None copies the image (colour/normal); an index writes that channel alone
    as a greyscale PNG with its raw values."""
    src = _image_file(img)
    if channel is None and src and os.path.splitext(src)[1].lower() in {".png", ".jpg", ".jpeg", ".tga", ".exr", ".tif",
                                                                          ".tiff", ".bmp"}:
        dst = os.path.splitext(dst)[0] + os.path.splitext(src)[1].lower()
        shutil.copyfile(src, dst)
        return dst
    import numpy as np
    w, h = img.size[:]
    if not w or not h:
        raise RuntimeError(f"image {img.name!r} has no pixels (missing file?)")
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    out = bpy.data.images.new("_ue_map_tmp", w, h, alpha=False, float_buffer=False, is_data=linear)
    try:
        if channel is not None:
            g = px[:, channel]
            px = np.stack([g, g, g, np.ones_like(g)], axis=1)
        out.pixels.foreach_set(px.ravel())
        out.filepath_raw = dst
        out.file_format = "PNG"
        out.save()
    finally:
        bpy.data.images.remove(out)
    return dst


def _material_entry(mat, stem, tex_dir, slot_index):
    """One slot of the manifest: maps written to tex_dir, constant values, and what does not travel."""
    entry = {"name": mat.name, "maps": {}, "values": {}, "masked": False, "translucent": False,
             "two_sided": False, "unsupported": []}
    roots = [r for r in _shader_outputs(mat) if r.type == "BSDF_PRINCIPLED"]
    if not roots:
        entry["unsupported"].append("no Principled BSDF at the output: only a grey default material is made")
        return entry
    bsdf = roots[0]
    safe = re.sub(r"[^A-Za-z0-9_]+", "_", mat.name).strip("_") or f"slot{slot_index}"
    for inp_name, role in ROLES.items():
        sock = bsdf.inputs.get(inp_name)
        if sock is None:
            continue
        if not sock.is_linked:
            if role == "normal":
                continue
            v = sock.default_value
            entry["values"][role] = [round(float(c), 5) for c in v][:3] if hasattr(v, "__len__") else round(float(v), 5)
            continue
        node, channel, note = _trace_image(sock)
        if node is None or node.image is None:
            entry["unsupported"].append(f"{role}: {note or 'no image map'}")
            continue
        if role == "normal":
            nm = sock.links[0].from_node
            strength = nm.inputs["Strength"].default_value if nm.type == "NORMAL_MAP" else 1.0
            if abs(strength - 1.0) > 1e-3:
                entry["unsupported"].append(f"normal strength {strength:g} (Unreal uses the map at 1)")
        if role in SCALAR_ROLES and channel is None:
            channel = 0
        linear = role != "base_color" and role != "emissive"
        dst = os.path.join(tex_dir, f"T_{stem}_{safe}_{role}.png")
        path = _write_map(node.image, channel, dst, linear)
        entry["maps"][role] = {"file": os.path.relpath(path, os.path.dirname(tex_dir)).replace("\\", "/"),
                               "srgb": not linear}
        if role == "opacity":
            entry["masked"] = True
    ior = bsdf.inputs.get("IOR")
    if ior is not None and ior.is_linked and "specular" not in entry["maps"]:
        # A Marso asset's USD import feeds its ior map to IOR as 0.79 * v + 1; the texel v itself is the specular level.
        node, channel, note = _trace_image(ior)
        chain = _upstream(ior.links[0].from_node)
        if node is not None and node.image is not None and any(
                _marso_ior_decode(mat.node_tree.nodes[n]) for n in chain):
            dst = os.path.join(tex_dir, f"T_{stem}_{safe}_specular.png")
            path = _write_map(node.image, 0 if channel is None else channel, dst, True)
            entry["maps"]["specular"] = {"file": os.path.relpath(path, os.path.dirname(tex_dir)).replace("\\", "/"),
                                         "srgb": False}
            entry["values"].pop("specular", None)
        else:
            entry["unsupported"].append(f"IOR driven by {note or 'a node chain'}: Unreal gets the specular value only")
    strength = bsdf.inputs.get("Emission Strength")
    if strength is not None and not strength.is_linked:
        entry["values"]["emission_strength"] = round(float(strength.default_value), 5)
    transmission = bsdf.inputs.get("Transmission Weight")
    if getattr(mat, "blend_method", "OPAQUE") == "BLEND" or getattr(mat, "surface_render_method", "") == "BLENDED" \
            or (transmission is not None and (transmission.is_linked or transmission.default_value > 0.01)):
        entry["translucent"] = True
        entry["unsupported"].append("glass or translucency: made opaque; build a translucent material by hand")
    # Blender shows both sides of every face by default, so its culling switch alone says nothing. Only a masked
    # surface (an alpha card, a leaf) is sent two-sided; anything else two-sided would hide flipped faces.
    entry["two_sided"] = bool(entry["masked"] and not entry["translucent"] and not mat.use_backface_culling)
    return entry


def _uv_first(mesh, name):
    """Rewrite the UV layers of a throwaway mesh with `name` first. Never call on a live mesh."""
    names = [uv.name for uv in mesh.uv_layers]
    if not names or names[0] == name or name not in names:
        return
    n = len(mesh.loops) * 2
    data = {}
    for uv in mesh.uv_layers:
        buf = [0.0] * n
        uv.data.foreach_get("uv", buf)
        data[uv.name] = buf
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    for nm in [name] + [x for x in names if x != name]:
        layer = mesh.uv_layers.new(name=nm)
        layer.data.foreach_set("uv", data[nm])
    mesh.uv_layers.active = mesh.uv_layers[0]
    mesh.uv_layers[0].active_render = True


def _own_export(filepath):
    """True when the FBX at filepath is from an earlier export of this script: its manifest sits beside it."""
    manifest = os.path.splitext(filepath)[0] + ".json"
    try:
        with open(manifest, encoding="utf-8") as fh:
            return json.load(fh).get("schema") == SCHEMA
    except (OSError, ValueError, AttributeError):
        return False


def export(name, filepath, overwrite=False):
    """Export one mesh object as an FBX for Unreal, from a temporary copy. Raises on preflight errors."""
    if bpy.context.mode != "OBJECT":
        raise RuntimeError("switch Blender to Object Mode first")
    report = preflight(name)
    if report["errors"]:
        raise ValueError("fix before export: " + "; ".join(report["errors"]))
    obj = _object(name)
    filepath = os.path.abspath(bpy.path.abspath(filepath))
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    stem = os.path.splitext(os.path.basename(filepath))[0]
    if not SAFE.match(stem):
        raise ValueError(f"file name {stem!r} is not Unreal-safe (letters, digits and _ only)")
    manifest_path = os.path.splitext(filepath)[0] + ".json"
    for existing in (filepath, manifest_path):
        if os.path.exists(existing) and not overwrite and not _own_export(filepath):
            raise ValueError(f"{existing} exists and is not from an earlier export of this asset: "
                             "choose another path, or pass overwrite=True if the user agrees")

    view_layer = bpy.context.view_layer
    was_active = view_layer.objects.active
    was_selected = [o for o in view_layer.objects if o.select_get()]

    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    mesh.name = stem
    coll = bpy.data.collections.new("_marso_ue_export_tmp")
    tmp = None
    try:
        world3 = obj.matrix_world.to_3x3()
        scale = _object_scale(obj)                 # world size, the mirror's sign from the object's own scale
        if (world3.determinant() < 0) != (sum(s < 0 for s in scale) % 2 == 1):
            raise ValueError("the mirror comes from a parent: apply the parent's scale first")
        mesh.transform(Matrix.Diagonal(scale).to_4x4())
        if world3.determinant() < 0:
            mesh.flip_normals()                    # a mirror reverses the winding; turn the faces back out
        mesh.update()
        mats = [s.material for s in obj.material_slots]
        mesh.materials.clear()
        for m in mats:
            mesh.materials.append(m)
        _uv_first(mesh, report["sampled_uv"])

        bpy.context.scene.collection.children.link(coll)
        tmp = bpy.data.objects.new(stem if stem not in bpy.data.objects else stem + "_export", mesh)
        coll.objects.link(tmp)
        for o in was_selected:
            o.select_set(False)
        tmp.select_set(True)
        view_layer.objects.active = tmp
        if not tmp.select_get():
            raise RuntimeError("the export copy could not be selected")

        bpy.ops.export_scene.fbx(filepath=filepath, use_selection=True, object_types={"MESH"},
                                 apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                                 use_mesh_modifiers=False, mesh_smooth_type="FACE", add_leaf_bones=False,
                                 bake_anim=False, path_mode="STRIP", use_custom_props=False,
                                 axis_forward="-Z", axis_up="Y", use_triangles=False)

        used = sorted({p.material_index for p in mesh.polygons})
        xs, ys, zs = zip(*(v.co[:] for v in mesh.vertices)) if mesh.vertices else ((0,), (0,), (0,))
        result = {
            "filepath": filepath,
            "object": obj.name,
            "slots": [mats[i].name for i in used if i < len(mats) and mats[i]],
            "uv0": mesh.uv_layers[0].name if mesh.uv_layers else None,
            "triangles": sum(len(p.vertices) - 2 for p in mesh.polygons),
            "dimensions_m": [round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4)],
            "scale_applied": [round(s, 4) for s in scale],
            "rotation_dropped": [round(math.degrees(a), 2) for a in obj.matrix_world.to_euler()],
            "fbx_node": tmp.name,
            "warnings": report["warnings"],
        }
        if not os.path.isfile(filepath) or os.path.getsize(filepath) == 0:
            raise RuntimeError(f"no FBX written at {filepath}")

        folder = os.path.dirname(filepath)
        tex_dir = os.path.join(folder, f"{stem}_textures")
        os.makedirs(tex_dir, exist_ok=True)
        slots = [_material_entry(mats[i], stem, tex_dir, i) for i in used if i < len(mats) and mats[i]]
        manifest = {
            "schema": SCHEMA,
            "mesh": stem,
            "fbx": os.path.basename(filepath),
            "source_object": obj.name,
            "dimensions_m": result["dimensions_m"],
            "has_vertex_colors": bool(mesh.color_attributes),
            "slots": slots,
        }
        with open(manifest_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        result["manifest"] = manifest_path
        result["unsupported"] = {s["name"]: s["unsupported"] for s in slots if s["unsupported"]}
        return result
    finally:
        if tmp is not None:
            bpy.data.objects.remove(tmp)
        if coll.name in bpy.data.collections:
            bpy.data.collections.remove(coll)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        view_layer.update()                        # drop the removed copy from the layer before touching selection
        for o in view_layer.objects:
            if o is not None:
                o.select_set(o in was_selected)
        view_layer.objects.active = was_active
