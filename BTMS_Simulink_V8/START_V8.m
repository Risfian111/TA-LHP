function L = START_V8(opsi)
%START_V8  Pintu utama BTMS Simulink V8.
%   START_V8                     menjalankan semua tahap (sekitar 5 menit)
%   START_V8(Bangun=true)        membangun ulang SLX sebelum simulasi
%   START_V8(Sensitivitas=false) melewati analisis sensitivitas dan semua grafik
%   Status akhir ada di results/STATUS_PENGUJIAN.csv dan .md.
arguments
    opsi.Bangun (1,1) logical = false
    opsi.Sensitivitas (1,1) logical = true
end
root = fileparts(mfilename('fullpath')); lama = path; pulih = onCleanup(@() path(lama));
addpath(root,fullfile(root,'config'),fullfile(root,'scripts'),fullfile(root,'tests'));
t0 = tic; U = cell(0,4); S = table(); tahap = "persiapan";
try
    fprintf('\n=== BTMS SIMULINK V8 ===\n[1/8] Memeriksa perangkat lunak dan dataset\n');
    v = ver; punya = string({v.Name});
    if ~any(punya=="Simulink"), error('START_V8:simulink','Simulink tidak terpasang. V8 memerlukan MATLAB dan Simulink R2025b.'); end
    if isMATLABReleaseOlderThan('R2025b'), warning('START_V8:rilis','V8 diuji pada R2025b, sedangkan MATLAB ini %s.',version('-release')); end
    cat_('Lingkungan','MATLAB dan Simulink tersedia',true,"MATLAB "+version('-release'));
    C = CONFIG_V8(); hilang = C.ses.berkas(~isfile(fullfile(C.dirRaw,C.ses.berkas)));
    if ~isempty(hilang), error('START_V8:dataset','Dataset tidak ditemukan di datasets/raw: %s',strjoin(hilang,', ')); end
    for d = {C.dirModel,C.dirProc,C.dirValid,C.dirResult,C.dirFig}, if ~isfolder(d{1}), mkdir(d{1}); end, end
    cat_('Dataset','Semua berkas rekaman ada',true,height(C.ses)+" sesi");

    tahap = "pembangunan model"; fprintf('[2/8] Model\n'); slx = fullfile(C.dirModel,{[C.model '.slx'],[C.modelRC '.slx']});
    sumber = [dir(fullfile(C.dirConfig,'*.*')); dir(fullfile(root,'scripts','BUILD_MODEL.m')); dir(fullfile(root,'scripts','PARAM_MODEL.m'))];
    perlu = opsi.Bangun || ~all(isfile(slx));
    if ~perlu, a = dir(slx{1}); if any([sumber(~[sumber.isdir]).datenum] > a.datenum), fprintf('  Catatan: konfigurasi lebih baru daripada SLX. Simulasi tetap memakai CONFIG_V8; gunakan Bangun=true untuk memperbarui nilai bawaan SLX.\n'); end, end
    if perlu, BUILD_MODEL(C); end
    P = CHECK_MODEL(C); for k = 1:height(P), cat_('Model',P.pemeriksaan(k),P.lulus(k),P.rincian(k)); end

    tahap = "skenario"; fprintf('[3/8] Skenario, proteksi, dan payload CAN\n'); H = RUN_ALL_SCENARIOS(C);
    K = CHECK_CONSISTENCY(C,H); for k = 1:height(K), cat_('Konsistensi',K.pemeriksaan(k),K.lulus(k),K.rincian(k)); end
    cat_('Proteksi','Uji logika sintetis',all(H.prot.hasil=="PASS"),sprintf('%d dari %d',nnz(H.prot.hasil=="PASS"),height(H.prot)));
    cat_('Instrumentasi','Payload CAN 0x103 dan cadangan 0x104',all(H.can.sesuai_harapan),sprintf('galat terbesar %.1f mA',max(abs(H.can.galat_mA))));

    tahap = "validasi"; fprintf('[4/8] Impor data dan validasi\n'); V = VALIDATE_MODEL(C); V.versi = COMPARE_VERSIONS(C,V);
    cat_('Validasi','Metrik dihitung ulang dengan rumus terpisah',cekMetrik(V),'RMSE, MAE, MBE pack');
    r = V.ringkas; cat_('Validasi','RMSE pack lebih kecil daripada persistence awal',all(r.RMSE_pack_V8_mV<r.RMSE_pack_persistence_mV),sprintf('%d dari %d sesi',nnz(r.RMSE_pack_V8_mV<r.RMSE_pack_persistence_mV),height(r)));
    vv = r(r.sesi~="CELL3",:); b = vv.RMSE_pack_V8_rentang_V6_mV<vv.RMSE_pack_V6_mV;
    cat_('Validasi','RMSE pack lebih kecil daripada V6 (tanpa Cell 3)',all(b),sprintf('%d dari %d sesi; V6 lebih baik pada: %s',nnz(b),numel(b),strjoin(vv.sesi(~b),', ')),true);
    p = V.protData(V.protData.sesi=="CELL3",:); cat_('Validasi','Waktu indikasi UVP Cell 3 terhadap alarm JK',abs(p.selisih_UVP_s)<=2.2,sprintf('selisih %.2f s; ambang berasal dari sesi yang sama, bukan validasi independen',p.selisih_UVP_s));

    tahap = "sensitivitas"; fprintf('[5/8] Sensitivitas\n');
    if opsi.Sensitivitas, S = SENSITIVITY_V8(C); n = nnz(isfinite(S.t_UVP_s(2:end))); cat_('Sensitivitas','Kasus dasar mencapai UVP dan semua variasi memberi hasil',isfinite(S.t_UVP_s(1)) && all(isfinite(S.Q_UVP_Ah)),sprintf('%d variasi, %d mencapai indikasi UVP',height(S)-1,n)); end
    tahap = "grafik"; fprintf('[6/8] Grafik\n');
    if opsi.Sensitivitas, F = MAKE_FIGURES(C,H,V,S); i = cekPng(F); cat_('Grafik','PNG 300 DPI',numel(F)>=15 && all(i>=299),sprintf('%d berkas, resolusi terendah %.0f DPI',numel(F),min(i)));
    else, fprintf('  Dilewati karena sensitivitas tidak dijalankan.\n'); end
    tahap = "ekspor"; fprintf('[7/8] Ekspor CSV dan MAT\n'); E = EXPORT_RESULTS(C,H,V,S); cat_('Ekspor','CSV dan MAT tidak kosong',all([E.bytes]>0),numel(E)+" berkas");
catch e
    cat_('Tahap gagal',tahap,false,e.message); L = simpanStatus(); fprintf(2,'\nBerhenti pada tahap %s: %s\nLokasi: %s baris %d\n',tahap,e.message,e.stack(1).name,e.stack(1).line); rethrow(e);
end
fprintf('[8/8] Laporan status\n'); L = simpanStatus(); disp(L); fprintf('Selesai dalam %.0f s. Hasil: %s\n',toc(t0),C.dirResult);

    function cat_(kel,nama,ok,ket,info)
        s = "PASS"; if ~ok, s = "FAIL"; if nargin>4 && info, s = "TIDAK TERCAPAI"; end, end
        U(end+1,:) = {string(kel),string(nama),s,string(ket)};
    end
    function T = simpanStatus()
        T = cell2table(U,'VariableNames',{'kelompok','pengujian','status','rincian'}); d = fullfile(root,'results'); writetable(T,fullfile(d,'STATUS_PENGUJIAN.csv'));
        x = ["# Status pengujian V8";"";"Dibuat otomatis oleh START_V8 pada "+string(datetime('now','Format','dd MMMM yyyy HH:mm','Locale','id_ID'))+", MATLAB "+version('-release')+".";"";"| Kelompok | Pengujian | Status | Rincian |";"|---|---|---|---|"; ...
            "| "+T.kelompok+" | "+T.pengujian+" | "+T.status+" | "+T.rincian+" |";"";"PASS berarti pemeriksaan itu benar-benar dijalankan dan memenuhi batasnya. PASS tidak berarti model sudah tervalidasi terhadap baterai atau JK BMS."];
        writelines(x,fullfile(d,'STATUS_PENGUJIAN.md'));
    end
end
function ok = cekMetrik(V)
ok = true;
for q = V.sesi
    e = sum(q.pred(q.dom,:),2)-sum(q.U(q.dom,:),2); m = V.metrik(V.metrik.sesi==q.id & startsWith(V.metrik.model,"V8 set") & ~contains(V.metrik.model,"rentang") & V.metrik.besaran=="pack",:); m = m(1,:);
    ok = ok && all(abs([norm(e)/sqrt(numel(e)) sum(abs(e))/numel(e) sum(e)/numel(e)]-[m.RMSE_V m.MAE_V m.MBE_V])<1e-9);
end
end
function d = cekPng(F)
d = zeros(numel(F),1); for k = 1:numel(F), i = imfinfo(F(k)); if ~isempty(i.XResolution), d(k) = i.XResolution*0.0254; end, end
end
