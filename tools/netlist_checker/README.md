# Netlist checker

Verifies that a submitted netlist resolves to official Sky130 subcircuits plus any ideal elements the task allows. Every Sky130 task uses this one checker. The simulator images carry no checker, so each task ships a copy of this directory's checker files and the netlist guide in `environment/analog-arena/` and `tests/analog-arena/`, and both Dockerfiles install them at `/opt/analog-arena/` (`tools/task_images.py`). It checks eligibility only and does not recognize topology or internal nodes.

```bash
/opt/analog-arena/check_circuit.py circuit.spi
/opt/analog-arena/check_circuit.py circuit.spi --allow-ideal R C
/opt/analog-arena/check_circuit.py circuit.spi \
  --require-subcircuit sc_2to1_converter vss vdd clk vout \
  --enforce-sky130-geometry
```

| Option | Effect |
|---|---|
| `--allow-ideal R C L K` | Allows those ideal elements. An ideal R, C or L is a literal value, optionally times an integer `m=<n>`; every other instance parameter (`ac=`, `tc1`, `tc2`, `dtemp`, `scale`, `noisy`, `ic`, …) is refused, because each makes the element differ between analyses, temperatures or noise runs |
| (always) PDK `mult` | On a PDK device, `mult` must equal the instance's `m` (default 1): the Sky130 wrappers divide the mismatch spread by sqrt(mult) without multiplying the device |
| (always) multiplicities | `m`, `mult`, `nf` and `mf` on any X line (PDK or local) must be integers ≥ 1, read as ngspice reads them (`1200.0`, `1.2k` and `1.2e3` are all 1200) |
| (always) PDK MOS parameters | A PDK MOS line takes only `w`, `l`, `nf`, `m`, `mult`, `ad`, `as`, `pd`, `ps`; `delvto`, `mulu0`, `nrd`, `nrs`, `sa`, `sb`, `mc_mm_switch` and every other name are refused. Explicit `ad`/`as` may not exceed `0.6·w` and `pd`/`ps` `2·(w + 0.6)` (um, um²): enough for a real layout's diffusion, but not for junction capacitance outside a task's capacitor budget |
| (always) command comments | A line starting with `*#` or `*ng_script` is refused: ngspice runs `*#` lines as frontend commands and treats `*ng_script` as a control script, so neither is a comment |
| (always) PDK namespace | A local `.subckt` may not take a PDK name, nor any name starting with `sky130_fd_`, so a task rule that recognises devices by name cannot be handed a local cell that hides other elements |
| `--require-subcircuit NAME PIN...` | Requires a published interface |
| `--passive-expressions` | With `--allow-ideal R L C` and `--require-subcircuit`, lets a pure ideal-RLC task use constant value expressions, `.param` and parameterized local helpers. A restricted interpreter, never `eval` or ngspice, checks every reachable R/L/C value is positive and finite; the adjacent `passive_expressions.py` must ship with the checker |
| `--enforce-sky130-geometry` | Rejects non-integral multiplicities, dimensions outside verified MOS model bins, lengths below the guide's minimums, and `mf` on MIM wrappers |
| `--allow-pdk PATTERN...`, `--disallow-pdk PATTERN...` | Select or exclude PDK wrappers by `fnmatch` pattern. They are mutually exclusive, and every pattern must match an approved name |

When the pinned Sky130 snapshot changes, regenerate `sky130_pdk_subcircuits.txt` with `update_sky130_pdk_subcircuits.py`, and `sky130_mos_geometry.json` with `update_sky130_mos_geometry.py /opt/sky130/continuous/models_fet.spice`.

Bin selection follows ngspice 46 with its default `wnflag=0`: it compares total `w`, not `w/nf`, with the model's width bounds. Changing the simulator, compatibility mode or PDK requires rechecking this policy.

After editing any file here, run `python3 tools/sync_task_images.py` to refresh every task's copy; CI fails while a copy differs.
