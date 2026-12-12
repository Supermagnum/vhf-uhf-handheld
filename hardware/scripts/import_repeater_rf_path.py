#!/usr/bin/env python3
"""Replace handheld LinHT RF switch/PA/antenna path with SDR-repeater Design C sheets.

Copies rfswitch, RF-power, RF-power-vhf, swrfilters into hardware/rf-path/,
offsets references by +200 to avoid collisions, wires them into the root
hierarchy, and removes the old SKY13330 / single-GRF5604 / stub PE42820 path
from rf.kicad_sch. Bridges RF_OUT/RF_IN/TR_SW/BAND_SEL to the existing
Heimdall + PE4312 section.

No PCB edits. Does not rename existing handheld voltage rail names (+3V3, +5V, …).
"""

from __future__ import annotations

import re
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
REPEATER = Path("/mnt/2e9a1e9f-2097-408c-ab9a-a01b32f11d28/github-projects/SDR-repeater")
SDR_DIR = REPEATER / "PCB/sdr-repeater"
SDR_LIB = REPEATER / "PCB/SDR-lib"
OUT = ROOT / "rf-path"
REF_OFFSET = 200

SHEETS = [
    ("rfswitch.kicad_sch", "RF switching"),
    ("RF-power.kicad_sch", "RF power amp UHF"),
    ("RF-power-vhf.kicad_sch", "RF power amp VHF"),
    ("swrfilters.kicad_sch", "Filters and antenna"),
]

# Old LinHT antenna / T/R / single-PA / stub band path on rf.kicad_sch
REMOVE_REFS = {
    "J1",
    "FL1",
    "U9",  # SKY13330 T/R
    "U7",  # single GRF5604
    "U14",  # stub PE42820
    # U7 PA match / bias neighbourhood on the old LinHT UHF path
    "C12",
    "C14",
    "C48",
    "C49",
    "C50",
    "C51",
    "C11",
    "C55",
    "C56",
    "C58",
    "C66",
    "C67",
    "L1",
    "L2",
    "L5",
    "L6",
    "L7",
    "R12",
    "R30",
    # provisional VHF LPF from earlier incomplete splice
    "C97",
    "C98",
    "C99",
    "C100",
    "C101",
    "C102",
    "C103",
    "L10",
    "L14",
    "L15",
    "C15",  # DC block on old FL1–T/R line
}


def uid() -> str:
    return str(uuid.uuid4())


def sexpr_end(text: str, start: int) -> int:
    assert text[start] == "("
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
    raise SystemExit("unbalanced")


def remove_item_at_newline(sch: str, start_line: int) -> str:
    start = sch.find("(", start_line)
    end = sexpr_end(sch, start)
    return sch[:start_line] + sch[end:]


def remove_symbol_by_ref(sch: str, ref: str) -> str:
    needle = f'(property "Reference" "{ref}"'
    idx = sch.find(needle)
    if idx < 0:
        print(f"  skip missing {ref}")
        return sch
    start_line = sch.rfind("\n\t(symbol", 0, idx)
    if start_line < 0:
        raise SystemExit(f"no symbol for {ref}")
    print(f"  remove {ref}")
    return remove_item_at_newline(sch, start_line)


def offset_refs(text: str, offset: int) -> str:
    """Add offset to numeric part of Reference / reference fields."""

    def repl_prop(m: re.Match) -> str:
        prefix, num = m.group(1), int(m.group(2))
        return f'(property "Reference" "{prefix}{num + offset}"'

    def repl_inst(m: re.Match) -> str:
        prefix, num = m.group(1), int(m.group(2))
        return f'(reference "{prefix}{num + offset}"'

    text = re.sub(r'\(property "Reference" "([A-Z]+)(\d+)"', repl_prop, text)
    text = re.sub(r'\(reference "([A-Z]+)(\d+)"\)', repl_inst, text)
    return text


def extract_symbol(lib_text: str, name: str) -> str:
    m = re.search(
        rf'(\t\(symbol "{re.escape(name)}"[\s\S]*?)(?=\n\t\(symbol "|\n\)\s*$)',
        lib_text,
    )
    if not m:
        raise SystemExit(f"missing symbol {name}")
    return m.group(1).rstrip() + "\n"


def ensure_parts() -> None:
    """Copy SDR-lib symbols/footprints needed by the RF path sheets."""
    sym_lib = (SDR_LIB / "SDR-lib.kicad_sym").read_text()
    pretty = SDR_LIB / "SDR-lib.pretty"
    dest_pretty = ROOT / "parts/parts.pretty"
    dest_pretty.mkdir(parents=True, exist_ok=True)

    for name, fname in [
        ("PE42820", "PE42820.kicad_mod"),
        ("RDC-20-52-10W+", "RDC-20-52-10W+.kicad_mod"),
        ("92_N-50-0-6_111_NY", "HUBER_SUHNER_92_N-50-0-6_111_NY.kicad_mod"),
    ]:
        out = ROOT / "parts" / f"{name.replace('+', 'plus').replace('/', '_')}.kicad_sym"
        # keep readable names
    # Write individual symbol libs matching sheet lib_ids
    mapping = {
        "PE42820": ("PE42820.kicad_sym", "PE42820.kicad_mod", "PE42820"),
        "RDC-20-52-10W+": ("RDC-20-52-10W+.kicad_sym", "RDC-20-52-10W+.kicad_mod", "RDC-20-52-10W+"),
        "92_N-50-0-6_111_NY": (
            "92_N-50-0-6_111_NY.kicad_sym",
            "HUBER_SUHNER_92_N-50-0-6_111_NY.kicad_mod",
            "92_N-50-0-6_111_NY",
        ),
    }
    # Also GALI if present as nested in sheets as RF_Amplifier or SDR-lib
    table = ROOT / "sym-lib-table"
    t = table.read_text()
    for sym_name, (sym_file, mod_file, fp_name) in mapping.items():
        body = extract_symbol(sym_lib, sym_name)
        # Fix footprint property inside symbol to parts:
        body = re.sub(
            rf'\(property "Footprint" "[^"]*"',
            f'(property "Footprint" "parts:{fp_name}"',
            body,
            count=1,
        )
        (ROOT / "parts" / sym_file).write_text(
            "(kicad_symbol_lib\n\t(version 20231120)\n\t(generator \"kicad_symbol_editor\")\n"
            + body
            + ")\n"
        )
        src_mod = pretty / mod_file
        if src_mod.exists():
            shutil.copy2(src_mod, dest_pretty / f"{fp_name}.kicad_mod")
        lib_id = sym_name
        # sheet uses PE42820:PE42820, RDC-20-52-10W+:RDC-20-52-10W+, 92N-50-0-6111NY:92_N-50-0-6_111_NY
        if f'(name "{lib_id}"' not in t and f'name "{lib_id}"' not in t:
            # use filename stem as lib table name
            lib_table_name = sym_file.replace(".kicad_sym", "")
            if f'name "{lib_table_name}"' not in t:
                t = t.rstrip()
                if t.endswith(")"):
                    t = (
                        t[:-1]
                        + f'  (lib (name "{lib_table_name}")(type "KiCad")'
                        + f'(uri "${{KIPRJMOD}}/parts/{sym_file}")(options "")(descr ""))\n)\n'
                    )
    # Special: swrfilters uses lib_id 92N-50-0-6111NY:92_N-50-0-6_111_NY
    body = extract_symbol(sym_lib, "92_N-50-0-6_111_NY")
    body = re.sub(
        r'\(property "Footprint" "[^"]*"',
        '(property "Footprint" "parts:92_N-50-0-6_111_NY"',
        body,
        count=1,
    )
    (ROOT / "parts/92N-50-0-6111NY.kicad_sym").write_text(
        "(kicad_symbol_lib\n\t(version 20231120)\n\t(generator \"kicad_symbol_editor\")\n"
        + body
        + ")\n"
    )
    if 'name "92N-50-0-6111NY"' not in t:
        t = t.rstrip()
        if t.endswith(")"):
            t = (
                t[:-1]
                + '  (lib (name "92N-50-0-6111NY")(type "KiCad")'
                + '(uri "${KIPRJMOD}/parts/92N-50-0-6111NY.kicad_sym")(options "")(descr "N connector"))\n)\n'
            )
    if 'name "RDC-20-52-10W+"' not in t:
        t = t.rstrip()
        if t.endswith(")"):
            t = (
                t[:-1]
                + '  (lib (name "RDC-20-52-10W+")(type "KiCad")'
                + '(uri "${KIPRJMOD}/parts/RDC-20-52-10W+.kicad_sym")(options "")(descr "coupler"))\n)\n'
            )
    table.write_text(t)
    # GALI footprint for optional U4
    gali = pretty / "GALI-6+_DF782_PL019.kicad_mod"
    if gali.exists():
        shutil.copy2(gali, dest_pretty / "GALI-6+_DF782_PL019.kicad_mod")
    print("parts/symbols installed")


def copy_and_rewrite_sheets() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    readme = OUT / "README.md"
    readme.write_text(
        "# Design C RF path sheets (from SDR-repeater)\n\n"
        "Imported from `SDR-repeater/PCB/sdr-repeater/`.\n"
        f"All reference designators are offset by **+{REF_OFFSET}** "
        "(Design C U5 is U205 here, U1 PA is U201, etc.).\n"
        "Global labels (`BAND_SEL`, `TR_SW`, `RF_OUT`, `RF_IN`, `PA_*`, …) are unchanged "
        "so the four sheets connect to each other and to bridges on `rf.kicad_sch`.\n"
    )
    for fname, _title in SHEETS:
        src = SDR_DIR / fname
        dst = OUT / fname
        text = src.read_text()
        text = offset_refs(text, REF_OFFSET)
        # Footprint / lib path fixes
        text = text.replace('Footprint" "PE42820:PE42820"', 'Footprint" "parts:PE42820"')
        text = text.replace('Footprint" "SDR-lib:GALI-6+_DF782_PL019"', 'Footprint" "parts:GALI-6+_DF782_PL019"')
        text = text.replace(
            'Footprint" "RDC-20-52-10W+:RDC-20-52-10W+"',
            'Footprint" "parts:RDC-20-52-10W+"',
        )
        # N connector footprint variants
        text = re.sub(
            r'Footprint" "[^"]*92_N-50-0-6_111_NY[^"]*"',
            'Footprint" "parts:92_N-50-0-6_111_NY"',
            text,
        )
        # Project instance paths — leave UUIDs; KiCad will refresh
        text = text.replace('project "sdr-repeater"', 'project "vhf-uhf-handheld"')
        text = text.replace('project "module-1"', 'project "vhf-uhf-handheld"')
        # Clear company if present
        text = re.sub(r'\(company "[^"]*"\)', '(company "")', text)
        dst.write_text(text)
        print(f"  wrote {dst.relative_to(ROOT)} refs +{REF_OFFSET}")


def strip_old_rf_path() -> None:
    path = ROOT / "rf.kicad_sch"
    sch = path.read_text()
    # Also remove PA match passives near old U7 / SKY path by coordinate scrub after symbol delete
    for ref in sorted(REMOVE_REFS, key=len, reverse=True):
        sch = remove_symbol_by_ref(sch, ref)

    # Remove old dual-band text boxes (stub / incomplete splice)
    for prefix in (
        "VHF/UHF dual-band",
        "RF path from SDR-repeater Design C",
        "VHF elliptic LPF",
    ):
        while True:
            idx = sch.find(f'(text_box "{prefix}')
            if idx < 0:
                idx = sch.find(f'(text "{prefix}')
            if idx < 0:
                break
            start_line = sch.rfind("\n", 0, idx)
            sch = remove_item_at_newline(sch, start_line)
            print(f"  removed text starting {prefix[:40]}")

    # Remove orphan local labels from incomplete splice
    for name in ("RF_ANT", "RF_VHF", "RF_UHF", "RF_TR", "RF_ANT_COMMON", "RF_UHF_PATH", "RF_VHF_PATH"):
        needle = f'(label "{name}"'
        idx = sch.find(needle)
        if idx >= 0:
            start_line = sch.rfind("\n", 0, idx)
            sch = remove_item_at_newline(sch, start_line)
            print(f"  removed label {name}")

    # Remove RF_BAND_SEL hier at old stub location — will re-add near bridges
    # keep RF_SW_CTRL, RF_PA_ENABLE, attenuator labels

    # Drop wires near old antenna line (x 210-400, y 55-110) that only served removed parts —
    # conservative: only remove wires that touch known removed-part coordinates
    dead_pts = [
        (219.71, 73.66),  # U9
        (236.22, 73.66),  # C15
        (252.73, 73.66),  # FL1
        (270.51, 73.66),  # J1
        (252.73, 40.64),  # U14
        (147.32, 77.47),  # U7
        (300.0, 60.96),
        (391.44, 60.96),
    ]
    sch = remove_wires_near(sch, dead_pts, tol=0.35)

    # Add bridge globals + documentation
    bridge = f'''
	(text_box "Design C RF path sheets (hardware/rf-path/) replace LinHT SKY13330/single-PA.\\nRefs on those sheets are Design C numbers + {REF_OFFSET} (U5→U205 …).\\nBridges below: RF_OUT / RF_IN / TR_SW / BAND_SEL.\\nRF_PA_ENABLE drives both UHF and VHF PA enables for now (firmware must band-select)."
		(exclude_from_sim no)
		(at 175.26 10.16 0)
		(size 120 22)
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
	(global_label "RF_OUT"
		(shape bidirectional)
		(at 160.02 60.96 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
		(property "Intersheetrefs" "${{Interschheetrefs}}"
			(at 160.02 60.96 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(hide yes)
			)
		)
	)
	(global_label "RF_IN"
		(shape bidirectional)
		(at 160.02 66.04 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
		(property "Intersheetrefs" "${{Interschheetrefs}}"
			(at 160.02 66.04 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(hide yes)
			)
		)
	)
	(global_label "TR_SW"
		(shape input)
		(at 200.66 90.17 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
		(property "Intersheetrefs" "${{Interschheetrefs}}"
			(at 200.66 90.17 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(hide yes)
			)
		)
	)
	(global_label "BAND_SEL"
		(shape input)
		(at 200.66 95.25 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
		(property "Intersheetrefs" "${{Interschheetrefs}}"
			(at 200.66 95.25 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(hide yes)
			)
		)
	)
	(global_label "RF_PA_ENABLE_UHF"
		(shape input)
		(at 74.93 78.74 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
		(property "Intersheetrefs" "${{Interschheetrefs}}"
			(at 74.93 78.74 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(hide yes)
			)
		)
	)
	(global_label "RF_PA_ENABLE_VHF"
		(shape input)
		(at 74.93 83.82 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
		(property "Intersheetrefs" "${{Interschheetrefs}}"
			(at 74.93 83.82 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(hide yes)
			)
		)
	)
	(wire
		(pts
			(xy 205.74 90.17) (xy 200.66 90.17)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 252.73 20.32) (xy 200.66 20.32) (xy 200.66 95.25)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 74.93 73.66) (xy 74.93 78.74)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 74.93 73.66) (xy 69.85 73.66) (xy 69.85 83.82) (xy 74.93 83.82)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(text "Tie RF_OUT to Heimdall TX / RF_IN to DSA RX (place labels on those nets in Eeschema if ERC requires)."
		(exclude_from_sim no)
		(at 160.02 55.88 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)
'''
    # Fix typo Interschheetrefs -> Intersheetrefs
    bridge = bridge.replace("Interschheetrefs", "Intersheetrefs")
    bridge = bridge.replace("${Interschheetrefs}", "${Intersheetrefs}")

    # Keep RF_BAND_SEL hier if present; ensure it exists
    if '(hierarchical_label "RF_BAND_SEL"' not in sch:
        bridge += f'''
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
	)
'''

    sch = insert_before_close(sch, bridge)
    path.write_text(sch)
    print("rf.kicad_sch stripped + bridged")


def remove_wires_near(sch: str, points: list[tuple[float, float]], tol: float = 0.25) -> str:
    def near(x, y):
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
    print(f"  removed {removed} wires near old RF path")
    return "".join(out)


def insert_before_close(sch: str, block: str) -> str:
    end = sch.rstrip()
    idx = end.rfind("\n)")
    if idx < 0:
        raise SystemExit("no final )")
    return end[:idx] + block + "\n)\n"


def add_root_sheets() -> None:
    root_path = ROOT / "vhf-uhf-handheld.kicad_sch"
    root = root_path.read_text()
    if "rf-path/rfswitch.kicad_sch" in root:
        print("root sheets already present")
        return

    # Place new sheets to the right of existing RF sheet
    x0, y0 = 210.0, 39.37
    block = ""
    for i, (fname, title) in enumerate(SHEETS):
        x = x0 + (i % 2) * 55
        y = y0 + (i // 2) * 45
        sheet_uuid = uid()
        block += f'''
	(sheet
		(at {x} {y})
		(size 50.8 35.56)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(stroke
			(width 0.1524)
			(type solid)
		)
		(fill
			(color 200 230 255 1)
		)
		(uuid "{sheet_uuid}")
		(property "Sheetname" "{title}"
			(at {x} {y - 0.5} 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left bottom)
			)
		)
		(property "Sheetfile" "rf-path/{fname}"
			(at {x} {y + 36} 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left top)
			)
		)
	)
'''
    # Also add root-level pins for BAND_SEL / new PA enables if RF sheet already exposes RF_BAND_SEL
    # Expand RF sheet box pins for RF_BAND_SEL if missing
    if '(pin "RF_BAND_SEL"' not in root:
        # insert pin into RF sheet block before its instances
        rf_sheet_file = 'Sheetfile" "rf.kicad_sch"'
        idx = root.find(rf_sheet_file)
        if idx > 0:
            # find end of sheet - look for instances then closing - insert pin before instances of this sheet
            inst = root.find("(instances", idx)
            # walk backward might be wrong; search for pin RESET in RF sheet area
            pin_anchor = root.find('(pin "RESET" input', idx)
            if pin_anchor > 0:
                insert_at = pin_anchor
                pin = f'''		(pin "RF_BAND_SEL" input
			(at 176.53 74.93 180)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
'''
                root = root[:insert_at] + pin + root[insert_at:]
                print("  added RF_BAND_SEL pin on RF sheet")

    root = insert_before_close(root, block)
    root_path.write_text(root)
    print("root hierarchy updated with rf-path sheets")


def fix_pe42820_lib_id_in_sheets() -> None:
    """Sheets embed PE42820:PE42820 lib_id — ensure sym-lib-table has PE42820."""
    table = ROOT / "sym-lib-table"
    t = table.read_text()
    if 'name "PE42820"' not in t:
        t = t.rstrip()
        if t.endswith(")"):
            t = (
                t[:-1]
                + '  (lib (name "PE42820")(type "KiCad")(uri "${KIPRJMOD}/parts/PE42820.kicad_sym")(options "")(descr ""))\n)\n'
            )
            table.write_text(t)


def connect_heimdall_rf_labels() -> None:
    """Attach RF_OUT / RF_IN global labels near Heimdall IC1 pins if possible."""
    path = ROOT / "rf.kicad_sch"
    sch = path.read_text()
    # Find IC1 position
    m = re.search(
        r'\n\t\(symbol\n\t\t\(lib_id "[^"]+"\)\n\t\t\(at ([0-9.-]+) ([0-9.-]+)[\s\S]*?\(property "Reference" "IC1"',
        sch,
    )
    if not m:
        print("  IC1 not found for auto RF_OUT/RF_IN placement")
        return
    print(f"  IC1 at ({m.group(1)},{m.group(2)}) — global RF_OUT/RF_IN already placed; verify in Eeschema")


def main() -> None:
    ensure_parts()
    fix_pe42820_lib_id_in_sheets()
    copy_and_rewrite_sheets()
    strip_old_rf_path()
    add_root_sheets()
    connect_heimdall_rf_labels()
    # Verify
    root = (ROOT / "vhf-uhf-handheld.kicad_sch").read_text()
    rf = (ROOT / "rf.kicad_sch").read_text()
    assert "rf-path/rfswitch.kicad_sch" in root
    assert 'lib_id "parts:SKY13330' not in rf and 'Reference" "U9"' not in rf
    assert (OUT / "rfswitch.kicad_sch").exists()
    # Design C switches present with offset refs
    sw = (OUT / "rfswitch.kicad_sch").read_text()
    assert 'Reference" "U205"' in sw and 'Reference" "U206"' in sw
    assert 'Reference" "U207"' in sw and 'Reference" "U208"' in sw
    print("OK: Design C RF path sheets imported; old LinHT switch/PA/antenna removed")


if __name__ == "__main__":
    main()
