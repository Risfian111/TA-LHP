function R = GENERATE_THERMAL_INPUT(skenario,opsi)
%GENERATE_THERMAL_INPUT Hitung panas per sel P = I^2 R dan q = P/V untuk satu skenario V2.
%   GENERATE_THERMAL_INPUT("S01_A") menulis thermal_inputs/<masukan>, experimental_data/<skenario>_telemetri.csv,
%   experimental_data/<skenario>_audit.json, dan figures/<skenario>_data_uji.png.
%   Jalankan dari folder V2/matlab. Fungsi bernama sama di V1 tidak dipakai.
%   Tulis=false hanya menghitung, dipakai oleh UJI_MASUKAN_TERMAL.
arguments
    skenario (1,1) string = "S01_A"
    opsi.Tulis (1,1) logical = true
end
v2 = fileparts(fileparts(mfilename("fullpath"))); cfg = jsondecode(fileread(fullfile(v2,"config","thermal_v2.json")));
s = jsondecode(fileread(fullfile(v2,"config","scenarios.json"))).skenario.(skenario);
D = IMPORT_DISCHARGE_DATA(skenario); t = D.data.Time_s; I = D.data.Current_A; g = cfg.geometri;
V = g.sel_x*g.sel_y*g.sel_z*1e-9; Rsel = cfg.listrik.R_sel_ohm;                 % m3, ohm
P = I.^2*Rsel; q = P/V;                                                        % W per sel, W/m3. Enam sel seri: arus sama.
T = array2table([t,I,repmat(P,1,6),6*P,repmat(q,1,6)],"VariableNames",["Time_s","Current_A","Q_Cell"+(1:6)+"_W","Q_Pack_W","q_Cell"+(1:6)+"_Wm3"]);
E = trapz(t,6*P); u = I > 0.5; Pout = I.*D.data.V_pack_BMS_V; Pout(~isfinite(Pout)) = 0;
R = struct("skenario",skenario,"sesi",D.sesi,"berkas",D.berkas,"mulai_utc",string(D.mulai_utc),"jumlah_sampel",D.jumlah_sampel, ...
    "durasi_s",t(end),"mulai_beban_s",D.mulai_beban_s,"semua_resistor_s",D.dua_resistor_s,"lepas_beban_s",D.lepas_beban_s, ...
    "resistor_metadata",D.resistor_metadata,"resistor_teramati",D.resistor_teramati,"R_total_median_ohm",D.R_total_median_ohm, ...
    "I_maks_A",max(I),"I_rms_A",sqrt(trapz(t,I.^2)/t(end)),"I_rms_berbeban_A",sqrt(trapz(t(u),I(u).^2)/(t(find(u,1,"last"))-t(find(u,1)))), ...
    "muatan_Ah",trapz(t,I)/3600,"R_sel_ohm",Rsel,"volume_sel_m3",V,"P_sel_maks_W",max(P),"P_pack_maks_W",6*max(P),"q_maks_Wm3",max(q), ...
    "E_panas_pack_J",E,"E_keluaran_J",trapz(t,Pout),"V_sel_min_V",D.V_sel_min_V,"beda_sel_maks_V",D.beda_sel_maks_V, ...
    "alarm_non_nol",D.alarm_non_nol,"rasio_JK_INA226",D.rasio_JK_INA226,"selisih_INA226_JK_maks_A",D.selisih_INA226_JK_maks_A, ...
    "selisih_V_INA_BMS_median_V",D.selisih_V_INA_BMS_median_V);
assert(abs(E - Rsel*6*trapz(t,I.^2)) < 1e-9*E && abs(max(q)*V - max(P)) < 1e-12,"Satuan atau volume tidak konsisten.");
R.tabel = T; if ~opsi.Tulis, return, end
writetable(T,fullfile(v2,"thermal_inputs",s.masukan));
writetable(D.data,fullfile(v2,"experimental_data",skenario+"_telemetri.csv"));
f = fopen(fullfile(v2,"experimental_data",skenario+"_audit.json"),"w","n","UTF-8"); fprintf(f,"%s",jsonencode(rmfield(R,"tabel"),PrettyPrint=true)); fclose(f);
gambar(D,P,Pout,fullfile(v2,"figures",skenario+"_data_uji.png"));
fprintf("I maks %.3f A, I rms %.4f A, P pack maks %.4f W, panas %.2f J, energi keluaran %.0f J\n",R.I_maks_A,R.I_rms_A,R.P_pack_maks_W,E,R.E_keluaran_J);
end

function gambar(D,P,Pout,file)
biru = [37 125 224]/255; jingga = [244 114 48]/255; d = D.data; x = d.Time_s/60;
f = figure("Visible","off","Units","centimeters","Position",[2 2 17 23],"Color","w","Theme","light"); bersih = onCleanup(@() close(f));
tl = tiledlayout(f,6,1,"TileSpacing","compact","Padding","compact");
ax = nexttile(tl); plot(ax,x,d.Current_A,"Color",biru,"LineWidth",1.4); hold(ax,"on"); plot(ax,x,d.I_INA226_A,"Color",jingga,"LineWidth",1.1);
judul(ax,"Arus","A"); legend(ax,["JK BMS (dipakai)","INA226 mentah"],"Location","south","Orientation","horizontal","Box","off");
ax = nexttile(tl); ok = d.V_pack_INA226_V > 5; v = d.V_pack_INA226_V; v(~ok) = NaN; b = d.V_pack_BMS_V; b(b < 5) = NaN; plot(ax,x,b,"Color",biru,"LineWidth",1.4); hold(ax,"on"); plot(ax,x,v,"Color",jingga,"LineWidth",1.1);
judul(ax,"Tegangan pack","V"); ylim(ax,[18.4 20.8]); legend(ax,["Jumlah sel JK BMS","INA226"],"Location","north","Orientation","horizontal","Box","off");
ax = nexttile(tl); c = d{:,"Cell"+(1:6)+"_V"}; c(any(c < 1,2),:) = NaN; plot(ax,x,max(c,[],2),"Color",biru,"LineWidth",1.4); hold(ax,"on"); plot(ax,x,min(c,[],2),"Color",jingga,"LineWidth",1.4);
judul(ax,"Tegangan sel","V"); ylim(ax,[3.0 3.5]); legend(ax,["Tertinggi","Terendah"],"Location","north","Orientation","horizontal","Box","off");
ax = nexttile(tl); plot(ax,x,Pout,"Color",biru,"LineWidth",1.4); judul(ax,"Daya ke beban (V × I), bukan panas sel","W");
ax = nexttile(tl); plot(ax,x,6*P,"Color",biru,"LineWidth",1.4); judul(ax,"Panas pack model (6 I²R, R = 4 m\Omega asumsi)","W");
ax = nexttile(tl); a = d.Alarm_bits; stairs(ax,x,a,"Color",biru,"LineWidth",1.4); judul(ax,"Bit alarm JK BMS","-"); ylim(ax,[-0.1 max(1,1.1*max([a;0]))]); yticks(ax,0:max(1,ceil(max([a;0])/4)):max(1,max([a;0]))); xticklabels(ax,"auto"); xlabel(ax,"Waktu (menit)");
exportgraphics(f,file,"Resolution",300);
    function judul(ax,j,s)
        title(ax,j,"FontWeight","normal","FontSize",9,"HorizontalAlignment","left","Units","normalized","Position",[0 1.03 0]); ylabel(ax,s); grid(ax,"on"); box(ax,"off");
        ax.GridColor = [.9 .9 .9]; ax.GridAlpha = 1; ax.FontSize = 8; xlim(ax,[0 x(end)]); xticklabels(ax,[]);
    end
end
