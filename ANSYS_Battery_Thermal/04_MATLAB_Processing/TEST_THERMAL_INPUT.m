function out = TEST_THERMAL_INPUT()
%TEST_THERMAL_INPUT Regresi di folder baru. Tabel masukan solver tidak ditimpa.
cfg = THERMAL_CONFIG();
out = string(tempname(fileparts(fileparts(cfg.root))));
assert(~isfolder(out) && ~isfile(out));
mkdir(out);
cfg.outDir = fullfile(out,"05_Thermal_Inputs");
cfg.figDir = fullfile(out,"14_Figures");
diary(fullfile(out,"matlab_thermal.log"));
cleanup = onCleanup(@() diary('off'));
disp(version);
fprintf('Volume termal %.9g m3 per sel\n',cfg.V_cell_m3);
summary = GENERATE_THERMAL_INPUT(cfg);
assert(height(summary)==9);
assert(isequal(summary.Sesi,["S06";"S05";"S04";"CELL2";"CELL3";"CELL4";"T01";"T02";"T03"]));
A = readtable(fullfile(cfg.outDir,'mutu_data.csv'));
assert(isequal(A.Baris_ditolak,[0;0;0;6;3;10]));
assert(isequal(A.Pra_beban_model_nol,[35;0;0;0;0;0]));
assert(max(abs(A.Muatan_JK_terukur_Ah(1:3)-[3.0717;11.8046;0.2508]))<5e-5);
assert(max(abs(A.Muatan_INA_mentah_Ah(1:3)-[1.94371727278;7.49216222458;0.16050550944]))<1e-9);
assert(max(abs(A.Muatan_INA_deadband_BTMS_Ah(1:3)-[1.9436;7.4922;0.1605]))<5e-5);
assert(isequal(A.Alarm_BMS(1:3),zeros(3,1)));
assert(abs(A.Sampel_pertama_lepas_terakhir_s(1)-1171.680)<1e-7);
assert(isnan(A.Sampel_pertama_lepas_terakhir_s(2)));
assert(abs(summary.Energi_panas_pack_J(1)-2670.48148170689)<1e-7);
assert(abs(summary.Durasi_s(1)-1242.782)<1e-8);
for k = 1:height(summary)
    if k<=6, s = cfg.sessions(k); dirName = "Eksperimen";
    else, s = cfg.theory(k-6); dirName = "Teoritis"; end
    d = readmatrix(fullfile(cfg.outDir,dirName,s.out+".csv"));
    assert(size(d,2)==15 && all(isfinite(d),"all") && d(1,1)==0 && all(diff(d(:,1))>0));
    p = d(:,2).^2 .* cfg.R_cell_ohm;
    assert(max(abs(d(:,3:8)-p),[],"all")<1e-10);
    assert(max(abs(d(:,9)-sum(p,2)))<1e-10);
    assert(max(abs(d(:,10:15).*cfg.V_cell_m3-p),[],"all")<1e-10);
    assert(abs(trapz(d(:,1),d(:,9))-summary.Energi_panas_pack_J(k))<1e-7);
    if k<=6
        t = readtable(fullfile(cfg.outDir,"Telemetri",s.id+".csv"));
        if k<=3
            assert(all(isnan(t{:, "TT0"+cfg.excludedNTC.(s.id)+"_C"}),"all"));
            assert(isequaln(t.I_JK_A(~t.Pra_beban_model_nol),-d(~t.Pra_beban_model_nol,2)));
        else
            assert(isequal(t.I_INA_A,d(:,2)));
        end
    end
    assert(isfile(fullfile(cfg.figDir,"Input_"+s.out+".png")));
    fprintf('%s lulus | %d sampel | %.3f s | %.6f J\n',s.id,height(d),d(end,1),trapz(d(:,1),d(:,9)));
end
assert(isempty(dir(fullfile(cfg.outDir,"Eksperimen","S02*.csv"))));
assert(isempty(dir(fullfile(cfg.outDir,"Eksperimen","S03*.csv"))));
disp("LULUS. Sembilan tabel panas dan grafik terisolasi. S02 dan S03 eksperimen tetap kosong.");
end
