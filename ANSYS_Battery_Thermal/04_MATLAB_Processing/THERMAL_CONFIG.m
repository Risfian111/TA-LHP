function cfg = THERMAL_CONFIG()
%THERMAL_CONFIG Satu tempat untuk seluruh pilihan dan asumsi pengolahan data.
%   Ubah nilai di sini, lalu jalankan ulang GENERATE_THERMAL_INPUT.

here = fileparts(mfilename("fullpath"));
cfg.root     = fileparts(here);
cfg.rawDir   = fullfile(cfg.root, "03_Raw_Experimental_Data");
cfg.outDir   = fullfile(cfg.root, "05_Thermal_Inputs");
cfg.figDir   = fullfile(cfg.root, "14_Figures");

% Resistansi internal per sel (ohm). ASUMSI, bukan hasil pengukuran.
cfg.R_cell_ohm  = 4e-3 * ones(1, 6);
cfg.R_status    = "ASUMSI 4 mOhm/sel, belum divalidasi";

% Volume dari geometri termal turunan STEP yang digunakan solver.
g = jsondecode(fileread(fullfile(cfg.root,"01_Geometry","geometry_parameters.json")));
cfg.dimensi_mm = [g.cell_x, g.cell_y, g.cell_z];
cfg.V_cell_m3 = (g.cell_x/1000) * (g.cell_z/1000) * (g.cell_y/1000);
cfg.V_status = "SpaceClaim V2, badan disederhanakan, terminal tidak dipanaskan";
cfg.integrasi = "Trapesium P(t) linear per interval, waktu asli perangkat, tanpa smoothing";
cfg.uncertainty = "JK dan INA226 belum dikalibrasi independen. Ketidakpastian absolut belum diketahui.";

% JK atau INA_RAW untuk rekaman JSONL. REFERENCE mewajibkan CSV terkalibrasi
% dengan waktu yang sama persis. Data Streamer selalu memakai INA_RAW.
cfg.currentSource = "JK";
cfg.ina.gain      = 1.57903;    % BTMS/config/system.json. Hanya diagnostik.
cfg.ina.offsetA   = -0.0054175;
cfg.ina.status    = "R100-REV4 UNVERIFIED, pembanding terhadap JK, dilarang untuk sumber panas";
cfg.ina.shunt_mOhm = 0.75;
cfg.ina.deadbandAudit_A = 0.1;  % khusus pemeriksaan angka di BTMS
cfg.excludedNTC = struct("S06",[1 4],"S05",1,"S04",[1 4]);
cfg.missingJK = "Hanya pra-beban S06. Syarat batas I=0 jika |INA| < 0,05 A. Data JK tetap NaN.";
cfg.restMaxA = 0.05;
cfg.evidence = "TA-LHP/BTMS_Proteus_Final/09_Documentation/Audit_PHASE00.md dan BTMS/docs/RESEARCH_DATA_INTEGRITY.md";

% Batas pemeriksaan.
cfg.maxGap_s        = 5;     % tolak integrasi jika celah lebih besar
cfg.inaJkWarn_A     = 1.0;   % selisih INA226 EST terhadap JK yang ditandai
cfg.activeCurrent_A = 0.5;   % ambang beban aktif
cfg.tempRange_C     = [0 60];% rentang wajar NTC pada sesi ini

% Daftar sesi. nRes = jumlah resistor paralel terbesar yang tersambung.
% Dasar jumlah resistor: BTMS_Proteus_Final/09_Documentation/Audit_PHASE00.md
% baris 85-86 dan VALIDATION_REPORT.md baris 88-89.
s = @(id, file, fmt, nRes, out, note) struct("id", id, "file", file, ...
    "format", fmt, "nRes", nRes, "out", out, "note", note);
cfg.sessions = [ ...
 s("S06",   "s06_raw_frames.jsonl.gz", "JSONL", 2, "S01_2_Wirewound_Thermal_Input", ...
   "Skenario S01. Satu lalu dua resistor, 25 Des 2026"), ...
 s("S05",   "s05_raw_frames.jsonl.gz", "JSONL", 3, "X05_3_Wirewound_Thermal_Input", ...
   "Satu hingga tiga resistor, 20 Des 2026. Sampel akhir masih berbeban"), ...
 s("S04",   "s04_raw_frames.jsonl.gz", "JSONL", 3, "X04_3_Wirewound_Thermal_Input", ...
   "Uji singkat 114 s, satu sampai tiga resistor, 19 Des 2026"), ...
 s("CELL2", "cell 2 pengujian tanpa CAN(2).csv", "DATASTREAMER", NaN, "XC2_LoadTester_Thermal_Input", ...
   "Load tester EBD-A20H, bukan wirewound"), ...
 s("CELL3", "cell 3 discharge tanpa CAN(2).csv", "DATASTREAMER", NaN, "XC3_LoadTester_Thermal_Input", ...
   "Load tester EBD-A20H, bukan wirewound"), ...
 s("CELL4", "CELL4(2).csv", "DATASTREAMER", NaN, "XC4_BebanBelumPasti_Thermal_Input", ...
   "Identitas alat beban belum terverifikasi. Di luar matriks S01-S03") ];

% Skenario teoritis. Arus dari model Simulink V8 set TEORI (4 mOhm/sel).
t = @(id, file, nRes, out) struct("id", id, "file", file, "nRes", nRes, "out", out);
cfg.theory = [ ...
 t("T01", "V8_TEORI_S01.csv", 2, "TEORI_S01_2_Wirewound_Thermal_Input"), ...
 t("T02", "V8_TEORI_S02.csv", 4, "TEORI_S02_4_Wirewound_Thermal_Input"), ...
 t("T03", "V8_TEORI_S03.csv", 6, "TEORI_S03_6_Wirewound_Thermal_Input") ];
end
