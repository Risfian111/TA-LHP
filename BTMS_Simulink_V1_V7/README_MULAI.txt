BTMS SIMULINK V1-V7 | LiFePO4 6S 22 Ah | MATLAB R2025b
=====================================================
1. Extract ZIP to a short writable path, e.g. C:\MATLAB\BTMS_Simulink_V1_V7.
2. Open MATLAB, change Current Folder to the extracted folder containing run_all.m.
3. In Command Window run:
   report = run_all;
4. Read RUN_STATUS.csv under runs\Run_YYYYMMDD_HHMMSS. OK means the stage completed;
   FAILED means read that stage's ERROR.txt. NOT_SELECTED is intentional.
5. Open a generated model, e.g. open_version(3). V7 is offline MATLAB diagnostics,
   not an SLX. V1-V6 are builders; SLX files are generated on your computer.

SELECTIVE EXECUTION
report = run_all(3);      % only V3
report = run_all(3:7);    % V3-V7
report = run_all(6:7);    % V6 and V7
report = run_all(7);      % V7 on previously archived V6 comparisons
% UVP_V must be the actual verified JK BMS cell setting, in volts:
% report = run_all(7, UVP_V);
No UVP is assumed by default. Threshold evaluation is offline, not BMS validation.
Each run creates a separate directory. Existing models are not overwritten.
The runner continues independent stages if one fails; selected dependent stages
fail explicitly if their required upstream stage failed. When upstream stages are
not selected, bundled archived inputs are used and provenance is recorded.
V5 reads fresh V3 OCV and V4 replay/resistance when those stages are selected.
V6 retains the original fixed empirical LUT and cleaned test records, not a
re-fitting pipeline. V7 reads fresh V6 comparisons when V6 is selected.

STAGES
V1 baseline Rint: current, SOC, Ah, ohmic voltage drop; no OCV by default.
V2 same equations, safer naming; V1 and V2 are not distinct physical models.
V3 illustrative OCV-SOC, terminal voltage, power, energy; 8.8/13.2/17.6 A.
V4 experimental replay: 6 cells, BMS, INA226 and unloading.
V5 Rint sensitivity: 24 mOhm assumption vs apparent resistance from V4.
V6 empirical six-cell lookup vs charge throughput; evaluated on Cell 2/4 records.
V7 offline minimum voltage / imbalance / weakest-cell diagnostics.

CHANGES FOR CONSOLIDATION
V1: unique model name guard added; V1 and V2 model base names distinguished.
V1/V2: runner exports existing plots as PNG; equations unchanged.
V7: original tie-aware WeakCellAgreement_pct preserved; strict first-minimum
index agreement and count of measured ties added. The two definitions differ
when cells have equal minimum voltage; this is not a physical discrepancy.
V5 and V7 archived inputs use the user's exported results for standalone runs.
previous_results contains previously uploaded outputs, not new computations.
raw_experiments contains the three original CSVs used for V4/V6; stages contain
cleaned data, rejected-row documentation, lookup tables and original notes.

RESEARCH LIMITATIONS
V3 OCV is illustrative, not measured. V4 is replay, not predictive validation.
V5 uses assumed capacity and inferred SOC with apparent resistance that includes
voltage recovery. V6 is empirical, not an identified Rint model. V7 cannot
validate real JK BMS protection or substitute for per-cell measurements.
No actual .slx files or MATLAB execution environment were available to the
packaging author; the integrated runner is statically checked, not MATLAB-tested.
