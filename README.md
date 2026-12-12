# VHF/UHF handheld

Open hardware for a dual-band VHF/UHF Linux SDR handheld, derived from the LinHT (M17) platform. Goal: keep the CompuLab MCM-iMX93 software stack and move into a sealed aluminium enclosure with a VHF-capable RF path, Grayhill sealed keypad, and on-board Wi-Fi/Bluetooth.

This repository is early schematic and enclosure work. It is not a finished product and is not certified for transmission. Builders and operators are responsible for local regulations.

## Status

Draft platform and enclosure specification; KiCad project renamed from LinHT-hw and adjusted for the new board outline and schematic-only dual-band / Wi-Fi changes.

Locked so far (see the [spec](LinHT-VHF-UHF-handheld-spec.md)):

| Item | Choice |
|---|---|
| SoM | CompuLab MCM-iMX93 (i.MX9352) |
| Main PCB | 100 × 74 mm, 2.5 mm corner radius |
| Enclosure width | 85 mm outside, 5 mm walls, 75 mm inside |
| Keypad | Grayhill 84LS-BB2-016-N (16-key, IP67) |
| Charger | BQ25792, 2S (7.4 V nominal / 8.4 V charge) |
| RFIC direction | Heimdall X1 / HT13G-M (SX1255 pin-compatible footprint) |
| Band switch | Infineon BGS12P2L6 (schematic symbol placed; RF splice open) |
| Wi-Fi / Bluetooth | Murata Type 2EL (LBES5PL2EL, NXP IW612) |

Open items (VHF L/C values, RF path splice of U14 into the antenna chain, SoC mapping for BT UART/PCM and `WL_PD_N`, display, battery pack) are listed in the spec section 9.

## Repository layout

```
.
├── LinHT-VHF-UHF-handheld-spec.md   Platform and enclosure specification
├── README.md
└── hardware/                        KiCad 9/10 project
    ├── vhf-uhf-handheld.kicad_pro
    ├── vhf-uhf-handheld.kicad_sch   Root schematic (hierarchical sheets)
    ├── vhf-uhf-handheld.kicad_pcb
    ├── rf.kicad_sch                 RF / Heimdall / band path
    ├── wifi-bt.kicad_sch            Murata 2EL
    ├── schematics/                  Exported PDF schematics
    │   ├── vhf-uhf-handheld.pdf
    │   ├── vhf-uhf-handheld_bw.pdf
    │   └── side-pcb.pdf
    ├── side-pcb/                    Side-button PCB project
    ├── parts/                       Custom symbols and footprints
    └── scripts/                     Schematic edit helpers
```

Open `hardware/vhf-uhf-handheld.kicad_pro` in KiCad. Exported schematics live under `hardware/schematics/` (regenerate with the project Makefile or KiCad Plot when sheets change).

## Relation to LinHT

Software, boot images, and much of the carrier design come from [LinHT-hw](https://github.com/M17-Project/LinHT-hw) and the M17 LinHT software stack. LinHT revisions are UHF-only (SX1255). This project targets VHF+UHF in a new enclosure rather than a C62 donor case.

Modes intended to keep (from LinHT software): FM, AM (RX), SSB, M17, TETRA, CARI, experimental FART / QAM demos.

## License

Hardware design files under `hardware/` remain under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International** (CC BY-NC-SA 4.0), as in the upstream LinHT-hw project. See `hardware/LICENSE.txt`.
