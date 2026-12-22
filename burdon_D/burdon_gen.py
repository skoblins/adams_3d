"""Build/check/export the folded D drone; run with headless freecadcmd."""
import ast
import json
import math
import os
import struct

import FreeCAD as App
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()

P = dict(
    channel_len=876.09599, bore_d=8.0, bore_end_d=10.0, wall=1.2,
    socket_bore_r=10.2, fit_clearance=0.15, spigot_len=50.0,
    reed_seat_d=10.0, reed_seat_depth=15.0, inlet_bend_r=5.2,
    start_arc_r=4.6, exit_curl_r=6.0, exit_curl_deg=60.0,
    exit_bend_r=5.2, turns=3, top_fillet=3.0,
    bottom_chamfer=0.4, tip_chamfer=0.8, seat_chamfer=0.5,
    reed_tail_od=9.7, reed_tail_len=15.0, reed_seal_wall=2.0,
    reed_seal_radial_interference=0.0, reed_seal_infill_pct=5.0,
)
# Hardware calibration: the 876.096 mm taper print played E2 at the reference reed setting.
MEASURED_LEN, MEASURED_CENTS = 876.09593, 200.0
# Bed-face identification label: 24 pt DejaVu Sans Condensed Bold (cap height 0.729 em), 0.4 mm deep.
LABEL_FONT = ("/usr/share/fonts/dejavu/", "DejaVuSansCondensed-Bold.ttf")
LABEL_CAP = 0.729*24*25.4/72
LABEL_PITCH = 1.6*LABEL_CAP
LABEL_DEPTH = 0.4
LABEL_FLOOR = 0.8


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    return value.Value if hasattr(value, "Value") else float(value)


def inlet_length(p):
    return p["reed_seat_depth"] + (p["reed_seat_d"] - p["bore_d"]) / 2


def radius_at(s, p):
    t = max(0.0, (s - inlet_length(p)) / (p["channel_len"] - inlet_length(p)))
    return (p["bore_d"] + (p["bore_end_d"] - p["bore_d"]) * min(t, 1.0)) / 2


def parameter_at(edge, distance):
    first, last = edge.FirstParameter, edge.LastParameter
    if isinstance(edge.Curve, (Part.Line, Part.Circle)):
        return first+(last-first)*distance/edge.Length
    lo, hi = first, last
    for _ in range(35):
        mid = (lo+hi)/2
        if edge.Curve.length(first, mid) < distance:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def label_lines(length, bore_d, bore_end_d):
    profile = (f"profile: {bore_d:g}mm" if abs(bore_end_d-bore_d) < 1e-6
               else f"d profile: {bore_d:g} -> {bore_end_d:g} mm")
    return [f"length: {round(length)}mm", profile]


def label_layouts(lines):
    """The given lines, then the widest one broken after its colon."""
    yield lines
    i = max(range(len(lines)), key=lambda k: len(lines[k]))
    if ": " in lines[i]:
        head, tail = lines[i].split(": ", 1)
        yield lines[:i]+[head+":", tail]+lines[i+1:]


def label_faces(lines):
    """Centred text block in the XY plane, first line on top, mirrored to read from below."""
    probe = Part.makeCompound([w for c in Part.makeWireString("H", *LABEL_FONT, 10, 0) for w in c])
    size = 10*LABEL_CAP/probe.BoundBox.YLength
    faces = []
    for i, line in enumerate(lines):
        glyphs = Part.makeCompound([Part.Face(c, "Part::FaceMakerBullseye")
                                    for c in Part.makeWireString(line, *LABEL_FONT, size, 0) if c])
        y = ((len(lines)-1)/2-i)*LABEL_PITCH-LABEL_CAP/2
        glyphs.translate(App.Vector(-glyphs.BoundBox.Center.x, y, 0))
        faces.extend(glyphs.Faces)
    return [face.mirror(App.Vector(), App.Vector(1, 0, 0)) for face in faces]


def label_cutter(lines, placement):
    """Glyph prisms from z=-0.01 to LABEL_DEPTH in the label frame, mapped by placement."""
    solids = Part.makeCompound([f.translated(App.Vector(0, 0, -0.01)).extrude(App.Vector(0, 0, LABEL_DEPTH+0.01))
                                for f in label_faces(lines)])
    solids.transformShape(placement.toMatrix())
    return solids


def pitch_namespace(doc, action):
    path = os.path.join(HERE, "pitch_labels.py")
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    ns = {"__name__": "pitch_label_loader"}
    exec(compile(source, path, "exec"), ns)
    return ns["load"](doc, action, source)


def parameters(doc):
    vs = doc.VarSet
    settings = (
        ("reed_tail_od", "Length", P["reed_tail_od"], "Reed seal",
         "Outside diameter of the rigid reed tail."),
        ("reed_tail_len", "Length", P["reed_tail_len"], "Reed seal",
         "Length of the rigid reed tail and TPU sleeve."),
        ("reed_seal_wall", "Length", P["reed_seal_wall"], "Reed seal",
         "Radial wall of the separate reed-tail sleeve."),
        ("reed_seal_radial_interference", "Length", P["reed_seal_radial_interference"], "Reed seal",
         "Radial compression of the TPU sleeve ID against the rigid tail."),
        ("reed_seal_infill_pct", "Float", P["reed_seal_infill_pct"], "Reed seal",
         "Recommended TPU infill percentage; set in the slicer."),
    )
    for name, kind, value, group, description in settings:
        if name not in vs.PropertiesList:
            vs.addProperty("App::Property"+kind, name, group, description)
            setattr(vs, name, value)
    if "folded_reference_len" not in vs.PropertiesList:
        vs.addProperty("App::PropertyLength", "folded_reference_len", "Folded",
                       "Cylindrical reference path for pitch matching, independent of straight length edits.")
        vs.folded_reference_len = vs.channel_len
    if "folded_channel_len" not in vs.PropertiesList:
        vs.addProperty("App::PropertyLength", "folded_channel_len", "Folded",
                       "Folded path only; does not change the straight drone.")
        vs.folded_channel_len = P["channel_len"]
    if "folded_extension_len" in vs.PropertiesList:
        vs.removeProperty("folded_extension_len")
    if "folded_measured_len" not in vs.PropertiesList:
        vs.addProperty("App::PropertyLength", "folded_measured_len", "Folded",
                       "Folded length of the print whose pitch is folded_measured_cents.")
        vs.folded_measured_len = MEASURED_LEN
    if "folded_measured_cents" not in vs.PropertiesList:
        vs.addProperty("App::PropertyFloat", "folded_measured_cents", "Folded",
                       "Measured pitch of that print above D2 at the reference reed setting "
                       "(ligature 14 mm, plug mid-travel); build lengthens the channel to cancel it.")
        vs.folded_measured_cents = MEASURED_CENTS
    if "bore_end_d" not in vs.PropertiesList:
        vs.addProperty("App::PropertyLength", "bore_end_d", "Folded",
                       "Folded outlet bore; linear diameter taper after the reed-seat transition.")
        vs.bore_end_d = P["bore_end_d"]
    return {k: int(number(vs.turns)) if k == "turns" else
            number(getattr(vs, "folded_channel_len" if k == "channel_len" else k)) for k in P}


def build(p):
    v = App.Vector
    r, rmax, w = p["bore_d"]/2, p["bore_end_d"]/2, p["wall"]
    require(0 < r <= rmax < p["socket_bore_r"] - p["fit_clearance"], "Invalid folded bore.")
    require(w > 0 and p["channel_len"] > inlet_length(p), "Invalid folded length/wall.")
    require(p["reed_seat_d"] > p["bore_d"], "Reed seat must be wider than the inlet.")
    pitch = 2*rmax + w
    zB = max(w+rmax, p["exit_bend_r"])
    zA = zB+pitch
    zT = zA + rmax + w
    ztip = zT + p["spigot_len"]
    Rb, a0, Re, turns = p["inlet_bend_r"], p["start_arc_r"], zB, int(p["turns"])
    require(turns >= 1 and a0 > r and Re > rmax, "Invalid folded bend radii.")
    cy = a0

    def arc(c, R, t1, t2, z):
        point = lambda t: v(c[0]+R*math.cos(t), c[1]+R*math.sin(t), z)
        return Part.Arc(point(t1), point((t1+t2)/2), point(t2)).toShape()

    def layout(bend, truncate):
        R1 = bend + a0 + pitch/2
        Rr = R1 + pitch/2 + (turns-1)*pitch
        require(bend < ztip-zA-inlet_length(p), "Inlet bend intersects the reed-seat transition.")
        edges = [Part.makeLine(v(0, 0, ztip), v(0, 0, zA+bend))]
        c = v(bend, 0, zA+bend)
        edges.append(Part.Arc(v(0, 0, zA+bend),
                              c+v(-bend/math.sqrt(2), 0, -bend/math.sqrt(2)),
                              v(bend, 0, zA)).toShape())
        edges.append(arc((bend, cy), a0, -math.pi/2, 0, zA))
        for i in range(turns):
            edges.append(arc((-pitch/2, cy), R1+i*pitch, 0, math.pi, zA))
            if i < turns-1:
                edges.append(arc((0, cy), R1+pitch/2+i*pitch, math.pi, 2*math.pi, zA))
        # Four short Beziers give horizontal end tangents and avoid a kink at either level.
        q = 4/3*math.tan(math.pi/16)
        for i in range(4):
            t0, t1 = i/4, (i+1)/4
            a, b = math.pi*(1+t0), math.pi*(1+t1)
            start = v(Rr*math.cos(a), cy+Rr*math.sin(a), zA-pitch*t0*t0*(3-2*t0))
            end = v(Rr*math.cos(b), cy+Rr*math.sin(b), zA-pitch*t1*t1*(3-2*t1))
            da = v(-Rr*math.sin(a), Rr*math.cos(a), -6*pitch*t0*(1-t0)/math.pi)
            db = v(-Rr*math.sin(b), Rr*math.cos(b), -6*pitch*t1*(1-t1)/math.pi)
            ramp = Part.BezierCurve()
            ramp.setPoles([start, start+da*q, end-db*q, end])
            edges.append(ramp.toShape())
        plan = []
        for i in range(turns-1, -1, -1):
            plan.append(((pitch/2, cy), R1+i*pitch, 0, math.pi))
            if i > 0:
                plan.append(((0, cy), R1+pitch/2+(i-1)*pitch, math.pi, 2*math.pi))
        plan.append(((-bend, cy), a0, math.pi, 1.5*math.pi))
        if truncate:
            rho, alpha = p["exit_curl_r"], math.radians(p["exit_curl_deg"])
            remaining = p["channel_len"]-sum(e.Length for e in edges)-rho*alpha-Re*math.pi/2
            require(remaining > 0, "Folded path is too short for the first spiral level.")
            for cc, R, t1, t2 in plan:
                take = min(remaining, R*(t2-t1))
                if take <= 1e-8:
                    break
                t2 = t1+take/R
                edges.append(arc(cc, R, t1, t2, zB))
                remaining -= take
                if remaining <= 1e-8:
                    break
            require(remaining < 1e-6, "Insufficient lower spiral path.")
            cc2 = (cc[0]+(R-rho)*math.cos(t2), cc[1]+(R-rho)*math.sin(t2))
            edges.append(arc(cc2, rho, t2, t2+alpha, zB))
            t3 = t2+alpha
            end = v(cc2[0]+rho*math.cos(t3), cc2[1]+rho*math.sin(t3), zB)
            tangent = v(-math.sin(t3), math.cos(t3), 0)
        else:
            for cc, R, t1, t2 in plan:
                edges.append(arc(cc, R, t1, t2, zB))
            require(bend >= Re, "Inlet bend is smaller than the outlet bend.")
            if bend > Re+1e-9:
                edges.append(Part.makeLine(v(-bend, 0, zB), v(-Re, 0, zB)))
            end, tangent = v(-Re, 0, zB), v(1, 0, 0)
        c = end-v(0, 0, Re)
        out = c+tangent*Re
        edges.append(Part.Arc(end, c+tangent*(Re/math.sqrt(2))+v(0, 0, Re/math.sqrt(2)), out).toShape())
        return edges, out, Rr

    Rb = max(Rb, Re)
    full_len = lambda b: sum(e.Length for e in layout(b, False)[0])
    if full_len(Rb) >= p["channel_len"]:
        edges, out, Rr = layout(Rb, True)
    else:
        lo, hi = Rb, min(Rb+4*pitch, ztip-zA-inlet_length(p)-1e-3)
        require(full_len(hi) >= p["channel_len"], "Channel too long for the selected turns.")
        for _ in range(50):
            mid = (lo+hi)/2
            if full_len(mid) < p["channel_len"]:
                lo = mid
            else:
                hi = mid
        Rb = (lo+hi)/2
        edges, out, Rr = layout(Rb, False)

    # Orient every edge so station distance always starts at the reed face.
    pending, ordered, walks = list(edges), [], []
    point = v(0, 0, ztip)
    while pending:
        for index, edge in enumerate(pending):
            first, last = edge.valueAt(edge.FirstParameter), edge.valueAt(edge.LastParameter)
            if (first-point).Length < 1e-6 or (last-point).Length < 1e-6:
                backwards = (last-point).Length < 1e-6
                oriented = edge.copy()
                if (oriented.Orientation == "Reversed") != backwards:
                    oriented.reverse()
                ordered.append(oriented)
                walks.append((edge, backwards))
                point = first if backwards else last
                pending.pop(index)
                break
        else:
            gap = min(min((e.valueAt(e.FirstParameter)-point).Length,
                          (e.valueAt(e.LastParameter)-point).Length) for e in pending)
            raise ValueError(f"Disconnected folded centreline at {point}: nearest gap {gap:g} mm.")
    spine = Part.Wire(ordered)
    require(abs(spine.Length-p["channel_len"]) < 1e-4, "Incorrect folded path length.")

    profiles, stations, profile_groups = [], [], []
    frame_x = v(1, 0, 0)
    distance = 0.0
    for edge, backwards in walks:
        start_profile = len(profiles)
        spacing = 8 if isinstance(edge.Curve, (Part.Line, Part.Circle)) else 0.5
        count = max(2, math.ceil(edge.Length/spacing))
        local = [edge.Length*i/count for i in range(count)]
        if distance < inlet_length(p) < distance+edge.Length:
            local.append(inlet_length(p)-distance)
        for offset in sorted(set(local)):
            u = parameter_at(edge, edge.Length-offset if backwards else offset)
            centre = edge.valueAt(u)
            tangent = edge.tangentAt(u) * (-1 if backwards else 1)
            frame_x = frame_x-tangent*frame_x.dot(tangent)
            frame_x.normalize()
            s = distance+offset
            rr = radius_at(s, p)
            profile = Part.Wire(Part.makeCircle(rr))
            profile.Placement = App.Placement(centre, App.Rotation(frame_x, tangent.cross(frame_x), tangent, "ZXY"))
            profiles.append(profile)
            stations.append((s, centre, tangent, rr))
        distance += edge.Length
        profile_groups.append((start_profile, len(profiles)))
    tangent = v(0, 0, -1)
    frame_x = frame_x-tangent*frame_x.dot(tangent)
    frame_x.normalize()
    profile = Part.Wire(Part.makeCircle(rmax))
    profile.Placement = App.Placement(out, App.Rotation(frame_x, tangent.cross(frame_x), tangent, "ZXY"))
    profiles.append(profile)
    stations.append((distance, out, v(0, 0, -1), rmax))
    pieces = []
    ramp_chord_error = 0.0
    for edge, (start, stop) in zip(ordered, profile_groups):
        if isinstance(edge.Curve, (Part.Line, Part.Circle)):
            piece = Part.Wire([edge]).makePipeShell(profiles[start:stop+1], True, False)
        else:
            # Ruled short sections avoid OCC's variable-radius law distortion on spline ramps.
            piece = Part.makeLoft(profiles[start:stop+1], True, True)
            chord_length = sum((stations[i+1][1]-stations[i][1]).Length for i in range(start, stop))
            ramp_chord_error += edge.Length-chord_length
        require(piece.isValid() and len(piece.Solids) == 1, "Invalid tapered edge sweep.")
        pieces.append(piece)
    channel = pieces[0].fuse(pieces[1:]).removeSplitter()
    require(channel.isValid() and len(channel.Solids) == 1, "Invalid tapered airway sweep.")
    Rd = Rr+rmax+w
    body = Part.makeCylinder(Rd, zT, v(0, cy, 0))
    body = body.makeFillet(p["top_fillet"], [e for e in body.Edges if abs(e.BoundBox.ZMin-zT) < 1e-6])
    body = body.makeChamfer(p["bottom_chamfer"], [e for e in body.Edges if abs(e.BoundBox.ZMax) < 1e-6])
    spigot = Part.makeCylinder(p["socket_bore_r"]-p["fit_clearance"],
                               p["spigot_len"]+1, v(0, 0, zT-1))
    spigot = spigot.makeChamfer(p["tip_chamfer"], [e for e in spigot.Edges if abs(e.BoundBox.ZMin-ztip) < 1e-6])
    body = body.fuse(spigot).removeSplitter()
    sr, ch = p["reed_seat_d"]/2, p["bottom_chamfer"]
    seat = Part.makeCylinder(sr, p["reed_seat_depth"]+1, v(0, 0, ztip-p["reed_seat_depth"]))
    seat = seat.fuse(Part.makeCone(r, sr, sr-r, v(0, 0, ztip-inlet_length(p))))
    seat = seat.fuse(Part.makeCone(sr, sr+p["seat_chamfer"], p["seat_chamfer"],
                                  v(0, 0, ztip-p["seat_chamfer"])))
    pocket = Part.makeCylinder(p["reed_tail_od"]/2+p["reed_seal_wall"],
                               p["reed_tail_len"]+0.002,
                               v(0, 0, ztip-p["reed_tail_len"]))
    seat = seat.fuse(pocket)
    tipcap = Part.makeCylinder(r, 1, v(0, 0, ztip-0.01))
    outlet = Part.makeCylinder(rmax, 1, v(out.x, out.y, -0.99))
    outlet = outlet.fuse(Part.makeCone(rmax+ch, rmax-ch, 2*ch, v(out.x, out.y, 0)))
    cutter = channel.fuse([seat, tipcap, outlet]).removeSplitter()
    part = body.cut(cutter).removeSplitter()
    # Label on the bed face, moved away from the outlet until the airway is LABEL_FLOOR above the glyphs.
    lines = label_lines(p["channel_len"], p["bore_d"], p["bore_end_d"])
    u = v(out.x, out.y-cy, 0).normalize()
    rotation = App.Rotation(v(0, 0, 1), math.degrees(math.atan2(u.y, u.x))-90)
    low = cutter.common(Part.makeBox(2*Rd+2, 2*Rd+2, zB-rmax+1.05, v(-Rd-1, cy-Rd-1, -1)))

    def place(lines):
        for shift in (0.5*i for i in range(int(Rd))):
            label = label_cutter(lines, App.Placement(v(0, cy, 0)-u*shift, rotation))
            if any(math.hypot(x.X, x.Y-cy) > Rd-p["bottom_chamfer"]-1 for x in label.Vertexes):
                continue
            label_clearance = label.distToShape(low)[0]
            if label_clearance >= LABEL_FLOOR:
                return label, shift, label_clearance
        return None

    for lines in label_layouts(lines):
        placed = place(lines)
        if placed:
            label, shift, label_clearance = placed
            break
    else:
        raise ValueError("Invalid folded label: no placement clears the outlet inside the disc.")
    part = part.cut(label).removeSplitter()
    require(part.isValid() and len(part.Solids) == 1, "Folded Burdon is not a valid single solid.")
    info = dict(Rd=Rd, Rr=Rr, zT=zT, ztip=ztip, inlet_bend_r=Rb, p=pitch,
                channel_len=spine.Length, stations=stations, walks=walks,
                outer=body, cutter=cutter, outlet=out, outlet_cut=outlet, ramp_chord_error=ramp_chord_error,
                label=label, label_lines=lines, label_shift=shift, label_clearance=label_clearance)
    info["min_wall"] = clearance(p, walks, 1.0)
    require(info["min_wall"] >= w-1e-3, "Insufficient wall between folded passages.")
    return spine, channel, part, info


def clearance(p, walks, step):
    points, distance = [], 0.0
    for edge, backwards in walks:
        n = math.ceil(edge.Length/step)
        for i in range(n):
            offset = edge.Length*i/n
            u = parameter_at(edge, edge.Length-offset if backwards else offset)
            s = distance+offset
            points.append((s, edge.valueAt(u), radius_at(s, p)))
        distance += edge.Length
    minimum = float("inf")
    # Adjacent sections of the same bend are not separate channel runs.
    exclusion = math.pi*p["bore_end_d"]
    for i, (s, point, r) in enumerate(points):
        for t, other, rr in points[i+1:]:
            if t-s >= exclusion:
                minimum = min(minimum, (point-other).Length-r-rr)
    return minimum


def reed_model():
    path = os.path.join(HERE, "..", "burdon_reed_D", "burdon_reed_D.FCStd")
    doc = App.openDocument(path)
    try:
        tree = ast.parse(doc.Generator.Text)
        names = {"_A", "_zin", "tongue_props", "playing_freq", "tuning_ranges", "cents", "real_cents"}
        nodes = [n for n in tree.body if
                 isinstance(n, ast.FunctionDef) and n.name in names or
                 isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ("P", "D2") for t in n.targets)]
        ns = {"math": math}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), "embedded reed acoustics", "exec"), ns)
        for key in ns["P"]:
            if key in doc.VarSet.PropertiesList:
                value = getattr(doc.VarSet, key)
                units = {"c": "m/s", "E": "Pa", "rho": "kg/m^3", "density": "kg/m^3"}
                if key in units and hasattr(value, "getValueAs"):
                    ns["P"][key] = value.getValueAs(units[key]).Value
                else:
                    ns["P"][key] = number(value)
        return ns
    finally:
        App.closeDocument(doc.Name)


def impedance(f, length, p, model, segments=1024):
    rp, area, zin = model["P"], model["_A"], model["_zin"]
    k = 2*math.pi*f/rp["c"]
    end = p["bore_end_d"]
    Z = 1j*rp["rho"]*rp["c"]/area(end)*k*0.82*end/2000
    fixed = inlet_length(p)
    dl = (length-fixed)/segments
    for i in reversed(range(segments)):
        diameter = p["bore_d"]+(end-p["bore_d"])*(i+0.5)/segments
        Z = zin(Z, area(diameter), dl/1000, k, rp)
    return zin(Z, area(p["bore_d"]), fixed/1000, k, rp)


def reference(model, original_length):
    rp = model["P"]
    limits, _ = model["tuning_ranges"](rp)
    x = sum(limits)/2
    f = model["playing_freq"](x, rp["free_len_nom"], rp["tongue_t"], rp, Lb=original_length)
    require(f is not None and math.isfinite(f), "No finite reference reed resonance.")
    return f, x


def compensate(p, model, original_length, segments=1024):
    f, _ = reference(model, original_length)
    old = dict(p, bore_end_d=p["bore_d"])
    target = impedance(f, original_length, old, model, segments).imag
    resid = lambda L: impedance(f, L, p, model, segments).imag-target
    lo, hi = original_length, original_length*1.3
    if abs(resid(lo)) < max(1, abs(target))*1e-10:
        return lo
    require(resid(lo)*resid(hi) < 0, "No bracketed taper compensation solution.")
    for _ in range(45):
        mid = (lo+hi)/2
        if resid(lo)*resid(mid) <= 0:
            hi = mid
        else:
            lo = mid
    result = (lo+hi)/2
    require(abs(resid(result)) < max(1, abs(target))*1e-7, "Compensation converged to an impedance pole.")
    return result


def frequency(p, model, original_length, segments=1024, near=None):
    baseline, x = reference(model, original_length)
    near = near or baseline
    rp, area, zin = model["P"], model["_A"], model["_zin"]
    win = (rp["window_z0"]+rp["window_z1"])/2
    C, fr, _ = model["tongue_props"](rp["free_len_nom"], rp["tongue_t"], rp)

    def resid(f):
        k = 2*math.pi*f/rp["c"]
        Z = zin(None, area(15), x/1000, k, rp) if x > 0 else None
        Z = zin(Z, area(rp["chamber_d"]), (rp["table_end"]-win)/1000, k, rp)
        downstream = zin(impedance(f, p["channel_len"], p, model, segments),
                         area(rp["chamber_d"]), win/1000, k, rp)
        return (1/Z+1/downstream+1j*2*math.pi*f*C/(1-(f/fr)**2)).imag

    lo, hi = near*0.98, near*1.02
    require(resid(lo)*resid(hi) < 0, "No resonance near the expected fundamental.")
    for _ in range(45):
        mid = (lo+hi)/2
        if resid(lo)*resid(mid) <= 0:
            hi = mid
        else:
            lo = mid
    result = (lo+hi)/2
    require(abs(resid(result)) < 1e-12, "Resonance converged to a pole.")
    return result


def calibrate(p, model, original_length, measured_len, cents, segments=1024):
    """Length whose model pitch is `cents` below the measured print's model pitch."""
    at = lambda L, near: frequency(dict(p, channel_len=L), model, original_length, segments, near)
    measured = at(measured_len, None)
    target = measured*2**(-cents/1200)
    if abs(cents) < 1e-9:
        return measured_len, measured, target
    # March in short steps so the +/-2 % resonance bracket stays on the fundamental branch.
    step = 5.0 if cents > 0 else -5.0
    lo, f_lo = measured_len, measured
    while True:
        hi = lo+step
        require(0 < hi < 2*measured_len, "No calibrated folded length within twice the measured length.")
        f_hi = at(hi, f_lo)
        if (f_hi-target)*(f_lo-target) <= 0:
            break
        lo, f_lo = hi, f_hi
    near = f_lo
    for _ in range(45):
        mid = (lo+hi)/2
        f_mid = at(mid, near)
        if (f_mid-target)*(f_lo-target) <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return (lo+hi)/2, measured, target


def validate(p, spine, channel, part, info):
    require(channel.isValid() and part.isValid() and len(part.Solids) == 1, "Invalid folded solids.")
    require(abs(spine.Length-p["channel_len"]) < 1e-4, "Folded length mismatch.")
    require(0 <= info["ramp_chord_error"] < 0.005, "Ramp loft path approximation exceeds 0.005 mm.")
    refined = clearance(p, info["walks"], 0.5)
    require(refined >= p["wall"]-1e-3, "Refined inter-channel wall check failed.")
    require(abs(refined-info["min_wall"]) < 0.02, "Wall sampling has not converged.")
    # Measure actual cut sections rather than merely checking the profile inputs.
    max_radius_error = 0.0
    bevel_sections = 0
    previous_radius = p["bore_d"]/2
    # Shell distances inspect actual surfaces without OCC's unreliable loft-solid classification.
    boundary = Part.makeShell(part.Faces)
    samples = []
    distance = 0.0
    for edge, backwards in info["walks"]:
        count = math.ceil(edge.Length/4)
        for i in range(count):
            offset = edge.Length*(i+0.5)/count
            u = parameter_at(edge, edge.Length-offset if backwards else offset)
            s = distance+offset
            samples.append((s, edge.valueAt(u), edge.tangentAt(u)*(-1 if backwards else 1), radius_at(s, p)))
        distance += edge.Length
    for s, centre, tangent, r in samples:
        if s <= inlet_length(p)+1 or s >= spine.Length-1:
            continue
        disk = Part.Face(Part.Wire(Part.makeCircle(r+0.5, centre, tangent)))
        if info["outlet_cut"].common(disk).Area > 1e-6:
            section = channel.section(disk)
            bevel_sections += 1
        else:
            section = part.section(disk)
        require(len(section.Edges) > 0, f"Missing bore section at {s:g} mm.")
        wire = Part.Wire(Part.__sortEdges__(section.Edges))
        require(wire.isClosed(), f"Open bore section at {s:g} mm.")
        boundary_points = [point for edge in wire.Edges for point in edge.discretize(Deflection=0.001)]
        radii = [(point-centre).Length for point in boundary_points]
        require(all(abs(rr-r) < 0.005 for rr in radii),
                f"Non-round or off-centre actual bore at {s:g} mm.")
        actual_radius = sum(radii)/len(radii)
        max_radius_error = max(max_radius_error, max(abs(rr-r) for rr in radii))
        require(actual_radius >= previous_radius-0.005, "Non-monotonic actual bore diameter.")
        previous_radius = actual_radius
        normal = tangent.cross(App.Vector(1, 0, 0))
        if normal.Length < 0.1:
            normal = tangent.cross(App.Vector(0, 1, 0))
        normal.normalize()
        second = tangent.cross(normal)
        for i in range(16):
            angle = i*math.pi/8
            direction = normal*math.cos(angle)+second*math.sin(angle)
            if s < spine.Length-(p["bore_end_d"]/2+p["wall"])*math.pi/2:
                require(info["outer"].isInside(centre+direction*(r+p["wall"]-0.01), 1e-6, True),
                        f"Insufficient exterior wall at {s:g} mm.")
    for s, centre, tangent, r in info["stations"][1:-1]:
        if inlet_length(p) < s < spine.Length-(p["bore_end_d"]/2+p["wall"])*math.pi/2:
            require(boundary.distToShape(Part.Vertex(centre))[0] >= r-0.005,
                    f"Internal face or obstruction at {s:g} mm.")
    for s, centre, tangent, r in (info["stations"][0], info["stations"][-1]):
        caps = [face for face in channel.Faces if isinstance(face.Surface, Part.Plane)
                and (face.CenterOfMass-centre).Length < 1e-4]
        require(len(caps) == 1 and abs(caps[0].Area-math.pi*r*r) < 1e-4,
                "Actual channel endpoint diameter mismatch.")
        disk = Part.Face(Part.Wire(Part.makeCircle(r-0.02, centre, tangent)))
        require(part.common(disk).Area < 1e-5, "Blocked port.")
    require(2*(p["socket_bore_r"]-p["fit_clearance"]) <= 58, "Bag insertion diameter exceeds 58 mm.")
    label = info["label"]
    require(" ".join(info["label_lines"]) == " ".join(label_lines(spine.Length, p["bore_d"], p["bore_end_d"])),
            "Stale label text.")
    require(abs(label.BoundBox.ZMax-LABEL_DEPTH) < 1e-6 and abs(label.BoundBox.ZMin+0.01) < 1e-6,
            "Label depth mismatch.")
    require(abs(label.common(info["outer"]).Volume-label.Volume*LABEL_DEPTH/(LABEL_DEPTH+0.01)) < 1e-3,
            "Label leaves the bed face.")
    require(label.distToShape(info["cutter"])[0] >= LABEL_FLOOR-1e-6, "Label floor under the airway is too thin.")
    info["min_wall"] = refined
    print(f"PASS folded: {spine.Length:.5f} mm, min inter-channel wall {refined:.4f} mm, "
          f"max section radius error {max_radius_error:.5f} mm, "
          f"ramp chord error {info['ramp_chord_error']:.6f} mm, "
          f"print bounds {part.optimalBoundingBox()}")
    print(f"PASS main-bore taper under {bevel_sections} outlet chamfer sections; both ports open")
    print(f"PASS label {info['label_lines']} {LABEL_DEPTH} mm deep, {info['label_shift']:g} mm off centre, "
          f"{info['label_clearance']:.3f} mm to the airway")


def reed_tail_seal(p):
    outer_r = p["reed_tail_od"]/2+p["reed_seal_wall"]
    inner_r = p["reed_tail_od"]/2-p["reed_seal_radial_interference"]
    outer = Part.makeCylinder(outer_r, p["reed_tail_len"], App.Vector(0, 0, 0))
    inner = Part.makeCylinder(inner_r, p["reed_tail_len"]+0.002,
                              App.Vector(0, 0, -0.001))
    return outer.cut(inner).removeSplitter()


def export_mesh(doc):
    import Mesh
    import MeshPart
    mesh = MeshPart.meshFromShape(Shape=doc.Burdon.Shape, LinearDeflection=0.025,
                                 AngularDeflection=math.radians(2), Relative=False)
    require(mesh.isSolid(), "Folded mesh is not closed.")
    path = os.path.join(HERE, "burdon (Meshed).stl")
    mesh.write(path, "STL")
    with open(path, "rb") as handle:
        handle.seek(80)
        facets = struct.unpack("<I", handle.read(4))[0]
    require(os.path.getsize(path) == 84+50*facets, "Folded STL is not binary.")
    loaded = Mesh.Mesh(path)
    require(loaded.isSolid() and loaded.CountFacets == facets, "Exported STL failed its reload check.")
    doc.Mesh.Mesh = mesh
    doc.Mesh.Visibility = False
    print("EXPORTED", path, facets, "facets")

    vs = doc.VarSet
    p = {key: number(getattr(vs, key)) for key in (
        "reed_tail_od", "reed_tail_len", "reed_seal_wall",
        "reed_seal_radial_interference", "reed_seal_infill_pct",
    )}
    seal = reed_tail_seal(p)
    require(seal.isValid() and len(seal.Solids) == 1, "Invalid D reed-tail TPU seal.")
    seal_obj = doc.getObject("ReedTailSeal")
    if seal_obj is None:
        seal_obj = doc.addObject("Part::Feature", "ReedTailSeal")
    seal_obj.Label = "reed-tail-seal-D (TPU, 5% infill)"
    seal_obj.Shape = seal
    if "InfillPercent" not in seal_obj.PropertiesList:
        seal_obj.addProperty("App::PropertyFloat", "InfillPercent", "Printing",
                             "Recommended flexible-filament infill percentage.")
    seal_obj.InfillPercent = p["reed_seal_infill_pct"]
    seal_mesh = MeshPart.meshFromShape(Shape=seal, LinearDeflection=0.025,
                                      AngularDeflection=math.radians(2), Relative=False)
    require(seal_mesh.isSolid() and not seal_mesh.hasNonManifolds(), "Invalid reed-tail TPU mesh.")
    require(not seal_mesh.getSelfIntersections(), "Self-intersections: reed-tail TPU mesh.")
    seal_path = os.path.join(HERE, "reed-tail-seal-D (Meshed).stl")
    seal_mesh.write(seal_path, "STL")
    with open(seal_path, "rb") as handle:
        handle.seek(80)
        seal_facets = struct.unpack("<I", handle.read(4))[0]
    require(os.path.getsize(seal_path) == 84+50*seal_facets,
            "Reed-tail TPU STL is not binary.")
    loaded = Mesh.Mesh(seal_path)
    require(loaded.isSolid() and loaded.CountFacets == seal_facets,
            "Exported reed-tail TPU STL failed reload.")
    print("EXPORTED", os.path.basename(seal_path), seal_facets, "facets")


def main():
    action = os.environ.get("FOLDED_ACTION", "build")
    require(action in ("build", "check", "export", "test"), "Unknown FOLDED_ACTION.")
    path = os.path.join(HERE, "Burdon.FCStd")
    doc = App.openDocument(path)
    try:
        p = parameters(doc)
        model = reed_model()
        original_length = number(doc.VarSet.folded_reference_len)
        compensated = compensate(p, model, original_length)
        measured_len = number(doc.VarSet.folded_measured_len)
        measured_cents = number(doc.VarSet.folded_measured_cents)
        solved, f_measured, f_target = calibrate(p, model, original_length, measured_len, measured_cents)
        App.Console.PrintMessage(f"MODEL c={model['P']['c']:g} m/s, compensated length={compensated:.5f} mm, "
                                 f"calibrated length={solved:.5f} mm\n")
        if action == "build":
            p["channel_len"] = solved
        else:
            require(abs(p["channel_len"]-solved) < 0.01, "Rebuild folded acoustic compensation.")
        spine, channel, part, info = build(p)
        validate(p, spine, channel, part, info)
        pitch = pitch_namespace(doc, action)
        part = pitch["top_pitch"](part, "D", label_faces, info["zT"],
                                  (0, p["start_arc_r"]), info["Rd"], info["cutter"])
        baseline, _ = reference(model, original_length)
        matched = frequency(dict(p, channel_len=compensated), model, original_length)
        refined = frequency(dict(p, channel_len=compensated), model, original_length, 4096)
        error = 1200*math.log2(matched/baseline)
        convergence = 1200*math.log2(refined/matched)
        require(abs(error) < 0.1 and abs(convergence) < 0.1, "Acoustic pitch/convergence exceeds 0.1 cent.")
        built = frequency(p, model, original_length, near=f_target)
        built_fine = frequency(p, model, original_length, 4096, near=f_target)
        shift = 1200*math.log2(built/f_measured)
        residual = shift+measured_cents
        require(abs(residual) < 0.1 and abs(1200*math.log2(built_fine/built)) < 0.1,
                "Calibrated pitch/convergence exceeds 0.1 cent.")
        print(f"ACOUSTICS compensated={compensated:.5f} mm, error={error:.6f} cents, "
              f"refinement={convergence:.6f} cents")
        print(f"CALIBRATION measured {measured_cents:+.1f} cents at {measured_len:.3f} mm; "
              f"built={p['channel_len']:.5f} mm (+{p['channel_len']-measured_len:.3f} mm), "
              f"model shift={shift:.3f} cents, residual={residual:.4f} cents")
        if action in ("check", "export", "test"):
            require(abs(doc.Burdon.Shape.Volume-part.Volume) < 0.01, "Saved folded solid is stale.")
            require(abs(doc.ChannelSpine.Shape.Length-spine.Length) < 1e-4, "Saved folded spine is stale.")
        if action == "build":
            straight_volumes = {o.Name: o.Shape.Volume for o in doc.Objects
                                if o.Name.startswith("Straight") and hasattr(o, "Shape")}
            doc.VarSet.folded_channel_len = p["channel_len"]
            doc.Burdon.Shape = part
            doc.Burdon.Visibility = True
            doc.ChannelSpine.Shape = spine
            doc.ChannelSpine.Visibility = False
            for name in ("StraightAssembled", "StraightPrintLower", "StraightPrintUpper"):
                if doc.getObject(name):
                    doc.getObject(name).Visibility = False
            for key in ("Rd", "Rr", "zT", "ztip", "min_wall", "channel_len"):
                name = "derived_"+key
                if name in doc.VarSet.PropertiesList:
                    setattr(doc.VarSet, name, info[key])
            doc.Generator.Text = open(__file__).read()
            if doc.getObject("StraightGenerator"):
                with open(os.path.join(HERE, "burdon_standard.py")) as source:
                    doc.StraightGenerator.Text = source.read()
            doc.Burdon.SharedBuildParameters = json.dumps(p, sort_keys=True)
            doc.recompute()
            require(all(abs(doc.getObject(n).Shape.Volume-volume) <= 1e-9*max(1.0, volume)
                        for n, volume in straight_volumes.items()), "Straight geometry changed.")
            export_mesh(doc)
            doc.save()
            print("SAVED", path)
        elif action == "export":
            export_mesh(doc)
        elif action == "test":
            cylinder = dict(p, bore_end_d=p["bore_d"], channel_len=original_length)
            require(abs(compensate(cylinder, model, original_length)-original_length) < 1e-5,
                    "Cylindrical limiting case failed.")
            print("PASS cylinder acoustic limit")
            require(abs(calibrate(p, model, original_length, measured_len, 0)[0]-measured_len) < 1e-9,
                    "Zero calibration changed the measured length.")
            print("PASS zero-offset calibration limit")
            wide = build(dict(p, bore_d=8.2))[3]
            require(wide["label_lines"] == [f"length: {round(p['channel_len'])}mm", "d profile:", "8.2 -> 10 mm"],
                    f"Unexpected wrapped label {wide['label_lines']}.")
            require(wide["label_clearance"] >= LABEL_FLOOR, "Wrapped label floor is too thin.")
            print(f"PASS over-wide label wraps to {wide['label_lines']}, {wide['label_shift']:g} mm off centre")
            for invalid in (dict(p, channel_len=0), dict(p, bore_end_d=7), dict(p, wall=0)):
                try:
                    build(invalid)
                except ValueError as error:
                    require("Invalid folded" in str(error), f"Unexpected invalid-input error: {error}")
                else:
                    raise ValueError("Invalid folded dimensions were accepted.")
            print("PASS invalid folded dimensions rejected")
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
