function F = MAKE_FIGURES(C,H,V,S)
%MAKE_FIGURES  Lima belas grafik Bab 4 (PNG 300 DPI) ke folder figures.
f = dir(fullfile(C.dirFig,'*.png')); for k = 1:numel(f), delete(fullfile(f(k).folder,f(k).name)); end
F = strings(0,1); pw = [0 114 178;213 94 0;0 158 115;204 121 167;230 159 0;86 180 233]/255;   % palet Okabe-Ito
gy = {'-','--','-.'}; set3 = {'TEORI','M4','S06'}; lab = {'Set teori','Set M4','Set S06'};
id = @(s,n) H.scn(strcmp({H.scn.set},s) & [H.scn.n]==n);
beb = {'S01, 2 resistor','S02, 4 resistor','S03, 6 resistor'}; sim_ = 'Simulasi';

% 1, 2, 8, 9, 10: tiga panel set parameter, tiga beban
daftar = {1,'arus_terhadap_waktu','I_A','Arus discharge (A)',1; 2,'tegangan_pack_terhadap_waktu','Vpack_V','Tegangan pack (V)',1; ...
          8,'SOC_estimasi','SOC_min','SOC estimasi (%)',100; 9,'daya_discharge','P_beban_W','Daya beban (W)',1; 10,'energi_discharge','E_pack_Wh','Energi pack (Wh)',1};
for d = 1:size(daftar,1)
    [g,t] = kanvas(18,8,1,3); ax = gobjects(1,3);
    for s = 1:3
        ax(s) = nexttile(t); hold on
        for k = 1:3
            R = id(set3{s},2*k); T = R.T; y = T.(daftar{d,3})*daftar{d,5}; plot(T.t_s/60,y,gy{k},'Color',pw(k,:),'LineWidth',1.5);
        end
        for k = 1:3, R = id(set3{s},2*k); if ~isempty(R.iUVP), plot(R.T.t_s(R.iUVP)/60,R.T.(daftar{d,3})(R.iUVP)*daftar{d,5},'v','Color','k','MarkerFaceColor',pw(k,:),'MarkerSize',6); end, end
        title(lab{s}); if s==1, ylabel(daftar{d,4}); end; rapi(ax(s));
    end
    linkaxes(ax,'y'); if daftar{d,1}==8, ylim(ax(1),[0 100]); end; xlabel(t,'Waktu (menit)','FontSize',9);
    h = plot(ax(1),nan,nan,'v','Color','k','MarkerFaceColor','w'); c = flipud(findobj(ax(1),'Type','line','-not','Marker','v'));
    l = legend([c(1:3);h],[beb {'Indikasi UVP model'}],'Orientation','horizontal','FontSize',8); l.Layout.Tile = 'south'; simpan(g,daftar{d,1},daftar{d,2});
end
% 3, 4: enam sel, S01, set M4
for d = 1:2
    [g,t] = kanvas(16,9,1,1); ax = nexttile(t); R = id('M4',2); T = R.T(R.T.I_A>0,:); hold on
    x = T.t_s/60; xl = 'Waktu (menit)'; nm = 'tegangan_enam_sel_terhadap_waktu'; if d==2, x = T.Q_Ah; xl = 'Kapasitas terdischarge (Ah)'; nm = 'tegangan_terhadap_kapasitas'; end
    for j = 1:6, plot(x,T.(sprintf('V%d_V',j)),'Color',pw(j,:),'LineWidth',1.4,'LineStyle',gy{1+(j>3)}); end
    yline(C.prot.UVP(1),':k','Ambang UVP model','FontSize',8,'LabelHorizontalAlignment','left'); xlabel(xl); ylabel('Tegangan sel (V)'); legend(compose('Sel %d',1:6),'Location','eastoutside'); title('S01 (2 resistor), set M4 - simulasi'); rapi(ax); simpan(g,2+d,nm);
end
% 5, 6: data ukur dan model, Cell 3
q = V.sesi([V.sesi.id]=="CELL3"); d = q.dom;
[g,t] = kanvas(16,9,1,1); ax = nexttile(t); hold on; m = q.t(d)/60;
plot(m,max(q.U(d,:),[],2),'-','Color',pw(1,:),'LineWidth',1.5); plot(m,max(q.pred(d,:),[],2),'--','Color',pw(1,:),'LineWidth',1.5);
plot(m,min(q.U(d,:),[],2),'-','Color',pw(2,:),'LineWidth',1.5); plot(m,min(q.pred(d,:),[],2),'--','Color',pw(2,:),'LineWidth',1.5);
xlabel('Waktu (menit)'); ylabel('Tegangan sel (V)'); legend('Maksimum, ukur','Maksimum, model','Minimum, ukur','Minimum, model','Location','eastoutside'); title('Sesi Cell 3, 8,80 A'); rapi(ax); simpan(g,5,'tegangan_sel_minimum_maksimum');
[g,t] = kanvas(18,8,1,2); for k = ["CELL3" "S05"]
    q = V.sesi([V.sesi.id]==k); d = q.dom; ax = nexttile(t); hold on
    plot(q.t(d)/60,1e3*(max(q.U(d,:),[],2)-min(q.U(d,:),[],2)),'-','Color',pw(1,:),'LineWidth',1.4); plot(q.t(d)/60,1e3*(max(q.pred(d,:),[],2)-min(q.pred(d,:),[],2)),'--','Color',pw(2,:),'LineWidth',1.4);
    xlabel('Waktu (menit)'); ylabel('Imbalance (mV)'); title("Sesi "+k); rapi(ax); end
l = legend('Ukur','Model V8','Orientation','horizontal'); l.Layout.Tile = 'south'; simpan(g,6,'cell_voltage_imbalance');
% 7: perbandingan tiga beban
[g,t] = kanvas(18,8,1,3); A = H.ringkasan; b = {'I_awal_A','Arus awal (A)';'P_resistor_maks_W','Daya maks. per resistor (W)';'Q_Ah','Muatan sampai UVP atau ujung domain (Ah)'};
for k = 1:3
    ax = nexttile(t); z = reshape(A.(b{k,1}),3,3); bar(categorical(["S01" "S02" "S03"]),z); colororder(ax,pw(1:3,:)); ylabel(b{k,2}); rapi(ax);
    if k==2, yline(C.load.P_rate,'--k','100 W','FontSize',8); end
    if k==1, yline(C.can.I_max,'--k','Batas CAN 0x103','FontSize',8); end
end
l = legend(ax,lab,'Orientation','horizontal'); l.Layout.Tile = 'south'; title(t,'Perbandingan tiga variasi beban (simulasi)','FontSize',10,'FontWeight','bold'); simpan(g,7,'perbandingan_tiga_beban');
% 11, 12: simulasi dan eksperimen
for d = 1:2
    [g,t] = kanvas(18,14,3,2); nm = 'perbandingan_simulasi_eksperimen'; if d==2, nm = 'residual_error'; end
    for k = 1:numel(V.sesi)
        q = V.sesi(k); ok = q.dom; ax = nexttile(t); hold on; x = q.t/60;
        if d==1
            plot(x,sum(q.U,2),'k-','LineWidth',1.3); y = sum(q.pred,2); y(~ok) = NaN; plot(x,y,'--','Color',pw(2,:),'LineWidth',1.4); plot(x,sum(q.v6,2),':','Color',pw(1,:),'LineWidth',1.6); if mod(k,2), ylabel('V pack (V)'); end
        else
            e = 1e3*(sum(q.pred,2)-sum(q.U,2)); e(~ok) = NaN; plot(x,e,'-','Color',pw(2,:),'LineWidth',1.2); plot(x,1e3*(sum(q.v6,2)-sum(q.U,2)),':','Color',pw(1,:),'LineWidth',1.5); yline(0,'k-'); if mod(k,2), ylabel('Model - ukur (mV)'); end
        end
        title(q.id+" - "+C.ses.peran(C.ses.id==q.id),'FontSize',8); rapi(ax);
    end
    xlabel(t,'Waktu (menit)','FontSize',9); if d==1, l = legend('Ukur','V8','V6','Orientation','horizontal'); else, l = legend('V8','V6','Orientation','horizontal'); end; l.Layout.Tile = 'south'; simpan(g,10+d,nm);
end
% 13: indikasi proteksi, uji sintetis
[g,t] = kanvas(18,12,3,2); P = H.protSinyal; n = [1 4 5 7 8 10];
for k = 1:6
    ax = nexttile(t); p = P(n(k)); h = H.prot(n(k),:); stairs(p.t,p.status,'Color',pw(2,:),'LineWidth',1.5); hold on; xline([h.t_aktif_harapan_s h.t_lepas_harapan_s],':k'); ylim([-.1 1.2]); xlim([0 100]); yticks([0 1]); yticklabels({'normal','aktif'}); title(p.kanal,'Interpreter','none'); rapi(ax);
end
xlabel(t,'Waktu (s)','FontSize',9); title(t,'Uji logika proteksi dengan masukan SINTETIS (garis titik: waktu harapan)','FontSize',10,'FontWeight','bold'); simpan(g,13,'indikasi_proteksi');
% 14: sensitivitas
[g,t] = kanvas(18,13,1,2); T = S(2:end,:); lb = T.parameter+": "+T.variasi; n = height(T);
b = {'perubahan_t_UVP_pct','Perubahan waktu indikasi UVP (%)';'galat_Ah_INA_pct','Galat Ah terkompensasi INA226 (%)'};
for k = 1:2, ax = nexttile(t); barh(1:n,T.(b{k,1}),'FaceColor',pw(k,:)); set(ax,'YDir','reverse','YTick',1:n,'YTickLabel',lb,'FontSize',7); if k==2, ax.YTickLabel = {}; end; xlabel(b{k,2}); rapi(ax); ax.FontSize = 7; 
    z = find(isnan(T.(b{k,1}))); for j = z', text(0,j,' UVP tidak tercapai','FontSize',7); end, end
title(t,'Sensitivitas S01, set M4 (SIMULASI)','FontSize',10,'FontWeight','bold'); simpan(g,14,'sensitivity_analysis');
% 15: V1-V8
[g,t] = kanvas(18,9,1,1); ax = nexttile(t); M = V.versi; ss = ["CELL2" "CELL3" "CELL4"]; vv = ["V3" "V5 (24 mohm)" "V5 (181 mohm)" "V6" "V8" "Persistence"]; z = nan(3,6);
for i = 1:3, for j = 1:6, r = M.sesi==ss(i) & M.versi==vv(j); if any(r), z(i,j) = M.RMSE_pack_mV(r); end, end, end
hb = bar(ax,z); colororder(ax,[pw;0 0 0]); ax.XTickLabel = ["Cell 2" "Cell 3" "Cell 4"]; ylabel('RMSE tegangan pack (mV)'); ax.YScale = 'log'; ylim([20 5000]);
for j = 1:6, x = hb(j).XEndPoints; for i = 1:3, if ~isnan(z(i,j)), text(x(i),z(i,j)*1.08,sprintf('%.0f',z(i,j)),'HorizontalAlignment','center','FontSize',7); end, end, end
legend(vv,'Location','eastoutside'); title({'Performa antarversi (skala log)','V1, V2, V4, V7 tidak menghasilkan prediksi tegangan. V6 pada Cell 3 = data fitting.'},'FontSize',9); rapi(ax); simpan(g,15,'perbandingan_versi_V1_V8');
% Tambahan: RC seri
[g,t] = kanvas(16,11,2,1); T = H.rc; ax = nexttile(t); plot(T.t_s,T.Vs_V,'k-',T.t_s,T.VR_V,'-',T.t_s,T.VC_V,'-','LineWidth',1.4); hold on; plot(T.t_s(1:60:end),T.VC_analitis_V(1:60:end),'o','MarkerSize',4,'Color',pw(3,:)); xline(C.rc.R*C.rc.C,':k','\tau = 1 s'); ylabel('Tegangan (V)'); legend('V_s','V_R','V_C simulasi','V_C analitis','Location','eastoutside'); title('Rangkaian RC seri (ilustrasi teori, bukan parameter baterai)'); rapi(ax);
ax = nexttile(t); plot(T.t_s,1e3*T.I_RC_A,'Color',pw(1,:),'LineWidth',1.4); ylabel('Arus (mA)'); xlabel('Waktu (s)'); rapi(ax); simpan(g,16,'RC_seri');

    function simpan(g,no,nm)
        p = fullfile(C.dirFig,sprintf('Gambar_%02d_%s.png',no,nm)); exportgraphics(g,p,'Resolution',300); close(g); F(end+1,1) = string(p);
    end
end
function [g,t] = kanvas(w,h,r,c)
g = figure('Visible','off','Color','w','Units','centimeters','Position',[1 1 w h]); try, theme(g,'light'); catch, end
t = tiledlayout(g,r,c,'TileSpacing','compact','Padding','compact');
end
function rapi(ax), grid(ax,'on'); box(ax,'on'); ax.FontSize = 8; ax.FontName = 'Arial'; ax.GridAlpha = 0.15; ax.Toolbar.Visible = 'off'; end
