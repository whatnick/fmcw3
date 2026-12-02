# KiCad 10 DRC clean-up of the fmcw3 board

This branch builds on the KiCad 10 migration in `davidmhunt/fmcw3`
(`kicad10-build`, 1398 DRC violations and 412 schematic-parity issues). The
result is a board with zero DRC violations at every severity, zero unconnected
items and zero schematic-parity issues under KiCad 10.0.3:

```powershell
tools\kicad10-drc\drc.ps1 final   # kicad-cli pcb drc --severity-all --schematic-parity
```

The 2017 copper was built and works. Wherever possible, the fixes keep the
as-built RF geometry. The changes fall into five groups, listed below.

## 1. Real defects fixed

| Issue | Fix | Tool |
|---|---|---|
| 412 parity issues (renamed nets, unit references, stale fields) | Synced the board from the schematic | `rename_nets.py`, `fix_unit_references.py`, `sync_fields.py`, `net_compare.py` |
| Coupler Z1 pads 1-2 and 3-4 shorted | Declared as net-tie pad groups | `coupler_net_tie.py` |
| All-zero UUIDs | Regenerated | `fix_null_uuids.py` |
| Overlapping 3V3A zones with equal priority | Gave them distinct priorities and refilled | `refill_zones.py` |
| Dangling 2017 stubs and vias | Removed them; reconnected orphaned stubs to the kept vias | `remove_dangling.py`, `retarget_stubs.py` |
| EP thermal-via pads with 0.3 mm copper rings | Enlarged to 0.5 mm in the board and libraries | `fix_text_and_vias.py` |
| Redundant same-net vias too close together | Removed 5 vias and re-added the U34 pad-22 GND feed | `fix_text_and_vias.py` |
| Text below fab minimum | Raised 7 fields from 0.5 to 0.6 mm | `fix_text_and_vias.py` |
| SMA (P1, P2, U15) centre-pad mask margin of 0.5 mm exceeded the 0.4 mm GND pour gap, exposing GND copper next to the RF pin (solder-short risk) | Set the pad-1 mask margin to 0.3 mm | library and board |
| Missing KiCad 4 stock footprints | Added project-local copies in `libs/kicad4-stock` and registered them in `fp-lib-table` | `export_legacy_footprints.py` |

## 2. Project rules aligned to the as-built 2017 design

The KiCad 10 defaults are stricter than the rules the board was designed
against. The values below match what the board was fabricated with and sit
within typical 2-layer and 4-layer prototype-fab capability. **Check them
against your fab before you order.**

| Setting | KiCad 10 default | Project |
|---|---|---|
| min_copper_edge_clearance | 0.5 | 0.3 |
| min_hole_clearance | 0.25 | 0.2 |
| min_hole_to_hole | 0.25 | 0.2 |
| min_resolved_spokes | 2 | 1 |
| min_text_height | 0.8 | 0.6 |
| min_through_hole_diameter | 0.254 | 0.25 |
| solder_mask_clearance / pad_to_mask_clearance | 0.2 | 0.05 |

## 3. Library and footprint changes

Library footprints were changed first, then synced to the board with
`fp_repair.py sync`, so `lib_footprint_mismatch` stays at 0.

- `fp_repair.py courtyard`: added IPC-7351B least-density courtyards
  (0.10 mm excess) to the chip passives, LED_0603, and the QFN-24/QFN-64 stock
  footprints.
- `fp_repair.py clipsilk`: clipped silkscreen at the footprint's own
  pad-mask openings (19 footprints). Also removed `F.SilkS` from the
  pad-layer lists of PTH pads.
- `fp_repair.py nosilk`: removed body silk from the 0402, 0603 and 0805
  chip passives.
- `fp_repair.py clipedge`: clipped USB_MICRO, EJ508A and DM3BT-DSF-PEJS silk
  at the board edge.
- `fp_repair.py clipmask`: clipped MGA-25203 silk at the board mask openings.
- `fp_repair.py pin1`: shrank the SOT-23-6 pin-1 marker.
- Set `allow_soldermask_bridges` on RF_via, CONSMA003.062 and MGA-25203.
  These are RF parts whose exposed GND copper is intentional.

## 4. Text placement

`place_refs.py` moved 269 reference fields clear of pads, silk and the board
edge. It hid 74 fields that could not be placed without overlap. The fab
layer still shows them, and the script logs each one as a `hidden …` line.

## 5. Custom rules (`hardware/fmcw3.kicad_dru`)

- **RF mask openings**: `bridged_mask` is ignored for board-level `F.Mask`
  graphics. All 34 of them lie over the PA output, the coupler, the filters
  and the SMA feed microstrip (x 202–218 mm), where exposed RF copper is
  deliberate.
- **As-built dense placement**: `courtyard_clearance` is ignored for 10 named
  reference pairs. They sit closer than the least-density courtyards allow, but
  pad clearances pass and the board was assembled this way.

Rules were used instead of DRC exclusions because KiCad 10 matches an
exclusion on the marker position. `kicad-cli` JSON reports do not include
that position, so exclusions cannot be generated reproducibly from the CLI.

Note: KiCad 10's aperture-to-zone mask-bridge check ignores both the
`bridged_mask` rule and `allow_soldermask_bridges`. Mask bridges against a
zone therefore have to be fixed in the geometry.

## Script order

Run the scripts with KiCad 10's Python
(`C:\Program Files\KiCad\10.0\bin\python.exe`) from `hardware/`, and run
`drc.ps1` after each step. `remove_dangling.py` reads a DRC JSON report and
must always be given the latest one.

1. Run `rename_nets.py`, `fix_unit_references.py` and `sync_fields.py` to sync parity.
2. Run `coupler_net_tie.py`, `fix_null_uuids.py` and `export_legacy_footprints.py`.
3. Run `remove_dangling.py`, then `retarget_stubs.py`, then `refill_zones.py`.
4. Run `fix_text_and_vias.py`.
5. Run `fp_repair.py` with `courtyard`, `clipsilk`, `nosilk`, `clipedge`, `clipmask` and `pin1` on the libraries, then `fp_repair.py sync`.
6. Run `place_refs.py`.
