V5 Rint diagnostic (not predictive validation)
Extract all files to one folder, open that folder in MATLAB R2025b, then run:
mdl = build_discharge_rint_v5;
The builder creates a uniquely named SLX and results folder in the current directory.
The two resistance scenarios use the measured discharge current and the same illustrative V3 OCV. Initial SOC is matched to first BMS terminal voltage, not measured. The 181 mOhm apparent value comes from unloading in the same recording; it is not a pure ohmic resistance. No extrapolation outside the OCV SOC domain. Metrics are exported for each available interval and a common interval. Do not use these as proof of independent model accuracy.
The default saved model displays the 24 mOhm case; the script runs both via SimulationInput. MATLAB execution has not been verified in the authoring environment.
