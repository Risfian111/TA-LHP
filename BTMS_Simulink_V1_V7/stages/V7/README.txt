V7: Offline monitoring diagnostics (MATLAB; no Simulink model required)
1. Extract ZIP and change MATLAB Current Folder to BTMS_V7_Diagnostics.
2. Run evaluate_discharge_v7
3. Optional: run evaluate_discharge_v7(UVP_V), where UVP_V is the verified JK BMS cell undervoltage setting in volts. No default is assumed.
The program compares measured and V6 predicted minimum cell voltages, imbalance, and weak-cell identity. It exports CSV and PNG. Each execution writes a new results folder.
Threshold evaluation counts samples at or below the supplied level, not actual trips. It does not simulate protection delay, hysteresis, MOSFETs, balancing, or firmware. NaN first crossing means not observed in the recorded samples. It does not authorize changing BMS settings or increasing test current. V6 is empirical, not a physically identified Rint model. Initial voltages are matched. No independent validation established. MATLAB script has not been executed in MATLAB by the author.
