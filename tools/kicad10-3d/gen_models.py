"""Generate parametric STEP models for fmcw3 parts that have no KiCad 10 stock model.

Each model is built directly in the fmcw3 footprint's local frame (KiCad 3D
space: x right, y up = -footprint y, z up from the board top), so it is
assigned with zero offset and rotation. Body sizes come from the vendor
catalogue dimensions; terminals sit on the footprint pads. These models are
intended for assembly visualisation and enclosure fit, not as exact
mechanical vendor models.

    python tools/kicad10-3d/gen_models.py
"""
import os

import cadquery as cq

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "hardware", "models", "step"))

BLACK = cq.Color(0.10, 0.10, 0.10)
GREY = cq.Color(0.30, 0.30, 0.32)
TIN = cq.Color(0.82, 0.82, 0.84)
GOLD = cq.Color(0.86, 0.70, 0.30)
WHITE = cq.Color(0.92, 0.92, 0.90)
CERAMIC = cq.Color(0.55, 0.45, 0.30)


def box(cx, cy, sx, sy, sz, z0=0.0):
    """Box centred at footprint coordinates (cx, cy), sitting on z0."""
    return cq.Workplane("XY").box(sx, sy, sz, centered=(True, True, False)).translate((cx, -cy, z0))


def cyl(cx, cy, d, h, z0=0.0):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((cx, -cy, z0))


def save(name, parts):
    assy = cq.Assembly(name=os.path.splitext(name)[0])
    for i, (shape, color) in enumerate(parts):
        assy.add(shape, name=f"p{i}", color=color)
    path = os.path.join(OUT, name)
    assy.save(path, exportType="STEP")
    print("wrote", path)


def sot416():
    # Rohm EMT3 (RE1C002UN): 1.6 x 0.8 x 0.7 mm body; pads 1,2 at y=0, pad 3 at y=-1.05.
    cx, cy = 0.5, -0.525
    body = box(cx, cy, 1.6, 0.8, 0.6, 0.1)
    leads = [box(x, y, 0.3, 0.45, 0.12) for x, y in ((0.0, -0.02), (1.0, -0.02), (0.5, -1.03))]
    return [(body, BLACK)] + [(lead, TIN) for lead in leads]


def pat1220():
    # Susumu PAT1220 thin-film attenuator, 0805 size 2.0 x 1.25 x 0.45 mm, three terminals.
    cx, cy = 0.75, 0.6
    body = box(cx, cy, 2.0, 1.25, 0.45)
    terms = [box(-0.15, 0.0, 0.3, 0.45, 0.47), box(1.65, 0.0, 0.3, 0.45, 0.47), box(0.75, 1.1, 1.9, 0.12, 0.47)]
    return [(body, CERAMIC)] + [(t, TIN) for t in terms]


def evp_aw():
    # Panasonic EVP-AW side-push light-touch switch, ~3.5 x 2.9 x 1.35 mm, actuator toward +y (board edge).
    body = box(1.625, 0.0, 3.5, 2.0, 1.35)
    actuator = box(1.625, 1.3, 1.4, 0.6, 0.7, 0.3)
    tabs = [box(x, 0.0, 0.5, 1.4, 0.15) for x in (0.0, 3.25)]
    return [(body, GREY), (actuator, BLACK)] + [(t, TIN) for t in tabs]


def srr6040a():
    # Bourns SRR6040A shielded power inductor, 6.0 x 6.0 x 4.0 mm.
    cx = -0.25
    core = cq.Workplane("XY").rect(6.0, 6.0).extrude(4.0).edges("|Z").fillet(0.8).translate((cx, 0, 0))
    top = cyl(cx, 0.0, 4.6, 0.02, 4.0)
    terms = [box(cx, y, 4.0, 1.0, 0.3) for y in (-2.9, 2.9)]
    return [(core, BLACK), (top, GREY)] + [(t, TIN) for t in terms]


def ej508a():
    # MPD EJ508A 2.0 mm DC barrel jack, 14.4 x 9.0 x 11.0 mm, mating face toward +y (board edge).
    cx, front = -4.5, 2.6
    length, width, height = 14.4, 9.0, 11.0
    cy = front - length / 2
    body = box(cx, cy, width, length, height)
    # Footprint +y (board edge) is model -y; bore and pin run from the mating face into the body.
    face_y = -front
    bore = cq.Workplane("XY").add(cq.Solid.makeCylinder(3.15, 8.0, cq.Vector(cx, face_y - 0.1, 5.5), cq.Vector(0, 1, 0)))
    body = body.cut(bore)
    pin = cq.Workplane("XY").add(cq.Solid.makeCylinder(1.0, 7.0, cq.Vector(cx, face_y + 1.0, 5.5), cq.Vector(0, 1, 0)))
    legs = [cyl(x, y, 1.6, 3.5, -3.5) for x, y in ((-5.9, -6.0), (-5.9, 0.0), (0.0, -3.0))]
    return [(body, BLACK), (pin, GOLD)] + [(leg, TIN) for leg in legs]


def dm3bt():
    # Hirose DM3BT-DSF-PEJS push-push microSD socket, metal shell ~14 x 16.5 x 1.45 mm,
    # card slot toward +y (board edge). Body follows the footprint's silkscreen extent.
    x0, x1, y0, y1 = -4.1, 9.75, -1.0, 15.6
    shell = box((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 1.45)
    slot = box((x0 + x1) / 2 - 0.4, y1 - 0.5, 11.2, 1.2, 0.9, 0.25)
    shell = shell.cut(slot)
    pins = [box(1.1 * i, -0.7, 0.5, 1.2, 0.12) for i in range(8)] + [box(8.65, -0.85, 0.5, 0.9, 0.12)]
    return [(shell, TIN)] + [(p, GOLD) for p in pins]


MODELS = {
    "SOT-416_EMT3.step": sot416,
    "Susumu_PAT1220.step": pat1220,
    "Panasonic_EVP-AWBA2A.step": evp_aw,
    "Bourns_SRR6040A.step": srr6040a,
    "MPD_EJ508A.step": ej508a,
    "Hirose_DM3BT-DSF-PEJS.step": dm3bt,
}


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in MODELS.items():
        save(name, fn())
