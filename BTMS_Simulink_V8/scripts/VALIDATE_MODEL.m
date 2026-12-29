function V = VALIDATE_MODEL(C)
%VALIDATE_MODEL  Membandingkan model dengan enam rekaman.
%   Parameter baterai berasal dari sesi M4 (tidak ada di dataset ini), sehingga
%   tidak ada rekaman di sini yang dipakai untuk fitting, kecuali set S06 yang
%   hambatannya dibaca dari akhir sesi S06 (validasi sebagian).
%   Yang diberikan ke model: arus terukur dan tegangan sel pada sampel berbeban
%   pertama (untuk memperkirakan muatan awal q0). Tegangan lain hanya pembanding.
if nargin<1, C = CONFIG_V8(); end
V.metrik = table(); V.ringkas = table(); V.mutu = table(); V.ditolak = table(); V.varian = table(); V.sesi = struct([]); V.protData = table();
L = readtable(fullfile(C.dirConfig,'lut_empiris_V6.csv'));
nm = compose('V%d_V',1:6);
for k = 1:height(C.ses)
    s = C.ses(k,:); D = IMPORT_EXPERIMENT(fullfile(C.dirRaw,s.berkas));
    V.mutu = [V.mutu; [table(s.id,'VariableNames',{'sesi'}) D.mutu]];
    if ~isempty(D.ditolak), V.ditolak = [V.ditolak; [table(repmat(s.id,height(D.ditolak),1),'VariableNames',{'sesi'}) D.ditolak]]; end
    A = D.data;
    if s.I_sumber=="LT", A.I_ref_A = A.I_INA_raw_A*s.gain; else, A.I_ref_A = A.I_JK_A; end
    writetable(A,fullfile(C.dirProc,s.id+"_seragam.csv"));
    P = proteksiReplay(C,s,A); V.protData = [V.protData; P];

    ok = isfinite(A.I_ref_A) & all(isfinite(A{:,nm}),2); B = A(ok,:);
    i0 = find(B.I_ref_A>1,1); i1 = find(B.I_ref_A>1,1,'last'); B = B(i0:i1,:); B.t_s = B.t_s-B.t_s(1);
    U = B{:,nm}; t = B.t_s; q = cumtrapz(t,B.I_ref_A)/3600; qr = cumtrapz(t,B.I_INA_raw_A)/3600;
    sets = unique([s.set "M4"],'stable'); hasil = struct();
    for m = sets
        st = C.set(strcmp({C.set.nama},m)); q0 = muatanAwal(st,U(1,:),B.I_ref_A(1));
        R = jalankan(C,char(m),B,q0); hasil.(m) = struct('pred',R,'q0',q0);
    end
    teori = jalankan(C,'TEORI',B,0);
    utama = hasil.(s.set); st = C.set(strcmp({C.set.nama},s.set));
    dom = utama.q0+q <= st.qBP(end); 
    v6 = U(1,:)+interp1(L.Q_Ah,L{:,2:7},qr,'linear',NaN); 
    dom6 = isfinite(v6(:,1)); bersama = dom & dom6;
    M = [ metrik(s,"V8 set "+s.set,U,utama.pred,dom,s.peran)
          metrik(s,"V3 (teori 4 mohm)",U,teori,dom,"TEORI")
          metrik(s,"Persistence awal",U,repmat(U(1,:),numel(t),1),dom,"PEMBANDING")
          metrik(s,"Persistence satu langkah",U,U([1 1:end-1],:),dom,"PEMBANDING, memakai data ukur terus-menerus")
          metrik(s,"V8 set "+s.set+", rentang bersama V6",U,utama.pred,bersama,s.peran)
          metrik(s,"V6 (LUT Cell 3), rentang bersama V6",U,v6,bersama,peranV6(s.id)) ];
    if s.set~="M4", M = [M; metrik(s,"V8 set M4",U,hasil.M4.pred,hasil.M4.q0+q<=C.set(2).qBP(end),"VALIDASI")]; end %#ok<AGROW>
    M.cakupan_pct = 100*M.N/numel(t); V.metrik = [V.metrik; M];
    a = pilih(M,"V8 set "+s.set); p = pilih(M,"Persistence awal"); b = pilih(M,"V8 set "+s.set+", rentang bersama V6"); c = pilih(M,"V6 (LUT Cell 3), rentang bersama V6");
    V.ringkas = [V.ringkas; table(s.id,s.peran,numel(t),t(end),q(end),utama.q0,100*mean(dom),1e3*a.RMSE_V,1e3*p.RMSE_V,100*(1-a.RMSE_V/p.RMSE_V), ...
        1e3*b.RMSE_V,1e3*c.RMSE_V,100*(1-b.RMSE_V/c.RMSE_V),a.sel_terlemah_pct,c.sel_terlemah_pct,'VariableNames', ...
        {'sesi','peran','N','durasi_s','Q_ref_Ah','q0_taksiran_Ah','cakupan_pct','RMSE_pack_V8_mV','RMSE_pack_persistence_mV','perbaikan_thd_persistence_pct', ...
        'RMSE_pack_V8_rentang_V6_mV','RMSE_pack_V6_mV','perbaikan_thd_V6_pct','sel_terlemah_V8_pct','sel_terlemah_V6_pct'})];
    V.varian = [V.varian; varian(s,st,U,B.I_ref_A,q,utama.q0)];
    V.sesi = [V.sesi struct('id',s.id,'t',t,'I',B.I_ref_A,'Iraw',B.I_INA_raw_A,'q',q,'U',U,'pred',utama.pred,'teori',teori,'v6',v6,'dom',dom,'beban',s.beban)];
    fprintf('  %-6s N=%d  RMSE pack V8 %.0f mV, persistence %.0f mV, V6 %.0f mV\n',s.id,numel(t),1e3*a.RMSE_V,1e3*p.RMSE_V,1e3*c.RMSE_V);
end
V.gainArus = gainArus(V.sesi,C);
end

function q0 = muatanAwal(st,v0,i0)
% Muatan awal tidak tercatat. Ditaksir dari satu sampel dengan kuadrat terkecil.
qq = (0:0.01:st.qBP(end))'; E = interp1(st.qBP,st.OCV',qq); [~,ix] = min(sum((E-i0*st.R_cell-v0).^2,2)); q0 = qq(ix);
end

function P = jalankan(C,nama,B,q0)
u = struct('LoadMode',2,'I_profile',[B.t_s B.I_ref_A],'q0',q0*ones(1,6),'Ts_log',C.sim.Ts, ...
    'V_meas',[B.t_s B{:,compose('V%d_V',1:6)}],'Data_ada',1,'CAN_ok',[0 1;1 1]);
T = SIM_V8(C,nama,u,'StopTime',ceil(B.t_s(end)*10)/10).T; P = nan(height(B),6);
P(:,:) = interp1(T.t_s,T{:,compose('V%d_V',1:6)},B.t_s,'linear',NaN);
end

function M = metrik(s,nama,U,P,dom,peran)
ok = dom & all(isfinite(P),2); U = U(ok,:); P = P(ok,:); n = nnz(ok);
[mu,iu] = min(U,[],2); [mp,ip] = min(P,[],2); w = 100*mean(U(sub2ind(size(U),(1:n)',ip))-mu<1e-9);
Y = [U sum(U,2) mu max(U,[],2)-mu]; X = [P sum(P,2) mp max(P,[],2)-mp]; nm = ["sel "+(1:6) "pack" "sel minimum" "imbalance"]';
E = X-Y; M = table(); 
for k = 1:9
    y = Y(:,k); e = E(:,k); sst = sum((y-mean(y)).^2); r2 = NaN; if sst>0, r2 = 1-sum(e.^2)/sst; end
    mp_ = NaN; if k<9 && all(abs(y)>1), mp_ = 100*mean(abs(e./y)); end     % penyebut imbalance dapat mendekati nol
    M = [M; table(s.id,string(nama),string(peran),nm(k),n,sqrt(mean(e.^2)),mean(abs(e)),mp_,mean(e),max(abs(e)),r2,w,'VariableNames', ...
        {'sesi','model','peran','besaran','N','RMSE_V','MAE_V','MAPE_pct','MBE_V','MaksGalat_V','R2','sel_terlemah_pct'})]; %#ok<AGROW>
end
M.sel_tepat_indeks_pct = repmat(100*mean(iu==ip),9,1);
end
function r = pilih(M,m), r = M(M.model==m & M.besaran=="pack",:); end
function p = peranV6(id), p = "VALIDASI"; if id=="CELL3", p = "FITTING (LUT V6 dibuat dari sesi ini)"; end, end

function T = varian(s,st,U,I,q,q0)
% Empat cara menetapkan kondisi awal. Dilaporkan semua agar pilihan tidak tersembunyi.
c = {"q0 ditaksir (dipakai)",q0,0;"q0 = 0",0,0;"q0 ditaksir + offset awal tiap sel",q0,1;"q0 = 0 + offset awal tiap sel",0,1}; T = table();
for k = 1:4
    ok = c{k,2}+q<=st.qBP(end); P = interp1(st.qBP,st.OCV',c{k,2}+q(ok))-I(ok)*st.R_cell; Y = U(ok,:);
    if c{k,3}, P = P+(Y(1,:)-P(1,:)); end
    e = sum(P-Y,2); T = [T; table(s.id,c{k,1},c{k,2},nnz(ok),1e3*sqrt(mean(e.^2)),1e3*sqrt(mean((P-Y).^2,'all')),'VariableNames',{'sesi','kondisi_awal','q0_Ah','N','RMSE_pack_mV','RMSE_sel_mV'})]; %#ok<AGROW>
end
end

function P = proteksiReplay(C,s,A)
% Tegangan sel TERUKUR dimasukkan ke logika proteksi. Hanya memeriksa indikasi, bukan MOSFET.
v = A{:,compose('V%d_V',1:6)}; ok = all(isfinite(v),2); v(~ok,:) = 0; i = A.I_ref_A; i(~isfinite(i)) = 0; t = A.t_s-A.t_s(1);
T = SIM_V8(C,'M4',struct('ProtSource',2,'Prot_ext',[t v i double(ok)],'Ts_log',C.sim.Ts,'LoadMode',2,'I_profile',[0 0;1 0]),'StopTime',ceil(t(end))).T;
f = @(x) awal(T.t_s,T.(x)); g = @(b) awal(t,isfinite(A.alarm) & bitand(uint32(max(A.alarm,0)),uint32(b))>0);
P = table(s.id,min([v(ok,:);inf(1,6)],[],'all'),f('UVP'),g(2^11),f('OVP'),g(2^4),f('OCP'),g(2^13),f('IMB'),f('SENSOR'),awal(t,~ok),'VariableNames', ...
   {'sesi','Vmin_ukur_V','UVP_model_s','UVP_alarm_JK_s','OVP_model_s','OVP_alarm_JK_s','OCP_model_s','OCP_alarm_JK_s','imbalance_model_s','sensor_invalid_model_s','JK_tanpa_data_s'});
P.selisih_UVP_s = P.UVP_model_s-P.UVP_alarm_JK_s;
end
function t0 = awal(t,x), t0 = t(find(x>0,1)); if isempty(t0), t0 = NaN; end, end

function G = gainArus(S,C)
% Ketidaksesuaian pembacaan arus antara INA226 mentah dan arus acuan
G = table();
for k = 1:numel(S)
    a = S(k).I>4 & S(k).Iraw>1; r = S(k).I(a)./S(k).Iraw(a); e = (S(k).Iraw(a)-C.ina.I_zero)*C.ina.K_fw;
    G = [G; table(S(k).id,nnz(a),median(S(k).I(a)),median(S(k).Iraw(a)),median(r),prctile(r,5),prctile(r,95),100*(median(e)/median(S(k).I(a))-1), ...
        trapz(S(k).t,S(k).Iraw)/3600,trapz(S(k).t,S(k).I)/3600,'VariableNames',{'sesi','N','I_acuan_median_A','I_INA_mentah_median_A','rasio','rasio_p5','rasio_p95','galat_faktor_firmware_pct','Q_INA_mentah_Ah','Q_acuan_Ah'})]; %#ok<AGROW>
end
G.sumber_acuan = C.ses.I_sumber;
end
