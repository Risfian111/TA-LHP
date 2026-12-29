function BUILD_MODEL(C)
%BUILD_MODEL  Membangun BTMS_V8_Main.slx dan BTMS_V8_RC_Series.slx dari CONFIG_V8.
%   Semua parameter disimpan di Model Workspace, sehingga SLX dapat dibuka dan
%   dijalankan tanpa variabel di base workspace.
if nargin<1, C = CONFIG_V8(); end
if ~isfolder(C.dirModel), mkdir(C.dirModel); end
load_system('simulink');
bangunUtama(C); bangunRC(C);
end

%% ======================================================= MODEL UTAMA
function bangunUtama(C)
m = baru(C.model);
set_param(m,'SolverType','Fixed-step','Solver','ode3','FixedStep','Ts','StopTime','T_max', ...
    'ReturnWorkspaceOutputs','on','SaveTime','off','SaveOutput','off','SignalLogging','off', ...
    'UnconnectedInputMsg','error','UnconnectedOutputMsg','error','UnconnectedLineMsg','error', ...
    'AlgebraicLoopMsg','error');
W = PARAM_MODEL(C,'M4'); w = get_param(m,'ModelWorkspace'); f = fieldnames(W);
for k = 1:numel(f), assignin(w,f{k},W.(f{k})); end

warna = struct('batt','[0.80 0.90 1.00]','beban','[1.00 0.90 0.78]','an','[0.85 0.95 0.85]', ...
    'ins','[0.92 0.87 0.98]','prot','[1.00 0.85 0.85]','data','[0.93 0.93 0.93]');

% nama, posisi, input, output, warna, keterangan
sub(m,'Beban_dan_Arus',[170 100 340 200],{'OCV_total_V'},{'I_A'},warna.beban, ...
 'Arus discharge. LoadMode 1: resistor wirewound paralel, I = OCV_total/(R_wire/n + sum R_sel + R_jalur). LoadMode 2: arus terukur dari From Workspace. Persamaan ini bentuk tertutup KVL sehingga tidak ada algebraic loop.');
sub(m,'Baterai_6S',[680 90 850 250],{'I_A'},{'V_sel_V','V_pack_V','OCV_total_V','SOC','q_ekuivalen_Ah'},warna.batt, ...
 'Enam sel seri, masing-masing V = OCV(q) + dV_awal - I*R. Model Rint tanpa cabang RC karena R1 dan C1 belum teridentifikasi.');
sub(m,'Analisis_Sel',[1190 60 1360 170],{'V_sel_V','I_A'},{'Statistik_sel','dVdt_V_per_s','dVdq_V_per_Ah'},warna.an, ...
 'Statistik enam sel: [Vmin; Vmaks; Vrata; nomor sel terlemah; deltaV]. Laju dihitung pada jendela N_win sampel.');
sub(m,'Daya_dan_Energi',[1190 230 1360 330],{'V_pack_V','I_A'},{'V_beban_V','Energi'},warna.an, ...
 'Energi = [P_pack W; P_beban W; P_per_resistor W; Ah; Wh_pack; Wh_beban]. P_per_resistor hanya berlaku pada beban wirewound.');
sub(m,'Instrumentasi',[680 400 850 530],{'V_sel_V','I_A','V_beban_V'},{'JK','HMI','Status_komunikasi'},warna.ins, ...
 'JK BMS, INA226 dengan shunt, Arduino Mega, CAN MCP2515, ESP32-S3, dan HMI. JK = [6 tegangan sel; arus; valid]. HMI = nilai yang diterima ESP32-S3.');
sub(m,'Proteksi_BMS',[1190 410 1360 520],{'JK','Status_komunikasi'},{'Status_proteksi','Fault_word'},warna.prot, ...
 'Logika indikasi proteksi: UVP, OVP, OCP, imbalance, sensor tidak valid, dan communication timeout. Ini representasi logika, BUKAN perilaku MOSFET atau cutoff JK BMS yang tervalidasi.');
sub(m,'Data_Aktual',[680 620 850 700],{},{'V_sel_ukur_V','Data_ada'},warna.data, ...
 'Rekaman pengujian dari IMPORT_EXPERIMENT. Data_ada = 0 bila tidak ada rekaman; residual lalu bernilai nol.');
sub(m,'Validasi',[1190 600 1360 710],{'V_sel_V','V_sel_ukur_V','Data_ada'},{'Residual_sel_V','Residual_pack_V'},warna.data, ...
 'Residual = model - ukur. Metrik resmi dihitung VALIDATE_MODEL pada waktu sampel asli.');
sub(m,'Penghenti_Simulasi',[1190 780 1360 860],{'q_ekuivalen_Ah','Status_proteksi'},{'Di_luar_domain'},warna.data, ...
 'Simulasi berhenti ketika muatan mencapai ujung tabel OCV (tanpa ekstrapolasi) atau, bila StopOnUVP = 1, ketika indikasi UVP aktif.');
sig = {'I_A','V_sel_V','V_pack_V','SOC','q_ekuivalen_Ah','Statistik_sel','dVdt_V_per_s','dVdq_V_per_Ah', ...
    'V_beban_V','Energi','JK','HMI','Status_komunikasi','Status_proteksi','Fault_word','Residual_sel_V','Residual_pack_V','Di_luar_domain','OCV_total_V'};
sub(m,'Data_Logger',[1700 60 1870 600],sig,{},warna.data, ...
 'Menyimpan semua sinyal ke output simulasi (To Workspace) dengan periode Ts_log.');
sco = {'I_A','V_pack_V','V_sel_V','SOC','Energi','Statistik_sel','Status_proteksi','Residual_sel_V'};
sub(m,'Scope_Monitoring',[1700 660 1870 900],sco,{},warna.data,'Scope untuk pengamatan langsung.');

% Isi subsystem
isiBeban(m); isiBaterai(m,C); isiAnalisis(m); isiDaya(m); isiInstr(m); isiProteksi(m);
isiData(m); isiValidasi(m); isiHenti(m);
for k = 1:numel(sig)
    s = [m '/Data_Logger']; y = 40+50*(k-1); set_param([s '/' sig{k}],'Position',[40 y 70 y+16]);
    add_block('simulink/Sinks/To Workspace',[s '/Log_' sig{k}],'Position',[190 y-7 340 y+23], ...
        'VariableName',sig{k},'SaveFormat','Timeseries','SampleTime','Ts_log');
    hub(s,sig{k},1,['Log_' sig{k}],1);
end
ylab = {'Arus (A)','Tegangan pack (V)','Tegangan sel 1-6 (V)','SOC model (-)','Daya, Ah, Wh','Vmin Vmaks Vrata sel dV','UVP OVP OCP IMB SENSOR COMM','Residual sel (V)'};
for k = 1:numel(sco)
    s = [m '/Scope_Monitoring']; y = 40+60*(k-1); set_param([s '/' sco{k}],'Position',[40 y 70 y+16]);
    add_block('simulink/Sinks/Scope',[s '/Scope_' sco{k}],'Position',[220 y-12 260 y+28]);
    q = get_param([s '/Scope_' sco{k}],'ScopeConfiguration'); q.YLabel = ylab{k}; q.Title = strrep(sco{k},'_',' '); q.ShowGrid = true;
    hub(s,sco{k},1,['Scope_' sco{k}],1);
end

% Sambungan antarsubsystem: jalur daya digambar langsung, sinyal lain lewat Goto/From
hub(m,'Beban_dan_Arus',1,'Baterai_6S',1);
from = {};
src = struct('I_A',{{'Beban_dan_Arus',1}},'V_sel_V',{{'Baterai_6S',1}},'V_pack_V',{{'Baterai_6S',2}}, ...
 'OCV_total_V',{{'Baterai_6S',3}},'SOC',{{'Baterai_6S',4}},'q_ekuivalen_Ah',{{'Baterai_6S',5}}, ...
 'Statistik_sel',{{'Analisis_Sel',1}},'dVdt_V_per_s',{{'Analisis_Sel',2}},'dVdq_V_per_Ah',{{'Analisis_Sel',3}}, ...
 'V_beban_V',{{'Daya_dan_Energi',1}},'Energi',{{'Daya_dan_Energi',2}},'JK',{{'Instrumentasi',1}},'HMI',{{'Instrumentasi',2}}, ...
 'Status_komunikasi',{{'Instrumentasi',3}},'Status_proteksi',{{'Proteksi_BMS',1}},'Fault_word',{{'Proteksi_BMS',2}}, ...
 'V_sel_ukur_V',{{'Data_Aktual',1}},'Data_ada',{{'Data_Aktual',2}},'Residual_sel_V',{{'Validasi',1}}, ...
 'Residual_pack_V',{{'Validasi',2}},'Di_luar_domain',{{'Penghenti_Simulasi',1}});
for n = fieldnames(src)'
    a = src.(n{1}); p = posPort([m '/' a{1}],'Outport',a{2});
    b = ['Kirim_' n{1}]; dy = 40*strcmp(n{1},'I_A');
    add_block('simulink/Signal Routing/Goto',[m '/' b],'Position',[p(1)+25 p(2)-8+dy p(1)+145 p(2)+8+dy], ...
        'GotoTag',n{1},'ShowName','off','FontSize','8');
    add_line(m,[a{1} '/' num2str(a{2})],[b '/1'],'autorouting','on');
end
tujuan = {'Beban_dan_Arus','Analisis_Sel','Daya_dan_Energi','Instrumentasi','Proteksi_BMS','Validasi','Penghenti_Simulasi','Data_Logger','Scope_Monitoring'};
for k = 1:numel(tujuan)
    ip = find_system([m '/' tujuan{k}],'SearchDepth',1,'BlockType','Inport');
    for j = 1:numel(ip)
        tag = get_param(ip{j},'Name'); p = posPort([m '/' tujuan{k}],'Inport',j);
        b = sprintf('Terima_%s_%s',tujuan{k},tag); from{end+1} = b; %#ok<AGROW>
        add_block('simulink/Signal Routing/From',[m '/' b],'Position',[p(1)-145 p(2)-8 p(1)-25 p(2)+8], ...
            'GotoTag',tag,'ShowName','off','FontSize','8');
        add_line(m,[b '/1'],[tujuan{k} '/' num2str(j)]);
    end
end
catatan(m,[25 20],['BTMS V8 - Monitoring dan proteksi arus-tegangan baterai LiFePO4 6S 22 Ah pada operasi discharge' newline ...
  'Parameter ada di Model Workspace dan berasal dari CONFIG_V8. Jalankan lewat START_V8.' newline ...
  'Proteksi hanya indikasi logika. Loop heat pipe tidak dimodelkan.'],12);
simpan(m,C);
end

function isiBeban(m)
s = [m '/Beban_dan_Arus']; set_param([s '/OCV_total_V'],'Position',[30 63 60 77]);
b(s,'Sources/Step','Sakelar_beban',[30 110 70 140],'Time','t_on','Before','0','After','1','SampleTime','0');
b(s,'Sources/Constant','R_total_ohm',[30 170 130 200],'Value','R_wire/n_res + sum(R_cell) + R_path');
b(s,'Math Operations/Product','Arus_wirewound',[190 60 230 200],'Inputs','**/');
hub(s,'OCV_total_V',1,'Arus_wirewound',1); hub(s,'Sakelar_beban',1,'Arus_wirewound',2); hub(s,'R_total_ohm',1,'Arus_wirewound',3);
b(s,'Sources/From Workspace','Arus_terukur',[80 270 200 300],'VariableName','I_profile','SampleTime','0','Interpolate','on','OutputAfterFinalValue','Holding final value');
b(s,'Sources/Constant','LoadMode_1_wirewound_2_replay',[80 220 200 250],'Value','LoadMode');
b(s,'Signal Routing/Multiport Switch','Pilih_beban',[300 110 340 300],'Inputs','2');
hub(s,'LoadMode_1_wirewound_2_replay',1,'Pilih_beban',1); hub(s,'Arus_wirewound',1,'Pilih_beban',2); hub(s,'Arus_terukur',1,'Pilih_beban',3);
set_param([s '/I_A'],'Position',[400 198 430 212]); hub(s,'Pilih_beban',1,'I_A',1);
end

function isiBaterai(m,C)
s = [m '/Baterai_6S']; set_param([s '/I_A'],'Position',[30 340 60 354]);
g = {'Mux_V','Mux_OCV','Mux_SOC','Mux_q'}; gy = [60 240 420 600];
for k = 1:4, b(s,'Signal Routing/Mux',g{k},[430 gy(k) 436 gy(k)+130],'Inputs','6'); end
for j = 1:C.bat.N
    n = sprintf('Sel_%d',j); y = 40+120*(j-1);
    sub(s,n,[160 y 280 y+90],{'I_A'},{'V_terminal_V','OCV_V','SOC','q_ekuivalen_Ah'},'[0.88 0.95 1.00]', ...
        sprintf('Sel %d: V = OCV(q*Q_ref/Q_nom) + dV_awal - I*R_cell. SOC = SOC0 - q/Q_nom.',j));
    c = [s '/' n]; J = num2str(j);
    set_param([c '/I_A'],'Position',[30 103 60 117]);
    b(c,'Math Operations/Gain','Coulomb_ke_Ah',[110 95 170 125],'Gain','1/3600');
    b(c,'Continuous/Integrator','Muatan_Ah',[210 95 250 125],'InitialCondition',['q0(' J ')']);
    b(c,'Math Operations/Gain','Skala_kapasitas',[300 95 370 125],'Gain',['Q_ref/Q_nom(' J ')']);
    b(c,'Lookup Tables/1-D Lookup Table','OCV_terhadap_muatan',[420 90 510 130],'BreakpointsForDimension1','qBP', ...
        'Table',['OCV_tab(' J ',:)'],'InterpMethod','Linear point-slope','ExtrapMethod','Clip');
    b(c,'Math Operations/Bias','Selisih_tegangan_awal',[550 95 610 125],'Bias',['dV_awal(' J ')']);
    b(c,'Math Operations/Gain','Drop_ohmik',[420 30 510 60],'Gain',['R_cell(' J ')']);
    b(c,'Math Operations/Sum','Tegangan_terminal',[670 60 700 100],'Inputs','-+');
    b(c,'Math Operations/Gain','Fraksi_terpakai',[300 185 370 215],'Gain',['1/Q_nom(' J ')']);
    b(c,'Sources/Constant','SOC_awal',[300 240 370 270],'Value',['SOC0(' J ')']);
    b(c,'Math Operations/Sum','SOC_estimasi',[430 190 460 260],'Inputs','-+');
    o = {'V_terminal_V',80;'OCV_V',150;'SOC',225;'q_ekuivalen_Ah',290};
    for k = 1:4, set_param([c '/' o{k,1}],'Position',[770 o{k,2}-7 800 o{k,2}+7]); end
    hub(c,'I_A',1,'Coulomb_ke_Ah',1); hub(c,'Coulomb_ke_Ah',1,'Muatan_Ah',1); hub(c,'Muatan_Ah',1,'Skala_kapasitas',1);
    hub(c,'Skala_kapasitas',1,'OCV_terhadap_muatan',1); hub(c,'OCV_terhadap_muatan',1,'Selisih_tegangan_awal',1);
    hub(c,'I_A',1,'Drop_ohmik',1); hub(c,'Drop_ohmik',1,'Tegangan_terminal',1); hub(c,'Selisih_tegangan_awal',1,'Tegangan_terminal',2);
    hub(c,'Tegangan_terminal',1,'V_terminal_V',1); hub(c,'Selisih_tegangan_awal',1,'OCV_V',1);
    hub(c,'Muatan_Ah',1,'Fraksi_terpakai',1); hub(c,'Fraksi_terpakai',1,'SOC_estimasi',1); hub(c,'SOC_awal',1,'SOC_estimasi',2);
    hub(c,'SOC_estimasi',1,'SOC',1); hub(c,'Skala_kapasitas',1,'q_ekuivalen_Ah',1);
    hub(s,'I_A',1,n,1); for k = 1:4, hub(s,n,k,g{k},j); end
end
b(s,'Math Operations/Sum','Jumlah_tegangan_pack',[520 165 550 195],'Inputs','+');
b(s,'Math Operations/Sum','Jumlah_OCV',[520 290 550 320],'Inputs','+');
b(s,'Math Operations/MinMax','q_terbesar',[520 645 560 685],'Function','max','Inputs','1');
o = {'V_sel_V',125,'Mux_V';'V_pack_V',180,'Jumlah_tegangan_pack';'OCV_total_V',305,'Jumlah_OCV';'SOC',485,'Mux_SOC';'q_ekuivalen_Ah',665,'q_terbesar'};
for k = 1:5, set_param([s '/' o{k,1}],'Position',[640 o{k,2}-7 670 o{k,2}+7]); hub(s,o{k,3},1,o{k,1},1); end
hub(s,'Mux_V',1,'Jumlah_tegangan_pack',1); hub(s,'Mux_OCV',1,'Jumlah_OCV',1); hub(s,'Mux_q',1,'q_terbesar',1);
end

function isiAnalisis(m)
s = [m '/Analisis_Sel']; set_param([s '/V_sel_V'],'Position',[30 83 60 97]); set_param([s '/I_A'],'Position',[30 303 60 317]);
fcn(s,'Statistik_enam_sel',[150 60 290 120],['function y = f(v)' newline ...
 '% [Vmin; Vmaks; Vrata; nomor sel terlemah; deltaV]' newline '[lo,ix] = min(v); hi = max(v);' newline ...
 'y = [lo; hi; sum(v)/6; ix; hi-lo];' newline 'end']);
b(s,'Discrete/Zero-Order Hold','Sampel_Ts',[150 170 190 200],'SampleTime','Ts');
b(s,'Discrete/Delay','Tunda_jendela',[230 200 280 230],'DelayLength','N_win','InitialCondition','0','SampleTime','Ts');
b(s,'Math Operations/Sum','Selisih',[330 175 360 215],'Inputs','+-');
b(s,'Sources/Clock','Waktu',[230 250 260 270]);
b(s,'Logic and Bit Operations/Compare To Constant','Jendela_penuh',[330 245 400 275],'relop','>=','const','N_win*Ts');
b(s,'Math Operations/Product','Hanya_jendela_penuh',[450 185 480 235],'Inputs','2');
b(s,'Math Operations/Gain','Bagi_waktu',[520 195 600 225],'Gain','1/(N_win*Ts)');
fcn(s,'Laju_terhadap_muatan',[650 260 790 320],['function y = f(dvdt,i)' newline ...
 '% dV/dq (V/Ah); nol bila arus di bawah 1 A' newline 'y = zeros(6,1);' newline 'if i > 1, y = dvdt*3600/i; end' newline 'end']);
set_param([s '/Statistik_sel'],'Position',[860 83 890 97]); set_param([s '/dVdt_V_per_s'],'Position',[860 203 890 217]); set_param([s '/dVdq_V_per_Ah'],'Position',[860 283 890 297]);
hub(s,'V_sel_V',1,'Statistik_enam_sel',1); hub(s,'Statistik_enam_sel',1,'Statistik_sel',1); hub(s,'V_sel_V',1,'Sampel_Ts',1);
hub(s,'Sampel_Ts',1,'Selisih',1); hub(s,'Sampel_Ts',1,'Tunda_jendela',1); hub(s,'Tunda_jendela',1,'Selisih',2);
hub(s,'Waktu',1,'Jendela_penuh',1); hub(s,'Selisih',1,'Hanya_jendela_penuh',1); hub(s,'Jendela_penuh',1,'Hanya_jendela_penuh',2);
hub(s,'Hanya_jendela_penuh',1,'Bagi_waktu',1); hub(s,'Bagi_waktu',1,'dVdt_V_per_s',1);
hub(s,'Bagi_waktu',1,'Laju_terhadap_muatan',1); hub(s,'I_A',1,'Laju_terhadap_muatan',2); hub(s,'Laju_terhadap_muatan',1,'dVdq_V_per_Ah',1);
end

function isiDaya(m)
s = [m '/Daya_dan_Energi']; set_param([s '/V_pack_V'],'Position',[30 63 60 77]); set_param([s '/I_A'],'Position',[30 183 60 197]);
b(s,'Math Operations/Gain','Drop_jalur',[110 105 180 135],'Gain','R_path');
b(s,'Math Operations/Sum','Tegangan_beban',[230 65 260 105],'Inputs','+-');
b(s,'Math Operations/Product','Daya_pack',[330 40 360 80]); b(s,'Math Operations/Product','Daya_beban',[330 110 360 150]);
b(s,'Math Operations/Gain','Daya_per_resistor',[420 160 500 190],'Gain','1/n_res');
b(s,'Math Operations/Gain','Laju_Ah',[420 215 500 245],'Gain','1/3600'); b(s,'Continuous/Integrator','Kapasitas_Ah',[540 215 580 245]);
b(s,'Math Operations/Gain','Laju_Wh_pack',[420 270 500 300],'Gain','1/3600'); b(s,'Continuous/Integrator','Energi_pack_Wh',[540 270 580 300]);
b(s,'Math Operations/Gain','Laju_Wh_beban',[420 325 500 355],'Gain','1/3600'); b(s,'Continuous/Integrator','Energi_beban_Wh',[540 325 580 355]);
b(s,'Signal Routing/Mux','Gabung',[680 40 686 360],'Inputs','6');
set_param([s '/V_beban_V'],'Position',[760 13 790 27]); set_param([s '/Energi'],'Position',[760 193 790 207]);
E = {'V_pack_V','Tegangan_beban',1;'I_A','Drop_jalur',1;'Drop_jalur','Tegangan_beban',2;'V_pack_V','Daya_pack',1;'I_A','Daya_pack',2; ...
 'Tegangan_beban','Daya_beban',1;'I_A','Daya_beban',2;'Daya_beban','Daya_per_resistor',1;'I_A','Laju_Ah',1;'Laju_Ah','Kapasitas_Ah',1; ...
 'Daya_pack','Laju_Wh_pack',1;'Laju_Wh_pack','Energi_pack_Wh',1;'Daya_beban','Laju_Wh_beban',1;'Laju_Wh_beban','Energi_beban_Wh',1; ...
 'Daya_pack','Gabung',1;'Daya_beban','Gabung',2;'Daya_per_resistor','Gabung',3;'Kapasitas_Ah','Gabung',4;'Energi_pack_Wh','Gabung',5; ...
 'Energi_beban_Wh','Gabung',6;'Tegangan_beban','V_beban_V',1;'Gabung','Energi',1};
for k = 1:size(E,1), hub(s,E{k,1},1,E{k,2},E{k,3}); end
end

function isiInstr(m)
s = [m '/Instrumentasi'];
set_param([s '/V_sel_V'],'Position',[30 63 60 77]); set_param([s '/I_A'],'Position',[30 193 60 207]); set_param([s '/V_beban_V'],'Position',[30 323 60 337]);
u = '[0.96 0.93 1.00]';
sub(s,'JK_BMS',[140 40 270 110],{'V_sel_V','I_A'},{'JK'},u,'Pembacaan JK BMS: resolusi 1 mV dan 0,075 A, periode Ts_ina, arus tertunda JK_lag sampel (rekaman menunjukkan 1-3 sampel).');
sub(s,'Shunt_100A_75mV',[140 180 270 220],{'I_A'},{'V_shunt_V'},u,'Shunt 0,75 mohm.');
sub(s,'INA226',[330 180 460 340],{'V_shunt_V','V_bus_V'},{'INA'},u,'V shunt dilemahkan jalur ukur (K_load), ditambah offset nol, dibulatkan ke 2,5 uV, dibatasi 81,92 mV. V bus dibulatkan ke 1,25 mV. INA = [I mentah A; V bus V; V shunt mV; valid].');
sub(s,'Mega_dan_CAN_TX',[520 90 660 190],{'JK','INA'},{'Frame'},u,'Menyusun payload 8 byte big-endian: 0x100, 0x101, 0x103, 0x104, 0x105. 0x103 ditandai tidak sah bila arus di luar int16 mA.');
sub(s,'Bus_CAN',[720 90 850 190],{'Frame'},{'Frame_diterima'},u,'Kehilangan frame dari sinyal CAN_ok. Baris kesembilan setiap frame berisi 1 bila frame sampai.');
sub(s,'ESP32_S3',[910 90 1050 190],{'Frame_diterima'},{'HMI','Status_komunikasi'},u,'Membaca payload, memakai 0x104 bila 0x103 tidak sah, menerapkan faktor K_fw (UNVERIFIED), menyimpan nilai terakhir, dan menghitung communication timeout.');
sub(s,'HMI_Nextion',[1110 230 1240 300],{'HMI'},{},u,'Tampilan nilai yang diterima ESP32-S3.');
E = {'V_sel_V',1,'JK_BMS',1;'I_A',1,'JK_BMS',2;'I_A',1,'Shunt_100A_75mV',1;'Shunt_100A_75mV',1,'INA226',1;'V_beban_V',1,'INA226',2; ...
 'JK_BMS',1,'Mega_dan_CAN_TX',1;'INA226',1,'Mega_dan_CAN_TX',2;'Mega_dan_CAN_TX',1,'Bus_CAN',1;'Bus_CAN',1,'ESP32_S3',1;'ESP32_S3',1,'HMI_Nextion',1; ...
 'JK_BMS',1,'JK',1;'ESP32_S3',1,'HMI',1;'ESP32_S3',2,'Status_komunikasi',1};
set_param([s '/JK'],'Position',[1300 33 1330 47]); set_param([s '/HMI'],'Position',[1300 113 1330 127]); set_param([s '/Status_komunikasi'],'Position',[1300 163 1330 177]);
% JK BMS
c=[s '/JK_BMS']; set_param([c '/V_sel_V'],'Position',[30 43 60 57]); set_param([c '/I_A'],'Position',[30 123 60 137]);
b(c,'Discrete/Zero-Order Hold','Sampel_V',[100 35 140 65],'SampleTime','Ts_ina'); b(c,'Discontinuities/Quantizer','Resolusi_1mV',[180 35 240 65],'QuantizationInterval','JK_LSB_V');
b(c,'Discrete/Zero-Order Hold','Sampel_I',[100 115 140 145],'SampleTime','Ts_ina'); b(c,'Discrete/Delay','Tunda_arus',[180 115 230 145],'DelayLength','JK_lag','SampleTime','Ts_ina');
b(c,'Discontinuities/Quantizer','Resolusi_arus',[270 115 330 145],'QuantizationInterval','JK_LSB_I');
b(c,'Sources/From Workspace','JK_valid',[180 185 300 215],'VariableName','JK_ok','SampleTime','Ts_ina','Interpolate','off','OutputAfterFinalValue','Holding final value');
b(c,'Signal Routing/Mux','Gabung',[400 30 406 220],'Inputs','3'); set_param([c '/JK'],'Position',[460 118 490 132]);
for e = {'V_sel_V','Sampel_V';'Sampel_V','Resolusi_1mV';'I_A','Sampel_I';'Sampel_I','Tunda_arus';'Tunda_arus','Resolusi_arus'}', hub(c,e{1},1,e{2},1); end
hub(c,'Resolusi_1mV',1,'Gabung',1); hub(c,'Resolusi_arus',1,'Gabung',2); hub(c,'JK_valid',1,'Gabung',3); hub(c,'Gabung',1,'JK',1);
% Shunt
c=[s '/Shunt_100A_75mV']; b(c,'Math Operations/Gain','R_shunt',[120 30 200 70],'Gain','R_shunt'); set_param([c '/I_A'],'Position',[30 43 60 57]); set_param([c '/V_shunt_V'],'Position',[260 43 290 57]);
hub(c,'I_A',1,'R_shunt',1); hub(c,'R_shunt',1,'V_shunt_V',1);
% INA226
c=[s '/INA226']; set_param([c '/V_shunt_V'],'Position',[30 53 60 67]); set_param([c '/V_bus_V'],'Position',[30 153 60 167]);
b(c,'Math Operations/Gain','Pelemahan_jalur_ukur',[90 45 180 75],'Gain','(1+ina_gainErr)/K_load'); b(c,'Math Operations/Bias','Offset_nol',[210 45 270 75],'Bias','I_zero*R_shunt');
b(c,'Discontinuities/Saturation','Batas_81_92_mV',[300 45 350 75],'UpperLimit','FS_shunt','LowerLimit','-FS_shunt');
b(c,'Discrete/Zero-Order Hold','Sampel_shunt',[380 45 420 75],'SampleTime','Ts_ina'); b(c,'Discontinuities/Quantizer','LSB_2_5_uV',[450 45 510 75],'QuantizationInterval','LSB_shunt');
b(c,'Discrete/Zero-Order Hold','Sampel_bus',[380 145 420 175],'SampleTime','Ts_ina'); b(c,'Discontinuities/Quantizer','LSB_1_25_mV',[450 145 510 175],'QuantizationInterval','LSB_bus');
b(c,'Math Operations/Gain','Arus_mentah',[560 20 630 50],'Gain','1/R_shunt'); b(c,'Math Operations/Gain','Ke_mV',[560 80 630 110],'Gain','1000');
b(c,'Logic and Bit Operations/Compare To Constant','Dalam_batas_ukur',[560 200 650 230],'relop','<','const','1000*FS_shunt','OutDataTypeStr','boolean'); b(c,'Math Operations/Abs','Besar',[480 200 520 230]);
b(c,'Signal Attributes/Data Type Conversion','Valid',[690 200 750 230],'OutDataTypeStr','double');
b(c,'Signal Routing/Mux','Gabung',[800 20 806 230],'Inputs','4'); set_param([c '/INA'],'Position',[850 118 880 132]);
for e = {'V_shunt_V','Pelemahan_jalur_ukur';'Pelemahan_jalur_ukur','Offset_nol';'Offset_nol','Batas_81_92_mV';'Batas_81_92_mV','Sampel_shunt';'Sampel_shunt','LSB_2_5_uV'; ...
  'LSB_2_5_uV','Arus_mentah';'LSB_2_5_uV','Ke_mV';'V_bus_V','Sampel_bus';'Sampel_bus','LSB_1_25_mV';'Ke_mV','Besar';'Besar','Dalam_batas_ukur';'Dalam_batas_ukur','Valid'}', hub(c,e{1},1,e{2},1); end
hub(c,'Arus_mentah',1,'Gabung',1); hub(c,'LSB_1_25_mV',1,'Gabung',2); hub(c,'Ke_mV',1,'Gabung',3); hub(c,'Valid',1,'Gabung',4); hub(c,'Gabung',1,'INA',1);
% Mega
c=[s '/Mega_dan_CAN_TX']; set_param([c '/JK'],'Position',[30 63 60 77]); set_param([c '/INA'],'Position',[30 123 60 137]); set_param([c '/Frame'],'Position',[460 103 490 117]);
b(c,'Sources/Constant','Mode_kirim_1_raw_2_kompensasi',[60 180 160 210],'Value','TxMode','SampleTime','Ts_ina');
fcn(c,'Susun_payload',[220 60 390 160],strjoin({'function F = f(jk,ina,mode,K,I0)'
 '% Baris = byte 0-7, kolom = 0x100 0x101 0x103 0x104 0x105'
 'F = zeros(8,5); v = round(jk(1:6)*1000); ok = double(jk(8)>0);'
 'for k = 1:3'
 '  F(2*k-1:2*k,1) = ok*u16(v(k)); F(2*k-1:2*k,2) = ok*u16(v(k+3));'
 'end'
 'F(7,1) = ok; F(7,2) = ok;'
 'i = ina(1); if mode==2, i = (i-I0)*K; end'
 'ma = round(i*1000); sah = double(ina(4)>0 && ma>=-32768 && ma<=32767);'
 'F(1:2,3) = sah*u16(round(ina(2)*1000)); F(3:4,3) = sah*u16(ma); F(5:6,3) = sah*u16(round(i*ina(2))); F(7,3) = sah;'
 'F(1:2,4) = u16(round(ina(3)*100)); F(3,4) = double(ina(4)>0);'
 'a = mod(round(-jk(7)*1000),4294967296); F(1:4,5) = ok*[floor(a/16777216); mod(floor(a/65536),256); mod(floor(a/256),256); mod(a,256)]; F(5,5) = ok;'
 'end'
 'function b = u16(x)'
 'x = mod(x,65536); b = [floor(x/256); mod(x,256)];'
 'end'},newline),{'K','K_fw';'I0','I_zero'});
hub(c,'JK',1,'Susun_payload',1); hub(c,'INA',1,'Susun_payload',2); hub(c,'Mode_kirim_1_raw_2_kompensasi',1,'Susun_payload',3); hub(c,'Susun_payload',1,'Frame',1);
% Bus CAN
c=[s '/Bus_CAN']; set_param([c '/Frame'],'Position',[30 63 60 77]); set_param([c '/Frame_diterima'],'Position',[400 83 430 97]);
b(c,'Sources/From Workspace','CAN_ok',[30 110 130 140],'VariableName','CAN_ok','SampleTime','Ts_ina','Interpolate','off','OutputAfterFinalValue','Holding final value');
fcn(c,'Kehilangan_frame',[200 60 340 130],['function G = f(F,ok)' newline '% Frame yang hilang dikirim sebagai nol dengan penanda 0' newline 'G = [F*ok; ok*ones(1,5)];' newline 'end']);
hub(c,'Frame',1,'Kehilangan_frame',1); hub(c,'CAN_ok',1,'Kehilangan_frame',2); hub(c,'Kehilangan_frame',1,'Frame_diterima',1);
% ESP32
c=[s '/ESP32_S3']; set_param([c '/Frame_diterima'],'Position',[30 83 60 97]); set_param([c '/HMI'],'Position',[380 73 410 87]); set_param([c '/Status_komunikasi'],'Position',[380 123 410 137]);
fcn(c,'Baca_payload',[140 60 310 150],strjoin({'function [h,st] = f(G,K,I0,Tout,Ts,mode)'
 '% h = [6 V sel; I INA mentah; I INA terkompensasi; V bus; I JK]'
 '% st = [timeout; umur data s; 0x103 sah; JK valid; frame hilang kumulatif]'
 'persistent H umur s3 s4 hilang'
 'if isempty(H), H = zeros(10,1); umur = 0; s3 = 0; s4 = 0; hilang = 0; end'
 'if G(9,1)>0'
 '  umur = 0; s4 = G(7,1);'
 '  if s4>0'
 '    for k = 1:3, H(k) = u(G(2*k-1:2*k,1))/1000; H(k+3) = u(G(2*k-1:2*k,2))/1000; end'
 '    a = G(1,5)*16777216+G(2,5)*65536+G(3,5)*256+G(4,5); if a>=2147483648, a = a-4294967296; end'
 '    H(10) = -a/1000;'
 '  end'
 '  s3 = G(7,3);'
 '  if s3>0'
 '    H(9) = u(G(1:2,3))/1000; i = i16(G(3:4,3))/1000;'
 '    if mode==2, H(8) = i; H(7) = i/K+I0; else, H(7) = i; H(8) = (i-I0)*K; end'
 '  elseif G(3,4)>0'
 '    H(7) = i16(G(1:2,4))/100/0.75; H(8) = (H(7)-I0)*K;'
 '  end'
 'else'
 '  umur = umur+Ts; hilang = hilang+5;'
 'end'
 'h = H; st = [double(umur>=Tout); umur; s3; s4; hilang];'
 'end'
 'function x = u(b)'
 'x = b(1)*256+b(2);'
 'end'
 'function x = i16(b)'
 'x = b(1)*256+b(2); if x>=32768, x = x-65536; end'
 'end'},newline),{'K','K_fw';'I0','I_zero';'Tout','CAN_timeout';'Ts','Ts_ina';'mode','TxMode'});
hub(c,'Frame_diterima',1,'Baca_payload',1); hub(c,'Baca_payload',1,'HMI',1); hub(c,'Baca_payload',2,'Status_komunikasi',1);
% HMI
c=[s '/HMI_Nextion']; set_param([c '/HMI'],'Position',[30 173 60 187]); nm={'V_sel_1','V_sel_2','V_sel_3','V_sel_4','V_sel_5','V_sel_6','I_INA_mentah_A','I_INA_kompensasi_A','V_bus_V','I_JK_A'};
b(c,'Signal Routing/Demux','Pisah',[110 30 116 430],'Outputs','10'); hub(c,'HMI',1,'Pisah',1);
for k=1:10, y=30+40*(k-1); b(c,'Sinks/Display',nm{k},[230 y 330 y+22],'Format','short'); hub(c,'Pisah',k,nm{k},1); end
for k=1:size(E,1), hub(s,E{k,1},E{k,2},E{k,3},E{k,4}); end
end

function isiProteksi(m)
s = [m '/Proteksi_BMS']; set_param([s '/JK'],'Position',[30 63 60 77]); set_param([s '/Status_komunikasi'],'Position',[30 583 60 597]);
b(s,'Sources/From Workspace','Masukan_uji',[30 110 130 140],'VariableName','Prot_ext','SampleTime','Ts','Interpolate','off','OutputAfterFinalValue','Holding final value');
b(s,'Sources/Constant','ProtSource_1_model_2_uji',[30 20 130 45],'Value','ProtSource');
b(s,'Signal Routing/Multiport Switch','Pilih_masukan',[190 20 220 150],'Inputs','2');
fcn(s,'Olah_masukan',[270 55 390 175],['function [lo,hi,i,d,ok] = f(x)' newline '% x = [6 tegangan sel; arus discharge; valid]' newline ...
 'v = x(1:6); lo = min(v); hi = max(v); i = x(7); d = hi-lo;' newline '% Tegangan di luar 1,5-4,3 V dianggap pembacaan rusak' newline 'ok = double(x(8)>0 && all(v>1.5 & v<4.3));' newline 'end']);
hub(s,'ProtSource_1_model_2_uji',1,'Pilih_masukan',1); hub(s,'JK',1,'Pilih_masukan',2); hub(s,'Masukan_uji',1,'Pilih_masukan',3); hub(s,'Pilih_masukan',1,'Olah_masukan',1);
n = {'UVP','OVP','OCP','Imbalance'}; p = {'UVP_par','OVP_par','OCP_par','IMB_par'}; d = {'-1','1','1','1'};
b(s,'Signal Routing/Mux','Gabung_status',[760 200 766 620],'Inputs','6');
for k = 1:4
    y = 200+80*(k-1);
    b(s,'Discrete/Zero-Order Hold',['Sampel_' n{k}],[450 y 480 y+24],'SampleTime','Ts');
    fcn(s,n{k},[540 y-5 660 y+45],strjoin({'function trip = f(x,ok,par,arah,Ts)'
     '% par = [ambang aktif, ambang lepas, tunda aktif, tunda lepas]; arah +1 lebih, -1 kurang'
     '% Pewaktu dibekukan selama pembacaan tidak valid.'
     'persistent s t'
     'if isempty(s), s = 0; t = 0; end'
     'if ok > 0'
     '  if s==0, syarat = arah*(x-par(1))>=-1e-9; batas = par(3); else, syarat = arah*(x-par(2))<=1e-9; batas = par(4); end'
     '  if syarat, t = t+Ts; else, t = 0; end'
     '  if t>=batas-1e-9, s = 1-s; t = 0; end'
     'end'
     'trip = s;'
     'end'},newline),{'par',p{k};'arah',d{k};'Ts','Ts'});
    hub(s,'Olah_masukan',k,['Sampel_' n{k}],1); hub(s,['Sampel_' n{k}],1,n{k},1); hub(s,'Olah_masukan',5,n{k},2); hub(s,n{k},1,'Gabung_status',k);
end
b(s,'Logic and Bit Operations/Compare To Zero','Sensor_tidak_valid',[540 515 640 545],'relop','==','OutDataTypeStr','boolean');
b(s,'Signal Attributes/Data Type Conversion','Ke_double',[680 515 730 545],'OutDataTypeStr','double');
b(s,'Signal Routing/Selector','Communication_timeout',[540 575 640 605],'InputPortWidth','5','Indices','1');
hub(s,'Olah_masukan',5,'Sensor_tidak_valid',1); hub(s,'Sensor_tidak_valid',1,'Ke_double',1); hub(s,'Ke_double',1,'Gabung_status',5);
hub(s,'Status_komunikasi',1,'Communication_timeout',1); hub(s,'Communication_timeout',1,'Gabung_status',6);
b(s,'Math Operations/Gain','Bobot_bit',[830 460 910 500],'Gain','[2^11 2^4 2^13 2^16 2^17 2^18]','Multiplication','Matrix(K*u)');
set_param([s '/Status_proteksi'],'Position',[980 403 1010 417]); set_param([s '/Fault_word'],'Position',[980 473 1010 487]);
hub(s,'Gabung_status',1,'Status_proteksi',1); hub(s,'Gabung_status',1,'Bobot_bit',1); hub(s,'Bobot_bit',1,'Fault_word',1);
catatan(s,[270 660],['Fault word: bit 11 UVP, bit 4 OVP, bit 13 OCP mengikuti pemetaan alarm JK BMS pada firmware Mega.' newline ...
 'Bit 16 imbalance, 17 sensor tidak valid, 18 timeout adalah tambahan V8. Setelan JK BMS belum terverifikasi.'],10);
end

function isiData(m)
s = [m '/Data_Aktual'];
b(s,'Sources/From Workspace','Rekaman_enam_sel',[40 40 170 80],'VariableName','V_meas','SampleTime','0','Interpolate','on','OutputAfterFinalValue','Holding final value');
b(s,'Sources/Constant','Ada_rekaman',[40 120 170 150],'Value','Data_ada');
set_param([s '/V_sel_ukur_V'],'Position',[250 53 280 67]); set_param([s '/Data_ada'],'Position',[250 128 280 142]);
hub(s,'Rekaman_enam_sel',1,'V_sel_ukur_V',1); hub(s,'Ada_rekaman',1,'Data_ada',1);
end

function isiValidasi(m)
s = [m '/Validasi']; set_param([s '/V_sel_V'],'Position',[30 53 60 67]); set_param([s '/V_sel_ukur_V'],'Position',[30 103 60 117]); set_param([s '/Data_ada'],'Position',[30 153 60 167]);
b(s,'Math Operations/Sum','Model_dikurangi_ukur',[130 65 160 105],'Inputs','+-'); b(s,'Math Operations/Product','Aktif_bila_ada_data',[220 70 250 120]);
b(s,'Math Operations/Sum','Jumlah_enam_sel',[320 140 350 170],'Inputs','+');
set_param([s '/Residual_sel_V'],'Position',[420 88 450 102]); set_param([s '/Residual_pack_V'],'Position',[420 148 450 162]);
hub(s,'V_sel_V',1,'Model_dikurangi_ukur',1); hub(s,'V_sel_ukur_V',1,'Model_dikurangi_ukur',2); hub(s,'Model_dikurangi_ukur',1,'Aktif_bila_ada_data',1); hub(s,'Data_ada',1,'Aktif_bila_ada_data',2);
hub(s,'Aktif_bila_ada_data',1,'Residual_sel_V',1); hub(s,'Aktif_bila_ada_data',1,'Jumlah_enam_sel',1); hub(s,'Jumlah_enam_sel',1,'Residual_pack_V',1);
end

function isiHenti(m)
s = [m '/Penghenti_Simulasi']; set_param([s '/q_ekuivalen_Ah'],'Position',[30 53 60 67]); set_param([s '/Status_proteksi'],'Position',[30 143 60 157]);
b(s,'Logic and Bit Operations/Compare To Constant','Batas_domain_OCV',[130 45 230 75],'relop','>=','const','qBP(end)','OutDataTypeStr','boolean');
b(s,'Signal Routing/Selector','Ambil_UVP',[130 135 200 165],'InputPortWidth','6','Indices','1');
b(s,'Math Operations/Gain','Izinkan_StopOnUVP',[230 135 300 165],'Gain','StopOnUVP');
b(s,'Logic and Bit Operations/Compare To Constant','UVP_aktif',[330 135 400 165],'relop','>','const','0.5','OutDataTypeStr','boolean');
b(s,'Logic and Bit Operations/Logical Operator','Salah_satu',[450 75 480 125],'Operator','OR','Inputs','2'); b(s,'Sinks/Stop Simulation','Berhenti',[540 80 580 120]);
b(s,'Signal Attributes/Data Type Conversion','Ke_double',[450 25 500 45],'OutDataTypeStr','double'); set_param([s '/Di_luar_domain'],'Position',[560 28 590 42]);
hub(s,'q_ekuivalen_Ah',1,'Batas_domain_OCV',1); hub(s,'Batas_domain_OCV',1,'Salah_satu',1); hub(s,'Batas_domain_OCV',1,'Ke_double',1); hub(s,'Ke_double',1,'Di_luar_domain',1);
hub(s,'Status_proteksi',1,'Ambil_UVP',1); hub(s,'Ambil_UVP',1,'Izinkan_StopOnUVP',1); hub(s,'Izinkan_StopOnUVP',1,'UVP_aktif',1); hub(s,'UVP_aktif',1,'Salah_satu',2); hub(s,'Salah_satu',1,'Berhenti',1);
end

%% ======================================================= MODEL RC
function bangunRC(C)
m = baru(C.modelRC); w = get_param(m,'ModelWorkspace');
for n = {'Vs','R','C','t1','Tend','Ts'}, assignin(w,['RC_' n{1}],C.rc.(n{1})); end
set_param(m,'SolverType','Fixed-step','Solver','ode4','FixedStep','RC_Ts','StopTime','RC_Tend','ReturnWorkspaceOutputs','on','SaveTime','off','SaveOutput','off', ...
    'UnconnectedInputMsg','error','UnconnectedOutputMsg','error','UnconnectedLineMsg','error');
b(m,'Sources/Step','Sumber_tegangan_V',[40 90 80 130],'Time','RC_t1','Before','RC_Vs','After','0','SampleTime','0');
b(m,'Math Operations/Sum','Tegangan_resistor_V',[140 95 170 125],'Inputs','+-');
b(m,'Math Operations/Gain','Arus_A',[220 90 300 130],'Gain','1/RC_R');
b(m,'Math Operations/Gain','Laju_tegangan',[350 90 430 130],'Gain','1/RC_C');
b(m,'Continuous/Integrator','Tegangan_kapasitor_V',[480 90 520 130],'InitialCondition','0');
b(m,'Sources/Clock','Waktu',[220 240 250 260]);
fcn(m,'Solusi_analitis',[330 225 470 275],['function vc = f(t,Vs,R,C,t1)' newline '% Pengisian lalu pengosongan, vc(0) = 0' newline 'a = R*C;' newline ...
 'if t<=t1, vc = Vs*(1-exp(-t/a)); else, vc = Vs*(1-exp(-t1/a))*exp(-(t-t1)/a); end' newline 'end'],{'Vs','RC_Vs';'R','RC_R';'C','RC_C';'t1','RC_t1'});
b(m,'Math Operations/Sum','Galat_simulasi_V',[580 220 610 260],'Inputs','+-');
L = {'Sumber_tegangan_V','Vs_V';'Tegangan_resistor_V','VR_V';'Tegangan_kapasitor_V','VC_V';'Arus_A','I_RC_A';'Solusi_analitis','VC_analitis_V';'Galat_simulasi_V','Galat_V'};
hub(m,'Sumber_tegangan_V',1,'Tegangan_resistor_V',1); hub(m,'Tegangan_kapasitor_V',1,'Tegangan_resistor_V',2); hub(m,'Tegangan_resistor_V',1,'Arus_A',1);
hub(m,'Arus_A',1,'Laju_tegangan',1); hub(m,'Laju_tegangan',1,'Tegangan_kapasitor_V',1); hub(m,'Waktu',1,'Solusi_analitis',1);
hub(m,'Tegangan_kapasitor_V',1,'Galat_simulasi_V',1); hub(m,'Solusi_analitis',1,'Galat_simulasi_V',2);
for k = 1:6
    y = 30+50*(k-1); b(m,'Sinks/To Workspace',['Log_' L{k,2}],[720 y 840 y+30],'VariableName',L{k,2},'SaveFormat','Timeseries','SampleTime','0.01'); hub(m,L{k,1},1,['Log_' L{k,2}],1);
end
b(m,'Signal Routing/Mux','Gabung_scope',[720 340 726 420],'Inputs','3'); b(m,'Sinks/Scope','Scope_RC',[780 360 820 400]);
hub(m,'Sumber_tegangan_V',1,'Gabung_scope',1); hub(m,'Tegangan_resistor_V',1,'Gabung_scope',2); hub(m,'Tegangan_kapasitor_V',1,'Gabung_scope',3); hub(m,'Gabung_scope',1,'Scope_RC',1);
catatan(m,[40 -30],['Rangkaian RC seri: Vs = VR + VC, I = VR/R, dVC/dt = I/C, tau = R*C' newline 'Ilustrasi dasar teori. R dan C di sini bukan parameter baterai.'],11);
simpan(m,C);
end

%% ======================================================= ALAT BANTU
function m = baru(m)
if bdIsLoaded(m), close_system(m,0); end
new_system(m);
end
function simpan(m,C)
f = fullfile(C.dirModel,[m '.slx']); set_param(m,'ZoomFactor','FitSystem');
save_system(m,f); close_system(m,0);
end
function b(s,lib,nama,pos,varargin)
add_block(['simulink/' lib],[s '/' nama],'Position',pos,varargin{:});
if strcmp(lib,'Math Operations/Sum'), set_param([s '/' nama],'IconShape','rectangular'); end
end
function hub(s,a,ap,t,tp)
add_line(s,sprintf('%s/%d',a,ap),sprintf('%s/%d',t,tp),'autorouting','smart');
end
function p = posPort(blk,jenis,k)
h = get_param(blk,'PortHandles'); p = get_param(h.(jenis)(k),'Position');
end
function sub(s,nama,pos,in,out,warna,ket)
p = [s '/' nama]; add_block('built-in/Subsystem',p,'Position',pos,'BackgroundColor',warna,'Description',ket,'ContentPreviewEnabled','off');
for k = 1:numel(in), add_block('built-in/Inport',[p '/' in{k}],'Position',[30 40*k 60 40*k+14]); end
for k = 1:numel(out), add_block('built-in/Outport',[p '/' out{k}],'Position',[600 40*k 630 40*k+14]); end
catatan(p,[30 -50],ket,10);
end
function catatan(s,pos,teks,uk)
% Bungkus teks panjang agar tidak melebar
baris = splitlines(string(teks)); h = strings(0,1);
for k = 1:numel(baris)
    kata = split(baris(k)," "); x = "";
    for j = 1:numel(kata)
        if strlength(x)+strlength(kata(j))>110, h(end+1,1) = x; x = ""; end %#ok<AGROW>
        x = strtrim(x+" "+kata(j));
    end
    h(end+1,1) = x; %#ok<AGROW>
end
a = Simulink.Annotation(s,char(strjoin(h,newline))); a.Position = [pos(1) pos(2)-13*(numel(h)-1) pos(1)+10 pos(2)]; a.FontSize = uk; a.HorizontalAlignment = 'left';
end
function fcn(s,nama,pos,kode,par)
%FCN  Blok MATLAB Function. par = {nama pada kode, variabel Model Workspace atau angka}
if nargin<5, par = cell(0,2); end
kode = char(kode); mask = cellfun(@isvarname,par(:,2));
for j = 1:size(par,1)
    if ~mask(j)      % angka: keluarkan dari daftar argumen, lalu tulis nilainya
        [kepala,isi_] = strtok(kode,newline); kepala = regexprep(kepala,[',\s*' par{j,1} '(?=[,)])'],'');
        kode = [kepala isi_];
    end
    ganti = par{j,2}; if ~mask(j), ganti = ['(' ganti ')']; end
    kode = regexprep(kode,['(?<![\w.])' par{j,1} '(?!\w)'],ganti);
end
p = [s '/' nama]; add_block('simulink/User-Defined Functions/MATLAB Function',p,'Position',pos);
k = get_param(p,'MATLABFunctionConfiguration'); k.FunctionScript = kode;
ch = find(sfroot,'-isa','Stateflow.EMChart','Path',p);
for j = find(mask)'
    d = find(ch,'-isa','Stateflow.Data','Name',par{j,2}); d.Scope = 'Parameter';
end
end
