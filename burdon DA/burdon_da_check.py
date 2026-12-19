"""Check the acoustic design, reference preservation, fitted parts and DA deliverables."""
import itertools
import json
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, HERE)
from burdon_da_build import (DEFAULTS, DESIGN, GENERATORS, PARTS, PATH, PLUG_TRAVEL, SEAT_ANGLE,
                            ROOT, V, VOICES, adapter_shape, coil, digest, generate, number,
                            previous_plan, radius_at, references, require, seat_xy, sources)


def same_shape(actual, expected, name, tolerance=0.01):
    require(actual.isValid() and len(actual.Solids) == 1, "Invalid saved solid: "+name)
    require(actual.cut(expected).Volume+expected.cut(actual).Volume < tolerance,
            "Saved geometry differs from regenerated geometry: "+name)


def check_reference(saved, refs, hashes):
    require(saved["hashes"] == hashes and saved["parameters"] == refs,
            "Saved source snapshots differ; review and rebuild explicitly.")


def placed_reeds(reeds, cfg, tip):
    result = {}
    for voice in VOICES:
        x, y = seat_xy(cfg, voice)
        shapes = []
        for shape in reeds[voice]["shapes"].values():
            shape = shape.copy()
            shape.rotate(V(), V(0, 0, 1), SEAT_ANGLE[voice])
            shape.translate(V(x, y, tip))
            shapes.append(shape)
        result[voice] = shapes
    return result


def validate_geometry(shapes, refs, reeds, cfg, info):
    for name in PARTS:
        shape = shapes[name]
        require(shape.isValid() and len(shape.Solids) == 1, "Invalid part: "+name)
    for a, b in itertools.combinations(VOICES, 2):
        require(shapes["Cutter"+a].distToShape(shapes["Cutter"+b])[0] >= cfg["wall"]-0.001,
                f"Insufficient wall between voices {a} and {b}.")
    for voice in VOICES:
        spine = shapes["Spine"+voice]
        require(abs(spine.Length-refs[voice]["channel_len"]) < 1e-4,
                voice+" reference length changed.")
        pieces = info["pieces"][voice]
        minimum = math.inf
        for i, a in enumerate(pieces):
            near = a.BoundBox
            near.enlarge(cfg["wall"])
            for b in pieces[i+2:]:
                if near.intersect(b.BoundBox):
                    minimum = min(minimum, a.distToShape(b)[0])
        require(minimum >= cfg["wall"]-0.001, voice+" non-neighbouring folds touch.")
        airway = shapes["Airway"+voice]
        wall = airway.Shells[0]
        for s, point, tangent, rr in info["stations"][voice]:
            require(abs(rr-radius_at(s, refs[voice])) < 1e-8, voice+" bore law changed.")
            if s < 16.01 or abs(s-spine.Length) < 0.01:
                continue
            envelope = rr+cfg["wall"]-0.001
            radius = math.hypot(point.x, point.y)
            if point.z+envelope > info["body_top"]:
                require(radius+envelope <= cfg["spigot_d"]/2,
                        voice+" inlet has insufficient external wall.")
            else:
                require(radius+envelope <= info["can_radius"],
                        voice+" coil has insufficient outer wall.")
            outlet_bend = spine.Length-math.pi*info["layouts"][voice]["outlet_bend"]/2
            require(s > outlet_bend-1e-6 or point.z-envelope >= -1e-5,
                    voice+" coil has insufficient bottom wall.")
            require(airway.isInside(point, 1e-6, False)
                    and (spine.Length-s < rr+0.01
                         or wall.distToShape(Part.Vertex(point))[0] > rr-0.0005),
                    f"{voice} CAD bore is narrower at {s:.6f} mm.")
            radial = tangent.cross(V(0, 0, 1))
            if radial.Length < 0.1:
                radial = V(1, 0, 0)
            radial.normalize()
            for direction in (radial, radial.cross(tangent)):
                for sign in (-1, 1):
                    require(wall.distToShape(Part.Vertex(point+direction*sign*rr))[0] < 0.0005,
                            f"{voice} CAD bore differs at {s:.6f} mm.")
        require(shapes["Can"].common(shapes["Cutter"+voice]).Volume < 1e-5,
                voice+" airway is blocked.")
        p = refs[voice]
        transition = (p["reed_seat_d"]-p["bore_d"])/2
        (x, y), tip = info["layouts"][voice]["seat"], info["tip"]
        for i in range(1, 10):
            s = 15+transition*i/10
            rr = p["reed_seat_d"]/2-(s-15)
            cutter = shapes["Cutter"+voice]
            require(all(cutter.isInside(V(x+sign*(rr-0.0005), y, tip-s), 1e-6, True)
                        and not cutter.isInside(V(x+sign*(rr+0.0005), y, tip-s), 1e-6, True)
                        for sign in (-1, 1)), voice+" original reed-seat transition changed.")
        print("PASS", voice, "length", spine.Length, "fold wall", minimum, flush=True)
    fitted = placed_reeds(reeds, cfg, info["tip"])
    for voice in VOICES:
        reed = Part.makeCompound(fitted[voice])
        require(reed.common(shapes["Can"]).Volume < 1e-5, voice+" reed collides with can.")
        require(reed.common(shapes["ReedSeal"+voice]).Volume < 1e-5,
                voice+" tail seal has nominal interference.")
        tail = Part.makeCylinder(4-0.001, 15, V(*info["layouts"][voice]["seat"],
                                               info["tip"]-15))
        require(tail.common(reed).Volume < 1e-5, voice+" existing tail airway is blocked.")
        for delta in (0, PLUG_TRAVEL[voice]):
            plug = fitted[voice][-1].copy()
            plug.translate(V(0, 0, delta))
            box = plug.optimalBoundingBox(False, False)
            passage = Part.makeCylinder(cfg["spigot_d"]/2, box.ZLength+2,
                                        V(0, 0, box.ZMin-1))
            require(plug.cut(passage).Volume < 1e-5,
                    voice+" tuning-plug envelope exceeds stock passage.")
        for shape in fitted[voice]:
            box = shape.optimalBoundingBox(False, False)
            passage = Part.makeCylinder(cfg["spigot_d"]/2, box.ZLength+2,
                                        V(0, 0, box.ZMin-1))
            require(shape.cut(passage).Volume < 1e-5,
                    voice+" complete reed cannot pass through stock.")
    for a, b in itertools.combinations(VOICES, 2):
        require(Part.makeCompound(fitted[a]).distToShape(Part.makeCompound(fitted[b]))[0] > 1,
                f"Reed assemblies {a} and {b} collide.")
    for name in ("SocketBase", "SocketWasher", "SocketCap", "SocketSeal", "BagSeal"):
        box = shapes[name].optimalBoundingBox(False, False)
        require(max(box.XLength, box.YLength) <= 58.00001, "Insertion target exceeded: "+name)
    for name in ("SocketBase", "SocketCap", "SocketWasher", "SocketSeal"):
        require(shapes[name].common(shapes["Can"]).Volume < 1e-5, "Stock collides with can: "+name)
    require(shapes["SocketBase"].common(shapes["SocketCap"]).Volume < 1e-5,
            "Stock threads collide in assembled phase.")
    require(shapes["SocketWasher"].common(shapes["SocketCap"]).Volume < 1e-5,
            "Stock washer overlaps cap.")
    require(shapes["SocketSeal"].common(shapes["SocketBase"]).Volume < 1e-5,
            "Socket liner interferes with base.")
    require(shapes["SocketSeal"].common(shapes["Can"]).Volume < 1e-5,
            "Socket liner has nominal interference.")
    gasket_overlap = shapes["BagSeal"].common(shapes["SocketBase"]).Volume
    gasket_gap = shapes["BagSeal"].distToShape(shapes["SocketBase"])[0]
    require(gasket_overlap < 1e-5 and gasket_gap < 1e-5,
            f"Bag gasket does not contact the base flange (overlap {gasket_overlap}, gap {gasket_gap}).")
    gap = (shapes["SocketWasher"].optimalBoundingBox(False, False).ZMin-
           shapes["BagSeal"].optimalBoundingBox(False, False).ZMax)
    require(abs(gap-cfg["bag_thickness"]) < 1e-5, "Bag clamping gap differs from bag thickness.")
    require(shapes["SocketWasher"].distToShape(shapes["SocketCap"])[0] < 1e-5,
            "Cap does not load the washer.")
    base_box = shapes["SocketBase"].optimalBoundingBox(False, False)
    cap_box = shapes["SocketCap"].optimalBoundingBox(False, False)
    overlap = min(base_box.ZMax, cap_box.ZMax)-max(base_box.ZMin+12, cap_box.ZMin+4)
    require(overlap >= 3*info["socket"]["thread_pitch"], "Insufficient socket thread engagement.")
    require(abs(shapes["SocketSeal"].optimalBoundingBox(False, False).ZLength-cfg["engagement"]) < 1e-5,
            "Socket liner does not cover engagement.")
    check_reservoir(shapes["Adapter"], fitted, refs, cfg, info)
    require(shapes["Adapter"].common(shapes["Can"]).Volume < 1e-5 and
            shapes["Adapter"].distToShape(shapes["Can"])[0] < 1e-5,
            "Adapter does not seat on the can.")
    seal = shapes["AdapterSeal"]
    box = seal.optimalBoundingBox(False, False)
    require(abs(box.XLength-cfg["spigot_d"]-6) < 1e-5 and abs(box.ZLength-cfg["engagement"]) < 1e-5,
            "Adapter seal is not a 3 mm wall over the full engagement.")
    for name in ("Adapter", "Can"):
        require(seal.common(shapes[name]).Volume < 1e-5 and
                seal.distToShape(shapes[name])[0] < 1e-5,
                "Adapter seal is not a zero-interference fit against "+name+".")
    print("PASS isolated airways, unchanged reeds, zero-interference seals, 58 mm stock "
          "and old-socket reservoir", flush=True)


def check_reservoir(adapter, fitted, refs, cfg, info):
    a = info["adapter"]
    for voice in VOICES:
        shapes = [shape.copy() for shape in fitted[voice]]
        shapes[-1].translate(V(0, 0, PLUG_TRAVEL[voice]))
        reed = Part.makeCompound(shapes)
        require(reed.common(adapter).Volume < 1e-5 and reed.distToShape(adapter)[0] >= 1.0,
                voice+" reed collides with reservoir.")
    old = refs["old_socket"]
    z = (a["tail_start_z"]+a["tail_top_z"])/2
    ring = adapter.common(Part.makeBox(60, 60, 1, V(-30, -30, z-0.5)))
    box = ring.optimalBoundingBox(False, False)
    require(abs(box.XLength-old["seal_inner_d"]) < 1e-6 and abs(box.YLength-old["seal_inner_d"]) < 1e-6,
            "Adapter tail is not a zero-interference fit in the standard socket liner.")
    require(a["tail_top_z"]-a["tail_start_z"] >= old["insertion"]-1e-6,
            "Adapter tail is shorter than the standard socket insertion.")
    axis = Part.makeLine(V(0, 0, info["tip"]+1), V(0, 0, a["tail_top_z"]+1))
    require(axis.common(adapter).Length < 1e-6, "Adapter air path is blocked.")
    require(a["height"] <= 220, "Adapter exceeds the reference printer height.")


def failure_cases(shapes, refs, reeds, cfg, info, hashes):
    def fails(callback, message):
        try:
            callback()
        except ValueError as error:
            require(message in str(error), "Failure test raised the wrong error: "+str(error))
        else:
            raise AssertionError("Expected rejection: "+message)
    collision = dict(shapes, CutterA=shapes["CutterD"])
    fails(lambda: validate_geometry(collision, refs, reeds, cfg, info), "wall between voices D and A")
    fails(lambda: generate(refs, reeds, dict(cfg, seal_wall=1)), "2 mm seal walls")
    fails(lambda: generate(refs, reeds, dict(cfg, flange_d=60.1)), "insertion envelope")
    fails(lambda: generate(refs, reeds, dict(cfg, adapter_seal_wall=2)), "3 mm adapter seal")
    short, short_info = adapter_shape(refs, reeds, dict(cfg, reservoir_clearance=-20.0),
                                      info["body_top"], info["tip"])
    fails(lambda: check_reservoir(short, placed_reeds(reeds, cfg, info["tip"]), refs, cfg,
                                  dict(info, adapter=short_info)),
          "collides with reservoir")
    altered = json.loads(json.dumps(refs))
    altered["D"]["channel_len"] += 1
    fails(lambda: check_reference(dict(parameters=altered, hashes=hashes), refs, hashes),
          "source snapshots differ")
    from burdon_da_design import verify
    with open(DESIGN, encoding="utf-8") as handle:
        sharp = json.load(handle)
    sharp["acoustics"]["A"]["cents_from_source"] += 1
    fails(lambda: verify(sharp), "100 cents lower")
    altered = json.loads(json.dumps(sharp))
    altered["acoustics"]["A"]["cents_from_source"] -= 1
    altered["voices"]["A"]["bore_end_d"] += 0.1
    fails(lambda: verify(altered), "A taper is not 20%")
    altered = json.loads(json.dumps(sharp))
    altered["acoustics"]["A"]["cents_from_source"] -= 1
    altered["voices"]["U"]["bore_d"] += 0.1
    fails(lambda: verify(altered), "U taper is not 20%")
    altered = json.loads(json.dumps(sharp))
    altered["acoustics"]["A"]["cents_from_source"] -= 1
    altered["voices"]["D"]["channel_len"] += 1
    fails(lambda: verify(altered), "Lower-D profile changed")
    altered = json.loads(json.dumps(sharp))
    altered["acoustics"]["A"]["cents_from_source"] -= 1
    altered["previous_voices"]["A"]["bore_end_d"] += 0.1
    fails(lambda: verify(altered), "A outlet changed")
    print("PASS eleven focused collision, seal, insertion, reservoir, reference and acoustic "
          "failure cases", flush=True)


def check_design():
    from burdon_da_design import design, verify
    src, _, hashes = sources()
    with open(DESIGN, encoding="utf-8") as handle:
        saved = json.load(handle)
    require(saved["hashes"] == hashes, "design.json was solved from different source documents.")
    fresh = design(src)
    verify(saved)
    for group in ("voices", "baseline_voices", "previous_voices"):
        for voice in VOICES:
            for key in ("channel_len", "bore_d", "bore_end_d"):
                require(abs(fresh[group][voice][key]-saved[group][voice][key]) < 1e-6,
                        f"design.json is stale: {group} {voice} {key}.")
    ac = saved["acoustics"]
    print(f"PASS acoustic design: D {ac['D']['cents_from_source']:+.3f} c, "
          f"A {ac['A']['cents_from_source']:+.3f} c, upper D {ac['U']['cents_from_fourth']:+.3f} c "
          f"from the fourth, resistance new/previous A "
          f"{ac['A']['resistance']/ac['A']['resistance_previous']:.6f}, "
          f"upper D {ac['U']['resistance']/ac['U']['resistance_previous']:.6f}",
          flush=True)


def check_lower_path(shapes, refs, cfg):
    previous = dict(refs["previous_voices"], baseline_voices=refs["baseline_voices"])
    layout = previous_plan(previous, cfg)
    radius, theta, count, feed, pitch = layout["D"]
    edges, _, _ = coil(previous["D"], cfg, "D", radius, theta, count, feed, pitch,
                       layout["tip"], layout["zb"]["D"])
    actual = shapes["SpineD"].Edges
    require(len(edges) == len(actual), "Lower-D spine edge count changed.")
    for before, after in zip(edges, actual):
        require(abs(before.Length-after.Length) < 1e-7, "Lower-D spine length changed.")
        for fraction in (0, 0.25, 0.5, 0.75, 1):
            first = before.valueAt(before.FirstParameter +
                                   fraction*(before.LastParameter-before.FirstParameter))
            second = after.valueAt(after.FirstParameter +
                                   fraction*(after.LastParameter-after.FirstParameter))
            require((first-second).Length < 1e-7, "Lower-D spine path changed.")
    print("PASS lower-D bore profile and complete spine preserved", flush=True)


def check_saved(meshes=True):
    check_design()
    refs, reeds, hashes = references()
    doc = App.openDocument(PATH)
    try:
        require(not [o.Name for o in doc.Objects if {"Error", "Invalid"} & set(o.State)],
                "Saved document contains failed objects.")
        saved = json.loads(doc.Reference.Text)
        check_reference(saved, refs, hashes)
        cfg = {key: number(getattr(doc.VarSet, key)) for key in DEFAULTS}
        shapes, info = generate(refs, reeds, cfg)
        check_lower_path(shapes, refs, cfg)
        validate_geometry(shapes, refs, reeds, cfg, info)
        failure_cases(shapes, refs, reeds, cfg, info, hashes)
        for name in (*PARTS, *(kind+v for v in VOICES for kind in ("Airway", "Cutter"))):
            same_shape(doc.getObject(name).Shape, shapes[name], name)
        with open(DESIGN, encoding="utf-8") as handle:
            require(doc.Design.Text == handle.read(), "Embedded design.json is stale.")
        for voice in VOICES:
            require(abs(doc.getObject("Spine"+voice).Shape.Length-refs[voice]["channel_len"]) < 1e-4,
                    "Saved spine is stale: "+voice)
            for key in ("channel_len", "bore_d", "bore_end_d"):
                require(abs(number(getattr(doc.VarSet, voice+"_"+key))-refs[voice][key]) < 1e-8,
                        "Saved fixed reference parameter changed.")
        for filename in GENERATORS:
            obj = doc.getObject(filename[:-3].replace("_", "")+"Generator")
            with open(os.path.join(HERE, filename), encoding="utf-8") as handle:
                require(obj.Text == handle.read(), "Embedded generator is stale: "+filename)
        if meshes:
            from burdon_da_export import verify_mesh
            for name, label in PARTS.items():
                mesh = verify_mesh(os.path.join(HERE, label+" (Meshed).stl"), shapes[name])
                saved_mesh = doc.getObject(name+"Mesh").Mesh
                require(saved_mesh.CountFacets == mesh.CountFacets and saved_mesh.isSolid(),
                        "Saved print mesh is stale: "+name)
    finally:
        App.closeDocument(doc.Name)
    require(all(digest(os.path.join(ROOT, rel)) == value for rel, value in hashes.items()),
            "Check modified source documents.")
    print("RESULT: all reference, geometry, fit and print checks passed", flush=True)


if __name__ == "__main__":
    check_saved()
