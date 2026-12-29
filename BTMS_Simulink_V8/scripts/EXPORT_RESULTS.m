function E = EXPORT_RESULTS(C,H,V,S)
%EXPORT_RESULTS  Menulis semua tabel ke CSV dan satu berkas MAT.
tulis = @(T,d,n) writetable(T,fullfile(d,n));
tulis(C.register,C.dirResult,'register_parameter.csv');
tulis(H.ringkasan,C.dirResult,'ringkasan_skenario.csv'); tulis(H.rating,C.dirResult,'pemeriksaan_rating.csv');
tulis(H.prot,C.dirValid,'uji_proteksi_sintetis.csv'); tulis(H.can,C.dirValid,'uji_payload_CAN.csv'); tulis(H.rc,C.dirResult,'RC_seri.csv');
for k = 1:numel(H.scn)
    T = H.scn(k).T; T.setelah_indikasi_UVP = false(height(T),1); if ~isempty(H.scn(k).iUVP), T.setelah_indikasi_UVP(H.scn(k).iUVP:end) = true; end
    n = height(T); T = T(unique([1:5:n n]),:);                       % 5 s per baris agar berkas ringkas
    tulis(T,C.dirResult,sprintf('skenario_%s_%s.csv',H.scn(k).id,H.scn(k).set));
end
tulis(V.metrik,C.dirValid,'metrik_lengkap.csv'); tulis(V.ringkas,C.dirValid,'metrik_ringkas.csv'); tulis(V.varian,C.dirValid,'varian_kondisi_awal.csv');
tulis(V.protData,C.dirValid,'proteksi_terhadap_rekaman.csv'); tulis(V.gainArus,C.dirValid,'ketidaksesuaian_arus.csv'); tulis(V.versi,C.dirValid,'perbandingan_versi.csv');
tulis(V.mutu,C.dirProc,'mutu_data.csv'); tulis(V.ditolak,C.dirProc,'baris_ditolak.csv'); tulis(S,C.dirResult,'sensitivitas.csv');
for q = V.sesi
    T = array2table([q.t q.I q.Iraw q.q q.U q.pred],'VariableNames',[{'t_s','I_acuan_A','I_INA_mentah_A','Q_Ah'} compose('V%d_ukur_V',1:6) compose('V%d_model_V',1:6)]);
    T.dalam_domain = q.dom; T.residual_pack_V = sum(q.pred,2)-sum(q.U,2); tulis(T,C.dirValid,"perbandingan_"+q.id+".csv");
end
hasil = struct('konfigurasi',C,'skenario',H,'validasi',V,'sensitivitas',S); save(fullfile(C.dirResult,'hasil_V8.mat'),'-struct','hasil','-v7');
E = [dir(fullfile(C.dirResult,'*.csv')); dir(fullfile(C.dirValid,'*.csv')); dir(fullfile(C.dirProc,'*.csv')); dir(fullfile(C.dirResult,'hasil_V8.mat'))];
end
