function C = CONFIG_V8()
%CONFIG_V8  Seluruh parameter V8 di satu tempat, lengkap dengan status sumbernya.
%   C = CONFIG_V8() mengembalikan struct konfigurasi. C.register adalah tabel
%   parameter dengan kolom Status:
%     TERUKUR      dibaca langsung dari rekaman
%     DATASHEET    lembar data atau label komponen
%     IDENTIFIKASI dihitung dari satu rekaman, belum tentu berlaku untuk sesi lain
%     TURUNAN      dihitung dari parameter lain
%     RANCANGAN    ditetapkan pada perancangan atau firmware
%     ASUMSI       belum ada dasar pengukuran
%     PERAGAAN     nilai contoh untuk menguji logika, bukan setelan alat

root = fileparts(fileparts(mfilename('fullpath')));
C.root      = root;
C.dirConfig = fullfile(root,'config');
C.dirModel  = fullfile(root,'models');
C.dirRaw    = fullfile(root,'datasets','raw');
C.dirProc   = fullfile(root,'datasets','processed');
C.dirValid  = fullfile(root,'validation');
C.dirResult = fullfile(root,'results');
C.dirFig    = fullfile(root,'figures');
C.model     = 'BTMS_V8_Main';
C.modelRC   = 'BTMS_V8_RC_Series';

%% Simulasi
C.sim.Ts      = 0.1;    % s, langkah tetap
C.sim.Ts_log  = 1;      % s, periode logger skenario
C.sim.t_on    = 5;      % s, beban disambungkan
C.sim.T_max   = 4*3600; % s, batas atas; simulasi normal berhenti di batas domain

%% Baterai
C.bat.Q_nom = 22;       % Ah
C.bat.V_nom = 3.2;      % V
C.bat.N     = 6;
O = readtable(fullfile(C.dirConfig,'ocv_ilustratif_V3.csv'));
z = flipud(O.SOC(:)); v = flipud(O.OCV_pack_V(:))/6;
P = readNum(fullfile(C.dirConfig,'tabel_ocv_semu_M4.csv'));
K = readNum(fullfile(C.dirConfig,'parameter_sel_M4.csv'));
H = readcell(fullfile(C.dirConfig,'hambatan_sel_antarsesi.csv'),'Delimiter',';','Encoding','UTF-8');
baris = find(strcmp(H(:,1),'S06') & strcmp(H(:,2),'2 resistor ke 0'));
assert(isscalar(baris),'CONFIG_V8:S06','Baris hambatan S06 tidak ditemukan.');
R06 = cellfun(@toNum,H(baris,8:13))/1000;
Rj06 = toNum(H{baris,15})/1000;          % jalur pack ke INA226, sudah termasuk shunt

C.ina.R_shunt = 0.75e-3;                 % ohm, 75 mV/100 A
s = struct('nama',{},'ket',{},'qBP',{},'OCV',{},'R_cell',{},'R_path',{},'status',{});
s(1) = struct('nama','TEORI','ket','OCV ilustratif V3, 4 mohm per sel', ...
    'qBP',((1-z)*C.bat.Q_nom)','OCV',repmat(v',6,1),'R_cell',4e-3*ones(1,6), ...
    'R_path',C.ina.R_shunt,'status','ASUMSI');
s(2) = struct('nama','M4','ket','OCV semu dan hambatan kanal sesi M4 (1 Nov 2026)', ...
    'qBP',P(:,1)','OCV',P(:,2:7)','R_cell',K(:,2)'/1000, ...
    'R_path',15.614e-3+C.ina.R_shunt,'status','IDENTIFIKASI');
s(3) = struct('nama','S06','ket','OCV semu M4, hambatan sesi S06 (25 Des 2026)', ...
    'qBP',P(:,1)','OCV',P(:,2:7)','R_cell',R06,'R_path',Rj06,'status','IDENTIFIKASI');
C.set = s;

%% Beban wirewound
C.load.R_wire = 3.3;    % ohm per resistor (nominal)
C.load.P_rate = 100;    % W per resistor, belum dipastikan dari label
C.load.R_wire_eff = [3.68 3.73]; % ohm, efektif terukur S05 dan S06
C.scn = struct('id',{'S01','S02','S03'},'n',{2,4,6});

%% INA226 dan shunt
C.ina.LSB_shunt = 2.5e-6;   C.ina.LSB_bus = 1.25e-3;  C.ina.FS_shunt = 81.92e-3;
C.ina.K_fw    = 1.57903;    C.ina.I_zero  = -0.0054175;
C.ina.K_load  = 1.57903;    % pelemahan jalur ukur yang disimulasikan (1 = tanpa pelemahan)
C.ina.Ts      = 1;          % s, periode baca Mega
C.ina.gainErr = 0;          % fraksi galat gain tambahan
C.bms.LSB_V = 1e-3; C.bms.LSB_I = 0.075; C.bms.lag = 2;   % sampel
C.can.I_max = 32.767; C.can.Tcyc = 1; C.can.timeout = 5;

%% Proteksi: [ambang aktif, ambang lepas, tunda aktif, tunda lepas]
C.prot.UVP = [2.600 2.700 4.2 3];
C.prot.OVP = [3.600 3.550 3.0 1];
C.prot.OCP = [30 29 5 60];
C.prot.IMB = [0.050 0.040 3 3];
C.prot.dashboardOC = 20;    % A, batas pemantauan sementara dashboard
C.prot.verified = false;    % ubah hanya setelah setelan dibaca dari aplikasi JK BMS

%% RC seri (peragaan, sama dengan rangkaian Proteus RC_Charging_Discharging)
C.rc = struct('Vs',5,'R',1000,'C',1e-3,'t1',7,'Tend',12,'Ts',0.001);

%% Sesi pengukuran
C.ses = sessions();
C.register = buildRegister(C);
end

function S = sessions()
% I_sumber: 'LT' = load tester 8,80 A (INA mentah diskalakan ke 8,80 A)
%           'JK' = arus JK BMS (tanda dibalik)
S = table( ...
 ["CELL2";"CELL3";"CELL4";"S04";"S05";"S06"], ...
 ["cell 2 pengujian tanpa CAN(2).csv";"cell 3 discharge tanpa CAN(2).csv";"CELL4(2).csv"; ...
  "s04_raw_frames.jsonl.gz";"s05_raw_frames.jsonl.gz";"s06_raw_frames.jsonl.gz"], ...
 ["LT";"LT";"LT";"JK";"JK";"JK"], ...
 [1.277;1.255;1.277;NaN;NaN;NaN], ...
 ["M4";"M4";"M4";"M4";"M4";"S06"], ...
 ["Arus konstan, load tester EBD-A20H";"Arus konstan, load tester EBD-A20H"; ...
  "Arus konstan, alat beban tidak tercatat";"Wirewound 1-3 resistor"; ...
  "Wirewound 1-3 resistor";"Wirewound 1-2 resistor"], ...
 ["Cocok dengan M2: JK BMS terputus saat pemutusan";"Cocok dengan M3: UVP pada 4554-4556 s"; ...
  "BELUM TERVERIFIKASI: tidak cocok dengan M1-M4; gain arus dipinjam dari M4"; ...
  "Metadata BTMS S04";"Metadata BTMS S05";"Metadata BTMS S06"], ...
 ["VALIDASI";"VALIDASI";"VALIDASI (arus belum pasti)";"VALIDASI (singkat)";"VALIDASI"; ...
  "VALIDASI SEBAGIAN"], ...
 'VariableNames',{'id','berkas','I_sumber','gain','set','beban','identitas','peran'});
end

function T = buildRegister(C)
r = { ...
'Kapasitas nominal sel',C.bat.Q_nom,'Ah','DATASHEET','EVE LF22K; belum diuji pada pack ini. Repo BTMS mencatat nameplate 30 Ah dan kapasitas efektif 22 Ah'
'Tegangan nominal sel',C.bat.V_nom,'V','RANCANGAN','Spesifikasi tugas akhir'
'Hambatan sel, set TEORI',4,'mohm','ASUMSI','Sama dengan V1-V3'
'Jumlah hambatan enam kanal, set M4',1e3*sum(C.set(2).R_cell),'mohm','IDENTIFIKASI','Sesi M4; memuat sambungan antarsel dan jalur ukur'
'Jumlah hambatan enam kanal, set S06',1e3*sum(C.set(3).R_cell),'mohm','IDENTIFIKASI','Pelepasan beban S06, satu kejadian'
'Hambatan jalur pack ke INA226, M4',1e3*C.set(2).R_path,'mohm','IDENTIFIKASI','Termasuk shunt'
'Hambatan jalur pack ke INA226, S06',1e3*C.set(3).R_path,'mohm','IDENTIFIKASI','Termasuk shunt'
'Tabel OCV, set TEORI',NaN,'V','ASUMSI','Ilustratif dari V3'
'Tabel OCV semu, set M4 dan S06',NaN,'V','IDENTIFIKASI','Sesi M4, 0 sampai 9,08 Ah, memuat polarisasi 8,80 A'
'SOC awal skenario',100,'%','ASUMSI','SOC adalah estimasi model terhadap 22 Ah'
'Resistor wirewound',C.load.R_wire,'ohm','RANCANGAN','Efektif terukur 3,68 (S05) dan 3,73 ohm (S06)'
'Rating daya resistor',C.load.P_rate,'W','ASUMSI','Belum dipastikan dari label'
'Hambatan shunt',1e3*C.ina.R_shunt,'mohm','DATASHEET','Label 100 A/75 mV'
'LSB tegangan shunt INA226',1e6*C.ina.LSB_shunt,'uV','DATASHEET','INA226'
'LSB tegangan bus INA226',1e3*C.ina.LSB_bus,'mV','DATASHEET','INA226'
'Batas ukur shunt INA226',1e3*C.ina.FS_shunt,'mV','DATASHEET','INA226'
'Faktor koreksi firmware',C.ina.K_fw,'-','IDENTIFIKASI','Satu titik terhadap JK BMS; UNVERIFIED pada repo BTMS'
'Offset nol INA226',C.ina.I_zero,'A','TERUKUR','Pembacaan tanpa arus, firmware Mega'
'Resolusi arus JK BMS',C.bms.LSB_I,'A','TERUKUR','KNOWN_LIMITATIONS repo BTMS'
'Batas arus CAN 0x103',C.can.I_max,'A','TURUNAN','int16 dalam mA'
'Batas waktu komunikasi',C.can.timeout,'s','RANCANGAN','Firmware ESP32-S3 REV8'
'UVP aktif',C.prot.UVP(1),'V','IDENTIFIKASI','Setelan JK BMS BELUM TERVERIFIKASI'
'UVP lepas',C.prot.UVP(2),'V','IDENTIFIKASI','Setelan JK BMS BELUM TERVERIFIKASI'
'UVP tunda aktif',C.prot.UVP(3),'s','IDENTIFIKASI','Setelan JK BMS BELUM TERVERIFIKASI'
'UVP tunda lepas',C.prot.UVP(4),'s','IDENTIFIKASI','Setelan JK BMS BELUM TERVERIFIKASI'
'OVP aktif',C.prot.OVP(1),'V','IDENTIFIKASI','Setelan JK BMS BELUM TERVERIFIKASI'
'OVP lepas',C.prot.OVP(2),'V','IDENTIFIKASI','Setelan JK BMS BELUM TERVERIFIKASI'
'OVP tunda aktif',C.prot.OVP(3),'s','IDENTIFIKASI','Setelan JK BMS BELUM TERVERIFIKASI'
'OVP tunda lepas',C.prot.OVP(4),'s','IDENTIFIKASI','Setelan JK BMS BELUM TERVERIFIKASI'
'OCP aktif',C.prot.OCP(1),'A','PERAGAAN','Nilai contoh, BELUM TERVERIFIKASI'
'OCP lepas',C.prot.OCP(2),'A','PERAGAAN','Nilai contoh, BELUM TERVERIFIKASI'
'OCP tunda aktif',C.prot.OCP(3),'s','PERAGAAN','Nilai contoh, BELUM TERVERIFIKASI'
'OCP tunda lepas',C.prot.OCP(4),'s','PERAGAAN','Nilai contoh, BELUM TERVERIFIKASI'
'Imbalance aktif',1e3*C.prot.IMB(1),'mV','RANCANGAN','Batas peringatan sementara dashboard, tidak memutus beban'
'Imbalance lepas',1e3*C.prot.IMB(2),'mV','RANCANGAN','Batas peringatan sementara dashboard'
'RC: tegangan sumber',C.rc.Vs,'V','PERAGAAN','Bukan parameter baterai'
'RC: resistor',C.rc.R,'ohm','PERAGAAN','Bukan parameter baterai'
'RC: kapasitor',1e6*C.rc.C,'uF','PERAGAAN','Bukan parameter baterai'};
T = cell2table(r,'VariableNames',{'Parameter','Nilai','Satuan','Status','Sumber'});
end

function M = readNum(f)
% CSV Proteus: pemisah titik koma, desimal koma.
L = splitlines(strtrim(string(fileread(f)))); L = L(2:end); M = [];
for k = 1:numel(L)
    x = str2double(replace(split(L(k),';'),',','.'))';
    if isempty(M), M = nan(numel(L),numel(x)); end
    M(k,:) = x(1:size(M,2));
end
end

function x = toNum(x)
if ~isnumeric(x), x = str2double(replace(string(x),',','.')); end
end
