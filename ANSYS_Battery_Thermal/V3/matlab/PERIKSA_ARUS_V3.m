function T = PERIKSA_ARUS_V3()
%PERIKSA_ARUS_V3 Hitung ulang audit arus V3 di MATLAB dan bandingkan dengan audit/audit_arus.csv dari Python.
%   Jalankan dari folder V3/matlab. Fungsi berhenti dengan galat bila selisihnya di atas 0,01 persen.
v3 = fileparts(fileparts(mfilename("fullpath"))); nama = ["JK_BMS","INA226"]; Rsel = 0.004; H = zeros(4,2);
for k = 1:2
    d = readtable(fullfile(v3,"thermal_inputs","S01_2WW_"+nama(k)+".csv"),"VariableNamingRule","preserve"); t = d.Time_s; I = d.Current_A;
    H(:,k) = [max(I); sqrt(trapz(t,I.^2)/t(end)); trapz(t,I)/3600; 6*Rsel*trapz(t,I.^2)];
end
a = readcell(fullfile(v3,"audit","audit_arus.csv"),"Delimiter",",","DatetimeType","text"); besaran = string(a(:,1)); P = zeros(4,2);
cari = ["Arus maksimum","Arus RMS","Muatan keluar","Energi panas pack"];
for i = 1:4, P(i,:) = cell2mat(a(find(startsWith(besaran,cari(i)),1),2:3)); end
T = table(cari',H(:,1),P(:,1),H(:,2),P(:,2),VariableNames=["Besaran","JK_MATLAB","JK_Python","INA_MATLAB","INA_Python"]); beda = max(abs(H./P-1),[],"all");
assert(beda < 1e-4,"Audit arus MATLAB dan Python berbeda %.3g",beda); fprintf("PASS: selisih relatif terbesar %.1e\n",beda);
end
