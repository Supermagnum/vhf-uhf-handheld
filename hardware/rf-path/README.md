# Design C RF path (from SDR-repeater)

Sheets copied from `SDR-repeater/PCB/sdr-repeater/`.

Instance references keep Design C numbering for now (annotate in eeschema before PCB to resolve project-wide collisions with the carrier).

Symbol instance paths are remapped to this project's sheet UUIDs.

Global labels: `BAND_SEL`, `TR_SW`, `RF_OUT`, `RF_IN`, `RF_PA_ENABLE_UHF`, `RF_PA_ENABLE_VHF`, etc.

Carrier control (MCM-iMX93):
- `RF_BAND_SEL` / `BAND_SEL` <- Pin 102 `GPIO2_IO[14]`
- `RF_SW_CTRL` / `TR_SW` <- Pin 103 `GPIO2_IO[15]`
- `RF_PA_ENABLE` -> `RF_PA_ENABLE_UHF` + `RF_PA_ENABLE_VHF`
