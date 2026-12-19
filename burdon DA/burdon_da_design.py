"""Solve the DA bore profiles and lengths with the upper-D drone's paired reed model."""
import json
import math
import os
import sys

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, HERE)
from burdon_da_build import DESIGN, ROOT, VOICES, namespace, require, sources

# A and upper-D taper is the diameter difference divided by the mean diameter.
BASELINE_TAPER = {"D": 0.02, "A": 0.10, "U": 0.10}
A_TAPER = 0.15
TARGET_TAPER = 0.20
D_INLET_FACTOR = 0.97
D_OUTLET_FACTOR = 1.02
A_SHIFT_CENTS = -100.0
U_RATIO_TO_A = 4/3


def model():
    path = os.path.join(ROOT, "burdon_D_168Hz", "Burdon.FCStd")
    doc = App.openDocument(path)
    try:
        ac = namespace(doc.AcousticGenerator.Text, path)
        reference = json.loads(doc.Reference.Text)
        a_model, d_model = ac["paired_models"](doc.ReedGeometryGenerator.Text, reference)
    finally:
        App.closeDocument(doc.Name)
    return ac, a_model, d_model


def tapered(p, mean, taper):
    return dict(p, bore_d=mean*(1-taper/2), bore_end_d=mean*(1+taper/2))


def cents(f, reference):
    return 1200*math.log2(f/reference)


def length_for(ac, p, m, target, lo, hi, steps=200):
    points = [lo+(hi-lo)*i/steps for i in range(steps+1)]
    values = [ac["residual"](target, dict(p, channel_len=x), m) for x in points]
    roots = []
    for i in range(steps):
        if values[i]*values[i+1] < 0:
            x = ac["bisect"](lambda v: ac["residual"](target, dict(p, channel_len=v), m),
                             points[i], points[i+1])
            if abs(cents(ac["fundamental"](dict(p, channel_len=x), m), target)) < 0.05:
                roots.append(x)
    require(roots, "No channel length reaches the target pitch.")
    return min(roots, key=lambda x: abs(x-p["channel_len"]))


def baseline_design(src):
    ac, mA, mD = model()
    D, A, U = src["D"], src["A"], src["U"]
    fD, fA = ac["fundamental"](D, mD), ac["fundamental"](A, mA)
    d = dict(D, bore_d=D["bore_d"]*(1-BASELINE_TAPER["D"]/2),
             bore_end_d=D["bore_end_d"]*(1+BASELINE_TAPER["D"]/2))
    d["channel_len"] = length_for(ac, d, mD, fD, 0.9*D["channel_len"], 1.1*D["channel_len"])
    require(abs(A["bore_d"]-A["bore_end_d"]) < 1e-9, "Source A bore is not constant.")
    a = tapered(A, A["bore_d"], BASELINE_TAPER["A"])
    a_target = fA*2**(A_SHIFT_CENTS/1200)
    a["channel_len"] = length_for(ac, a, mA, a_target, 0.95*A["channel_len"], 1.25*A["channel_len"])
    fa = ac["fundamental"](a, mA)
    resistance = ac["resistance"](a, mA["P"])
    u_target = fa*U_RATIO_TO_A

    def at_length(length):
        def excess(mean):
            return ac["resistance"](dict(tapered(U, mean, BASELINE_TAPER["U"]), channel_len=length),
                                    mA["P"])-resistance
        mean = ac["bisect"](excess, 2.0, (U["reed_seat_d"]-1e-4)/(1+BASELINE_TAPER["U"]/2))
        return dict(tapered(U, mean, BASELINE_TAPER["U"]), channel_len=length)

    lo, hi, steps = 0.25*a["channel_len"], a["channel_len"], 128
    points = [lo+(hi-lo)*i/steps for i in range(steps+1)]
    values = [ac["residual"](u_target, at_length(x), mA) for x in points]
    roots = []
    for i in range(steps):
        if values[i]*values[i+1] < 0:
            x = ac["bisect"](lambda v: ac["residual"](u_target, at_length(v), mA),
                             points[i], points[i+1])
            if abs(cents(ac["fundamental"](at_length(x), mA), u_target)) < 0.05:
                roots.append(x)
    require(roots, "No equal-resistance upper-D length reaches a fourth above A.")
    u = at_length(min(roots))
    voices = dict(D=d, A=a, U=u)
    acoustics = dict(
        model="burdon_D_168Hz paired reed model (A reed for A and upper D, D reed for D)",
        D=dict(source_hz=fD, hz=ac["fundamental"](d, mD), cents_from_source=0.0),
        A=dict(source_hz=fA, hz=fa, target_cents_from_source=A_SHIFT_CENTS,
               resistance_source=ac["resistance"](A, mA["P"]), resistance=resistance),
        U=dict(hz=ac["fundamental"](u, mA), target_ratio_to_A=U_RATIO_TO_A,
               resistance=ac["resistance"](u, mA["P"])))
    acoustics["D"]["cents_from_source"] = cents(acoustics["D"]["hz"], fD)
    acoustics["A"]["cents_from_source"] = cents(fa, fA)
    acoustics["U"]["cents_from_fourth"] = cents(acoustics["U"]["hz"], u_target)
    return dict(voices={v: voices[v] for v in VOICES}, acoustics=acoustics)


def previous_design(src):
    baseline = baseline_design(src)
    ac, mA, mD = model()
    D, A = src["D"], src["A"]
    previous = baseline["voices"]
    d = dict(D, bore_d=D["bore_d"]*D_INLET_FACTOR,
             bore_end_d=D["bore_end_d"]*D_OUTLET_FACTOR)
    fD = ac["fundamental"](previous["D"], mD)
    d["channel_len"] = length_for(ac, d, mD, fD, 0.9*D["channel_len"], 1.1*D["channel_len"])
    target_frequency = ac["fundamental"](previous["A"], mA)
    target_resistance = ac["resistance"](previous["A"], mA["P"])

    def at_length(length):
        def excess(mean):
            candidate = dict(tapered(A, mean, A_TAPER), channel_len=length)
            return ac["resistance"](candidate, mA["P"])-target_resistance
        mean = ac["bisect"](excess, 2.0, (A["reed_seat_d"]-1e-4)/(1+A_TAPER/2))
        return dict(tapered(A, mean, A_TAPER), channel_len=length)

    lo, hi, steps = 0.85*previous["A"]["channel_len"], 1.15*previous["A"]["channel_len"], 100
    points = [lo+(hi-lo)*i/steps for i in range(steps+1)]
    values = [ac["residual"](target_frequency, at_length(x), mA) for x in points]
    roots = []
    for i in range(steps):
        if values[i]*values[i+1] < 0:
            length = ac["bisect"](
                lambda x: ac["residual"](target_frequency, at_length(x), mA),
                points[i], points[i+1])
            candidate = at_length(length)
            if abs(cents(ac["fundamental"](candidate, mA), target_frequency)) < 0.05:
                roots.append(candidate)
    require(roots, "No 15% A profile preserves modeled pitch and resistance.")
    a = min(roots, key=lambda p: abs(p["channel_len"]-previous["A"]["channel_len"]))
    u = previous["U"]
    fa, fu = ac["fundamental"](a, mA), ac["fundamental"](u, mA)
    return dict(
        taper=dict(A=A_TAPER, U=BASELINE_TAPER["U"]),
        baseline_voices=previous,
        voices=dict(D=d, A=a, U=u),
        acoustics=dict(
            model=baseline["acoustics"]["model"],
            D=dict(source_hz=fD, hz=ac["fundamental"](d, mD),
                   cents_from_source=cents(ac["fundamental"](d, mD), fD)),
            A=dict(source_hz=baseline["acoustics"]["A"]["source_hz"], hz=fa,
                   target_cents_from_source=A_SHIFT_CENTS,
                   cents_from_source=cents(fa, baseline["acoustics"]["A"]["source_hz"]),
                   resistance=ac["resistance"](a, mA["P"]),
                   resistance_previous=target_resistance),
            U=dict(hz=fu, target_ratio_to_A=U_RATIO_TO_A,
                   cents_from_fourth=cents(fu, fa*U_RATIO_TO_A),
                   resistance=ac["resistance"](u, mA["P"]))))


def design(src):
    previous = previous_design(src)
    ac, mA, mD = model()
    before = previous["voices"]
    voices = dict(D=dict(before["D"]))
    for voice in ("A", "U"):
        old = before[voice]
        p = dict(old, bore_d=old["bore_end_d"]/(1+TARGET_TAPER))
        target = ac["fundamental"](old, mA)
        p["channel_len"] = length_for(ac, p, mA, target,
                                      0.85*old["channel_len"], 1.15*old["channel_len"])
        voices[voice] = p
    fa = ac["fundamental"](voices["A"], mA)
    fu = ac["fundamental"](voices["U"], mA)
    acoustics = dict(
        model=previous["acoustics"]["model"],
        D=dict(source_hz=previous["acoustics"]["D"]["hz"],
               hz=ac["fundamental"](voices["D"], mD),
               cents_from_source=cents(ac["fundamental"](voices["D"], mD),
                                       previous["acoustics"]["D"]["hz"])),
        A=dict(source_hz=previous["acoustics"]["A"]["source_hz"], hz=fa,
               cents_from_source=cents(fa, previous["acoustics"]["A"]["source_hz"]),
               cents_from_previous=cents(fa, previous["acoustics"]["A"]["hz"]),
               resistance=ac["resistance"](voices["A"], mA["P"]),
               resistance_previous=ac["resistance"](before["A"], mA["P"])),
        U=dict(hz=fu, target_ratio_to_A=U_RATIO_TO_A,
               cents_from_fourth=cents(fu, fa*U_RATIO_TO_A),
               cents_from_previous=cents(fu, previous["acoustics"]["U"]["hz"]),
               resistance=ac["resistance"](voices["U"], mA["P"]),
               resistance_previous=ac["resistance"](before["U"], mA["P"])))
    return dict(taper=dict(A=TARGET_TAPER, U=TARGET_TAPER),
                baseline_voices=previous["baseline_voices"], previous_voices=before,
                voices=voices, acoustics=acoustics)


def verify(result):
    v, ac = result["voices"], result["acoustics"]
    require(abs(ac["D"]["cents_from_source"]) < 0.05, "D pitch moved.")
    require(abs(ac["A"]["cents_from_source"]-A_SHIFT_CENTS) < 0.05, "A is not 100 cents lower.")
    require(abs(ac["U"]["cents_from_fourth"]) < 0.05, "Upper D is not a fourth above A.")
    for voice in ("A", "U"):
        old, p = result["previous_voices"][voice], v[voice]
        require(abs(p["bore_end_d"]/p["bore_d"]-1-TARGET_TAPER) < 1e-9,
                voice+" taper is not 20% of its inlet diameter.")
        require(abs(p["bore_end_d"]-old["bore_end_d"]) < 1e-9 and
                p["bore_d"] < old["bore_d"], voice+" outlet changed or inlet did not narrow.")
        require(abs(ac[voice]["cents_from_previous"]) < 0.05,
                voice+" pitch changed from previous design.")
        require(ac[voice]["resistance"] > ac[voice]["resistance_previous"],
                voice+" modeled resistance did not increase.")
    previous_d = result["baseline_voices"]["D"]
    require(abs(v["D"]["bore_d"]-previous_d["bore_d"]*D_INLET_FACTOR/
                (1-BASELINE_TAPER["D"]/2)) < 1e-9 and
            abs(v["D"]["bore_end_d"]-previous_d["bore_end_d"]*D_OUTLET_FACTOR/
                (1+BASELINE_TAPER["D"]/2)) < 1e-9,
            "D bore does not match the requested source-relative changes.")
    require(v["D"] == result["previous_voices"]["D"], "Lower-D profile changed.")
    require(v["U"]["channel_len"] < v["A"]["channel_len"] < v["D"]["channel_len"],
            "Voice lengths are not ordered D > A > upper D.")
    for voice in VOICES:
        p = v[voice]
        require(p["bore_end_d"] > p["bore_d"] and p["bore_end_d"] < 2*p["reed_seat_d"],
                voice+" profile does not widen towards the outlet.")


def main():
    src, _, hashes = sources()
    result = design(src)
    verify(result)
    result["hashes"] = hashes
    with open(DESIGN, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    for voice in VOICES:
        p = result["voices"][voice]
        print(f"DESIGN {voice}: {p['channel_len']:.4f} mm, bore {p['bore_d']:.4f} -> "
              f"{p['bore_end_d']:.4f} mm", flush=True)
    print("DESIGN acoustics", json.dumps(result["acoustics"], sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
