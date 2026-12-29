function R = SIM_V8(C, namaSet, ubah, opsi)
%SIM_V8  Menjalankan BTMS_V8_Main sekali dan mengembalikan tabel hasil.
%   R = SIM_V8(C,'M4',struct('n_res',4)) mengubah parameter Model Workspace
%   hanya untuk simulasi ini; berkas SLX tidak berubah.
%   R.T tabel sinyal per waktu; R.alasan sebab simulasi berhenti.
arguments
    C struct
    namaSet char
    ubah struct = struct()
    opsi.StopTime double = NaN
end
if ~bdIsLoaded(C.model), load_system(fullfile(C.dirModel,[C.model '.slx'])); end
W = PARAM_MODEL(C,namaSet); f = fieldnames(ubah);
for k = 1:numel(f)
    assert(isfield(W,f{k}),'SIM_V8:param','Parameter "%s" tidak ada pada model.',f{k});
    W.(f{k}) = ubah.(f{k});
end
if ~isnan(opsi.StopTime), W.T_max = opsi.StopTime; end
in = Simulink.SimulationInput(C.model); f = fieldnames(W);
for k = 1:numel(f), in = in.setVariable(f{k},W.(f{k}),'Workspace',C.model); end
in = in.setModelParameter('StopTime',num2str(W.T_max,17));
try
    o = sim(in);
catch e
    if ~isempty(e.cause), e = e.cause{1}; end
    error('SIM_V8:gagal','Simulasi set %s gagal: %s',namaSet,e.message);
end
g = @(n) rapi(o.get(n)); T = table(o.get('I_A').Time(:),'VariableNames',{'t_s'});
T.I_A = g('I_A'); T = [T array2table(g('V_sel_V'),'VariableNames',compose('V%d_V',1:6))];
T.Vpack_V = g('V_pack_V'); T.OCV_total_V = g('OCV_total_V'); T.V_beban_V = g('V_beban_V');
z = g('SOC'); T.SOC_min = min(z,[],2); T.q_Ah = g('q_ekuivalen_Ah');
T = [T array2table(g('Statistik_sel'),'VariableNames',{'Vmin_V','Vmaks_V','Vrata_V','Sel_terlemah','DeltaV_V'})];
T = [T array2table(g('dVdt_V_per_s'),'VariableNames',compose('dVdt%d_V_s',1:6)) array2table(g('dVdq_V_per_Ah'),'VariableNames',compose('dVdq%d_V_Ah',1:6))];
T = [T array2table(g('Energi'),'VariableNames',{'P_pack_W','P_beban_W','P_resistor_W','Q_Ah','E_pack_Wh','E_beban_Wh'})];
j = g('JK'); T.I_JK_A = j(:,7); h = g('HMI'); T.I_INA_raw_A = h(:,7); T.I_INA_est_A = h(:,8); T.V_bus_A_V = h(:,9);
k = g('Status_komunikasi'); T.CAN103_sah = k(:,3); T.Umur_data_s = k(:,2); T.Frame_hilang = k(:,5);
T = [T array2table(g('Status_proteksi'),'VariableNames',{'UVP','OVP','OCP','IMB','SENSOR','COMM'})];
T.Fault_word = g('Fault_word'); T.Residual_pack_V = g('Residual_pack_V');
% Sampel terakhir logger dapat jatuh sebelum saat berhenti, jadi StopOnUVP dibaca dari waktu akhir.
R.T = T; R.set = namaSet; R.W = W; d = g('Di_luar_domain'); 
if T.q_Ah(end) >= W.qBP(end)-1e-2 || d(end)>0, R.alasan = "ujung tabel OCV";
elseif W.StopOnUVP && T.t_s(end) < W.T_max-W.Ts_log, R.alasan = "indikasi UVP";
else, R.alasan = "waktu akhir"; end
end

function y = rapi(ts)
y = ts.Data; n = numel(ts.Time);
if ndims(y)==3, y = permute(y,[3 1 2]); y = reshape(y,n,[]); elseif size(y,1)~=n, y = y'; end
y = double(y);
end
