#!/usr/bin/env python3
"""Schematic-only edits: SDR-repeater RF band path, remove flashlight, Newhaven display FFC.

Does not rename GND symbols, hierarchical labels, or voltage rails. No PCB edits.
"""

from __future__ import annotations

import re
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPEATER = Path("/mnt/2e9a1e9f-2097-408c-ab9a-a01b32f11d28/github-projects/SDR-repeater")
SDR_SYM = REPEATER / "PCB/SDR-lib/SDR-lib.kicad_sym"
SDR_FP = REPEATER / "PCB/SDR-lib/SDR-lib.pretty/PE42820.kicad_mod"


def uid() -> str:
    return str(uuid.uuid4())


def sexpr_end(text: str, start: int) -> int:
    """Return index after the S-expression that begins at text[start] == '('."""
    assert text[start] == "(", repr(text[start : start + 20])
    depth = 0
    i = start
    in_str = False
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\" and i + 1 < len(text):
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            i += 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise SystemExit(f"unbalanced sexpr at {start}")


def remove_top_item_with_ref(sch: str, ref: str) -> str:
    """Remove a top-level (symbol ...) whose Reference property is ref."""
    needle = f'(property "Reference" "{ref}"'
    idx = sch.find(needle)
    if idx < 0:
        print(f"  skip missing ref {ref}")
        return sch
    start = sch.rfind("\n\t(symbol", 0, idx)
    if start < 0:
        raise SystemExit(f"no symbol start for {ref}")
    start += 1  # point at '('
    end = sexpr_end(sch, start)
    if end < len(sch) and sch[end] == "\n":
        end += 1
    print(f"  removed symbol {ref}")
    return sch[: start - 1] + sch[end - (1 if sch[start - 1] == "\n" else 0) :]
    # Keep leading newline of next item: sch[:start] already excludes from '(';
    # use sch[:start] + sch[end:] but start includes '(' so drop from start.


def _remove_item(sch: str, start_line: int) -> tuple[str, int]:
    """start_line indexes the newline before a top-level item; returns (new_sch, end)."""
    start = sch.find("(", start_line)
    end = sexpr_end(sch, start)
    return sch[:start_line] + sch[end:], end


def remove_symbol(sch: str, ref: str) -> str:
    needle = f'(property "Reference" "{ref}"'
    idx = sch.find(needle)
    if idx < 0:
        print(f"  skip missing ref {ref}")
        return sch
    start_line = sch.rfind("\n", 0, idx)
    # walk back to the symbol keyword for this Reference
    start_line = sch.rfind("\n\t(symbol", 0, idx + 1)
    if start_line < 0 or start_line > idx:
        # Reference property is inside the symbol; find '(' of that symbol by scanning left for unmatched
        start_line = sch.rfind("\n\t(symbol\n", 0, idx)
    if start_line < 0:
        raise SystemExit(f"no symbol start for {ref}")
    sch, _ = _remove_item(sch, start_line)
    print(f"  removed symbol {ref}")
    return sch


def remove_hier_label(sch: str, name: str) -> str:
    needle = f'(hierarchical_label "{name}"'
    idx = sch.find(needle)
    if idx < 0:
        print(f"  skip missing hier {name}")
        return sch
    start_line = sch.rfind("\n\t(hierarchical_label", 0, idx + 1)
    sch, _ = _remove_item(sch, start_line)
    print(f"  removed hier {name}")
    return sch


def remove_label(sch: str, name: str) -> str:
    needle = f'(label "{name}"'
    idx = sch.find(needle)
    if idx < 0:
        return sch
    start_line = sch.rfind("\n\t(label", 0, idx + 1)
    sch, _ = _remove_item(sch, start_line)
    print(f"  removed label {name}")
    return sch


def remove_text_box_starting(sch: str, prefix: str) -> str:
    needle = f'(text_box "{prefix}'
    idx = sch.find(needle)
    if idx < 0:
        return sch
    start_line = sch.rfind("\n\t(text_box", 0, idx + 1)
    sch, _ = _remove_item(sch, start_line)
    print(f"  removed text_box {prefix[:40]}...")
    return sch


def remove_wires_near(sch: str, points: list[tuple[float, float]], tol: float = 0.2) -> str:
    def near(x: float, y: float) -> bool:
        return any(abs(x - px) <= tol and abs(y - py) <= tol for px, py in points)

    out = []
    pos = 0
    removed = 0
    while True:
        start_line = sch.find("\n\t(wire", pos)
        if start_line < 0:
            out.append(sch[pos:])
            break
        out.append(sch[pos:start_line])
        start = sch.find("(", start_line)
        end = sexpr_end(sch, start)
        block = sch[start:end]
        pts = [(float(a), float(b)) for a, b in re.findall(r"\(xy ([0-9.-]+) ([0-9.-]+)\)", block)]
        if any(near(x, y) for x, y in pts):
            removed += 1
        else:
            out.append(sch[start_line:end])
        pos = end
    print(f"  removed {removed} wires")
    return "".join(out)


def insert_before_close(sch: str, block: str) -> str:
    # File ends with top-level closing ')'
    end = sch.rstrip()
    if not end.endswith(")"):
        raise SystemExit("schematic does not end with )")
    # find last lone closing paren
    idx = end.rfind("\n)")
    if idx < 0:
        raise SystemExit("no final newline-paren")
    return end[:idx] + block + "\n)\n"


def extract_symbol(lib_text: str, name: str) -> str:
    m = re.search(rf'(\t\(symbol "{re.escape(name)}"[\s\S]*?)(?=\n\t\(symbol "|\n\)\s*$)', lib_text)
    if not m:
        raise SystemExit(f"symbol {name} not in library")
    return m.group(1).rstrip() + "\n"


def embed_lib_symbol(sch: str, symbol_body: str, lib_name: str, sym_name: str) -> str:
    tagged = f'(symbol "{lib_name}:{sym_name}"'
    if tagged in sch:
        return sch
    body = re.sub(
        rf'\(symbol "{re.escape(sym_name)}"',
        tagged,
        symbol_body,
        count=1,
    )
    # nested unit names stay as Conn_01x40_1_1 / PE42820_0_1 without lib prefix — already OK in KiCad
    body = re.sub(
        rf'\(symbol "{re.escape(lib_name)}:{re.escape(sym_name)}_',
        f'(symbol "{sym_name}_',
        body,
    )
    # After first replace, unit symbols still named "PE42820_0_1" in original — good.
    # If first replace only hit top, units are still PE42820_0_1.
    loc = sch.find("(lib_symbols")
    if loc < 0:
        raise SystemExit("no lib_symbols")
    # insert after the opening line of lib_symbols
    nl = sch.find("\n", loc)
    return sch[: nl + 1] + body + sch[nl + 1 :]


def wire(x1, y1, x2, y2) -> str:
    return f'''
	(wire
		(pts
			(xy {x1} {y1}) (xy {x2} {y2})
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)'''


def power_sym(net: str, x: float, y: float) -> str:
    return f'''
	(symbol
		(lib_id "power:{net}")
		(at {x} {y} 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "#{uid()[:8]}"
			(at {x} {y} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "{net}"
			(at {x} {y - (2.54 if net != "GND" else -2.54)} 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" ""
			(at {x} {y} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" ""
			(at {x} {y} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" ""
			(at {x} {y} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
	)'''


def passive(ref: str, lib: str, value: str, x: float, y: float, rot: int = 0) -> str:
    fp = (
        "Capacitor_SMD:C_0402_1005Metric"
        if ":C" in lib
        else "Inductor_SMD:L_0402_1005Metric"
    )
    return f'''
	(symbol
		(lib_id "{lib}")
		(at {x} {y} {rot})
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "{ref}"
			(at {x} {y - 2.54} 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "{value}"
			(at {x} {y + 2.54} 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" "{fp}"
			(at {x} {y} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" ""
			(at {x} {y} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "VHF LPF from SDR-repeater swrfilters"
			(at {x} {y} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
	)'''


def install_pe42820() -> None:
    dest_sym = ROOT / "parts/PE42820.kicad_sym"
    fp_dir = ROOT / "parts/parts.pretty"
    fp_dir.mkdir(parents=True, exist_ok=True)
    body = extract_symbol(SDR_SYM.read_text(), "PE42820")
    dest_sym.write_text(
        "(kicad_symbol_lib\n\t(version 20231120)\n\t(generator \"kicad_symbol_editor\")\n"
        + body
        + ")\n"
    )
    shutil.copy2(SDR_FP, fp_dir / "PE42820.kicad_mod")
    table = ROOT / "sym-lib-table"
    text = table.read_text()
    if 'name "PE42820"' not in text:
        text = text.rstrip()
        if text.endswith(")"):
            text = text[:-1] + '  (lib (name "PE42820")(type "KiCad")(uri "${KIPRJMOD}/parts/PE42820.kicad_sym")(options "")(descr "pSemi PE42820 RF SPDT"))\n)\n'
            table.write_text(text)
    print("PE42820 installed")


def fix_flashlight() -> None:
    print("flashlight...")
    path = ROOT / "display.kicad_sch"
    sch = path.read_text()
    for ref in ("D6", "Q4", "R38", "R39", "R42"):
        sch = remove_symbol(sch, ref)
    sch = remove_hier_label(sch, "FLASHLIGHT")
    sch = remove_wires_near(
        sch,
        [
            (179.07, 99.06),
            (185.42, 99.06),
            (191.77, 105.41),
            (191.77, 110.49),
            (199.39, 99.06),
            (209.55, 90.17),
            (219.71, 90.17),
            (201.93, 106.68),
        ],
        tol=0.35,
    )
    path.write_text(sch)

    root = ROOT / "vhf-uhf-handheld.kicad_sch"
    r = root.read_text()
    needle = '(pin "FLASHLIGHT" input'
    idx = r.find(needle)
    if idx >= 0:
        start_line = r.rfind("\n\t\t(pin", 0, idx + 1)
        r, _ = _remove_item(r, start_line)
        print("  removed root FLASHLIGHT pin")
    root.write_text(r)


def fix_display() -> None:
    print("display connector...")
    path = ROOT / "display.kicad_sch"
    sch = path.read_text()
    sys_lib = Path("/usr/share/kicad/symbols/Connector_Generic.kicad_sym").read_text()
    body = extract_symbol(sys_lib, "Conn_01x40")
    sch = embed_lib_symbol(sch, body, "Connector_Generic", "Conn_01x40")

    # Remove old J5 and its pin-row wires
    sch = remove_symbol(sch, "J5")
    old_ys = [85.09 + (22.86 - i * 2.54) for i in range(20)]
    sch = remove_wires_near(
        sch,
        [(114.3, y) for y in old_ys] + [(110.49, y) for y in old_ys] + [(119.38, 85.09)],
        tol=0.25,
    )

    jx, jy = 160.0, 100.0

    def pin_xy(n: int) -> tuple[float, float]:
        return (jx - 5.08, jy + 48.26 - (n - 1) * 2.54)

    # Move existing LCD_* hierarchical labels to new pin Y (keep names)
    for name, pn in (("LCD_SDA", 9), ("LCD_RS", 12), ("LCD_CLK", 11), ("LCD_CS", 10)):
        px, py = pin_xy(pn)
        sch = re.sub(
            rf'(\(hierarchical_label "{name}"\n\t\t\(shape input\)\n\t\t\(at )[0-9.-]+ [0-9.-]+',
            rf"\g<1>{px - 15.24} {py}",
            sch,
            count=1,
        )

    block = f'''
	(text_box "J5 Newhaven NHD-2.4-240320AF-CSXP\\n40-pin 0.5 mm FFC, bottom-contact ZIF\\nHirose FH12-40S-0.5SH(55) or Molex 54132-4062\\nFFC gold fingers face the PCB (datasheet).\\n4-wire SPI: IM0=0, IM1=1, IM2=1.\\nLCD_* label names unchanged."
		(exclude_from_sim no)
		(at 88.9 35.56 0)
		(size 65 25)
		(margins 0.9525 0.9525 0.9525 0.9525)
		(stroke
			(width 0)
			(type solid)
		)
		(fill
			(type none)
		)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left top)
		)
		(uuid "{uid()}")
	)
	(symbol
		(lib_id "Connector_Generic:Conn_01x40")
		(at {jx} {jy} 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "J5"
			(at {jx + 3.81} {jy - 52} 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(property "Value" "NHD-2.4-240320AF-CSXP"
			(at {jx + 3.81} {jy - 49.53} 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(property "Footprint" "Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal"
			(at {jx} {jy} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" "https://newhavendisplay.com/content/specs/NHD-2.4-240320AF-CSXP.pdf"
			(at {jx} {jy} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "40-pin 0.5mm bottom-contact FFC/ZIF for Newhaven NHD-2.4-240320AF-CSXP"
			(at {jx} {jy} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "MPN" "FH12-40S-0.5SH(55)"
			(at {jx} {jy} 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
	)'''

    # Wire LCD_* hier labels to pins
    for name, pn in (("LCD_SDA", 9), ("LCD_RS", 12), ("LCD_CLK", 11), ("LCD_CS", 10)):
        px, py = pin_xy(pn)
        block += wire(px - 15.24, py, px, py)

    # Power / IM / backlight per Newhaven Rev2B (voltage rail names unchanged)
    for pn, net in (
        (1, "GND"),
        (7, "+3V3"),
        (8, "+3V3"),
        (31, "GND"),
        (32, "+3V3"),
        (33, "+3V3"),
        (39, "GND"),
    ):
        px, py = pin_xy(pn)
        block += power_sym(net, px - 12.7, py)
        block += wire(px - 12.7, py, px, py)

    # LED-K cathodes tied; LED-A anode label (backlight drive stays on DISP_PWM/Q3)
    for pn in (34, 35, 36, 37):
        px, py = pin_xy(pn)
        block += f'''
	(label "LED_K"
		(at {px - 12.7} {py} 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right)
		)
		(uuid "{uid()}")
	)'''
        block += wire(px - 12.7, py, px, py)
    # vertical tie
    for a, b in ((34, 35), (35, 36), (36, 37)):
        ax, ay = pin_xy(a)
        bx, by = pin_xy(b)
        block += wire(ax - 15.24, ay, bx - 15.24, by)
        block += wire(ax - 15.24, ay, ax - 12.7, ay)
        block += wire(bx - 15.24, by, bx - 12.7, by)

    px, py = pin_xy(38)
    block += f'''
	(label "LED_A_BL"
		(at {px - 12.7} {py} 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right)
		)
		(uuid "{uid()}")
	)'''
    block += wire(px - 12.7, py, px, py)

    # Pin callouts
    for pn, name in (
        (1, "GND"),
        (6, "SDO"),
        (7, "VDD"),
        (8, "VDDI"),
        (9, "SDA"),
        (10, "CSX"),
        (11, "SCL"),
        (12, "DCX"),
        (30, "RESX"),
        (31, "IM0"),
        (32, "IM1"),
        (33, "IM2"),
        (38, "LED-A"),
        (39, "GND"),
        (40, "TE"),
    ):
        px, py = pin_xy(pn)
        block += f'''
	(text "{pn} {name}"
		(exclude_from_sim no)
		(at {px + 2.54} {py} 0)
		(effects
			(font
				(size 0.762 0.762)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)'''

    sch = insert_before_close(sch, block)
    path.write_text(sch)
    print("  display done")


def fix_rf() -> None:
    print("RF path...")
    path = ROOT / "rf.kicad_sch"
    sch = path.read_text()
    pe_body = extract_symbol(SDR_SYM.read_text(), "PE42820")
    sch = embed_lib_symbol(sch, pe_body, "PE42820", "PE42820")

    # Remove provisional BGS12 stub
    for ref in ("U14", "L9", "C96"):
        sch = remove_symbol(sch, ref)
    for name in ("RF_ANT_COMMON", "RF_UHF_PATH", "RF_VHF_PATH"):
        sch = remove_label(sch, name)
    sch = remove_text_box_starting(sch, "VHF/UHF dual-band")
    sch = remove_wires_near(
        sch,
        [
            (247.65, 60.96),
            (295.91, 60.96),
            (295.91, 107.7),
            (269.24, 78.74),
            (282.54, 78.74),
            (282.54, 97.46),
            (320.04, 71.12),
            (308.61, 71.12),
            (308.61, 101.35),
            (320.04, 88.9),
            (308.61, 93.69),
            (332.74, 88.9),
            (337.82, 88.9),
            (345.44, 88.9),
            (345.44, 99.06),
            (345.44, 101.6),
            (335.28, 88.9),
            (262.89, 73.66),
            (265.43, 73.66),
        ],
        tol=0.25,
    )

    # Keep existing RF_BAND_SEL hier label if present; else add
    if '(hierarchical_label "RF_BAND_SEL"' not in sch:
        # will add in block
        pass
    else:
        # move near new switch
        sch = re.sub(
            r'(\(hierarchical_label "RF_BAND_SEL"\n\t\t\(shape input\)\n\t\t\(at )[0-9.-]+ [0-9.-]+',
            r"\g<1>252.73 20.32",
            sch,
            count=1,
        )

    vhf_y = 60.96
    x0 = 300.0
    block = f'''
	(text_box "RF path from SDR-repeater Design C (schematic only)\\nJ1 antenna splits to VHF elliptic LPF and UHF FL1.\\nU14 PE42820 CTRL=RF_BAND_SEL: high => RFC-RF1 (VHF).\\nRFC feeds T/R U9 via C15. Shared GRF5604 kept.\\nNo rail/label/GND renames; no PCB change."
		(exclude_from_sim no)
		(at 175.26 10.16 0)
		(size 100 25)
		(margins 0.9525 0.9525 0.9525 0.9525)
		(stroke
			(width 0)
			(type solid)
		)
		(fill
			(type none)
		)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left top)
		)
		(uuid "{uid()}")
	)
	(symbol
		(lib_id "PE42820:PE42820")
		(at 252.73 40.64 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "U14"
			(at 221 27 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "PE42820"
			(at 221 29.5 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" "parts:PE42820"
			(at 252.73 40.64 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" "https://www.psemi.com/products/rf-switches/broadband-rf-switches/pe42820"
			(at 252.73 40.64 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "High-power RF SPDT from SDR-repeater band path"
			(at 252.73 40.64 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "MPN" "PE42820B-X"
			(at 252.73 40.64 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
	)
	(label "RF_ANT"
		(at 270.51 68.58 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)
	(label "RF_VHF"
		(at 320.04 55.88 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)
	(label "RF_UHF"
		(at 252.73 55.88 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)
	(label "RF_TR"
		(at 236.22 55.88 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)
	(text "VHF elliptic LPF (SDR-repeater swrfilters values)"
		(exclude_from_sim no)
		(at {x0} 48.26 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)'''

    if '(hierarchical_label "RF_BAND_SEL"' not in sch:
        block += f'''
	(hierarchical_label "RF_BAND_SEL"
		(shape input)
		(at 252.73 20.32 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)'''

    # Antenna split and switch legs
    block += wire(270.51, 73.66, 270.51, 68.58)
    block += wire(270.51, 68.58, 252.73, 68.58)
    block += wire(252.73, 68.58, 252.73, 73.66)  # into FL1 antenna side
    block += wire(270.51, 68.58, 320.04, 68.58)
    block += wire(320.04, 68.58, 320.04, 60.96)
    block += wire(252.73, 55.88, 252.73, 48.0)  # RF2 toward switch
    block += wire(236.22, 55.88, 236.22, 73.66)  # RFC/TR node at C15
    block += wire(236.22, 73.66, 240.03, 73.66)
    block += wire(320.04, 55.88, 265.43, 55.88)
    block += wire(265.43, 55.88, 265.43, 47.0)  # RF1 toward switch
    block += wire(252.73, 20.32, 252.73, 28.0)  # CTRL

    # PE42820 VDD
    block += power_sym("+3V3", 241.3, 53.34)
    block += wire(241.3, 53.34, 251.46, 53.34)

    # VHF LPF series: C28=33p C30=75p C32=68p C34=27p; L11=36n L12=22n L13=24n
    series = [
        ("C97", "Device:C", "33pF"),
        ("L10", "Device:L", "36nH"),
        ("C99", "Device:C", "75pF"),
        ("L14", "Device:L", "22nH"),
        ("C101", "Device:C", "68pF"),
        ("L15", "Device:L", "24nH"),
        ("C103", "Device:C", "27pF"),
    ]
    for i, (ref, lib, val) in enumerate(series):
        x = x0 + i * 15.24
        block += passive(ref, lib, val, x, vhf_y, 90 if lib.endswith(":C") else 0)
        if i == 0:
            block += wire(320.04, 60.96, x - 2.54, vhf_y)
        if i < len(series) - 1:
            block += wire(x + 2.54, vhf_y, x + 15.24 - 2.54, vhf_y)
        else:
            # end of LPF back to RF_VHF label / switch RF1 net
            block += wire(x + 2.54, vhf_y, x + 12.7, vhf_y)
            block += wire(x + 12.7, vhf_y, x + 12.7, 55.88)
            block += wire(x + 12.7, 55.88, 320.04, 55.88)

    # shunt caps C29/C31/C33
    for ref, val, i_series in (("C98", "2.7pF", 1), ("C100", "12pF", 3), ("C102", "15pF", 5)):
        x = x0 + i_series * 15.24
        block += passive(ref, "Device:C", val, x, vhf_y + 12.7, 0)
        block += wire(x, vhf_y, x, vhf_y + 10.16)
        block += power_sym("GND", x, vhf_y + 17.78)

    sch = insert_before_close(sch, block)
    path.write_text(sch)
    print("  RF done")


def main() -> None:
    install_pe42820()
    fix_flashlight()
    fix_display()
    fix_rf()
    # quick checks
    disp = (ROOT / "display.kicad_sch").read_text()
    rf = (ROOT / "rf.kicad_sch").read_text()
    root = (ROOT / "vhf-uhf-handheld.kicad_sch").read_text()
    assert "FLASHLIGHT" not in disp and "FLASHLIGHT" not in root
    assert 'Reference" "J5"' in disp and "NHD-2.4-240320AF-CSXP" in disp
    assert "PE42820" in rf and 'Reference" "U14"' in rf
    assert "33pF" in rf and "36nH" in rf
    print("OK")


if __name__ == "__main__":
    main()
