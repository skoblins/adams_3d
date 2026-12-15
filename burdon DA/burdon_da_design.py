"""Solve the DA bore profiles and lengths with the upper-D drone's paired reed model."""
import json
import math
import os
import sys

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, HERE)
from burdon_da_build import DESIGN, ROOT, VOICES, namespace, require, sources

# Total taper as a fraction of the source bore: half narrower at the inlet, half wider at the outlet.
TAPER = {"D": 0.02, "A": 0.10, "U": 0.10}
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


def design(src):
    ac, mA, mD = model()
    D, A, U = src["D"], src["A"], src["U"]
    fD, fA = ac["fundamental"](D, mD), ac["fundamental"](A, mA)
    d = dict(D, bore_d=D["bore_d"]*(1-TAPER["D"]/2), bore_end_d=D["bore_end_d"]*(1+TAPER["D"]/2))
    d["channel_len"] = length_for(ac, d, mD, fD, 0.9*D["channel_len"], 1.1*D["channel_len"])
    require(abs(A["bore_d"]-A["bore_end_d"]) < 1e-9, "Source A bore is not constant.")
    a = tapered(A, A["bore_d"], TAPER["A"])
    a_target = fA*2**(A_SHIFT_CENTS/1200)
    a["channel_len"] = length_for(ac, a, mA, a_target, 0.95*A["channel_len"], 1.25*A["channel_len"])
    fa = ac["fundamental"](a, mA)
    resistance = ac["resistance"](a, mA["P"])
    u_target = fa*U_RATIO_TO_A

    def at_length(length):
        def excess(mean):
            return ac["resistance"](dict(tapered(U, mean, TAPER["U"]), channel_len=length),
                                    mA["P"])-resistance
        mean = ac["bisect"](excess, 2.0, (U["reed_seat_d"]-1e-4)/(1+TAPER["U"]/2))
        return dict(tapered(U, mean, TAPER["U"]), channel_len=length)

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
    return dict(taper=TAPER, voices={v: voices[v] for v in VOICES}, acoustics=acoustics)


def verify(result):
    v, ac = result["voices"], result["acoustics"]
    require(abs(ac["D"]["cents_from_source"]) < 0.05, "D pitch moved.")
    require(abs(ac["A"]["cents_from_source"]-A_SHIFT_CENTS) < 0.05, "A is not 100 cents lower.")
    require(abs(ac["U"]["cents_from_fourth"]) < 0.05, "Upper D is not a fourth above A.")
    require(abs(ac["U"]["resistance"]/ac["A"]["resistance"]-1) < 1e-6,
            "Upper-D resistance differs from A.")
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
