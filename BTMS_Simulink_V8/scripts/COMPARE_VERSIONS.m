function T = COMPARE_VERSIONS(C,V)
%COMPARE_VERSIONS  RMSE tegangan pack V1-V8 pada rekaman yang sama.
%   V5 diambil dari hasil arsip karena hanya dihitung pada Cell 3 dan rentangnya berbeda.
T = table('Size',[0 6],'VariableTypes',["string" "string" "double" "double" "double" "string"],'VariableNames',{'versi','sesi','N','cakupan_pct','RMSE_pack_mV','catatan'});
for v = ["V1" "V2"], T(end+1,:) = {v,"-",0,NaN,NaN,"Tidak menghitung tegangan terminal (tanpa OCV)"}; end
T(end+1,:) = {"V4","-",0,NaN,NaN,"Memutar ulang data ukur, bukan prediksi"}; T(end+1,:) = {"V7","-",0,NaN,NaN,"Diagnostik atas hasil V6"};
m = V.metrik(V.metrik.besaran=="pack",:); 
for s = ["CELL2" "CELL3" "CELL4"]
    a = m(m.sesi==s,:); r = a(a.model=="V3 (teori 4 mohm)",:); T(end+1,:) = {"V3",s,r.N,r.cakupan_pct,1e3*r.RMSE_V,"Persamaan V3 dengan arus acuan sesi, SOC awal 100%"}; %#ok<*AGROW>
    r = a(a.model=="V6 (LUT Cell 3), rentang bersama V6",:); c = "Validasi"; if s=="CELL3", c = "DATA FITTING V6, bukan validasi"; end; T(end+1,:) = {"V6",s,r.N,r.cakupan_pct,1e3*r.RMSE_V,c};
    r = a(a.model=="V8 set M4",:); T(end+1,:) = {"V8",s,r.N,r.cakupan_pct,1e3*r.RMSE_V,"Parameter M4, tidak difit pada sesi ini"};
    r = a(a.model=="Persistence awal",:); T(end+1,:) = {"Persistence",s,r.N,r.cakupan_pct,1e3*r.RMSE_V,"Tegangan awal dianggap tetap"};
end
f = fullfile(fileparts(C.root),'BTMS_Simulink_V1_V7','previous_results','V5','metrics_available_domain.csv');
if isfile(f)
    A = readtable(f); n = ["V5 (24 mohm)" "V5 (181 mohm)"]; c = ["Arsip V5; hanya sebagian rekaman" "Arsip V5; hambatan dibaca dari sesi yang sama"];
    for k = 1:2, T(end+1,:) = {n(k),"CELL3",A.N(k),A.Coverage_pct(k),1e3*A.RMSE_V(k),c(k)}; end
end
end
