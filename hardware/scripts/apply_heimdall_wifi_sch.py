#!/usr/bin/env python3
"""Schematic-only edits: Heimdall RFIC, dual-band path, Murata Type 2EL Wi-Fi/BT."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROOT_UUID = "73efc1fc-21f6-4aef-9f73-508fe18fa32e"
RF_SHEET_UUID = "396f7379-aa29-4457-8ed7-53dec5fceba4"
WIFI_SHEET_UUID = "a7c3e91d-4b2f-4e8a-9c1d-5f6e8a2b3c4d"


def uid() -> str:
    return str(uuid.uuid4())


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"missing expected string for {label}")
    return text.replace(old, new, 1)


def embed_symbol(sch: str, sym_path: Path, lib_name: str, sym_name: str) -> str:
    """Embed lib_name:sym_name into lib_symbols if absent."""
    key = f'(symbol "{lib_name}:{sym_name}"'
    if key in sch:
        return sch
    raw = sym_path.read_text()
    m = re.search(rf'\(symbol "{re.escape(sym_name)}"(.*)\n\t\(embedded_fonts no\)\n\t\)\n\)\s*$', raw, re.S)
    if not m:
        m = re.search(rf'\(symbol "{re.escape(sym_name)}"(.*)\n\t\)\n\)\s*$', raw, re.S)
    if not m:
        raise SystemExit(f"could not parse symbol {sym_path}")
    body = m.group(0)
    # strip outer lib wrapper
    body = re.sub(r'^\(kicad_symbol_lib\n.*?\n', '', body, count=1, flags=re.S)
    body = re.sub(r'\n\)\s*$', '', body)
    body = body.replace(f'(symbol "{sym_name}"', f'(symbol "{lib_name}:{sym_name}"', 1)
    # indent one level for lib_symbols child
    body = "\n".join("\t" + line if line else line for line in body.splitlines())
    start = sch.find("(lib_symbols")
    if start < 0:
        raise SystemExit("no lib_symbols")
    depth = 0
    pos = start
    end_lib = None
    while pos < len(sch):
        ch = sch[pos]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                end_lib = pos
                break
        pos += 1
    if end_lib is None:
        raise SystemExit("lib_symbols end not found")
    return sch[:end_lib] + "\n" + body + "\n\t" + sch[end_lib:]


def patch_heimdall(rf: str) -> str:
    ic1_uuid = "af080030-0d5b-4859-9219-11b3ff4f1147"
    start = rf.find(f'(uuid "{ic1_uuid}")')
    if start < 0:
        raise SystemExit("IC1 uuid not found")
    # walk back to symbol start
    sym_start = rf.rfind("\n\t(symbol\n", 0, start)
    if sym_start < 0:
        raise SystemExit("IC1 symbol start not found")
    sym_start += 1
    end = rf.find("\n\t(symbol\n", start + 10)
    if end < 0:
        raise SystemExit("IC1 symbol end not found")
    block = rf[sym_start:end]
    reps = [
        ('(property "Value" "SX1255IWLTRT"', '(property "Value" "Heimdall X1"'),
        (
            '(property "Description" "RF Transceiver RF Front End Transceiver"',
            '(property "Description" "Heimdall X1 / HT13G-M RFIC (SX1255 pin-compatible)"',
        ),
        ('(property "Manufacturer_Name" "SEMTECH"', '(property "Manufacturer_Name" "M17 / Heimdall"'),
        ('(property "Manufacturer_Part_Number" "SX1255IWLTRT"', '(property "Manufacturer_Part_Number" "Heimdall-X1"'),
        ('(property "MPN" "SX1255IWLTRT"', '(property "MPN" "Heimdall-X1"'),
        ('(property "PN" "947-SX1255IWLTRT"', '(property "PN" "Heimdall-X1"'),
        ('(property "LCSC" "C89372"', '(property "LCSC" ""'),
    ]
    for old, new in reps:
        if old not in block:
            raise SystemExit(f"IC1 field missing: {old}")
        block = block.replace(old, new, 1)
    rf = rf[:sym_start] + block + rf[end:]

    # lib symbol Value (display alias)
    lib_pat = re.compile(
        r'(\(symbol "SX1255:SX1255IWLTRT"\n(?:.*?\n){0,30}?\t\t\t\(property "Value" ")SX1255IWLTRT(")',
        re.S,
    )
    rf, n = lib_pat.subn(r"\1Heimdall X1 (SX1255 pinout)\2", rf, count=1)
    if n != 1:
        raise SystemExit(f"lib Value replace failed ({n})")
    return rf


def append_dual_band(rf: str) -> str:
    rf = embed_symbol(rf, ROOT / "parts/BGS12P2L6.kicad_sym", "BGS12P2L6", "BGS12P2L6")
    path = f"/{ROOT_UUID}/{RF_SHEET_UUID}"
    block = f'''
	(text_box "VHF/UHF dual-band (Heimdall X1 / HT13G-M)\\nBand select RF_BAND_SEL (SoC GPIO) drives U14 BGS12P2L6.\\nUHF path: existing FL1 LFCN-490+.\\nVHF path: discrete elliptic LPF (L9/C96 provisional).\\nPA: shared GRF5604; VHF match switched (TBD).\\nChip band_sel is in-register; RF_BAND_SEL selects external filter path.\\nSchematic only — no PCB change in this step."
		(exclude_from_sim no)
		(at 247.65 25.4 0)
		(size 76.2 30.48)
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
	(hierarchical_label "RF_BAND_SEL"
		(shape input)
		(at 247.65 60.96 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)
	(label "RF_ANT_COMMON"
		(at 269.24 78.74 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)
	(label "RF_UHF_PATH"
		(at 320.04 71.12 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)
	(label "RF_VHF_PATH"
		(at 320.04 88.9 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 247.65 60.96) (xy 295.91 60.96) (xy 295.91 107.7)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 269.24 78.74) (xy 282.54 78.74) (xy 282.54 97.46)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 320.04 71.12) (xy 308.61 71.12) (xy 308.61 101.35)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 320.04 88.9) (xy 308.61 88.9) (xy 308.61 93.69)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(symbol
		(lib_id "BGS12P2L6:BGS12P2L6")
		(at 295.91 95 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "U14"
			(at 295.91 80.01 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "BGS12P2L6"
			(at 295.91 82.55 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" "parts:TSLP-6-4"
			(at 295.91 95 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" ""
			(at 295.91 95 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "SPDT RF switch — VHF/UHF band path select"
			(at 295.91 95 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(pin "2" (uuid "{uid()}"))
		(pin "3" (uuid "{uid()}"))
		(pin "4" (uuid "{uid()}"))
		(pin "5" (uuid "{uid()}"))
		(pin "6" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "U14")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "power:+3V3")
		(at 288.29 107.7 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "#PWR0900"
			(at 288.29 111.76 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "+3V3"
			(at 288.29 103.505 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" ""
			(at 288.29 107.7 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" ""
			(at 288.29 107.7 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "Power symbol creates a global label with name +3V3"
			(at 288.29 107.7 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "#PWR0900")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "power:GND")
		(at 303.53 107.7 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "#PWR0901"
			(at 303.53 114.05 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "GND"
			(at 303.53 111.76 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" ""
			(at 303.53 107.7 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" ""
			(at 303.53 107.7 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "Power symbol creates a global label with name GND"
			(at 303.53 107.7 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "#PWR0901")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "Device:L_Small")
		(at 335.28 88.9 90)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "L9"
			(at 338.328 87.63 90)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "TBD_VHF"
			(at 338.328 90.17 90)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" "Inductor_SMD:L_0805_2012Metric"
			(at 335.28 88.9 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" ""
			(at 335.28 88.9 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "VHF harmonic LPF series L (provisional)"
			(at 335.28 88.9 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(pin "2" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "L9")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "Device:C_Small")
		(at 345.44 101.6 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "C96"
			(at 348.488 100.33 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "TBD_VHF"
			(at 348.488 102.87 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" "Capacitor_SMD:C_0402_1005Metric"
			(at 345.44 101.6 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" ""
			(at 345.44 101.6 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "VHF harmonic LPF shunt C (provisional)"
			(at 345.44 101.6 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(pin "2" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "C96")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "power:GND")
		(at 345.44 109.22 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "#PWR0902"
			(at 345.44 115.57 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "GND"
			(at 345.44 113.03 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" ""
			(at 345.44 109.22 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" ""
			(at 345.44 109.22 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "Power symbol creates a global label with name GND"
			(at 345.44 109.22 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "#PWR0902")
					(unit 1)
				)
			)
		)
	)
	(wire
		(pts
			(xy 320.04 88.9) (xy 332.74 88.9)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 337.82 88.9) (xy 345.44 88.9) (xy 345.44 99.06)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
'''
    if not rf.rstrip().endswith(")"):
        raise SystemExit("rf.kicad_sch unexpected ending")
    # insert before final closing paren of root sch
    rf = rf.rstrip()
    if rf.endswith(")"):
        rf = rf[:-1] + block + ")\n"
    return rf


def write_wifi_sheet() -> None:
    path = f"/{ROOT_UUID}/{WIFI_SHEET_UUID}"
    sch = f'''(kicad_sch
	(version 20250114)
	(generator "eeschema")
	(generator_version "9.0")
	(uuid "{WIFI_SHEET_UUID}")
	(paper "A4")
	(title_block
		(title "LinHT - Wi-Fi / Bluetooth (Murata Type 2EL)")
		(date "2026-12-12")
		(rev "D+")
		(company "M17 Foundation")
		(comment 1 "LBES5PL2EL / IW612 — schematic only")
	)
	(lib_symbols
	)
	(text_box "Murata LBES5PL2EL (Type 2EL, NXP IW612)\\nWi-Fi: SDIO (SoC USDHC2 / SD2_*)\\nBluetooth: 4-wire UART + PCM\\nAntenna: shared ANT0 via Hirose U.FL-R-SMT-1(10)\\nANT1 left for optional dedicated BT/802.15.4\\nPower: existing +3V3 / +1V8 rails (unchanged)\\nBT UART maps to MCM UART2 (was NC). PCM maps to free SoC GPIOs."
		(exclude_from_sim no)
		(at 25.4 20.32 0)
		(size 101.6 27.94)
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
	(hierarchical_label "SD2_{{CMD}}"
		(shape bidirectional)
		(at 30.48 60.96 180)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "SD2_{{CLK}}"
		(shape input)
		(at 30.48 63.5 180)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "SD2_{{D0}}"
		(shape bidirectional)
		(at 30.48 66.04 180)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "SD2_{{D1}}"
		(shape bidirectional)
		(at 30.48 68.58 180)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "SD2_{{D2}}"
		(shape bidirectional)
		(at 30.48 71.12 180)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "SD2_{{D3}}"
		(shape bidirectional)
		(at 30.48 73.66 180)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "BT_UART_TX"
		(shape input)
		(at 165.1 55.88 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "BT_UART_RX"
		(shape output)
		(at 165.1 58.42 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "BT_UART_CTS"
		(shape output)
		(at 165.1 60.96 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "BT_UART_RTS"
		(shape input)
		(at 165.1 63.5 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "BT_PCM_CLK"
		(shape bidirectional)
		(at 165.1 71.12 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "BT_PCM_SYNC"
		(shape bidirectional)
		(at 165.1 73.66 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "BT_PCM_DOUT"
		(shape bidirectional)
		(at 165.1 76.2 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "BT_PCM_DIN"
		(shape bidirectional)
		(at 165.1 78.74 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left)
		)
		(uuid "{uid()}")
	)
	(hierarchical_label "WL_PD_N"
		(shape input)
		(at 30.48 81.28 180)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right)
		)
		(uuid "{uid()}")
	)
	(label "WL_ANT"
		(at 97.79 40.64 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify left bottom)
		)
		(uuid "{uid()}")
	)
	(symbol
		(lib_id "LBES5PL2EL:LBES5PL2EL")
		(at 97.79 66.04 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "U15"
			(at 97.79 40.64 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "LBES5PL2EL"
			(at 97.79 43.18 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Footprint" ""
			(at 97.79 66.04 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" "https://www.murata.com/en-sg/products/connectivitymodule/wi-fi-bluetooth/overview/lineup/type2el"
			(at 97.79 66.04 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "Murata Type 2EL Wi-Fi/BT module"
			(at 97.79 66.04 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "MPN" "LBES5PL2EL"
			(at 97.79 66.04 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "12" (uuid "{uid()}"))
		(pin "13" (uuid "{uid()}"))
		(pin "31" (uuid "{uid()}"))
		(pin "30" (uuid "{uid()}"))
		(pin "54" (uuid "{uid()}"))
		(pin "40" (uuid "{uid()}"))
		(pin "10" (uuid "{uid()}"))
		(pin "42" (uuid "{uid()}"))
		(pin "44" (uuid "{uid()}"))
		(pin "48" (uuid "{uid()}"))
		(pin "45" (uuid "{uid()}"))
		(pin "47" (uuid "{uid()}"))
		(pin "46" (uuid "{uid()}"))
		(pin "49" (uuid "{uid()}"))
		(pin "51" (uuid "{uid()}"))
		(pin "50" (uuid "{uid()}"))
		(pin "52" (uuid "{uid()}"))
		(pin "57" (uuid "{uid()}"))
		(pin "61" (uuid "{uid()}"))
		(pin "59" (uuid "{uid()}"))
		(pin "60" (uuid "{uid()}"))
		(pin "15" (uuid "{uid()}"))
		(pin "18" (uuid "{uid()}"))
		(pin "23" (uuid "{uid()}"))
		(pin "1" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "U15")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "Connector:Conn_Coaxial")
		(at 97.79 25.4 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "J15"
			(at 101.6 24.13 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(property "Value" "U.FL-R-SMT-1(10)"
			(at 101.6 26.67 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(property "Footprint" "parts:Connector_ufl_1909763-1"
			(at 97.79 25.4 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Datasheet" ""
			(at 97.79 25.4 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" "Hirose U.FL receptacle for BT/Wi-Fi antenna pigtail"
			(at 97.79 25.4 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "LCSC" "C88373"
			(at 97.79 25.4 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "MPN" "U.FL-R-SMT-1(10)"
			(at 97.79 25.4 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(pin "2" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "J15")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "power:+3V3")
		(at 55.88 45.72 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "#PWR0910"
			(at 55.88 49.53 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "+3V3"
			(at 55.88 41.91 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "#PWR0910")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "power:+1V8")
		(at 63.5 45.72 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "#PWR0911"
			(at 63.5 49.53 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "+1V8"
			(at 63.5 41.91 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "#PWR0911")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "power:GND")
		(at 97.79 96.52 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "#PWR0912"
			(at 97.79 102.87 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "GND"
			(at 97.79 100.33 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "#PWR0912")
					(unit 1)
				)
			)
		)
	)
	(symbol
		(lib_id "power:GND")
		(at 97.79 33.02 0)
		(unit 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "#PWR0913"
			(at 97.79 39.37 0)
			(hide yes)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Value" "GND"
			(at 97.79 36.83 0)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(pin "1" (uuid "{uid()}"))
		(instances
			(project "vhf-uhf-handheld"
				(path "{path}"
					(reference "#PWR0913")
					(unit 1)
				)
			)
		)
	)
	(wire
		(pts
			(xy 97.79 40.64) (xy 97.79 43.18)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 30.48 60.96) (xy 77.47 60.96)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 30.48 63.5) (xy 77.47 63.5)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 30.48 66.04) (xy 77.47 66.04)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 30.48 68.58) (xy 77.47 68.58)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 30.48 71.12) (xy 77.47 71.12)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 30.48 73.66) (xy 77.47 73.66)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 30.48 81.28) (xy 77.47 81.28) (xy 77.47 68.58)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 118.11 45.72) (xy 118.11 55.88) (xy 165.1 55.88)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 118.11 48.26) (xy 129.54 48.26) (xy 129.54 58.42) (xy 165.1 58.42)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 118.11 50.8) (xy 132.08 50.8) (xy 132.08 60.96) (xy 165.1 60.96)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 118.11 53.34) (xy 134.62 53.34) (xy 134.62 63.5) (xy 165.1 63.5)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 118.11 60.96) (xy 137.16 60.96) (xy 137.16 71.12) (xy 165.1 71.12)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 118.11 63.5) (xy 139.7 63.5) (xy 139.7 73.66) (xy 165.1 73.66)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 118.11 66.04) (xy 142.24 66.04) (xy 142.24 76.2) (xy 165.1 76.2)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 118.11 68.58) (xy 144.78 68.58) (xy 144.78 78.74) (xy 165.1 78.74)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(embedded_fonts no)
)
'''
    # Fix f-string braces for SD2 labels - I used {{ which is correct for literal braces in f-string
    out = ROOT / "wifi-bt.kicad_sch"
    # Embed symbols by opening empty and letting KiCad cache, OR embed now
    text = sch
    # Embed LBES5 and Connector into wifi sheet lib_symbols
    text = embed_symbol(text, ROOT / "parts/LBES5PL2EL.kicad_sym", "LBES5PL2EL", "LBES5PL2EL")
    out.write_text(text)
    print("wrote", out)


def patch_root() -> None:
    root = (ROOT / "vhf-uhf-handheld.kicad_sch").read_text()
    if "wifi-bt.kicad_sch" in root:
        print("root already has wifi sheet")
        return

    # Add RF_BAND_SEL pin to RF sheet symbol
    rf_sheet_pin = '''\t\t(pin "RF_BAND_SEL" input
			(at 201.93 72.39 0)
			(uuid "''' + uid() + '''")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify right)
			)
		)
'''
    root = replace_once(
        root,
        '\t\t(pin "RF_PA_ENABLE" input\n\t\t\t(at 176.53 54.61 180)',
        rf_sheet_pin + '\t\t(pin "RF_PA_ENABLE" input\n\t\t\t(at 176.53 54.61 180)',
        "RF_BAND_SEL pin on RF sheet",
    )

    wifi_sheet = f'''
	(sheet
		(at 214.63 39.37)
		(size 33.02 48.26)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(stroke
			(width 0.1524)
			(type solid)
		)
		(fill
			(color 194 255 194 1)
		)
		(uuid "{WIFI_SHEET_UUID}")
		(property "Sheetname" "WiFi-BT"
			(at 214.63 38.862 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left bottom)
			)
		)
		(property "Sheetfile" "wifi-bt.kicad_sch"
			(at 214.63 88.214 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left top)
			)
		)
		(pin "SD2_{{CLK}}" input
			(at 214.63 45.72 180)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(pin "SD2_{{CMD}}" bidirectional
			(at 214.63 48.26 180)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(pin "SD2_{{D0}}" bidirectional
			(at 214.63 50.8 180)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(pin "SD2_{{D1}}" bidirectional
			(at 214.63 53.34 180)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(pin "SD2_{{D2}}" bidirectional
			(at 214.63 55.88 180)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(pin "SD2_{{D3}}" bidirectional
			(at 214.63 58.42 180)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(pin "WL_PD_N" input
			(at 214.63 63.5 180)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(pin "BT_UART_TX" input
			(at 247.65 45.72 0)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify right)
			)
		)
		(pin "BT_UART_RX" output
			(at 247.65 48.26 0)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify right)
			)
		)
		(pin "BT_UART_CTS" output
			(at 247.65 50.8 0)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify right)
			)
		)
		(pin "BT_UART_RTS" input
			(at 247.65 53.34 0)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify right)
			)
		)
		(pin "BT_PCM_CLK" bidirectional
			(at 247.65 58.42 0)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify right)
			)
		)
		(pin "BT_PCM_SYNC" bidirectional
			(at 247.65 60.96 0)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify right)
			)
		)
		(pin "BT_PCM_DOUT" bidirectional
			(at 247.65 63.5 0)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify right)
			)
		)
		(pin "BT_PCM_DIN" bidirectional
			(at 247.65 66.04 0)
			(uuid "{uid()}")
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify right)
			)
		)
	)
'''
    # Insert wifi sheet before sheet_instances
    if "\n\t(sheet_instances\n" in root:
        root = root.replace("\n\t(sheet_instances\n", wifi_sheet + "\n\t(sheet_instances\n", 1)
    else:
        raise SystemExit("sheet_instances not found in root")

    # Add local labels on root to bridge SoC SD2 to WiFi sheet (place near WiFi sheet)
    bridge = f'''
	(label "SD2_{{CLK}}"
		(at 209.55 45.72 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right bottom)
		)
		(uuid "{uid()}")
	)
	(label "SD2_{{CMD}}"
		(at 209.55 48.26 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right bottom)
		)
		(uuid "{uid()}")
	)
	(label "SD2_{{D0}}"
		(at 209.55 50.8 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right bottom)
		)
		(uuid "{uid()}")
	)
	(label "SD2_{{D1}}"
		(at 209.55 53.34 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right bottom)
		)
		(uuid "{uid()}")
	)
	(label "SD2_{{D2}}"
		(at 209.55 55.88 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right bottom)
		)
		(uuid "{uid()}")
	)
	(label "SD2_{{D3}}"
		(at 209.55 58.42 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right bottom)
		)
		(uuid "{uid()}")
	)
	(label "RF_BAND_SEL"
		(at 207.01 72.39 0)
		(effects
			(font
				(size 1.27 1.27)
			)
			(justify right bottom)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 209.55 45.72) (xy 214.63 45.72)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 209.55 48.26) (xy 214.63 48.26)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 209.55 50.8) (xy 214.63 50.8)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 209.55 53.34) (xy 214.63 53.34)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 209.55 55.88) (xy 214.63 55.88)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 209.55 58.42) (xy 214.63 58.42)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
	(wire
		(pts
			(xy 207.01 72.39) (xy 201.93 72.39)
		)
		(stroke
			(width 0)
			(type default)
		)
		(uuid "{uid()}")
	)
'''
    root = root.replace("\n\t(sheet_instances\n", bridge + "\n\t(sheet_instances\n", 1)
    (ROOT / "vhf-uhf-handheld.kicad_sch").write_text(root)
    print("patched root sheet")


def patch_sym_lib_table() -> None:
    path = ROOT / "sym-lib-table"
    text = path.read_text()
    if "BGS12P2L6" not in text:
        text = text.replace(
            ")\n",
            '  (lib (name "BGS12P2L6")(type "KiCad")(uri "${KIPRJMOD}/parts/BGS12P2L6.kicad_sym")(options "")(descr "Infineon SPDT RF switch"))\n)\n',
            1,
        )
    if "LBES5PL2EL" not in text:
        text = text.replace(
            ")\n",
            '  (lib (name "LBES5PL2EL")(type "KiCad")(uri "${KIPRJMOD}/parts/LBES5PL2EL.kicad_sym")(options "")(descr "Murata Type 2EL Wi-Fi/BT IW612"))\n)\n',
            1,
        )
    path.write_text(text)
    print("sym-lib-table ok")


def patch_pinout_md() -> None:
    path = ROOT / "mcm-imx93-pinout.md"
    text = path.read_text()
    if "LBES5PL2EL" in text:
        return
    note = """

## Carrier additions (dual-band handheld draft)

Schematic-only connections for the Murata Type 2EL (`LBES5PL2EL`) and Heimdall dual-band path.
Existing voltage rails are unchanged.

| Function | MCM / net | LinHT use |
| --- | --- | --- |
| Wi-Fi SDIO | `SD2_CLK/CMD/D0..D3` (USDHC2) | Type 2EL SDIO |
| Bluetooth UART | UART2_TX / UART2_RX (+ CTS/RTS GPIOs) | Type 2EL HCI UART (was NC) |
| Bluetooth PCM | free 3.3 V GPIOs / SAI | Type 2EL PCM voice |
| WLAN power-down | GPIO | `WL_PD_N` → Type 2EL `PDn` |
| RF band path | GPIO | `RF_BAND_SEL` → U14 BGS12P2L6 |
| BT/Wi-Fi antenna | — | J15 Hirose U.FL-R-SMT-1(10) on ANT0 (shared) |

RFIC IC1 Value is **Heimdall X1** (HT13G-M), SX1255 pin-compatible footprint retained.
"""
    path.write_text(text.rstrip() + note + "\n")
    print("pinout md updated")


def main() -> None:
    rf_path = ROOT / "rf.kicad_sch"
    rf = rf_path.read_text()
    if 'property "Value" "Heimdall X1"' not in rf:
        rf = patch_heimdall(rf)
        print("Heimdall rename done")
    else:
        print("Heimdall already renamed")
    if "RF_BAND_SEL" not in rf:
        rf = append_dual_band(rf)
        print("dual-band block added")
    else:
        print("dual-band block already present")
    rf_path.write_text(rf)

    write_wifi_sheet()
    # embed connector into wifi sheet from gnss cached? skip — Conn_Coaxial from global KiCad lib
    patch_root()
    patch_sym_lib_table()
    patch_pinout_md()
    print("OK")


if __name__ == "__main__":
    main()
