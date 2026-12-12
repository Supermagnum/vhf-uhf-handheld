# linht-hw revD: manufacturing files

Made by kicad-fab 1.0.6 with KiCad 10.0.8 and KiKit 1.8.1+9.g2aa564f. See `manifest.json` for all versions and checks.

## Board

| Item | Value |
|---|---|
| Size | 45.48 x 96.00 mm |
| Copper layers | 6 |
| Stackup | JLC061011-2116 |
| Thickness | 1.0 mm |
| Outer / inner copper | 1 oz / 1 oz |
| Impedance control | no (dielectric constraints in the board stackup) |
| Surface finish | ENIG |
| Solder mask / silkscreen | not set (choose it in the order form) / not set (choose it in the order form) |
| Minimum track | 0.160 mm |
| Minimum via | hole 0.20 mm, diameter 0.50 mm (730 vias) |
| Plated holes (pads) | 43, minimum 0.30 mm |
| Non-plated holes (pads) | 9 |

Stackup in the board file:

| Layer | Type | Thickness | Material | Er |
|---|---|---|---|---|
| F.Mask | Top Solder Mask | 0.0100 mm |  |  |
| F.Cu | copper | 0.0350 mm |  |  |
| dielectric 1 | prepreg | 0.1090 mm | FR4 2116 | 4.16 |
| In1.Cu | copper | 0.0300 mm |  |  |
| dielectric 2 | core | 0.1000 mm | FR4 | 4.6 |
| In2.Cu | copper | 0.0300 mm |  |  |
| dielectric 3 | prepreg | 0.4060 mm | FR4 7628 x2 | 4.4 |
| In3.Cu | copper | 0.0300 mm |  |  |
| dielectric 4 | core | 0.1000 mm | FR4 | 4.6 |
| In4.Cu | copper | 0.0300 mm |  |  |
| dielectric 5 | prepreg | 0.1090 mm | FR4 2116 | 4.16 |
| B.Cu | copper | 0.0350 mm |  |  |
| B.Mask | Bottom Solder Mask | 0.0100 mm |  |  |

## Panel

| Item | Value |
|---|---|
| Panel size | 71.58 x 122.10 mm |
| Boards | 1 rows x 1 columns = 1 boards in one panel |
| Separation | vcuts, 2 horizontal and 2 vertical V-cut lines |
| Rails | top 11.03 mm, bottom 11.03 mm, left 11.03 mm, right 11.03 mm |
| Fiducials | Top 3, Bottom 3, centre 5.5mm from the panel edge |
| Tooling holes | 3 x 1.152mm NPTH |
| Panel check | passed: 0 errors, 6 warnings (`reports/panel-check.json`) |
| Order quantity | 50 boards = 50 panels |

The V-cut lines are in the outline Gerber (`*-Edge_Cuts.gm1`), with a `V-CUT` text at each line, as JLCPCB requires. JLCPCB reads V-cuts, slots and milling only from the outline layer. The online Gerber viewer of JLCPCB shows the V-cut lines as outline lines; this is normal.

## Order at JLCPCB

### PCB

| Order form | Value |
|---|---|
| Gerber file | `panel/linht-hw_panel_gerbers.zip` |
| Base material | FR-4 |
| Layers | 6 |
| Dimensions | 71.58 x 122.10 mm |
| PCB qty | 50 (panels) |
| Delivery format | Panel by Customer |
| Different designs | 1 |
| PCB thickness | 1.0 mm |
| Impedance control | no |
| Outer / inner copper weight | 1 oz / 1 oz |
| Via covering | not set (choose it in the order form) |
| Min via hole / diameter | 0.20 mm / 0.50 mm |
| Surface finish | ENIG |
| PCB color / silkscreen | not set (choose it in the order form) / not set (choose it in the order form) |
| Edge rails, fiducials, tooling holes | already in the panel: do not add |

Remark for the order: "Panel by customer. V-cut lines are in the outline layer (GM1) and are marked with V-CUT text. All other lines in the outline layer are routed edges."

### Assembly

| Order form | Value |
|---|---|
| PCBA type | Standard (Economic PCBA does not accept V-cut panels) |
| Assembly side | Bottom, Top |
| PCBA qty | 50 boards |
| Tooling holes | added by customer |
| BOM | `panel/linht-hw_panel_bom_jlcpcb.csv` (79 lines) |
| CPL | `panel/linht-hw_panel_pos_jlcpcb.csv` |
| Panel data | "Complete File, just proceed with my own files": the BOM and CPL describe the whole panel, with unique designators (C1_1 ... C1_n). The silkscreen shows C1 on every board. |
| Not assembled (hand soldered) | none |

Check the part placement and the rotation in the JLCPCB preview before you confirm the order.

## Parts bought at Mouser

`bom/linht-hw_bom_mouser.csv` has the Mouser numbers for 50 boards (with spares), the references in `Customer Part Number` and the drop-in alternates in the `Alt` columns. Upload it in the Mouser BOM tool and map the columns on the first upload. `bom/linht-hw_bom_alternates.csv` lists each alternate; `bom/linht-hw_bom_other.csv` lists parts with neither a Mouser nor an LCSC number.

## Files

| Path | Content |
|---|---|
| `linht-hw_schematic.pdf` | schematic |
| `fab/linht-hw_gerbers.zip` | Gerbers and drill files of one board |
| `fab/linht-hw_pos_jlcpcb.csv` | positions of one board |
| `bom/` | BOM files: JLCPCB, Mouser, alternates, other |
| `panel/linht-hw_panel_gerbers.zip` | Gerbers and drill files of the panel |
| `panel/linht-hw_panel_bom_jlcpcb.csv`, `..._pos_jlcpcb.csv` | assembly files of the panel |
| `panel/linht-hw_panel.kicad_pcb` | panel board file |
| `panel/linht-hw_panel.png` | panel render |
| `linht-hw.step.xz` | 3D model |
| `render/` | board renders |
| `reports/` | ERC, DRC and panel check |
| `manifest.json` | versions, checks and SHA-256 of all files |

All coordinates in the Gerber, drill and CPL files start at the lower left corner of the board (or panel) outline.
