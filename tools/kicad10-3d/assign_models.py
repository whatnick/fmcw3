"""Vendor STEP models into hardware/models/step and assign them to fmcw3 footprints.

Stock parts reuse the KiCad 10 library model. The model transform is solved by
fitting the stock footprint's pads onto the fmcw3 footprint's pads (rotation in
90 degree steps plus translation, courtyard centre as a tie-break for symmetric
parts). Parts without a stock model use parametric STEP files from
gen_models.py, which are already built in footprint-local coordinates.

Run with KiCad 10's python from the repository root:
    "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools\\kicad10-3d\\assign_models.py [--dry-run]
"""
import math
import os
import re
import shutil
import sys

import pcbnew

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HW = os.path.join(ROOT, "hardware")
STEP_DIR = os.path.join(HW, "models", "step")
KICAD_SHARE = r"C:\Program Files\KiCad\10.0\share\kicad"
FP_DIR = os.path.join(KICAD_SHARE, "footprints")
MODEL_DIR = os.path.join(KICAD_SHARE, "3dmodels")
DRY = "--dry-run" in sys.argv

# fmcw3 footprint -> stock KiCad 10 footprint whose model is reused, or GEN:<file> for gen_models.py output.
# A tuple restricts the pad numbers used for fitting (connectors with shield or mounting pads).
MAP = {
    "fmcw3:C_0402b": "Capacitor_SMD:C_0402_1005Metric",
    "fmcw3:C_0603b": "Capacitor_SMD:C_0603_1608Metric",
    "fmcw3:C_0805b": "Capacitor_SMD:C_0805_2012Metric",
    "fmcw3:R_0402b": "Resistor_SMD:R_0402_1005Metric",
    "fmcw3:LED_0603": "LED_SMD:LED_0603_1608Metric",
    "Capacitors_SMD:C_1206": "Capacitor_SMD:C_1206_3216Metric",
    "Capacitors_SMD:C_1210": "Capacitor_SMD:C_1210_3225Metric",
    "Housings_DFN_QFN:DFN-8-1EP_3x3mm_Pitch0.5mm": "Package_DFN_QFN:DFN-8-1EP_3x3mm_P0.5mm_EP1.66x2.38mm",
    "Housings_DFN_QFN:DFN-S-8-1EP_6x5mm_Pitch1.27mm": "Package_DFN_QFN:WDFN-8-1EP_6x5mm_P1.27mm_EP3.4x4mm",
    "Housings_DFN_QFN:QFN-24-1EP_4x4mm_Pitch0.5mm": "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm",
    "Housings_DFN_QFN:QFN-64-1EP_9x9mm_Pitch0.5mm": "Package_DFN_QFN:QFN-64-1EP_9x9mm_P0.5mm_EP7.35x7.35mm",
    "Housings_QFP:LQFP-64_10x10mm_Pitch0.5mm": "Package_QFP:LQFP-64_10x10mm_P0.5mm",
    "Pin_Headers:Pin_Header_Straight_2x04_Pitch2.54mm_SMD": "Connector_PinHeader_2.54mm:PinHeader_2x04_P2.54mm_Vertical_SMD",
    "TO_SOT_Packages_SMD:SOT-353_SC-70-5": "Package_TO_SOT_SMD:SOT-353_SC-70-5",
    "fmcw3:DFN-8": "Package_DFN_QFN:DFN-8-1EP_2x2mm_P0.5mm_EP0.6x1.2mm",
    "fmcw3:DFN-8-1EP_2x2mm_Pitch0.5mm": "Package_DFN_QFN:DFN-8-1EP_2x2mm_P0.5mm_EP0.6x1.2mm",
    "fmcw3:SOT-23-5": "Package_TO_SOT_SMD:SOT-23-5",
    "fmcw3:SOT-23-6": "Package_TO_SOT_SMD:SOT-23-6",
    "fmcw3:SON-10_2.5x2.5mm": "Package_SON:WSON-10-1EP_2.5x2.5mm_P0.5mm_EP1.2x2mm",
    "fmcw3:VQFN-24": "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm",
    "fmcw3:VFQFN-24": "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm",
    "fmcw3:MGA-25203": "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.75x1.75mm",
    "fmcw3:XFDFN-6": "Package_SON:WSON-6_1.5x1.5mm_P0.5mm",
    "fmcw3:FTG256": "Package_BGA:Xilinx_FTG256",
    "fmcw3:SOD-123F": "Diode_SMD:D_SOD-123F",
    "fmcw3:ABM10": "Crystal:Crystal_SMD_2520-4Pin_2.5x2.0mm",
    "fmcw3:KT2520K": "Oscillator:Oscillator_SMD_Kyocera_2520-6Pin_2.5x2.0mm",
    "fmcw3:5400BL15B050E": "RF_Converter:Balun_Johanson_0896BM15A0001",
    "fmcw3:DM3BT-DSF-PEJS": "GEN:Hirose_DM3BT-DSF-PEJS.step",
    "fmcw3:USB_MICRO": ("Connector_USB:USB_Micro-B_Molex_47346-0001", ["1", "2", "3", "4", "5"]),
    "fmcw3:CONSMA003.062": ("Connector_Coaxial:SMA_Amphenol_132289_EdgeMount", ["1"]),
    "fmcw3:SOT-416": "GEN:SOT-416_EMT3.step",
    "fmcw3:PAT1220": "GEN:Susumu_PAT1220.step",
    "fmcw3:EVP-AWBA2A": "GEN:Panasonic_EVP-AWBA2A.step",
    "fmcw3:SRR6040A": "GEN:Bourns_SRR6040A.step",
    "fmcw3:EJ508A": "GEN:MPD_EJ508A.step",
}
# Board-only features with no physical part: microstrip coupler, RF via fences, test pads, mounting holes.
NO_MODEL = {"fmcw3:coupler", "fmcw3:RF_via", "fmcw3:TP_1.00", "fmcw3:MountingHole_3.2mm_M3_Pad_Via_mod"}
# Stock footprints whose referenced model is not shipped with KiCad 10.0: fit to the footprint, use an
# equivalent shipped body centred on the same origin.
MODEL_OVERRIDE = {
    "fmcw3:FTG256": "BGA-256_17.0x17.0mm_Layout16x16_P1.0mm_Ball0.5mm_Pad0.4mm_NSMD.step",
    "fmcw3:KT2520K": ("Oscillator_SMD_SeikoEpson_SG210-4Pin_2.5x2.0mm.step", -90),  # SG210 body is long in x, Kyocera footprint in y
    "fmcw3:MGA-25203": "QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm.step",
}


def mm(v):
    return pcbnew.ToMM(v)


def pad_centres(fp, only=None):
    acc = {}
    origin = fp.GetPosition()
    for p in fp.Pads():
        n = p.GetNumber()
        if not n or (only and n not in only):
            continue
        pos = p.GetFPRelativePosition()
        acc.setdefault(n, []).append((mm(pos.x), -mm(pos.y)))  # y-up, matching 3D model space
    return {n: (sum(x for x, _ in v) / len(v), sum(y for _, y in v) / len(v)) for n, v in acc.items()}


def courtyard_centre(fp):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            bb = g.GetBoundingBox()
            xs += [bb.GetLeft(), bb.GetRight()]
            ys += [bb.GetTop(), bb.GetBottom()]
    if not xs:
        return None
    # Board instances may be rotated; express the centre in footprint-local, y-up coordinates.
    c = pcbnew.VECTOR2I(int((min(xs) + max(xs)) / 2), int((min(ys) + max(ys)) / 2)) - fp.GetPosition()
    a = math.radians(fp.GetOrientationDegrees())
    x, y = mm(c.x), mm(c.y)
    lx = x * math.cos(a) - y * math.sin(a)
    ly = x * math.sin(a) + y * math.cos(a)
    return (lx, -ly)


def rot(p, deg):
    a = math.radians(deg)
    return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))


def fit(ours, stock, ours_cy, stock_cy):
    common = sorted(set(ours) & set(stock))
    if not common:
        raise ValueError("no common pad numbers")
    best = None
    for deg in (0, 90, 180, 270):
        rs = [rot(stock[n], deg) for n in common]
        tx = sum(ours[n][0] - r[0] for n, r in zip(common, rs)) / len(common)
        ty = sum(ours[n][1] - r[1] for n, r in zip(common, rs)) / len(common)
        rms = math.sqrt(sum((ours[n][0] - r[0] - tx) ** 2 + (ours[n][1] - r[1] - ty) ** 2
                            for n, r in zip(common, rs)) / len(common))
        tie = 0.0
        if ours_cy and stock_cy:
            c = rot(stock_cy, deg)
            tie = math.hypot(c[0] + tx - ours_cy[0], c[1] + ty - ours_cy[1])
        key = (round(rms, 2), round(tie, 2))
        if best is None or key < best[0]:
            best = (key, deg, tx, ty, rms, len(common), tie)
    return best[1:]


def resolve_model(path):
    p = re.sub(r"\$\{KICAD\d*_3DMODEL_DIR\}", MODEL_DIR.replace("\\", "/"), path)
    step = os.path.splitext(p)[0] + ".step"
    for cand in (step, p):
        if os.path.exists(cand):
            return cand
    # Some stock footprints point at a .3dshapes directory that ships the model elsewhere.
    want = os.path.basename(step)
    for d, _, files in os.walk(MODEL_DIR):
        if want in files:
            return os.path.join(d, want)
    raise FileNotFoundError(path)


def model_block(indent, name, off, rotz):
    i = "\t" * indent
    return (f'{i}(model "${{KIPRJMOD}}/models/step/{name}"\n'
            f"{i}\t(offset\n{i}\t\t(xyz {off[0]:.4f} {off[1]:.4f} {off[2]:.4f})\n{i}\t)\n"
            f"{i}\t(scale\n{i}\t\t(xyz 1 1 1)\n{i}\t)\n"
            f"{i}\t(rotate\n{i}\t\t(xyz {rotz[0]:g} {rotz[1]:g} {rotz[2]:g})\n{i}\t)\n{i})")


def sexpr_end(text, start):
    depth, i, instr = 0, start, False
    while True:
        ch = text[i]
        if instr:
            if ch == "\\":
                i += 1
            elif ch == '"':
                instr = False
        elif ch == '"':
            instr = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1


def replace_models(body, indent, block):
    """Drop every (model ...) child at `indent` tabs and append `block` before the closing paren."""
    pat = re.compile(r"\n" + "\t" * indent + r"\(model ")
    while True:
        m = pat.search(body)
        if not m:
            break
        end = sexpr_end(body, m.start() + 1 + indent)
        body = body[:m.start()] + body[end:]
    close = body.rstrip().rfind(")")
    head = body[:close].rstrip("\n\t ")
    return head + ("\n" + block if block else "") + "\n" + "\t" * (indent - 1) + ")" + body[close + 1:]


def lib_path(fpid):
    lib, name = fpid.split(":")
    base = os.path.join(HW, "fmcw3.pretty") if lib == "fmcw3" else os.path.join(HW, "libs", "kicad4-stock", lib + ".pretty")
    return os.path.join(base, name + ".kicad_mod")


def main():
    os.makedirs(STEP_DIR, exist_ok=True)
    board = pcbnew.LoadBoard(os.path.join(HW, "fmcw3.kicad_pcb"))
    keep = []
    samples = {}
    for f in board.GetFootprints():
        samples.setdefault(f.GetFPIDAsString(), f)
    assign = {}
    for fpid, f in sorted(samples.items()):
        if fpid in NO_MODEL:
            assign[fpid] = None
            continue
        spec = MAP[fpid]
        only = None
        if isinstance(spec, tuple):
            spec, only = spec
        if spec.startswith("GEN:"):
            name = spec[4:]
            if not os.path.exists(os.path.join(STEP_DIR, name)):
                raise FileNotFoundError(f"run gen_models.py first: {name}")
            assign[fpid] = (name, (0, 0, 0), (0, 0, 0))
            print(f"{fpid:52s} generated {name}")
            continue
        lib, name = spec.split(":")
        sfp = pcbnew.FootprintLoad(os.path.join(FP_DIR, lib + ".pretty"), name)
        keep.append(sfp)
        models = list(sfp.Models())
        if not models:
            raise ValueError(f"{spec} has no model")
        m = models[0]
        extra_rot = 0
        try:
            src = resolve_model(m.m_Filename)
        except FileNotFoundError as e:
            if fpid not in MODEL_OVERRIDE:
                print(f"{fpid:52s} MISSING {e}")
                continue
            ov = MODEL_OVERRIDE[fpid]
            ov, extra_rot = ov if isinstance(ov, tuple) else (ov, 0)
            src = resolve_model(ov)
        so = (m.m_Offset.x, m.m_Offset.y, m.m_Offset.z)
        sr = (m.m_Rotation.x, m.m_Rotation.y, m.m_Rotation.z)
        deg, tx, ty, rms, n, tie = fit(pad_centres(f, only), pad_centres(sfp, only),
                                       courtyard_centre(f), courtyard_centre(sfp))
        if (sr[0] or sr[1]) and deg:
            raise ValueError(f"{spec}: cannot compose x/y model rotation with {deg} deg")
        o = rot((so[0], so[1]), deg)
        off = (tx + o[0], ty + o[1], so[2])
        rz = (sr[0], sr[1], (sr[2] + deg + extra_rot) % 360)
        dst = os.path.basename(src)
        if not DRY:
            shutil.copyfile(src, os.path.join(STEP_DIR, dst))
        assign[fpid] = (dst, off, rz)
        flag = "" if rms < 0.06 else "  <-- check"
        print(f"{fpid:52s} {dst[:56]:56s} rot {deg:3d} off ({off[0]:.3f},{off[1]:.3f}) rms {rms:.3f} cy {tie:.2f} n={n}{flag}")
    if DRY:
        return

    for fpid, a in assign.items():
        path = lib_path(fpid)
        text = open(path, encoding="utf8").read()
        text = replace_models(text.rstrip("\n"), 1, model_block(1, *a) if a else "") + "\n"
        open(path, "w", encoding="utf8", newline="\n").write(text)

    pcb = os.path.join(HW, "fmcw3.kicad_pcb")
    text = open(pcb, encoding="utf8").read()
    out, pos, count = [], 0, 0
    for m in re.finditer(r'\n\t\(footprint "([^"]+)"', text):
        if m.group(1) not in assign:
            continue
        end = sexpr_end(text, m.start() + 2)
        a = assign[m.group(1)]
        out.append(text[pos:m.start() + 1])
        out.append(replace_models(text[m.start() + 1:end], 2, model_block(2, *a) if a else ""))
        pos = end
        count += 1
    out.append(text[pos:])
    open(pcb, "w", encoding="utf8", newline="\n").write("".join(out))
    print(f"updated {count} board footprints")


if __name__ == "__main__":
    main()
