# RF documentation from SDR-repeater

Reference material copied from the companion [SDR-repeater](https://github.com/Supermagnum/SDR-repeater) project for the dual-band RF path used on this handheld (Design C style: PE42820 band switching, VHF elliptic LPF, UHF LFCN-490+, GRF5604 PA).

These files describe the repeater module architecture. The handheld schematic adapts the Design C band path (PE42820, dual GRF5604, filters, RDC-20-52 coupler). Planned RF/PA monitor is a shared **TI MSPM0L1304** (same circuit/firmware as the repeater), replacing the **ADS1118** in `swr-volts`; see the root [README](../../README.md#rf--pa-monitor-mspm0l1304). The repeater backplane is not part of this project.

## Markdown

| File | Topic |
|---|---|
| [method-of-operation.md](method-of-operation.md) | How Design C RF modules are meant to work (signal path, control nets) |
| [rf-switches-and-filters.md](rf-switches-and-filters.md) | Switch parts, VHF LPF design, UHF LFCN-490+ notes |
| [pa-match-and-parts.md](pa-match-and-parts.md) | GRF5604 match and PA parts |
| [RF-modules.md](RF-modules.md) | Broader RF module design notes |
| [rf-filter-emc-analysis.md](rf-filter-emc-analysis.md) | Filter / EMC analysis summary |
| [layout-notes.md](layout-notes.md) | PCB layout guidance for the RF path |
| [schematic-change-log.md](schematic-change-log.md) | Repeater schematic revision history |

## Datasheets and models (PDF / ZIP)

| File | Part |
|---|---|
| [pe42820ds.pdf](pe42820ds.pdf) | pSemi PE42820 RF SPDT |
| [GRF5604DS.pdf](GRF5604DS.pdf) | Guerrilla RF GRF5604 PA |
| [pe4312ds.pdf](pe4312ds.pdf) | pSemi PE4312 DSA |
| [RDC-20-52-10W+.pdf](RDC-20-52-10W+.pdf) | Mini-Circuits directional coupler (SWR path; on handheld in `hardware/rf-path/swrfilters.kicad_sch`) |
| [pe42820_s-parameters.zip](pe42820_s-parameters.zip) | PE42820 S-parameters |
| [LFCN-490+_S2P.zip](LFCN-490+_S2P.zip) | Mini-Circuits LFCN-490+ Touchstone |

## Figures

Under [img/](img/): Design C schematic PDF, VHF filter and UHF LFCN response plots, PA match plots.
