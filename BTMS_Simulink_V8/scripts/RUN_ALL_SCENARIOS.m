function H = RUN_ALL_SCENARIOS(C)
%RUN_ALL_SCENARIOS  RC seri, tiga beban wirewound x tiga set parameter, dan uji logika proteksi.
%   Hasil adalah simulasi, bukan rekomendasi untuk menguji beban fisik.
if nargin<1, C = CONFIG_V8(); end
H.rc = simRC(C);
H.scn = struct([]); r = cell(0,17);
for s = 1:numel(C.set)
    for k = 1:numel(C.scn)
        R = SIM_V8(C,C.set(s).nama,struct('n_res',C.scn(k).n)); T = R.T;
        i0 = find(T.I_A>0,1); iu = find(T.UVP>0,1); akhir = height(T); tU = NaN; if ~isempty(iu), tU = T.t_s(iu)-C.sim.t_on; akhir = iu; end
        R.id = C.scn(k).id; R.n = C.scn(k).n; R.iUVP = iu; H.scn = [H.scn R]; %#ok<AGROW>
        r(end+1,:) = {string(R.id),string(R.set),R.n,C.load.R_wire/R.n,T.I_A(i0),mean(T.I_A(i0:akhir)),T.I_A(i0)/C.bat.Q_nom, ...
            T.Vpack_V(i0),T.Vmin_V(i0),max(T.P_beban_W),max(T.P_resistor_W),tU,T.t_s(end)-C.sim.t_on, ...
            T.Q_Ah(akhir),T.E_pack_Wh(akhir),100*T.SOC_min(akhir),R.alasan}; %#ok<AGROW>
        fprintf('  %s %-5s %d resistor: I awal %.2f A, UVP %.0f s, %.2f Ah\n',R.id,R.set,R.n,T.I_A(i0),tU,T.Q_Ah(akhir));
    end
end
H.ringkasan = cell2table(r,'VariableNames',{'skenario','set_parameter','n_resistor','R_beban_ohm','I_awal_A','I_rata_A','C_rate_awal', ...
    'Vpack_awal_V','Vmin_awal_V','P_beban_maks_W','P_resistor_maks_W','t_indikasi_UVP_s','t_ujung_domain_s','Q_Ah','E_pack_Wh','SOC_akhir_pct','sebab_berhenti'});
H.rating = rating(C,H.ringkasan);
[H.prot,H.protSinyal] = ujiProteksi(C);
H.can = ujiCAN(C);
end

function T = simRC(C)
load_system(fullfile(C.dirModel,[C.modelRC '.slx'])); o = sim(C.modelRC); t = o.get('VC_V').Time(:); T = table(t,'VariableNames',{'t_s'});
for n = {'Vs_V','VR_V','VC_V','I_RC_A','VC_analitis_V','Galat_V'}, T.(n{1}) = o.get(n{1}).Data(:); end
close_system(C.modelRC,0);
end

function Q = rating(C,S)
% Perbandingan dengan batas komponen. Status memakai arus awal, yaitu yang terbesar.
r = cell(0,7);
for k = 1:height(S)
    I = S.I_awal_A(k); Iraw = I/C.ina.K_load; a = {S.skenario(k),S.set_parameter(k)};
    r(end+1,:) = [a {"Daya per resistor",S.P_resistor_maks_W(k),C.load.P_rate,"W","Rating 100 W belum dipastikan dari label"}]; %#ok<*AGROW>
    r(end+1,:) = [a {"Arus pada CAN 0x103, mode kompensasi",I,C.can.I_max,"A","int16 mA; di atas batas, penerima harus memakai 0x104"}];
    r(end+1,:) = [a {"Arus pada CAN 0x103, mode mentah",Iraw,C.can.I_max,"A","Arus mentah INA226 bila R100 masih terpasang"}];
    r(end+1,:) = [a {"Tegangan shunt",1e3*I*C.ina.R_shunt,1e3*C.ina.FS_shunt,"mV","Batas ukur INA226"}];
    r(end+1,:) = [a {"Arus shunt",I,100,"A","Label shunt 100 A"}];
    r(end+1,:) = [a {"Batas pemantauan dashboard",I,C.prot.dashboardOC,"A","Batas sementara BTMS, bukan setelan JK BMS"}];
    r(end+1,:) = [a {"OCP pada model",I,C.prot.OCP(1),"A","Nilai peragaan; setelan JK BMS belum diketahui"}];
end
Q = cell2table(r,'VariableNames',{'skenario','set_parameter','besaran','nilai','batas','satuan','catatan'});
Q.status = repmat("DI BAWAH BATAS",height(Q),1); Q.status(Q.nilai>Q.batas) = "MELEBIHI BATAS";
end

function [P,S] = ujiProteksi(C)
% Uji SINTETIS: masukan buatan untuk memeriksa logika. Bukan data eksperimen.
u = C.prot.UVP; o = C.prot.OVP; oc = C.prot.OCP; im = C.prot.IMB; n = ones(1,6); d = @(x,j) 3.3*n+(x-3.3)*((1:6)==j);
kas = { % nama, kanal, [t V1..6 I valid], CAN_ok, t aktif, t lepas (NaN = tidak boleh terjadi)
 'UVP aktif lalu lepas','UVP',[0 3.3*n 9 1;10 d(u(1)-0.05,4) 9 1;30 d(u(2)+0.05,4) 0 1],[0 1;1 1],10+u(3),30+u(4)
 'Tegangan rendah lebih singkat dari tunda UVP','UVP',[0 3.3*n 9 1;10 d(u(1)-0.05,4) 9 1;10+u(3)-1 3.3*n 9 1],[0 1;1 1],NaN,NaN
 'UVP bertahan di antara ambang aktif dan lepas','UVP',[0 3.3*n 9 1;10 d(u(1)-0.05,4) 9 1;30 d(mean(u(1:2)),4) 0 1],[0 1;1 1],10+u(3),NaN
 'OVP aktif lalu lepas','OVP',[0 3.4*n 0 1;10 d(o(1)+0.02,1) 0 1;25 d(o(2)-0.02,1) 0 1],[0 1;1 1],10+o(3),25+o(4)
 'OCP aktif lalu lepas','OCP',[0 3.3*n 9 1;10 3.2*n oc(1)+2 1;20 3.3*n 0 1],[0 1;1 1],10+oc(3),20+oc(4)
 'Arus lebih lebih singkat dari tunda OCP','OCP',[0 3.3*n 9 1;10 3.2*n oc(1)+2 1;10+oc(3)-1 3.3*n 9 1],[0 1;1 1],NaN,NaN
 'Imbalance aktif lalu lepas','IMB',[0 3.3*n 9 1;10 d(3.3-im(1)-0.01,2) 9 1;30 d(3.3-im(2)+0.01,2) 9 1],[0 1;1 1],10+im(3),30+im(4)
 'Sensor tidak valid','SENSOR',[0 3.3*n 9 1;10 0*n 0 0;20 3.3*n 9 1],[0 1;1 1],10,20
 'Tegangan rusak ditandai valid','SENSOR',[0 3.3*n 9 1;10 d(0.23,3) 9 1;20 3.3*n 9 1],[0 1;1 1],10,20
 'Communication timeout','COMM',[0 3.3*n 9 1;1 3.3*n 9 1],[0 1;10 0;25 1],10+C.can.timeout,25};
r = cell(0,8); S = struct([]);
for k = 1:size(kas,1)
    R = SIM_V8(C,'M4',struct('ProtSource',2,'Prot_ext',kas{k,3},'CAN_ok',kas{k,4},'Ts_log',C.sim.Ts,'n_res',2),'StopTime',100);
    x = R.T.(kas{k,2}); t = R.T.t_s; a = t(find(x>0,1)); if isempty(a), a = NaN; end
    l = t(find(x==0 & t>a,1)); if isempty(l), l = NaN; end
    tol = C.sim.Ts*2; if strcmp(kas{k,2},'COMM'), tol = C.can.Tcyc+C.sim.Ts; end
    ok = cocok(a,kas{k,5},tol) && cocok(l,kas{k,6},tol);
    r(end+1,:) = {string(kas{k,1}),string(kas{k,2}),kas{k,5},a,kas{k,6},l,tol,lulus(ok)};
    S = [S struct('nama',kas{k,1},'kanal',kas{k,2},'t',t,'status',x,'masukan',kas{k,3})];
end
P = cell2table(r,'VariableNames',{'kasus_sintetis','kanal','t_aktif_harapan_s','t_aktif_s','t_lepas_harapan_s','t_lepas_s','toleransi_s','hasil'});
end

function T = ujiCAN(C)
% Pengiriman arus lewat payload 0x103 pada beban terbesar
r = cell(0,8);
for set_ = {'TEORI','M4','S06'}
    for mode = 1:2
        x = SIM_V8(C,set_{1},struct('n_res',6,'TxMode',mode),'StopTime',20).T(end,:);
        nm = ["mentah" "kompensasi"];
        r(end+1,:) = {string(set_{1}),nm(mode),x.I_A,x.I_INA_raw_A,x.CAN103_sah,x.I_INA_est_A,1000*(x.I_INA_est_A-x.I_A),(x.CAN103_sah==1)==(ternary(mode==1,x.I_INA_raw_A,x.I_A)<=C.can.I_max)};
    end
end
T = cell2table(r,'VariableNames',{'set_parameter','mode_0x103','I_model_A','I_INA_mentah_A','sah_0x103','I_diterima_ESP32_A','galat_mA','sesuai_harapan'});
end
function y = ternary(c,a,b), if c, y = a; else, y = b; end, end
function ok = cocok(a,b,tol), ok = (isnan(a) && isnan(b)) || abs(a-b)<=tol; end
function s = lulus(ok), if ok, s = "PASS"; else, s = "FAIL"; end, end
