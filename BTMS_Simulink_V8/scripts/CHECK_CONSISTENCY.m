function K = CHECK_CONSISTENCY(C,H)
%CHECK_CONSISTENCY  Hukum dasar diperiksa ulang dari hasil simulasi.
e = zeros(numel(H.scn),6);
for k = 1:numel(H.scn)
    T = H.scn(k).T; W = H.scn(k).W; v = T{:,compose('V%d_V',1:6)}; on = T.I_A>0; R = W.R_wire/W.n_res;
    e(k,:) = [max(abs(sum(v,2)-T.Vpack_V)), max(abs(T.V_beban_V(on)-T.I_A(on)*R)), max(abs(T.P_beban_W(on)-T.I_A(on).^2*R)), ...
        max(abs(T.P_beban_W-W.n_res*T.P_resistor_W)), abs(trapz(T.t_s,T.I_A)/3600-T.Q_Ah(end))/T.Q_Ah(end), abs(trapz(T.t_s,T.P_pack_W)/3600-T.E_pack_Wh(end))/T.E_pack_Wh(end)];
end
% Trapesium 1 s melewatkan sebagian tepi sakelar, jadi batas Ah dan Wh memuat satu selang arus awal.
n = ["Vpack = jumlah enam sel";"Vbeban = I x R (hukum Ohm)";"Pbeban = I^2 x R";"Pbeban = n x Presistor";"Integral arus = Ah";"Integral daya = Wh"];
b = [1e-9 1e-9 1e-8 1e-8 1e-3 1e-3]; s = ["V" "V" "W" "W" "fraksi" "fraksi"]; m = max(e,[],1);
K = table(n,(m<=b)',compose("selisih terbesar %.2g ",m')+s','VariableNames',{'pemeriksaan','lulus','rincian'});
rc = H.rc; a = max(abs(rc.Galat_V)); K = [K; table("RC: simulasi terhadap solusi analitis",a<=1e-3*C.rc.Vs,compose("selisih terbesar %.2g V",a),'VariableNames',K.Properties.VariableNames)];
a = max(abs(rc.Vs_V-rc.VR_V-rc.VC_V)); K = [K; table("RC: Vs = VR + VC",a<1e-9,compose("selisih terbesar %.2g V",a),'VariableNames',K.Properties.VariableNames)];
q = arrayfun(@(x) max(x.T.q_Ah)-x.W.qBP(end),H.scn); K = [K; table("Muatan tidak melewati ujung tabel OCV",all(q<0.01),compose("kelebihan terbesar %.2g Ah",max(q)),'VariableNames',K.Properties.VariableNames)];
end
