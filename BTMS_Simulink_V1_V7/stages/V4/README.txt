BTMS V4 — measured replay, not predictive model
Source: cell 3 discharge tanpa CAN(2).csv, user upload.
CSV header mapping inferred from recurring fields and consistency with 0.75 mOhm shunt: time ms, six BMS voltages, BMS sum, INA bus voltage, INA current, status mask. Verify firmware/header and current sign before formal publication.
3 rows excluded: source lines 77, 126, 753. Two have malformed column count and one nonmonotonic timestamp. See rejected_rows.csv. No invented data, no smoothing. Time re-zeroed at first available record. Linear interpolation in Simulink and trapezoidal integration bridge the small gaps; no extrapolation.
Active portion: 1579 valid samples from first available loaded sample through last sample >1 A before unloading; 3371.988 s. Threshold 1 A is only a data segmentation rule, not a protection setting.
Full cleaned file includes 53 post-load samples. The first unload observation includes status mask 2048 and INA voltage 0.765 V, then INA voltage 18.609 V at the next sample. Do not infer exact alarm or cutoff cause without firmware mapping and BMS configuration.
Apparent resistance from voltage recovery / current change across the 2.133 s sample gap includes polarization/recovery and sampling effects. It is not pure R0. Do not use this value uncritically as Rint.
No absolute SOC, individual capacity, rested OCV-SOC or simulated JK BMS firmware is claimed. BMS and INA voltage channels kept separate. Nominal SOC decrease is Qout/22*100, not measured SOC. Energy is calculated at INA voltage measurement point.
Run MATLAB R2025b: extract ZIP, cd to extracted folder, run mdl=build_discharge_rint_v4; open_system(mdl). Requires Simulink. MATLAB execution not verified in this environment. Existing models not overwritten.
