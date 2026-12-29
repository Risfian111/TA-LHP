function W = PARAM_MODEL(C, namaSet)
%PARAM_MODEL  Isi Model Workspace BTMS_V8_Main untuk satu set parameter baterai.
%   namaSet: 'TEORI', 'M4', atau 'S06' (lihat CONFIG_V8).
s = C.set(strcmp({C.set.nama},namaSet));
assert(isscalar(s),'PARAM_MODEL:set','Set parameter "%s" tidak dikenal.',namaSet);
W.Ts = C.sim.Ts; W.Ts_log = C.sim.Ts_log; W.T_max = C.sim.T_max; W.t_on = C.sim.t_on;
W.qBP = s.qBP; W.OCV_tab = s.OCV; W.R_cell = s.R_cell; W.R_path = s.R_path;
W.Q_ref = C.bat.Q_nom; W.Q_nom = C.bat.Q_nom*ones(1,6); W.SOC0 = ones(1,6);
W.q0 = zeros(1,6); W.dV_awal = zeros(1,6);
W.LoadMode = 1; W.R_wire = C.load.R_wire; W.n_res = 2; W.I_profile = [0 0;1 0];
W.N_win = round(60/C.sim.Ts);
W.R_shunt = C.ina.R_shunt; W.K_load = C.ina.K_load; W.K_fw = C.ina.K_fw; W.I_zero = C.ina.I_zero;
W.ina_gainErr = C.ina.gainErr; W.FS_shunt = C.ina.FS_shunt; W.LSB_shunt = C.ina.LSB_shunt; W.LSB_bus = C.ina.LSB_bus;
W.Ts_ina = C.ina.Ts; W.JK_LSB_V = C.bms.LSB_V; W.JK_LSB_I = C.bms.LSB_I; W.JK_lag = C.bms.lag; W.JK_ok = [0 1;1 1];
W.TxMode = 1; W.CAN_ok = [0 1;1 1]; W.CAN_timeout = C.can.timeout;
W.ProtSource = 1; W.Prot_ext = [0 3.3*ones(1,6) 0 1;1 3.3*ones(1,6) 0 1];
W.UVP_par = C.prot.UVP; W.OVP_par = C.prot.OVP; W.OCP_par = C.prot.OCP; W.IMB_par = C.prot.IMB;
W.StopOnUVP = 0; W.V_meas = [0 zeros(1,6);1 zeros(1,6)]; W.Data_ada = 0;
end
