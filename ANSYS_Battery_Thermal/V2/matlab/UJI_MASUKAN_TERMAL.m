%UJI_MASUKAN_TERMAL Periksa masukan termal V2. Menulis verification/uji_masukan_termal.csv.
v2 = fileparts(fileparts(mfilename("fullpath"))); addpath(fullfile(v2,"matlab")); B = {};
R = GENERATE_THERMAL_INPUT("S01_A",Tulis=false); T = R.tabel; t = T.Time_s;
lama = readtable(fullfile(fileparts(v2),"05_Thermal_Inputs","Eksperimen","S01_2_Wirewound_Thermal_Input.csv")); baru = readtable(fullfile(v2,"thermal_inputs","S01_2WW.csv"));
B(end+1,:) = uji("Kolom dan baris sama dengan masukan V1",isequal(size(lama),size(T)) && isequal(string(lama.Properties.VariableNames),string(T.Properties.VariableNames)),height(T));
B(end+1,:) = uji("Selisih terbesar terhadap masukan V1 (relatif)",max(abs(lama{:,:}-T{:,:})./max(1,abs(lama{:,:})),[],"all") < 1e-12,max(abs(lama{:,:}-T{:,:}),[],"all"));
B(end+1,:) = uji("CSV yang dipakai solver sama dengan hasil hitung",max(abs(baru{:,:}-T{:,:})./max(1,abs(T{:,:})),[],"all") < 1e-12,max(abs(baru{:,:}-T{:,:}),[],"all"));
B(end+1,:) = uji("Panas sama di enam sel (seri)",all(T{:,3:8} == T{:,3},"all"),0);
B(end+1,:) = uji("P = I^2 R",max(abs(T.Q_Cell1_W - T.Current_A.^2*R.R_sel_ohm)) < 1e-12,max(T.Q_Cell1_W));
B(end+1,:) = uji("q V = P",max(abs(T.q_Cell1_Wm3*R.volume_sel_m3 - T.Q_Cell1_W)) < 1e-12,max(T.q_Cell1_Wm3));
B(end+1,:) = uji("Panas bukan V x I (energi panas / energi keluaran)",R.E_panas_pack_J/R.E_keluaran_J < 0.05,R.E_panas_pack_J/R.E_keluaran_J);
B(end+1,:) = uji("Panas = 6 R I_rms^2 t",abs(6*R.R_sel_ohm*R.I_rms_A^2*t(end)/R.E_panas_pack_J - 1) < 1e-9,R.E_panas_pack_J);
B(end+1,:) = uji("Resistor teramati dari V/I = metadata (2)",max(R.resistor_teramati) == 2,R.R_total_median_ohm);
for k = ["S02_A","S03_A"]
    try, IMPORT_DISCHARGE_DATA(k); ok = false; catch e, ok = e.identifier == "V2:PENDING_DATA"; end
    B(end+1,:) = uji(k + " ditolak sebagai PENDING_DATA",ok,NaN); %#ok<SAGROW>
end
H = cell2table(B,"VariableNames",["Uji","Status","Nilai"]); writetable(H,fullfile(v2,"verification","uji_masukan_termal.csv"),"Encoding","UTF-8"); disp(H);
assert(all(H.Status == "PASS"),"Ada uji masukan termal yang gagal.");

function b = uji(nama,ok,nilai)
st = "FAIL"; if ok, st = "PASS"; end
b = {string(nama),st,nilai};
end
