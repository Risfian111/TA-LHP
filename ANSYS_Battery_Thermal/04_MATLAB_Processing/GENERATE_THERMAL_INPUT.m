function summary = GENERATE_THERMAL_INPUT(cfg)
%GENERATE_THERMAL_INPUT Bentuk tabel W dan W/m3 untuk enam beban termal.
%   GENERATE_THERMAL_INPUT memakai THERMAL_CONFIG tanpa argumen.
%   GENERATE_THERMAL_INPUT(cfg) memungkinkan uji terisolasi di folder terpisah.
if nargin==0, cfg = THERMAL_CONFIG(); end
validateattributes(cfg.R_cell_ohm,{'numeric'},{'size',[1 6],'positive','finite'});
validateattributes(cfg.V_cell_m3,{'numeric'},{'scalar','positive','finite'});
assert(ismember(cfg.currentSource,["JK","INA_RAW","REFERENCE"]), ...
    "Sumber tidak sah. INA_EST tidak diperbolehkan sebagai beban termal.");
for folder = ["Eksperimen","Teoritis","Template","Telemetri"]
    dest = fullfile(cfg.outDir,folder);
    if ~isfolder(dest), mkdir(dest); end
end
if ~isfolder(cfg.figDir), mkdir(cfg.figDir); end
rows = {}; quality = {}; legacy = {}; rejected = table();
for s = cfg.sessions
    if startsWith(s.out,"S0")
        assert(ismember(s.nRes,[2 4 6]) && startsWith(s.out,"S0"+s.nRes/2+"_"+s.nRes+"_Wirewound_") ...
            && s.format=="JSONL","Nomor skenario dan metadata resistor bertentangan.");
    end
    [r,rej] = READ_DISCHARGE(s,cfg);
    [r,source,q] = cleanSession(r,s,cfg,rej);
    rejected = [rejected;rej]; %#ok<AGROW>
    writetable(r,fullfile(cfg.outDir,"Telemetri",s.id+".csv"));
    out = writeInput(r.Time_s,r.I_model_A,fullfile(cfg.outDir,"Eksperimen",s.out+".csv"),cfg);
    if s.format=="JSONL"
        N = r(:,["Time_s","I_model_A","TT0"+(1:6)+"_C"]);
        N.Properties.VariableNames{2} = 'Current_A';
        writetable(N,fullfile(cfg.outDir,"Eksperimen",s.out+"_NTC.csv"));
        if any(s.id==["S04","S05"])
            legacy(end+1,:) = compareLegacy(s,r,cfg); %#ok<AGROW>
        end
    end
    plotInput(out,s.id+" | "+source+" | "+s.note,fullfile(cfg.figDir,"Input_"+s.out));
    rows(end+1,:) = summarise(s.id,"EKSPERIMEN",s.nRes,out,source,s.note); %#ok<AGROW>
    quality(end+1,:) = q; %#ok<AGROW>
end
for s = cfg.theory
    T = readtable(fullfile(cfg.rawDir,s.file),"VariableNamingRule","preserve");
    keep = T.setelah_indikasi_UVP==0;
    assert(all(diff(keep)<=0),"Indikasi UVP teoretis terputus.");
    out = writeInput(T.t_s(keep),T.I_A(keep),fullfile(cfg.outDir,"Teoritis",s.out+".csv"),cfg);
    note = "Arus model Simulink V8 set TEORI, "+s.nRes+" resistor";
    plotInput(out,s.id+" | TEORI Simulink V8 | "+s.nRes+" resistor",fullfile(cfg.figDir,"Input_"+s.out));
    rows(end+1,:) = summarise(s.id,"TEORITIS",s.nRes,out,"Simulink V8",note); %#ok<AGROW>
end
summary = cell2table(rows,"VariableNames",["Sesi","Jenis","Jumlah_resistor","Durasi_s", ...
    "Arus_maks_A","Arus_rms_A","Muatan_Ah","Q_sel_maks_W","Q_pack_maks_W", ...
    "Energi_panas_pack_J","Energi_panas_pack_Wh","Sumber_arus","Catatan"]);
writetable(summary,fullfile(cfg.outDir,"ringkasan_input_termal.csv"));
Q = cell2table(quality,"VariableNames",["Sesi","Baris_sah_terbaca","Baris_ditolak","Baris_dipakai","Timestamp_ganda", ...
    "Timestamp_mundur","dt_median_s","Celah_terbesar_s","Arus_hilang","Pra_beban_model_nol", ...
    "Tanda_asli_discharge","Selisih_INA_EST_JK_median_A","Selisih_INA_EST_JK_maks_A", ...
    "Sampel_selisih_lebih_1A","Alarm_BMS","NTC_sah","Alarm_tidak_tersedia","Sel_tidak_sah","V_INA_diluar_12_24V", ...
    "Selisih_INA_mentah_JK_median_A","Awal_beban_s","Sampel_pertama_lepas_terakhir_s","Status_akhir", ...
    "Arus_akhir_A","Muatan_INA_mentah_Ah","Muatan_JK_terukur_Ah","Sampel_arah_berlawanan","Muatan_INA_deadband_BTMS_Ah"]);
writetable(Q,fullfile(cfg.outDir,"mutu_data.csv"));
writetable(rejected,fullfile(cfg.outDir,"baris_ditolak.csv"));
if ~isempty(legacy)
    A = cell2table(legacy,"VariableNames",["Sesi","Baris_CSV","Baris_JSONL","Cocok_waktu_dan_seq","Selisih_JK_maks_A", ...
        "Selisih_INA_maks_A","Trip_CSV_lama","Alarm_bits_non_nol_JSONL"]);
    writetable(A,fullfile(cfg.outDir,"audit_csv_legacy.csv"));
end
writeTemplates(cfg);
writelines(jsonencode(rmfield(cfg,["root","rawDir","outDir","figDir"]),"PrettyPrint",true), ...
    fullfile(cfg.outDir,"konfigurasi_dan_asumsi.json"));
disp(summary(:,1:11)); disp(Q(:,["Sesi","Baris_dipakai","Baris_ditolak","Status_akhir"]));
end

function [r,source,q] = cleanSession(r,s,cfg,rej)
t = (r.Uptime_ms-r.Uptime_ms(1))/1000; g = diff(t);
assert(all(g<=cfg.maxGap_s),"Sesi %s memiliki celah > %g s. Periksa dan pisahkan sesi.",s.id,cfg.maxGap_s);
jk = -r.I_JK_A;
sgn = 1;
if s.format=="JSONL", sgn = -1; end
ina = sgn*r.I_INA_A;
est = nan(size(t));
if s.format=="JSONL", est = sgn*(r.I_INA_A-cfg.ina.offsetA)*cfg.ina.gain; end
r.Time_s = t; r.I_INA_EST_diagnostik_A = est;
if s.format=="DATASTREAMER" || cfg.currentSource=="INA_RAW"
    I = ina; source = "INA226 mentah";
elseif cfg.currentSource=="JK"
    I = jk; source = "JK BMS";
else
    ref = readtable(fullfile(cfg.rawDir,"Referensi",s.id+".csv"),"TextType","string");
    assert(isequal(size(ref.Time_s),size(t)) && all(abs(ref.Time_s-t)<1e-8) && ...
        all(isfinite(ref.ExpandedUncertainty_A) & ref.ExpandedUncertainty_A>0) && ...
        all(~ismissing(ref.CalibrationID)) && numel(unique(ref.CalibrationID))==1 && ...
        all(string(ref.Status)=="VERIFIED"),"Acuan harus tersinkron, terkalibrasi, dan menyertakan ketidakpastian.");
    I = ref.Current_A; source = "Acuan "+string(ref.CalibrationID(1));
    r.U_acuan_A = ref.ExpandedUncertainty_A; sgn = 1;
end
miss = ~isfinite(I); rest = false(size(t));
% Nol pra-beban adalah syarat batas termal. Telemetri JK tetap NaN.
if s.id=="S06" && cfg.currentSource=="JK"
    first = find(~miss,1);
    assert(~isempty(first) && abs(I(first))<cfg.restMaxA,"Awal sesi JK belum sah.");
    rest = miss & (1:height(r))'<first & abs(ina)<cfg.restMaxA;
    I(rest) = 0;
end
assert(all(isfinite(I)) && all(abs(I)<=100),"Arus tidak sah. Jangan mengisi celah aktif.");
I(I==0) = 0; % konsistensi penulisan nol setelah perubahan tanda
active = I>cfg.activeCurrent_A;
assert(any(active) && ~any(I < -cfg.activeCurrent_A),"Arah atau jenis pengujian tidak sesuai discharge.");
r.I_model_A = I; r.Pra_beban_model_nol = rest;
last = find(active,1,'last'); stop = NaN; state = "rekaman berakhir saat berbeban";
if last<height(r)
    stop = t(last+1); state = "arus turun di bawah ambang, penyebab belum dipastikan";
end
r.Aktif = active;
r.Transisi_lepas = [false;diff(active)<0];
r.Selisih_INA_JK_A = ina-jk;
ch = "TT0"+(1:6)+"_C"; T = r{:,ch};
T(T<cfg.tempRange_C(1) | T>cfg.tempRange_C(2)) = NaN;
if isfield(cfg.excludedNTC,s.id), T(:,cfg.excludedNTC.(s.id)) = NaN; end
r{:,ch} = T;
ix = isfinite(jk) & isfinite(ina) & jk>cfg.activeCurrent_A;
df = abs(est(ix)-jk(ix)); dr = abs(ina(ix)-jk(ix));
if isempty(df), df = NaN; dr = NaN; end
ok = isfinite(jk);
ahJK = NaN;
if nnz(ok)>1 && all(diff(t(ok))<=cfg.maxGap_s), ahJK = trapz(t(ok),jk(ok))/3600; end
ahBTMS = NaN;
if s.format=="JSONL"
    % Replikasi diagnostik deadband dari BTMS/config/system.json.
    % Tidak diterapkan ke I_model_A, P, q maupun arus mentah.
    ahBTMS = trapz(t,ina.*(abs(ina)>=cfg.ina.deadbandAudit_A))/3600;
end
q = {s.id,height(r),height(rej),height(r),nnz(rej.Alasan=="timestamp duplikat"), ...
    nnz(startsWith(rej.Alasan,"timestamp mundur")),median(g),max(g),nnz(miss),nnz(rest),sgn, ...
    median(df),max(df),nnz(df>cfg.inaJkWarn_A),nnz(r.Alarm_bits>0),mat2str(mean(isfinite(T),1)>0.99), ...
    nnz(~isfinite(r.Alarm_bits)),nnz(~r.Sel_dalam_2_4V),nnz(~r.V_INA_dalam_12_24V),median(dr), ...
    t(find(active,1)),stop,state,I(end),trapz(t,ina)/3600,ahJK,nnz(ix & ina < -cfg.activeCurrent_A),ahBTMS};
end

function a = compareLegacy(s,r,cfg)
% CSV lama hanya untuk pemeriksaan. JSONL lebih lengkap dan tidak digabung.
path = fullfile(cfg.rawDir,"Legacy"); files = dir(fullfile(path,s.id+"*.csv*"));
assert(numel(files)==1,"CSV lama tidak unik.");
file = fullfile(path,files.name);
if endsWith(file,".gz")
    tmp = string(tempname); mkdir(tmp);
    cleanup = onCleanup(@() rmdir(tmp,"s"));
    f = gunzip(file,tmp); file = f{1};
end
L = readlines(file,"EmptyLineRule","skip");
assert(any(contains(L,"simulated") & endsWith(strtrim(L),"no")),"Data simulator ditolak.");
L = L(~startsWith(L,"#")); h = split(L(1),","); d = split(L(2:end),",");
stamp = datetime(d(:,h=="timestamp"),"InputFormat","yyyy-MM-dd'T'HH:mm:ss.SSS'Z'","TimeZone","UTC");
[ok,j] = ismember(round(1000*posixtime(stamp)),r.Server_ms);
assert(all(ok) && all(str2double(d(:,h=="seq"))==r.Seq(j)),"CSV dan JSONL tidak sinkron.");
a = {s.id,numel(ok),height(r),nnz(ok),max(abs(str2double(d(:,h=="bms_current_A"))-r.I_JK_A(j))), ...
    max(abs(str2double(d(:,h=="current_A"))-r.I_INA_A(j))),nnz(d(:,h=="bms_trip")=="1"),nnz(r.Alarm_bits(j)>0)};
end

function T = writeInput(t,I,file,cfg)
assert(numel(t)>1 && t(1)==0 && all(isfinite(t)) && all(diff(t)>0) && ...
    all(diff(t)<=cfg.maxGap_s) && all(isfinite(I)),"Tabel waktu atau arus tidak sah.");
Q = I.^2 * cfg.R_cell_ohm;
q = Q / cfg.V_cell_m3;
M = [t,I,Q,sum(Q,2),q];
T = array2table(M,"VariableNames",heatColumns());
writetable(T,file);
end

function names = heatColumns()
names = ["Time_s","Current_A","Q_Cell"+(1:6)+"_W","Q_Pack_W","q_Cell"+(1:6)+"_Wm3"];
end

function a = summarise(id,kind,nRes,T,source,note)
t = T.Time_s; E = trapz(t,T.Q_Pack_W);
a = {id,kind,nRes,t(end),max(T.Current_A),sqrt(trapz(t,T.Current_A.^2)/t(end)), ...
    trapz(t,T.Current_A)/3600,max(T{:,3:8},[],"all"),max(T.Q_Pack_W),E,E/3600,string(source),string(note)};
end

function plotInput(T,ttl,file)
f = figure("Visible","off","Units","centimeters","Position",[2 2 18 16],"Theme","light");
cleanup = onCleanup(@() close(f));
tl = tiledlayout(f,4,1,"TileSpacing","compact","Padding","compact");
title(tl,ttl,"FontSize",9,"Interpreter","none");
E = cumtrapz(T.Time_s,T.Q_Pack_W)/1000;
Y = {T.Current_A,T{:,3:8},T.Q_Pack_W,E};
L = ["Arus (A)","Daya per sel (W)","Daya pack (W)","Energi panas (kJ)"];
for k = 1:4
    ax = nexttile(tl);
    if k==2 && any(Y{k}~=Y{k}(:,1),"all")
        plot(ax,T.Time_s/60,Y{k},"LineWidth",1.1);
        legend(ax,"Sel "+(1:6),"Location","best","NumColumns",3);
    else
        plot(ax,T.Time_s/60,Y{k}(:,1),"LineWidth",1.2,"Color",[0.10 0.35 0.65]);
        if k==2, legend(ax,"Sel 1–6 berimpit","Location","best"); end
    end
    ylabel(ax,L(k)); grid(ax,"on"); xlim(ax,[0 T.Time_s(end)/60]);
    ylim(ax,[min(0,1.1*min(Y{k},[],"all")) max(1e-3,1.1*max(Y{k},[],"all"))]);
end
xlabel(ax,"Waktu (menit)");
exportgraphics(f,file+".png","Resolution",300);
end

function writeTemplates(cfg)
for f = ["S02_4_Wirewound","S03_6_Wirewound"]
    writelines(join(heatColumns(),","),fullfile(cfg.outDir,"Template","TEMPLATE_"+f+"_Thermal_Input.csv"));
end
writelines("Time_s,Current_A,ExpandedUncertainty_A,CalibrationID,Status", ...
    fullfile(cfg.outDir,"Template","TEMPLATE_Referensi.csv"));
end
