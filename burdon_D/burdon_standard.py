"""Build/check/export the straight drone alongside the folded Burdon.

Run using freecadcmd; BURDON_ACTION selects build (default), check, test or export.
VarSet supplies shared inlet/seat dimensions and the straight length;
folded_channel_len independently controls the folded drone.
"""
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

PATH = os.path.join(HERE, "Burdon.FCStd")
V = App.Vector
PREFIX = "Straight"
LABEL_END_MARGIN = 5.0
LABEL_EDGE_MARGIN = 1.0


def require(condition, message):
    if not condition:
        raise ValueError(message)


def length(value):
    return value.Value if hasattr(value, "Value") else float(value)


def scalar(doc, name):
    return length(getattr(doc.StraightParameters, name))


def expression(obj, prop, value):
    obj.setExpression(prop, value)


def parameter(vs, name, kind, value, group, description):
    if name not in vs.PropertiesList:
        vs.addProperty("App::Property" + kind, name, group, description)
        setattr(vs, name, value)


def make_parameters(doc):
    p = doc.getObject("StraightParameters")
    if p is None:
        p = doc.addObject("App::VarSet", "StraightParameters")
    p.Label = "Straight drone parameters (shared acoustics: VarSet)"
    settings = [
        ("body_af", "Length", 24.0, "Body", "Hexagonal body across flats."),
        ("reed_tail_od", "Length", 9.7, "Reed seal", "Outside diameter of the rigid D reed tail."),
        ("reed_tail_len", "Length", 15.0, "Reed seal", "Length of the rigid reed tail and TPU sleeve."),
        ("reed_seal_wall", "Length", 2.0, "Reed seal", "Radial wall of the separate reed-tail sleeve."),
        ("reed_seal_radial_interference", "Length", 0.0, "Reed seal", "Radial squeeze of the sleeve ID."),
        ("reed_seal_infill_pct", "Float", 5.0, "Reed seal", "Recommended flexible-filament infill percentage."),
        ("rail_af", "Length", 2.4, "Alignment", "Male hexagonal rail across flats."),
        ("rail_clearance", "Length", 0.2, "Alignment", "TOTAL across-flats clearance, not per face."),
        ("rail_x", "Length", 10.9, "Alignment", "Rail centres either side of the bore; moved outward to clear the TPU-lined entries."),
        ("rail_y", "Length", 0.6, "Alignment", "Rail centre above the longitudinal seam."),
        ("seam_stagger", "Length", 20.0, "Alignment", "Offset between transverse seams in opposing shells."),
        ("glue_depth", "Length", 20.0, "Inserts", "Insertion of plug and tuning tube into the lower body; seal length."),
        ("glue_clearance", "Length", 0.2, "Inserts", "Legacy name: original total diametral fit allowance before the TPU seal."),
        ("connector_depth", "Length", 20.0, "Inserts", "Connector overlap beyond each staggered end seam."),
        ("slide_od", "Length", 12.0, "Tuning", "Round tuning tube outside diameter; bore is shared bore_d."),
        ("slide_clearance", "Length", 0.3, "Tuning", "Legacy fit allowance before the TPU seal."),
        ("slide_length", "Length", 70.0, "Tuning", "Tuning tube length beyond the lower body shoulder."),
        ("slide_nominal", "Length", 20.0, "Tuning", "Nominal distance between body shoulders."),
        ("slide_pull", "Length", 20.0, "Tuning", "Current shoulder separation; adjust 0 to slide_max."),
        ("slide_max", "Length", 40.0, "Tuning", "Maximum working pull, preserving 30 mm engagement."),
        ("seal_radial_growth", "Length", 2.0, "Seals", "Radial increase in each receiving bore for its separate TPU liner."),
        ("seal_radial_interference", "Length", 0.10, "Seals", "Radial compression of the free liner ID against an inserted part."),
        ("seal_infill_pct", "Float", 5.0, "Seals", "Recommended TPU infill percentage; set in the slicer."),
        ("seal_bevel", "Length", 1.0, "Seals", "45-degree internal entry bevel depth and radial expansion."),
        ("max_print_length", "Length", 230.0, "Limits", "Target maximum axial print-part length."),
        ("transport_limit", "Length", 600.0, "Limits", "Maximum length of either glued assembly."),
    ]
    had_seal_parameters = "seal_radial_growth" in p.PropertiesList
    for args in settings:
        parameter(p, *args)
    if not had_seal_parameters and abs(length(p.rail_x) - 9.0) < 1e-8:
        p.rail_x = 10.9
    derived = {
        "bore": "VarSet.bore_d",
        "seat_d": "VarSet.reed_seat_d",
        "seat_depth": "VarSet.reed_seat_depth",
        "reed_seal_od": "reed_tail_od + 2 * reed_seal_wall",
        "reed_seal_id": "reed_tail_od - 2 * reed_seal_radial_interference",
        "spigot": "2 * (VarSet.socket_bore_r - VarSet.fit_clearance)",
        "stock_depth": "VarSet.spigot_len",
        "nominal_length": "VarSet.channel_len",
        "shoulder": "(nominal_length - slide_nominal) / 2",
        "lower_length": "shoulder + slide_length",
        "upper_length": "nominal_length - shoulder - slide_nominal",
        "upper_start": "shoulder + slide_pull",
        "assembled_length": "upper_start + upper_length",
        "engagement": "slide_length - slide_pull",
        "lower_body_length": "shoulder - stock_depth",
        "connector_length": "seam_stagger + 2 * connector_depth",
        "seal_id": "slide_od - 2 * seal_radial_interference",
    }
    for name, formula in derived.items():
        parameter(p, name, "Length", 0, "Derived", "Derived from shared or straight-drone parameters.")
        expression(p, name, formula)
        p.setEditorMode(name, 1)
    doc.recompute()
    return p


def validate_parameters(doc):
    p = doc.StraightParameters
    s = lambda n: scalar(doc, n)
    require(abs(s("reed_tail_od")-9.7) < 1e-8, "Unexpected D reed-tail OD.")
    require(s("reed_tail_len") == 15, "D reed-tail sleeve must be 15 mm long.")
    require(s("reed_seal_wall") == 2, "D reed-tail sleeve needs 2 mm radial walls.")
    require(s("reed_seal_radial_interference") == 0,
            "D reed-tail sleeve must have zero nominal interference.")
    require(s("reed_seal_od") == 13.7, "Incorrect D reed-tail pocket OD.")
    require(s("reed_seal_id") == s("reed_tail_od"), "Incorrect D reed-tail sleeve ID.")
    require(s("bore") > 0, "Bore must be positive.")
    require(s("seat_d") > s("bore"), "Reed seat must be wider than the bore.")
    require(0 < s("seat_depth") < s("stock_depth") - 1, "Reed seat must end within the socket plug.")
    require(s("spigot") > s("seat_d") + 2.4, "Socket plug wall must exceed 1.2 mm.")
    require(s("slide_od") >= s("bore") + 3.2, "Tuning tube needs at least 1.6 mm wall.")
    require(0 < s("slide_clearance") <= 0.6, "Slide clearance must be positive and no more than 0.6 mm.")
    require(0 < s("glue_clearance") <= 0.4, "Glue clearance must be positive and no more than 0.4 mm.")
    require(s("seal_radial_growth") > 0, "Seal bore growth must be positive.")
    require(0 < s("seal_radial_interference") < s("slide_od")/2,
            "Seal interference must leave a positive liner opening.")
    require(abs(s("seal_bevel")-1.0) < 1e-8,
            "The internal liner bevel must be 1 mm axial and radial for 45 degrees.")
    require(s("seal_id") > s("bore") + 1.2, "TPU liner leaves insufficient wall around the acoustic bore.")
    require(0 < s("seal_infill_pct") <= 100, "Seal infill must be between 0 and 100 percent.")
    require(0 <= s("slide_pull") <= s("slide_max"), "Tuning pull is outside its working range.")
    require(0 <= s("slide_nominal") <= s("slide_max"), "Nominal pull must be within its working range.")
    require(s("slide_length") - s("slide_max") >= 25, "Tuning slide needs at least 25 mm engagement.")
    require(s("slide_nominal") + s("upper_length") > s("slide_length"), "Slide cannot extend beyond the upper pipe.")
    require(s("upper_length") > s("slide_length") + 10, "Upper pipe is too short for its tuning cavity.")
    require(s("lower_body_length") > 2*s("glue_depth") + 10, "Lower stem-entry cavities overlap.")
    require(s("glue_depth") > 10, "Stem inserts need more than 10 mm engagement.")
    require(s("connector_depth") >= 15, "Seam sleeves need at least 15 mm overlap beyond each seam.")
    require(s("connector_length") < 220, "Upright seam sleeve exceeds the print height.")
    for side in ("Lower", "Upper"):
        height = s("lower_body_length" if side == "Lower" else "upper_length")
        count = section_count(doc, side)
        if count > 1:
            spacing = height/count
            half_length = s("connector_length")/2
            end_cavity = s("glue_depth") if side == "Lower" else s("slide_length")
            require(spacing-half_length > end_cavity+1,
                    f"{side}: seam sleeve overlaps an end insert or tuning cavity.")
            require(spacing-half_length > (s("glue_depth") if side == "Lower" else 0)+1,
                    f"{side}: seam sleeve reaches the far end cavity.")
            require(count == 2 or spacing > s("connector_length")+1,
                    f"{side}: adjacent seam sleeves overlap.")
    require(s("rail_af") > 0 and s("rail_clearance") > 0, "Rail dimensions must be positive.")
    require(0 < s("rail_y") < s("rail_af")/2, "Rails must cross the seam and overlap the lower shell.")
    rail_radius = (s("rail_af")+s("rail_clearance")) / math.sqrt(3)
    inner_x = s("rail_x") - rail_radius
    cavity_radius = (s("slide_od") + max(s("slide_clearance"), s("glue_clearance")))/2 + s("seal_radial_growth")
    require(inner_x - cavity_radius >= 1.2, "Rail groove is too close to the round cavity.")
    require(s("body_af")/math.sqrt(3) - s("rail_x") - rail_radius >= 1.2,
            "Rail groove is too close to the outer side wall.")
    require(s("body_af")/2 - cavity_radius >= 1.2, "Round cavity leaves too little body wall.")
    require(s("body_af")/2 > s("rail_y")+(s("rail_af")+s("rail_clearance"))/2,
            "Rail cavity reaches the outer flat.")
    require(0 <= s("seam_stagger") < s("max_print_length")/2, "Invalid seam stagger.")
    require(s("max_print_length") <= 240, "Print-part length must leave MK4 edge clearance.")
    require(s("max_print_length") > s("seam_stagger") + 30, "Print length is too small.")
    require(max(s("stock_depth")+s("glue_depth"), s("slide_length")+s("glue_depth"))
            <= s("max_print_length"), "An insert exceeds the print length limit.")
    require(max(s("lower_length"), s("upper_length")) <= s("transport_limit"),
            "A transport assembly exceeds its length limit.")
    require(s("transport_limit") <= 600, "Transport limit cannot exceed the requested 600 mm.")
    return p


def section_count(doc, side):
    height = scalar(doc, "lower_body_length" if side == "Lower" else "upper_length")
    return max(1, math.ceil((height+scalar(doc, "seam_stagger"))/scalar(doc, "max_print_length")))


class Builder:
    def __init__(self, doc):
        self.doc = doc
        self.core = doc.addObject("App::DocumentObjectGroup", "StraightConstruction")
        self.core.Label = "Straight construction (native primitives and booleans)"
        self.parts = doc.addObject("App::DocumentObjectGroup", "StraightParts")
        self.parts.Label = "Straight drone: sections, inserts and separate TPU seals"

    def add(self, kind, name):
        obj = self.doc.addObject(kind, PREFIX + name)
        self.core.addObject(obj)
        return obj

    def cylinder(self, name, radius, height, start):
        obj = self.add("Part::Cylinder", name)
        expression(obj, "Radius", radius)
        expression(obj, "Height", height)
        expression(obj, "Placement.Base.z", start)
        return obj

    def annular(self, name, outer_radius, inner_radius, height, start):
        outer = self.cylinder(name+"Outer", outer_radius, height, start)
        inner = self.cylinder(name+"Core", inner_radius, height+" + 2 mm", start+" - 1 mm")
        return self.cut(name, outer, inner)

    def annular_bevel(self, name, outer_radius, inner_radius, height, start):
        bevel = "StraightParameters.seal_bevel"
        outer = self.cylinder(name+"Outer", outer_radius, height, start)

        mid = self.cylinder(name+"Core", inner_radius,
                            f"({height}) - ({bevel})",
                            f"({start}) + ({bevel})")
        bottom = self.add("Part::Cone", name+"BottomBevel")
        expression(bottom, "Radius1", f"({inner_radius}) + {bevel}")
        expression(bottom, "Radius2", inner_radius)
        expression(bottom, "Height", bevel)
        expression(bottom, "Placement.Base.z", start)

        core = self.boolean(name+"CoreBlank", "Fuse", mid, bottom)
        core.Refine = True
        liner = self.cut(name, outer, core)
        liner.Refine = True
        return liner

    def seal(self, name, label, outer_radius, inner_radius, height, start, split=False):
        pieces = 2 if split else 1
        for i in range(pieces):
            suffix = str(i+1) if split else ""
            piece_height = f"({height}) / 2" if split else height
            piece_start = f"({start}) + ({height}) * {i} / 2" if split else start
            obj = self.annular_bevel(name+suffix, outer_radius, inner_radius, piece_height, piece_start)
            piece_label = f"{label}-{i+1}" if split else label
            self.final(obj, piece_label, piece_start, False, insert=True, seal=True,
                       seal_length=piece_height)

    def hexagon(self, name, af, height, start, x="0 mm", y="0 mm"):
        obj = self.add("Part::Prism", name)
        obj.Polygon = 6
        expression(obj, "Circumradius", f"({af}) / sqrt(3)")
        expression(obj, "Height", height)
        for axis, value in (("x", x), ("y", y), ("z", start)):
            expression(obj, "Placement.Base."+axis, value)
        return obj

    def box(self, name, start, height, upper):
        obj = self.add("Part::Box", name)
        for prop, value in (
            ("Length", "2 * StraightParameters.body_af"),
            ("Width", "StraightParameters.body_af"),
            ("Height", height),
            ("Placement.Base.x", "-StraightParameters.body_af"),
            ("Placement.Base.y", "0 mm" if upper else "-StraightParameters.body_af"),
            ("Placement.Base.z", start),
        ):
            expression(obj, prop, value)
        return obj

    def boolean(self, name, kind, base, tool):
        obj = self.add("Part::"+kind, name)
        obj.Base, obj.Tool = base, tool
        obj.Refine = True
        return obj

    def cut(self, name, base, tool):
        return self.boolean(name, "Cut", base, tool)

    def half(self, name, shape, start, height, upper):
        box = self.box(name+"Clip", start, height, upper)
        return self.boolean(name, "Common", shape, box)

    def final(self, obj, label, start, upper, insert=False, connector=False,
              seal=False, seal_length=None):
        self.parts.addObject(obj)
        obj.Label = label
        for name, kind in (("PrintStart", "Length"), ("UpperShell", "Bool"),
                           ("Insert", "Bool"), ("Connector", "Bool"), ("Seal", "Bool")):
            obj.addProperty("App::Property"+kind, name, "Print")
        expression(obj, "PrintStart", start)
        obj.UpperShell = upper
        obj.Insert = insert
        obj.Connector = connector
        obj.Seal = seal
        if seal:
            require(seal_length is not None, f"{label}: missing seal length.")
            obj.addProperty("App::PropertyLength", "SealLength", "Seal")
            expression(obj, "SealLength", seal_length)
        return obj


def straight_label_text(doc):
    lines = folded_namespace(doc)["label_lines"](scalar(doc, "nominal_length"), scalar(doc, "bore"), scalar(doc, "bore"))
    return "   ".join(lines)


def section_label(doc, core, sign):
    """Bed-flat label cutter (flat at local y = -sign*body_af/2), centred on the section's full-hex core."""
    ns = folded_namespace(doc)
    af = scalar(doc, "body_af")
    m = App.Matrix()
    # Columns: text runs along +Z, glyph height across the flat, depth into the body.
    m.A11, m.A12, m.A13 = 0, sign, 0
    m.A21, m.A22, m.A23 = 0, 0, sign
    m.A31, m.A32, m.A33 = 1, 0, 0
    label = ns["label_cutter"]([straight_label_text(doc)],
                               App.Placement(V(0, -sign*af/2, core.Center.z), App.Rotation(m)))
    bb = label.BoundBox
    require(bb.ZLength <= core.ZLength-2*LABEL_END_MARGIN, "Straight label is longer than the section core.")
    require(bb.XLength <= af/math.sqrt(3)-2*LABEL_EDGE_MARGIN, "Straight label is wider than the bed flat.")
    return label


def section_pitch_label(doc, core, sign):
    ns = folded_namespace(doc)
    af = scalar(doc, "body_af")
    m = App.Matrix()
    m.A11, m.A12, m.A13 = 0, -sign, 0
    m.A21, m.A22, m.A23 = 0, 0, -sign
    m.A31, m.A32, m.A33 = 1, 0, 0
    return ns["label_cutter"](["D"],
                              App.Placement(V(0, sign*af/2, core.Center.z), App.Rotation(m)))


def make_geometry(doc):
    b = Builder(doc)
    p = "StraightParameters."
    for side in ("Lower", "Upper"):
        lower = side == "Lower"
        start = p+"stock_depth" if lower else p+"upper_start"
        height = p+"lower_body_length" if lower else p+"upper_length"
        count = section_count(doc, side)
        outer = b.hexagon(side+"Outer", p+"body_af", height, start)
        bore = b.cylinder(side+"Bore", p+"bore / 2", height+" + 2 mm", start+" - 1 mm")
        tube = b.cut(side+"Tube", outer, bore)
        if lower:
            for name, z in (("Plug", start), ("Tenon", p+"shoulder - "+p+"glue_depth")):
                cavity_radius = f"({p}slide_od + {p}glue_clearance) / 2 + {p}seal_radial_growth"
                tool = b.cylinder(name+"GlueCavity", cavity_radius,
                                  p+"glue_depth", z)
                tube = b.cut(name+"Socket", tube, tool)
                b.seal(name+"Seal", f"straight-lower-{name.lower()}-seal",
                       cavity_radius, p+"seal_id / 2", p+"glue_depth", z)
        else:
            cavity_radius = f"({p}slide_od + {p}slide_clearance) / 2 + {p}seal_radial_growth"
            tool = b.cylinder("SlideCavity", cavity_radius,
                              p+"slide_length", start)
            tube = b.cut("SlideSocket", tube, tool)
            b.seal("SlideSeal", "straight-upper-slide-seal", cavity_radius,
                   p+"seal_id / 2", p+"slide_length", start, split=True)
        for j in range(1, count):
            name = side+f"Connector{j}"
            sleeve_start = f"({start}) + ({height}) * {j} / {count} - {p}connector_length / 2"
            cavity_radius = f"({p}slide_od + {p}glue_clearance) / 2 + {p}seal_radial_growth"
            cavity = b.cylinder(name+"Cavity", cavity_radius,
                                p+"connector_length", sleeve_start)
            tube = b.cut(name+"Socket", tube, cavity)
            sleeve = b.cylinder(name+"Outer", p+"slide_od / 2", p+"connector_length", sleeve_start)
            through = b.cylinder(name+"Bore", p+"bore / 2", p+"connector_length + 2 mm",
                                 f"({sleeve_start}) - 1 mm")
            sleeve = b.cut(name, sleeve, through)
            b.final(sleeve, f"straight-{side.lower()}-connector-{j}", sleeve_start, False,
                    insert=True, connector=True)
            b.seal(name+"Seal", f"straight-{side.lower()}-connector-{j}-seal",
                   cavity_radius, p+"seal_id / 2", p+"connector_length", sleeve_start,
                   split=True)
        for upper in (False, True):
            name = side + ("Female" if upper else "Male")
            shell = b.half(name+"Half", tube, start, height, upper)
            for i, sign in enumerate(("-", "")):
                rail = b.hexagon(name+f"Rail{i+1}",
                                 p+"rail_af" + (" + "+p+"rail_clearance" if upper else ""),
                                 height, start, sign+p+"rail_x", p+"rail_y")
                shell = b.boolean(name+f"Keyed{i+1}", "Cut" if upper else "Fuse", shell, rail)
            for i in range(count):
                def boundary(j):
                    if j == 0:
                        return start
                    if j == count:
                        return f"({start}) + ({height})"
                    offset = "+" if upper else "-"
                    return f"({start}) + ({height}) * {j} / {count} {offset} {p}seam_stagger / 2"
                a, z = boundary(i), boundary(i+1)
                clip = b.box(name+f"SectionClip{i+1}", a, f"({z}) - ({a})", upper=False)
                expression(clip, "Width", "2 * "+p+"body_af")
                section = b.boolean(name+f"Section{i+1}", "Common", shell, clip)
        for i in range(count):
            male = doc.getObject(f"Straight{side}MaleSection{i+1}")
            female = doc.getObject(f"Straight{side}FemaleSection{i+1}")
            merged = b.boolean(side+f"JoinedSection{i+1}", "Fuse", male, female)
            overlap_start = start if i == 0 else (
                f"({start}) + ({height}) * {i} / {count} + {p}seam_stagger / 2")
            overlap_end = f"({start}) + ({height})" if i == count-1 else (
                f"({start}) + ({height}) * {i+1} / {count} - {p}seam_stagger / 2")
            clip = b.box(side+f"SolidSectionClip{i+1}", overlap_start,
                         f"({overlap_end}) - ({overlap_start})", upper=False)
            expression(clip, "Width", "2 * "+p+"body_af")
            core = b.boolean(side+f"SolidSectionCore{i+1}", "Common", tube, clip)
            merged = b.boolean(side+f"SolidSection{i+1}", "Fuse", merged, core)
            sign = -1 if i == 0 else 1
            doc.recompute()
            label = b.add("Part::Feature", side+f"Section{i+1}Label")
            label.Shape = section_label(doc, core.Shape.BoundBox, sign)
            label.addProperty("App::PropertyString", "Text", "Label")
            label.Text = straight_label_text(doc)
            merged = b.cut(side+f"BedLabeledSection{i+1}", merged, label)
            pitch = b.add("Part::Feature", side+f"Section{i+1}PitchLabel")
            pitch.Shape = section_pitch_label(doc, core.Shape.BoundBox, sign)
            pitch.addProperty("App::PropertyString", "Text", "Label")
            pitch.Text = "D"
            merged = b.cut(side+f"Section{i+1}", merged, pitch)
            print_start = start if i == 0 else (
                f"({start}) + ({height}) * {i} / {count} - {p}seam_stagger / 2")
            b.final(merged, f"straight-{side.lower()}-section-{i+1}", print_start, sign < 0)
    plug = b.cylinder("StockPlug", p+"spigot / 2", p+"stock_depth", "0 mm")
    stem = b.cylinder("StockPlugStem", p+"slide_od / 2", p+"glue_depth", p+"stock_depth")
    plug = b.boolean("StockPlugBlank", "Fuse", plug, stem)
    through = b.cylinder("StockPlugBore", p+"bore / 2",
                         p+"stock_depth + "+p+"glue_depth + 2 mm", "-1 mm")
    plug = b.cut("StockPlugThrough", plug, through)
    seat = b.cylinder("ReedSeat", p+"seat_d / 2", p+"seat_depth + 1 mm", "-1 mm")
    pocket = b.cylinder("ReedTailPocket", p+"reed_seal_od / 2",
                        p+"reed_tail_len + 1 mm", "-1 mm")
    plug = b.cut("StockPlugPocketed", plug, pocket)
    plug = b.cut("StockPlugSeated", plug, seat)
    pocket_transition = b.add("Part::Cone", "ReedTailPocketTransition")
    expression(pocket_transition, "Radius1", p+"reed_seal_od / 2")
    expression(pocket_transition, "Radius2", p+"seat_d / 2")
    expression(pocket_transition, "Height",
               f"({p}reed_seal_od - {p}seat_d) / 2")
    expression(pocket_transition, "Placement.Base.z",
               f"{p}seat_depth - ({p}reed_seal_od - {p}seat_d) / 2")
    plug = b.cut("PlugPocketTransition", plug, pocket_transition)
    cone = b.add("Part::Cone", "ReedSeatTransition")
    expression(cone, "Radius1", p+"seat_d / 2")
    expression(cone, "Radius2", p+"bore / 2")
    expression(cone, "Height", f"({p}seat_d - {p}bore) / 2")
    expression(cone, "Placement.Base.z", p+"seat_depth")
    plug = b.cut("Plug", plug, cone)
    insert_start = p+"shoulder - "+p+"glue_depth"
    insert_height = p+"slide_length + "+p+"glue_depth"
    tenon = b.cylinder("TuningTenon", p+"slide_od / 2", insert_height, insert_start)
    through = b.cylinder("TuningTenonBore", p+"bore / 2", insert_height+" + 2 mm", insert_start+" - 1 mm")
    tenon = b.cut("Tenon", tenon, through)
    for name, obj, start in (
        ("plug", plug, "0 mm"),
        ("tenon", tenon, insert_start),
    ):
        b.final(obj, f"straight-{name}", start, False, insert=True)
    doc.recompute()
    for obj in b.core.Group:
        obj.Visibility = False
    for obj in b.parts.Group:
        obj.Visibility = True
    b.parts.Visibility = False
    b.core.Visibility = False
    return b.parts


def rotation(sign):
    m = App.Matrix()
    m.A11, m.A12, m.A13 = 0, 0, 1
    m.A21, m.A22, m.A23 = sign, 0, 0
    m.A31, m.A32, m.A33 = 0, sign, 0
    return App.Rotation(m)


def make_layouts(doc, parts):
    assembled = doc.addObject("App::DocumentObjectGroup", "StraightAssembled")
    assembled.Label = "Straight drone assembled (outlet +Z, socket and reed below)"
    plates = {}
    for side in ("Lower", "Upper"):
        plate = doc.addObject("App::DocumentObjectGroup", "StraightPrint"+side)
        plate.Label = "MK4 plate: "+side.lower()+" assembly (250 x 210)"
        plates[side] = plate
    rows = {"Lower": 0, "Upper": 0}
    seal_columns = {"Lower": 0, "Upper": 0}
    for part in parts.Group:
        link = doc.addObject("App::Link", part.Name+"Assembly")
        link.setLink(part)
        link.Label = part.Label+" (assembled)"
        assembled.addObject(link)
        plate_name = "Lower" if "-lower-" in part.Label or part.Name == "StraightPlug" else "Upper"
        print_link = doc.addObject("App::Link", part.Name+"Print")
        print_link.setLink(part)
        print_link.Label = part.Label+" (print)"
        plates[plate_name].addObject(print_link)
        if part.Seal:
            print_link.Placement = App.Placement()
            column = seal_columns[plate_name] % 4
            row = seal_columns[plate_name] // 4
            print_link.Placement.Base.x = 175 + 20*column
            print_link.Placement.Base.y = 175 - 20*row
            expression(print_link, "Placement.Base.z", "-"+part.Name+".PrintStart")
            seal_columns[plate_name] += 1
        else:
            if part.Insert:
                print_link.Placement = App.Placement()
                print_link.Placement.Base.x = 25
                expression(print_link, "Placement.Base.z", "-"+part.Name+".PrintStart")
            else:
                print_link.Placement = App.Placement(V(0, 0, 0), rotation(-1 if part.UpperShell else 1))
                expression(print_link, "Placement.Base.x", "10 mm - "+part.Name+".PrintStart")
                expression(print_link, "Placement.Base.z", "StraightParameters.body_af / 2")
            print_link.Placement.Base.y = 20 + 32*rows[plate_name]
            rows[plate_name] += 1
        print_link.Visibility = True
        link.Visibility = True
        if App.GuiUp:
            color = ((0.15, 0.68, 0.58) if part.Seal else
                     (0.72, 0.85, 0.93) if plate_name == "Lower" else (0.71, 0.86, 0.76))
            part.ViewObject.ShapeColor = color
    assembled.Visibility = True
    for plate in plates.values():
        plate.Visibility = False
    doc.recompute()


def folded_namespace(doc):
    source = ast.parse(doc.Generator.Text)
    require(isinstance(source.body[-1], ast.If), "Unrecognised embedded folded generator entry point.")
    source.body.pop()
    ns = {"__name__": "burdon_folded_library"}
    exec(compile(source, "embedded burdon_gen.py", "exec"), ns)
    return ns


def sync_folded(doc):
    ns = folded_namespace(doc)
    defaults = ns["P"]
    current = {key: length(getattr(doc.VarSet, "folded_channel_len"
                                  if key == "channel_len" and "folded_channel_len" in doc.VarSet.PropertiesList
                                  else key)) for key in defaults}
    current["turns"] = int(current["turns"])
    obj = doc.Burdon
    saved = json.loads(obj.SharedBuildParameters) if "SharedBuildParameters" in obj.PropertiesList else defaults
    if saved != current:
        spine, channel, shape, info = ns["build"](current)
        if doc.getObject("PitchLabelGenerator") is None:
            raise ValueError("Build the folded drone to embed its pitch label generator.")
        pitch = {"__name__": "pitch_label_library"}
        exec(compile(doc.PitchLabelGenerator.Text, "embedded pitch_labels.py", "exec"), pitch)
        shape = pitch["top_pitch"](shape, "D", ns["label_faces"], info["zT"],
                                   (0, current["start_arc_r"]), info["Rd"], info["cutter"])
        require(shape.isValid() and len(shape.Solids) == 1, "Rebuilt folded Burdon is not a valid single solid.")
        require(info["min_wall"] >= current["wall"]-1e-4, "Rebuilt folded Burdon has insufficient channel separation.")
        obj.Shape = shape
        doc.ChannelSpine.Shape = spine
        for key in ("Rd", "Rr", "zT", "ztip", "min_wall", "channel_len"):
            prop = "derived_"+key
            if prop in doc.VarSet.PropertiesList:
                setattr(doc.VarSet, prop, info[key] if key in info else spine.Length)
        if doc.getObject("Mesh"):
            doc.Mesh.Visibility = False
    if "SharedBuildParameters" not in obj.PropertiesList:
        obj.addProperty("App::PropertyString", "SharedBuildParameters", "Generator")
    obj.SharedBuildParameters = json.dumps(current, sort_keys=True)


def build(doc):
    make_parameters(doc)
    validate_parameters(doc)
    for obj in reversed(list(doc.Objects)):
        if obj.Name.startswith(PREFIX) and obj.Name != "StraightParameters":
            doc.removeObject(obj.Name)
    sync_folded(doc)
    parts = make_geometry(doc)
    make_layouts(doc, parts)
    source = doc.addObject("App::TextDocument", "StraightGenerator")
    source.Label = "generator (burdon_standard.py)"
    with open(__file__, encoding="utf-8") as handle:
        source.Text = handle.read()
    for name in ("Burdon", "ChannelSpine", "Mesh"):
        doc.getObject(name).Visibility = False
    doc.recompute()


def shape(obj):
    return Part.getShape(obj)


def compound(parts):
    return Part.makeCompound([shape(obj) for obj in parts])


def check_overhangs(doc):
    label_depth = folded_namespace(doc)["LABEL_DEPTH"]
    for plate in (doc.StraightPrintLower, doc.StraightPrintUpper):
        for link in plate.Group:
            item = shape(link)
            for face in item.Faces:
                # Bed-face label pockets only bridge their 0.4 mm depth.
                if face.BoundBox.ZMax < label_depth+0.02:
                    continue
                if link.LinkedObject.Insert and isinstance(face.Surface, Part.Plane):
                    continue
                points, triangles = face.tessellate(0.05)
                flagged = 0.0
                internal_crown = isinstance(face.Surface, (Part.Cylinder, Part.Cone))
                for a, b, c in triangles:
                    pa, pb, pc = points[a], points[b], points[c]
                    normal = (pb-pa).cross(pc-pa)
                    size = normal.Length
                    if size < 1e-12:
                        continue
                    centre = (pa+pb+pc)/3
                    # Analytic normals avoid coarse cone facets overstating the roof slope.
                    outward = face.normalAt(*face.Surface.parameter(centre))
                    if outward.z < -math.sin(math.radians(45.5)):
                        flagged += size/2
                        if internal_crown:
                            axis = face.Surface.Axis
                            location = centre-face.Surface.Center
                            radial = location-axis*location.dot(axis)
                            internal_crown = outward.dot(radial) < 0
                require(flagged <= 0.1 or internal_crown,
                        f"{link.Label}: unexpected >45-degree overhang on {type(face.Surface).__name__}.")
            if not link.LinkedObject.Insert:
                require(any(abs(f.BoundBox.ZMin-label_depth) < 1e-6 and abs(f.BoundBox.ZMax-label_depth) < 1e-6
                            for f in item.Faces), f"{link.Label}: label is not on the bed face.")
            print(f"PASS {link.LinkedObject.Label}: no steep exterior overhang; round bore crowns allowed")


def check_connectors(doc, parts):
    for side in ("Lower", "Upper"):
        start = scalar(doc, "stock_depth" if side == "Lower" else "upper_start")
        height = scalar(doc, "lower_body_length" if side == "Lower" else "upper_length")
        count = section_count(doc, side)
        sleeves = [obj for obj in parts if obj.Connector and f"-{side.lower()}-" in obj.Label]
        require(len(sleeves) == count-1, f"{side}: expected one sleeve per staggered seam pair.")
        shells = compound([obj for obj in parts if not obj.Insert and f"-{side.lower()}-" in obj.Label])
        for j in range(1, count):
            sleeve = doc.getObject(f"Straight{side}Connector{j}")
            seals = [doc.getObject(f"Straight{side}Connector{j}Seal{i}") for i in (1, 2)]
            seal_shape = Part.makeCompound([seal.Shape for seal in seals])
            centre = start+height*j/count
            z0 = centre-scalar(doc, "connector_length")/2
            r = scalar(doc, "slide_od")/2
            bore = scalar(doc, "bore")/2
            ideal = Part.makeCylinder(r, scalar(doc, "connector_length"), V(0, 0, z0)).cut(
                Part.makeCylinder(bore, scalar(doc, "connector_length"), V(0, 0, z0)))
            require(ideal.cut(sleeve.Shape).Volume + sleeve.Shape.cut(ideal).Volume < 1e-6,
                    f"{sleeve.Label}: not a continuous full-round sleeve with the shared bore.")
            outer_r = scalar(doc, "glue_clearance")/2 + r + scalar(doc, "seal_radial_growth")
            inner_r = scalar(doc, "seal_id")/2
            bevel = scalar(doc, "seal_bevel")
            liner = Part.makeCylinder(outer_r, scalar(doc, "connector_length"), V(0, 0, z0))
            cores = []
            for piece in range(2):
                ps = z0+piece*scalar(doc, "connector_length")/2
                ph = scalar(doc, "connector_length")/2
                core = Part.makeCylinder(inner_r, ph-bevel, V(0, 0, ps+bevel))
                core = core.fuse(Part.makeCone(inner_r+bevel, inner_r, bevel, V(0, 0, ps)))
                cores.append(core)
            liner = liner.cut(cores[0]).cut(cores[1])
            require(seal_shape.cut(liner).Volume + liner.cut(seal_shape).Volume < 1e-6,
                    f"{sleeve.Label}: two TPU sections do not span the full connector pocket.")
            for seam in (centre-scalar(doc, "seam_stagger")/2, centre+scalar(doc, "seam_stagger")/2):
                require(seam-z0 >= scalar(doc, "connector_depth")-1e-6
                        and z0+scalar(doc, "connector_length")-seam >= scalar(doc, "connector_depth")-1e-6,
                        f"{sleeve.Label}: insufficient overlap past a staggered seam.")
                gap = Part.makeBox(100, 100, 0.4, V(-50, -50, seam-0.2))
                gapped = shells.cut(gap).fuse(sleeve.Shape).fuse(seal_shape)
                ring = Part.makeCylinder(r, 0.4, V(0, 0, seam-0.2)).cut(
                    Part.makeCylinder(bore, 0.4, V(0, 0, seam-0.2)))
                require(ring.cut(gapped).Volume < 1e-6,
                        f"{sleeve.Label}: connector and TPU liner do not seal a simulated 0.4 mm end gap.")
            cavity = doc.getObject(f"Straight{side}Connector{j}Cavity")
            expected_growth = scalar(doc, "glue_clearance") + 2*scalar(doc, "seal_radial_growth")
            require(abs(2*(cavity.Radius.Value-r)-expected_growth) < 1e-8,
                    f"{sleeve.Label}: incorrect expanded connector pocket.")
            require(abs(cavity.Radius.Value-(r+scalar(doc, "glue_clearance")/2
                                              +scalar(doc, "seal_radial_growth"))) < 1e-8,
                    f"{sleeve.Label}: TPU liner outer radius does not match the pocket.")
            print(f"PASS {sleeve.Label}: two-piece full-length TPU liner, {scalar(doc, 'connector_depth'):g} mm minimum "
                  "overlap, simulated 0.4 mm end gaps bridged")


def check_end_seals(doc):
    p = doc.StraightParameters
    expected = (
        ("StraightPlugSeal", "StraightPlugGlueCavity", scalar(doc, "stock_depth"), scalar(doc, "glue_depth")),
        ("StraightTenonSeal", "StraightTenonGlueCavity",
         scalar(doc, "shoulder")-scalar(doc, "glue_depth"), scalar(doc, "glue_depth")),
        ("StraightSlideSeal1", "StraightSlideCavity", scalar(doc, "upper_start"),
         scalar(doc, "slide_length")/2),
        ("StraightSlideSeal2", "StraightSlideCavity",
         scalar(doc, "upper_start")+scalar(doc, "slide_length")/2, scalar(doc, "slide_length")/2),
    )
    for seal_name, cavity_name, start, seal_length in expected:
        seal = doc.getObject(seal_name)
        cavity = doc.getObject(cavity_name)
        require(abs(length(seal.SealLength)-seal_length) < 1e-8,
                f"{seal.Label}: does not span the full receiving-bore length.")
        inner_r = scalar(doc, "seal_id")/2
        bevel = scalar(doc, "seal_bevel")
        inner_profile = Part.makeCylinder(inner_r, seal_length-bevel, V(0, 0, start+bevel))
        inner_profile = inner_profile.fuse(
            Part.makeCone(inner_r+bevel, inner_r, bevel, V(0, 0, start)))
        expected_shape = Part.makeCylinder(cavity.Radius.Value, seal_length, V(0, 0, start)).cut(
            inner_profile)
        require(seal.Shape.cut(expected_shape).Volume + expected_shape.cut(seal.Shape).Volume < 1e-6,
                f"{seal.Label}: dimensions do not match its receiving bore and insert.")
        print(f"PASS {seal.Label}: full {seal_length:g} mm entry length, "
              f"Ø{scalar(doc, 'seal_id'):g} mm free ID")


def check(doc):
    validate_parameters(doc)
    doc.recompute()
    require("SharedBuildParameters" in doc.Burdon.PropertiesList, "Run build before checking the straight drone.")
    for key, value in json.loads(doc.Burdon.SharedBuildParameters).items():
        prop = ("folded_channel_len" if key == "channel_len" and
                "folded_channel_len" in doc.VarSet.PropertiesList else key)
        require(abs(length(getattr(doc.VarSet, prop))-value) < 1e-8,
                f"Shared parameter {key} has changed: run build to synchronise the folded Burdon.")
    folded_length = getattr(doc.VarSet, "folded_channel_len", doc.VarSet.channel_len)
    require(abs(doc.ChannelSpine.Shape.Length-length(folded_length)) < 1e-4,
            "Folded centreline does not match the shared length.")
    for obj in doc.Objects:
        if obj.Name.startswith(PREFIX):
            require(not obj.State or "Invalid" not in obj.State, f"{obj.Name}: {obj.State}")
    parts = list(doc.StraightParts.Group)
    connector_count = sum(section_count(doc, side)-1 for side in ("Lower", "Upper"))
    expected_seals = 4 + 2*connector_count
    require(len(parts) == sum(2*section_count(doc, side)-1 for side in ("Lower", "Upper"))+2+expected_seals,
            "Expected body sections, seam connectors, inserts and TPU seal sections.")
    seals = [obj for obj in parts if obj.Seal]
    require(len(seals) == expected_seals, "Missing TPU seal sections.")
    require(abs(scalar(doc, "seal_id") -
                (scalar(doc, "slide_od")-2*scalar(doc, "seal_radial_interference"))) < 1e-8,
            "Incorrect free TPU seal ID.")
    inserts = [obj for obj in parts if obj.Insert and not obj.Connector and not obj.Seal]
    require({obj.Name for obj in inserts} == {"StraightPlug", "StraightTenon"},
            "Expected one whole socket plug and one whole tuning tenon.")
    for obj in parts:
        require(obj.Shape.isValid() and len(obj.Shape.Solids) == 1, f"{obj.Label}: invalid or disconnected part.")
    text = straight_label_text(doc)
    depth = folded_namespace(doc)["LABEL_DEPTH"]
    for obj in parts:
        if obj.Insert:
            continue
        label = doc.getObject(obj.Name+"Label")
        pitch = doc.getObject(obj.Name+"PitchLabel")
        solid = doc.getObject(obj.Name.replace("Section", "SolidSection"))
        require(label is not None and label.Text == text, f"{obj.Label}: label is missing or stale; run build.")
        require(pitch is not None and pitch.Text == "D", f"{obj.Label}: pitch label is missing; run build.")
        removed = solid.Shape.Volume-obj.Shape.Volume
        require(abs(removed-(label.Shape.Volume+pitch.Shape.Volume)*depth/(depth+0.01)) < 1e-3,
                f"{obj.Label}: labels are not fully engraved into the flats.")
        print(f"PASS {obj.Label}: '{text}' engraved {depth:g} mm deep ({removed:.1f} mm3)")
    insert_seal_pairs = {
        frozenset(("StraightPlug", "StraightPlugSeal")),
        frozenset(("StraightTenon", "StraightTenonSeal")),
        frozenset(("StraightTenon", "StraightSlideSeal1")),
        frozenset(("StraightTenon", "StraightSlideSeal2")),
    }
    insert_seal_pairs.update(
        frozenset((f"Straight{side}Connector{j}", f"Straight{side}Connector{j}Seal{i}"))
        for side in ("Lower", "Upper")
        for j in range(1, section_count(doc, side))
        for i in (1, 2)
    )
    for plate_name in ("Lower", "Upper"):
        plate = doc.getObject("StraightPrint"+plate_name)
        shapes = []
        for link in plate.Group:
            item = shape(link)
            bb = item.BoundBox
            require(bb.XMin >= 4 and bb.XMax <= 246 and bb.YMin >= 4 and bb.YMax <= 206,
                    f"{link.Label}: does not fit MK4 plate with 4 mm edge allowance: {bb}")
            require(abs(bb.ZMin) < 1e-6 and bb.ZMax < 220, f"{link.Label}: not on bed or exceeds build height.")
            if link.LinkedObject.Insert:
                require((link.Placement.Rotation.multVec(V(0, 0, 1))-V(0, 0, 1)).Length < 1e-8,
                        f"{link.Label}: insert must print upright.")
                if link.LinkedObject.Seal:
                    expected_height = length(link.LinkedObject.SealLength)
                else:
                    expected_height = (scalar(doc, "connector_length") if link.LinkedObject.Connector
                                       else scalar(doc, "glue_depth") + scalar(
                                           doc, "stock_depth" if link.LinkedObject.Name == "StraightPlug"
                                           else "slide_length"))
                require(abs(bb.ZLength-expected_height) < 1e-6, f"{link.Label}: wrong upright height.")
            bed_contact = item.common(Part.makeBox(250, 210, 0.05)).Volume / 0.05
            require(bed_contact > 10, f"{link.Label}: inadequate bed contact.")
            for other in shapes:
                require(item.distToShape(other)[0] >= 3, "Print parts need at least 3 mm separation.")
            shapes.append(item)
        print(f"PASS {plate.Label}: {len(plate.Group)} parts, each on bed, >=4 mm edge margin")
    lower = [obj for obj in parts if "-lower-" in obj.Label or obj.Name in ("StraightPlug", "StraightTenon")]
    upper = [obj for obj in parts if "-upper-" in obj.Label]
    for label, objs, expected in (
        ("lower", lower, scalar(doc, "lower_length")),
        ("upper", upper, scalar(doc, "upper_length")),
    ):
        combined = compound(objs)
        require(abs(combined.BoundBox.ZLength-expected) < 1e-6, f"{label}: wrong transport length.")
        require(combined.BoundBox.ZLength <= 600, f"{label}: exceeds 600 mm transport length.")
        for solid in combined.Solids[1:]:
            require(solid.isValid(), f"{label}: invalid component.")
        visited = {0}
        while True:
            neighbours = {
                j for i in visited for j in range(len(objs))
                if j not in visited and objs[i].Shape.distToShape(objs[j].Shape)[0] <= 0.21
            }
            if not neighbours:
                break
            visited.update(neighbours)
        require(len(visited) == len(objs), f"{label}: a component cannot be reached across the glue seams.")
        print(f"PASS {label} glue-free sealed assembly length: {expected:.3f} mm")
    for i, a in enumerate(parts):
        for b in parts[i+1:]:
            pair = frozenset((a.Name, b.Name))
            overlap = a.Shape.common(b.Shape).Volume
            if pair in insert_seal_pairs:
                require(overlap > 1e-5, f"{a.Label} / {b.Label}: expected TPU compression is missing.")
            else:
                require(overlap < 1e-5, f"Assembly collision: {a.Label} / {b.Label}")
    all_parts = compound(parts)
    bore = scalar(doc, "bore")/2
    probe = Part.makeCylinder(bore-0.01, scalar(doc, "assembled_length")-0.02, V(0, 0, 0.01))
    require(all_parts.common(probe).Volume < 1e-5, "Bore is obstructed.")
    require(abs(all_parts.BoundBox.ZLength-scalar(doc, "assembled_length")) < 1e-6, "Wrong assembled length.")
    require(abs(scalar(doc, "bore")-length(doc.VarSet.bore_d)) < 1e-9, "Shared bore mismatch.")
    require(abs(scalar(doc, "nominal_length")-length(doc.VarSet.channel_len)) < 1e-9, "Shared length mismatch.")
    require(abs(scalar(doc, "spigot")-2*length(doc.VarSet.socket_bore_r-doc.VarSet.fit_clearance)) < 1e-9,
            "Shared socket interface mismatch.")
    for side in ("Lower", "Upper"):
        for rail in (1, 2):
            male = doc.getObject(f"Straight{side}MaleRail{rail}")
            female = doc.getObject(f"Straight{side}FemaleRail{rail}")
            actual = female.Circumradius.Value*math.sqrt(3)-male.Circumradius.Value*math.sqrt(3)
            require(abs(actual-scalar(doc, "rail_clearance")) < 1e-8, "Rail across-flats clearance mismatch.")
            # Polygon apothem controls normal face clearance, irrespective of OCC face ordering.
            normal_gap = (female.Circumradius.Value-male.Circumradius.Value)*math.sqrt(3)/2
            require(abs(normal_gap-scalar(doc, "rail_clearance")/2) < 1e-8, "Wrong rail face clearance.")
            actual_shell = doc.getObject(f"Straight{side}FemaleKeyed2").Shape
            cx, cy = male.Placement.Base.x, male.Placement.Base.y
            z = male.Placement.Base.z + male.Height.Value/2
            radius = male.Circumradius.Value
            for angle in (30, 90, 150):
                normal = V(math.cos(math.radians(angle)), math.sin(math.radians(angle)), 0)
                point = V(cx, cy, z) + normal*(radius*math.sqrt(3)/2)
                measured = actual_shell.distToShape(Part.Vertex(point))[0]
                require(abs(measured-normal_gap) < 1e-6,
                        f"{side} rail {rail}: actual groove face clearance is {measured:g} mm.")
    original_pull = scalar(doc, "slide_pull")
    original_interference = scalar(doc, "seal_radial_interference")
    try:
        for pull in (0, scalar(doc, "slide_nominal"), scalar(doc, "slide_max")):
            doc.StraightParameters.slide_pull = pull
            doc.recompute()
            require(scalar(doc, "engagement") >= 25, "Insufficient tuning-joint engagement.")
            lower_rigid = compound([obj for obj in lower if not obj.Seal])
            upper_rigid = compound([obj for obj in upper if not obj.Seal])
            require(lower_rigid.common(upper_rigid).Volume < 1e-5, "Tuning joint rigid-part collision.")
            slide_seal = Part.makeCompound([
                doc.StraightSlideSeal1.Shape, doc.StraightSlideSeal2.Shape])
            tenon = doc.StraightTenon.Shape
            overlap_start = scalar(doc, "upper_start")
            overlap_length = scalar(doc, "engagement")
            piece_length = scalar(doc, "slide_length")/2
            bevel = scalar(doc, "seal_bevel")
            inner_r = scalar(doc, "seal_id")/2
            outer_r = doc.StraightSlideCavity.Radius.Value
            outer = Part.makeCylinder(outer_r, scalar(doc, "slide_length"),
                                      V(0, 0, overlap_start))
            core_profile = []
            for piece in range(2):
                ps = overlap_start+piece*piece_length
                pe = ps+piece_length
                core = Part.makeCylinder(inner_r, piece_length-bevel, V(0, 0, ps+bevel))
                core = core.fuse(Part.makeCone(inner_r+bevel, inner_r, bevel, V(0, 0, ps)))
                core_profile.append(core)
            expected_liner = outer.cut(core_profile[0]).cut(core_profile[1])
            overlap_clip = Part.makeBox(100, 100, overlap_length, V(-50, -50, overlap_start))
            expected_contact = expected_liner.common(overlap_clip).common(tenon)
            contact = slide_seal.common(tenon)
            require(contact.cut(expected_contact).Volume + expected_contact.cut(contact).Volume < 1e-6,
                    "Tuning liner compression does not match the slide engagement.")
            print(f"PASS tuning pull {pull:g} mm: engagement {scalar(doc, 'engagement'):g} mm")
        doc.StraightParameters.seal_radial_interference = original_interference + 0.05
        doc.recompute()
        require(abs(doc.StraightPlugSealCore.Radius.Value -
                    (scalar(doc, "slide_od")/2-original_interference-0.05)) < 1e-8,
                "TPU interference edit did not propagate to the liner.")
        print("PASS TPU interference edit updates the liner ID")
    finally:
        doc.StraightParameters.slide_pull = original_pull
        doc.StraightParameters.seal_radial_interference = original_interference
        doc.recompute()
    print(f"PASS shared bore {2*bore:g} mm; nominal length {scalar(doc, 'nominal_length'):g} mm")
    print(f"PASS hex rails: {scalar(doc, 'rail_af'):g} mm AF, "
          f"{scalar(doc, 'rail_clearance'):g} mm TOTAL clearance at ±{scalar(doc, 'rail_x'):g} mm")
    check_end_seals(doc)
    check_connectors(doc, parts)
    check_overhangs(doc)


def export(doc):
    import MeshPart

    check(doc)
    for plate in (doc.StraightPrintLower, doc.StraightPrintUpper):
        for link in plate.Group:
            item = shape(link)
            mesh = MeshPart.meshFromShape(Shape=item, LinearDeflection=0.025,
                                          AngularDeflection=math.radians(2), Relative=False)
            require(mesh.isSolid(), f"{link.Label}: mesh is not closed.")
            path = os.path.join(HERE, link.LinkedObject.Label+" (Meshed).stl")
            mesh.write(path, "STL")
            with open(path, "rb") as handle:
                handle.seek(80)
                facets = struct.unpack("<I", handle.read(4))[0]
            require(os.path.getsize(path) == 84+50*facets, f"{link.Label}: STL is not binary.")
            print(f"EXPORTED {os.path.basename(path)} ({facets} facets)")
    outer_r = scalar(doc, "reed_seal_od")/2
    inner_r = scalar(doc, "reed_seal_id")/2
    length_ = scalar(doc, "reed_tail_len")
    outer = Part.makeCylinder(outer_r, length_, V(0, 0, 0))
    inner = Part.makeCylinder(inner_r, length_+0.002, V(0, 0, -0.001))
    seal = outer.cut(inner).removeSplitter()
    require(seal.isValid() and len(seal.Solids) == 1, "Invalid D reed-tail TPU sleeve.")
    mesh = MeshPart.meshFromShape(Shape=seal, LinearDeflection=0.025,
                                  AngularDeflection=math.radians(2), Relative=False)
    require(mesh.isSolid() and not mesh.hasNonManifolds(), "Invalid reed-tail TPU mesh.")
    require(not mesh.getSelfIntersections(), "Self-intersections: reed-tail TPU mesh.")
    path = os.path.join(HERE, "reed-tail-seal-D (Meshed).stl")
    mesh.write(path, "STL")
    with open(path, "rb") as handle:
        handle.seek(80)
        facets = struct.unpack("<I", handle.read(4))[0]
    require(os.path.getsize(path) == 84+50*facets, "Reed-tail TPU STL is not binary.")
    print(f"EXPORTED {os.path.basename(path)} ({facets} facets)")


def regression_test(doc):
    check(doc)
    old_length = length(doc.VarSet.channel_len)
    old_bore = length(doc.VarSet.bore_d)
    old_volume = doc.Burdon.Shape.Volume
    old_folded_length = doc.ChannelSpine.Shape.Length
    doc.VarSet.channel_len = old_length+4
    doc.VarSet.bore_d = old_bore+0.2
    doc.StraightParameters.rail_clearance = 0.24
    doc.recompute()
    require(abs(doc.StraightLowerBore.Radius.Value-(old_bore+0.2)/2) < 1e-8,
            "Shared bore edit did not propagate through native expressions.")
    require(abs(scalar(doc, "nominal_length")-(old_length+4)) < 1e-8,
            "Shared length edit did not propagate through native expressions.")
    build(doc)
    check(doc)
    if "folded_channel_len" in doc.VarSet.PropertiesList:
        require(abs(doc.ChannelSpine.Shape.Length-old_folded_length) < 1e-4,
                "Straight length edit changed the independent folded length.")
    require(abs(doc.Burdon.Shape.Volume-old_volume) > 0.01, "Shared edits did not rebuild the folded Burdon.")
    for prop, invalid, expected in (
        ("slide_pull", scalar(doc, "slide_max")+1, "Tuning pull"),
        ("rail_clearance", -0.1, "Rail dimensions"),
        ("transport_limit", 400, "transport assembly"),
        ("connector_depth", 5, "Seam sleeves"),
        ("seal_radial_interference", 0, "Seal interference"),
    ):
        saved = getattr(doc.StraightParameters, prop)
        try:
            setattr(doc.StraightParameters, prop, invalid)
            doc.recompute()
            rejected = False
            try:
                validate_parameters(doc)
            except ValueError as error:
                require(expected in str(error), f"Unexpected validation error: {error}")
                rejected = True
            require(rejected, f"Invalid {prop} was accepted.")
        finally:
            setattr(doc.StraightParameters, prop, saved)
            doc.recompute()
        print(f"PASS invalid {prop} rejected")
    print("PASS shared-parameter/rail-clearance regression (in memory only; document not saved)")


def main():
    action = os.environ.get("BURDON_ACTION", "build")
    require(action in ("build", "check", "test", "export"), "BURDON_ACTION must be build, check, test or export.")
    doc = App.openDocument(PATH)
    try:
        if action == "build":
            build(doc)
            check(doc)
            doc.recompute()
            doc.save()
            print("SAVED", PATH)
        elif action == "check":
            check(doc)
        elif action == "test":
            regression_test(doc)
        else:
            export(doc)
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
