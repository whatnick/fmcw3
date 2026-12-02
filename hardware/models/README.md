# fmcw3 3D models

All populated footprints reference project-local models via
`${KIPRJMOD}/models/step/<name>.step`, so the board renders and exports a full
STEP assembly without depending on an installed KiCad library version.

## Sources

### KiCad 10 stock library (CC-BY-SA 4.0 with the KiCad library exception)

Copied from `KiCad/10.0/share/kicad/3dmodels`. Transforms were solved by
least-squares fitting the stock footprint pads onto the fmcw3 footprint pads.

| fmcw3 footprint | Model | Notes |
|---|---|---|
| R/C/LED 0402, 0603, 0805, 1206, 1210 | `R_*`, `C_*`, `LED_*` | exact |
| DFN-8 2x2, DFN-8 3x3, SON-10, XFDFN-6 | `DFN-8-*`, `WSON-10-*`, `WSON-6_*` | exact |
| DFN-S-8 6x5 | `WDFN-8-1EP_6x5mm_*` | WSON-8 6x5 model is not shipped |
| QFN-24 4x4, VQFN-24, VFQFN-24 | `QFN-24-1EP_4x4mm_*` | VQFN/VFQFN rotated 90° |
| QFN-64 9x9, LQFP-64 | `QFN-64-*`, `LQFP-64_*` | exact |
| SOT-23-5, SOT-23-6, SOT-353, SOD-123F | stock | SOT-23 rotated 90° |
| 2x04 SMD header | `PinHeader_2x04_P2.54mm_Vertical_SMD` | exact |
| **Substitutes** | | |
| FTG256 (Xilinx) | `BGA-256_17.0x17.0mm_*` | same 16x16 1.0 mm ball grid, fitted by ball name |
| MGA-25203 | `QFN-16-1EP_3x3mm_*_EP1.7x1.7mm` | same 3x3 QFN-16 outline |
| KT2520K TCXO | `Oscillator_SMD_SeikoEpson_SG210-4Pin_2.5x2.0mm` | 2520 body, rotated -90° |
| ABM10 crystal | `Crystal_SMD_2520-4Pin_2.5x2.0mm` | 2520 body |
| 5400BL15B050E balun | `Balun_Johanson_0896BM15A0001` | same 0805 6-pad body |
| USB_MICRO | `USB_Micro-B_Molex_47346-0001` | fitted on signal pins 1-5 |
| CONSMA003.062 | `SMA_Amphenol_132289_EdgeMount` | edge-launch SMA |

### Generated (`tools/kicad10-3d/gen_models.py`, CadQuery)

Simplified envelope models from catalogue dimensions; good for enclosure fit
and renders, not for detailed mechanical sign-off.

| Model | Part | Envelope (mm) |
|---|---|---|
| `MPD_EJ508A` | DC barrel jack | 14.4 x 9.0 x 11 |
| `Hirose_DM3BT-DSF-PEJS` | microSD socket | ~14 x 16.6 x 1.45 |
| `Panasonic_EVP-AWBA2A` | side-actuated switch | 3.5 x 2.0 x 1.35 |
| `Bourns_SRR6040A` | power inductor | 6 x 6 x 4 |
| `SOT-416_EMT3` | SOT-416 transistor | 1.6 x 0.8 body |
| `Susumu_PAT1220` | attenuator | 2.0 x 1.25 body |

### No model (board-only footprints)

`coupler`, `RF_via`, `TP_1.00`, and mounting holes are copper features only.
