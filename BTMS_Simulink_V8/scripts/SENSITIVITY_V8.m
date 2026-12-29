function S = SENSITIVITY_V8(C)
%SENSITIVITY_V8  Sensitivitas satu-per-satu pada S01 (2 resistor), set M4.
%   SELURUH HASIL ADALAH SIMULASI. Rentang dan dasarnya tercatat di setiap baris.
if nargin<1, C = CONFIG_V8(); end
R4 = C.set(2).R_cell; R6 = C.set(3).R_cell; rasio = 8.284/9.075; rb = mean(R4); [~,lemah] = min(C.set(2).OCV(:,end));
k = { % parameter, variasi, struct, dasar
 'Dasar','S01, set M4',struct(),'-'
 'Resistansi internal sel','Nilai sesi S06',struct('R_cell',R6),'Terukur 25 Des 2026: 43,7 mohm'
 'Resistansi internal sel','x1,07',struct('R_cell',1.07*R4),'Terukur terbesar 157,3 mohm (S04)'
 'Resistansi beban','3,135 ohm (-5%)',struct('R_wire',3.135),'Toleransi 5% (asumsi, label belum dibaca)'
 'Resistansi beban','3,73 ohm (+13%)',struct('R_wire',3.73),'Efektif terukur S06'
 'Kapasitas','x0,913',struct('Q_nom',22*rasio*ones(1,6)),'Muatan sampai UVP: M3 8,284 Ah terhadap M4 9,075 Ah'
 'Kapasitas','x1,087',struct('Q_nom',22*(2-rasio)*ones(1,6)),'Simetris terhadap selisih M3-M4'
 'Ketidakseimbangan','Hambatan seragam',struct('R_cell',rb*ones(1,6)),'Jumlah hambatan tetap, selisih antarsel dihapus'
 'Ketidakseimbangan','Selisih hambatan x1,25',struct('R_cell',rb+1.25*(R4-rb)),'Variasi antarsesi kanal sel (asumsi 25%)'
 'Ketidakseimbangan',sprintf('Kapasitas sel %d x0,913',lemah),struct('Q_nom',22*(1-(1-rasio)*((1:6)==lemah))),'Selisih M3-M4 hanya pada sel terlemah'
 'Error arus','Rasio jalur ukur 1,255',struct('K_load',1.255),'Rasio terukur Cell 3 (M3)'
 'Error arus','Rasio jalur ukur 1,277',struct('K_load',1.277),'Rasio terukur Cell 2 (M2)'
 'Error arus','Rasio jalur ukur 1,582',struct('K_load',1.582),'Rasio terukur S06'
 'Error tegangan','JK membaca +5 mV',struct('UVP_par',C.prot.UVP-[.005 .005 0 0]),'Asumsi; dihitung setara dengan pergeseran ambang'
 'Error tegangan','JK membaca -5 mV',struct('UVP_par',C.prot.UVP+[.005 .005 0 0]),'Asumsi; dihitung setara dengan pergeseran ambang'
 'Sampling time','0,5 s',struct('Ts_ina',0.5),'Dua kali lebih cepat dari firmware'
 'Sampling time','2,1 s',struct('Ts_ina',2.1),'Periode rekaman Oktober-November'
 'Sampling time','5 s',struct('Ts_ina',5),'Batas umur data JK pada CAN_PROTOCOL'};
for j = 1:6, k(end+1,:) = {'Tegangan awal sel',sprintf('Sel %d -16 mV',j),struct('dV_awal',-0.016*((1:6)==j)),'Rentang tegangan diam S04: 3,327-3,343 V'}; end %#ok<AGROW>
r = cell(size(k,1),13);
for n = 1:size(k,1)
    u = k{n,3}; u.n_res = 2; u.Ts_log = 0.5; T = SIM_V8(C,'M4',u).T; i0 = find(T.I_A>0,1);
    iu = find(T.UVP>0,1); tU = NaN; if ~isempty(iu), tU = T.t_s(iu)-C.sim.t_on; T = T(1:iu,:); end   % besaran dihitung sampai indikasi UVP
    qEst = trapz(T.t_s,T.I_INA_est_A)/3600;
    r(n,:) = {string(k{n,1}),string(k{n,2}),T.I_A(i0),mean(T.I_A(i0:end)),T.Vpack_V(i0),T.Vmin_V(end),1e3*T.DeltaV_V(end),T.Sel_terlemah(end),tU,T.Q_Ah(end),T.E_pack_Wh(end),100*(qEst/T.Q_Ah(end)-1),string(k{n,4})};
end
S = cell2table(r,'VariableNames',{'parameter','variasi','I_awal_A','I_rata_A','Vpack_awal_V','Vmin_akhir_V','DeltaV_akhir_mV','sel_terlemah','t_UVP_s','Q_UVP_Ah','E_UVP_Wh','galat_Ah_INA_pct','dasar'});
S.perubahan_t_UVP_pct = 100*(S.t_UVP_s/S.t_UVP_s(1)-1); S.perubahan_I_pct = 100*(S.I_rata_A/S.I_rata_A(1)-1); S.perubahan_Q_pct = 100*(S.Q_UVP_Ah/S.Q_UVP_Ah(1)-1);
S.jenis = repmat("SIMULASI",height(S),1);
end
