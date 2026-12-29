function D = IMPORT_EXPERIMENT(berkas, opsi)
%IMPORT_EXPERIMENT  Membaca rekaman pengujian tanpa mengubah nilai ukur.
%   D = IMPORT_EXPERIMENT(berkas) mengenali empat format:
%     DATASTREAMER  CSV Excel Data Streamer tanpa judul kolom (28 atau 36 kolom)
%     BTMS_CSV      CSV dashboard BTMS dengan baris '#' dan judul kolom
%     BTMS_JSONL    payload MQTT mentah (JSON Lines)
%     TABEL         CSV lain dengan judul kolom yang dikenali
%   Berkas .gz diekstrak ke folder sementara.
%
%   D.data      tabel seragam; baris yang ditolak tidak diganti dan tidak diinterpolasi
%   D.ditolak   nomor baris, alasan, dan isi asli
%   D.mutu      ringkasan mutu data
%   D.kolom     asal setiap kolom dan dasar pengenalannya
%
%   Opsi: tandaINA dan tandaJK (+1 atau -1) menormalkan arah arus agar
%   discharge positif. Kosong = ditentukan dari tanda mayoritas saat berbeban.
arguments
    berkas (1,1) string {mustBeFile}
    opsi.tandaINA double = []
    opsi.tandaJK  double = []
end
asli = berkas;
if endsWith(berkas,'.gz')
    tmp = tempname; mkdir(tmp); hapus = onCleanup(@() rmdir(tmp,'s'));
    berkas = string(gunzip(berkas,tmp));
end
L = splitlines(string(fileread(berkas)));
L = erase(L,char(65279)); L = erase(L,char([239 187 191]));
no = (1:numel(L))'; isi = strlength(strtrim(L))>0; L = L(isi); no = no(isi);

if startsWith(L(1),'{')
    fmt = "BTMS_JSONL"; [T,X,kol,t] = bacaJsonl(L,no);
elseif startsWith(L(1),'#!')
    fmt = "DATASTREAMER"; k = ~startsWith(L,'#!'); [T,X,kol,t] = bacaStreamer(L(k),no(k));
else
    fmt = "TABEL"; if startsWith(L(1),'#'), fmt = "BTMS_CSV"; end
    k = ~startsWith(L,'#'); [T,X,kol,t] = bacaJudul(L(k),no(k));
end

% Satuan waktu
[skala,satuan,dasar] = satuanWaktu(t,kol);
T.t_s = T.t_s*skala;

% Waktu: duplikat dan mundur ditolak
n0 = height(T); tolak = false(n0,1); alasan = strings(n0,1); terakhir = -inf; dup = 0; mundur = 0;
for i = 1:n0
    if ~isfinite(T.t_s(i)), tolak(i)=true; alasan(i)="waktu tidak terbaca";
    elseif i<n0 && T.t_s(i+1)<T.t_s(i) && T.t_s(i+1)>terakhir   % lonjakan satu baris
        tolak(i)=true; alasan(i)="timestamp melonjak sesaat"; mundur=mundur+1;
    elseif T.t_s(i)==terakhir, tolak(i)=true; alasan(i)="timestamp ganda"; dup=dup+1;
    elseif T.t_s(i)<terakhir, tolak(i)=true; alasan(i)="timestamp mundur atau terpotong"; mundur=mundur+1;
    else, terakhir = T.t_s(i);
    end
end
X = [X; table(T.baris(tolak),alasan(tolak),T.asli(tolak),'VariableNames',X.Properties.VariableNames)];
T(tolak,:) = [];
assert(height(T)>=2,'IMPORT:kosong','Tidak ada data valid pada %s.',asli);
T.asli = [];

% Kewajaran sel: baris dengan sel rusak ditolak, baris tanpa data JK dipertahankan sebagai NaN
V = T{:,compose('V%d_V',1:6)}; adaJK = T.valid_JK;
rusak = adaJK & (any(~(V>1.5 & V<4.3),2) | abs(sum(V,2)-T.Vpack_BMS_V)>0.02);
nol = rusak & all(V==0,2);                         % JK belum siap: bukan baris rusak
T.valid_JK(nol) = false; rusak = rusak & ~nol;
X = [X; table(T.baris(rusak),repmat("tegangan sel di luar 1,5-4,3 V atau tidak sama dengan tegangan pack BMS",nnz(rusak),1), ...
    strings(nnz(rusak),1),'VariableNames',X.Properties.VariableNames)];
T(rusak,:) = [];
beda = T.valid_INA & abs(T.I_INA_raw_A - T.Vshunt_mV/0.75)>0.05;
X = [X; table(T.baris(beda),repmat("arus INA226 tidak sesuai dengan tegangan shunt",nnz(beda),1), ...
    strings(nnz(beda),1),'VariableNames',X.Properties.VariableNames)];
T(beda,:) = [];
T{~T.valid_JK,[compose('V%d_V',1:6) {'Vpack_BMS_V','I_JK_A'}]} = NaN;
T{~T.valid_INA,{'Vpack_INA_V','I_INA_raw_A','Vshunt_mV'}} = NaN;
for b = 1:height(X)
    if X.isi(b)=="", X.isi(b) = L(no==X.baris(b)); end
end

% Arah arus
[T.I_INA_raw_A,sI] = arah(T.I_INA_raw_A,opsi.tandaINA);
[T.I_JK_A,sJ]      = arah(T.I_JK_A,opsi.tandaJK);

dt = diff(T.t_s); med = median(dt); celah = dt>1.5*med;
D.berkas = asli; D.format = fmt; D.data = T; D.ditolak = sortrows(X,'baris'); D.kolom = kol;
D.mutu = table(asli,fmt,n0+height(X)-nnz(tolak)-nnz(rusak)-nnz(beda),height(T),height(X),dup,mundur, ...
    med,max(dt),nnz(celah),sum(round(dt(celah)/med)-1),nnz(~T.valid_JK),nnz(~T.valid_INA), ...
    satuan,dasar,sI,sJ,'VariableNames',{'berkas','format','baris_data','baris_dipakai','baris_ditolak', ...
    'timestamp_ganda','timestamp_mundur','dt_median_s','dt_maks_s','jumlah_celah','perkiraan_sampel_hilang', ...
    'tanpa_data_JK','tanpa_data_INA','satuan_waktu','dasar_satuan','tanda_INA','tanda_JK'});
[~,nm,ex] = fileparts(asli); D.mutu.berkas = nm+ex;
end

%% ---------------------------------------------------------------- pembaca
function T = kosong(n)
T = array2table(nan(n,14),'VariableNames',[{'baris','t_s'},compose('V%d_V',1:6), ...
    {'Vpack_BMS_V','Vpack_INA_V','Vshunt_mV','I_INA_raw_A','I_JK_A','alarm'}]);
T.valid_JK = false(n,1); T.valid_INA = false(n,1); T.asli = strings(n,1);
end
function X = tolakan()
X = table(zeros(0,1),strings(0,1),strings(0,1),'VariableNames',{'baris','alasan','isi'});
end

function [T,X,kol,t] = bacaStreamer(L,no)
% Berkas tanpa judul kolom. Urutan kolom tidak diterima begitu saja: urutan
% dibuktikan dengan hubungan antarkolom pada data itu sendiri.
C = arrayfun(@(s) split(s,',')',L,'UniformOutput',false);
nk = cellfun(@numel,C); lebar = mode(nk); X = tolakan();
salah = nk~=lebar;
X = [X; table(no(salah),"jumlah kolom "+nk(salah)+", seharusnya "+lebar,L(salah),'VariableNames',X.Properties.VariableNames)];
C = vertcat(C{~salah}); L = L(~salah); no = no(~salah);
assert(lebar>=28,'IMPORT:kolom','Format Data Streamer memerlukan minimal 28 kolom.');
N = str2double(C); jk = C(:,2)=="OK"; ina = C(:,23)=="OK";
statusAneh = ~ismember(C(:,2),["OK","ERROR"]) | ~ismember(C(:,23),["OK","ERROR"]);
angka = [3:12 22]; rusakJK = jk & any(~isfinite(N(:,angka)),2); rusakINA = ina & any(~isfinite(N(:,24:27)),2);
b = statusAneh | rusakJK | rusakINA;
al = strings(numel(b),1); al(statusAneh)="kolom status rusak"; al(rusakJK|rusakINA)="angka tidak terbaca";
X = [X; table(no(b),al(b),L(b),'VariableNames',X.Properties.VariableNames)];
N = N(~b,:); jk = jk(~b); ina = ina(~b); L = L(~b); no = no(~b);
cek = [mean(abs(sum(N(jk,3:8),2)-N(jk,9))<=0.02), mean(abs(min(N(jk,3:8),[],2)-N(jk,10))<=0.002), ...
       mean(abs(max(N(jk,3:8),[],2)-N(jk,11))<=0.002), mean(abs(N(ina,25)/0.75-N(ina,26))<=0.02), ...
       mean(abs(N(ina,24).*N(ina,26)-N(ina,27))<=1)];
assert(all(cek>0.98),'IMPORT:peta','Urutan kolom tidak terbukti (kecocokan %s).',mat2str(cek,3));
T = kosong(size(N,1)); T.baris = no; T.asli = L; T.t_s = N(:,1);
T{:,compose('V%d_V',1:6)} = N(:,3:8);
T.Vpack_BMS_V=N(:,9); T.alarm=N(:,22); T.Vpack_INA_V=N(:,24); T.Vshunt_mV=N(:,25); T.I_INA_raw_A=N(:,26);
T.valid_JK=jk; T.valid_INA=ina; t = N(:,1);
kol = table(["waktu";"V sel 1-6";"V pack BMS";"alarm";"V pack INA226";"V shunt";"arus INA226"], ...
    ["kolom 1";"kolom 3-8";"kolom 9";"kolom 22";"kolom 24";"kolom 25";"kolom 26"], ...
    ["naik monoton"; compose("min/maks = kolom 10/11 pada %.1f%%/%.1f%% baris",100*cek(2),100*cek(3)); ...
     compose("jumlah enam sel pada %.1f%% baris",100*cek(1)); "posisi pada firmware"; ...
     compose("V x I = daya pada %.1f%% baris",100*cek(5)); compose("V/0,75 mohm = arus pada %.1f%% baris",100*cek(4)); ...
     compose("V/0,75 mohm = arus pada %.1f%% baris",100*cek(4))], 'VariableNames',{'besaran','asal','dasar'});
end

function [T,X,kol,t] = bacaJudul(L,no)
H = lower(strtrim(split(L(1),',')))'; X = tolakan(); L = L(2:end); no = no(2:end);
C = arrayfun(@(s) split(s,',')',L,'UniformOutput',false); nk = cellfun(@numel,C); s = nk~=numel(H);
X = [X; table(no(s),"jumlah kolom "+nk(s)+", seharusnya "+numel(H),L(s),'VariableNames',X.Properties.VariableNames)];
C = vertcat(C{~s}); L = L(~s); no = no(~s);
T = kosong(size(C,1)); T.baris = no; T.asli = L;
alias = {'t_s',["elapsed_s","time_s","timestamp_ms","time_ms","t_s","time","waktu"]
 'Vpack_BMS_V',["vpack_bms_v","bms_pack_v","total_cell_voltage"]
 'Vpack_INA_V',["vpack_ina_v","pack_v","pack_voltage_v","ina_v"]
 'Vshunt_mV',["vshunt_mv","shunt_mv","shunt_voltage_mv"]
 'I_INA_raw_A',["i_a","current_a","pack_current_a","ina_current_a"]
 'I_JK_A',["bms_current_a","jk_current_a"]
 'alarm',["status_mask","alarm_bits"]};
for j = 1:6, alias(end+1,:) = {sprintf('V%d_V',j),["v"+j+"_v","cell_v"+j,"vcell"+j,"cell"+j]}; end %#ok<AGROW>
bes = strings(0,1); asal = bes;
for k = 1:size(alias,1)
    [ada,ix] = ismember(alias{k,2},H); ix = ix(ada);
    if ~isempty(ix), T.(alias{k,1}) = str2double(C(:,ix(1))); bes(end+1,1)=alias{k,1}; asal(end+1,1)=H(ix(1)); end %#ok<AGROW>
end
assert(any(bes=="t_s") && all(ismember("V"+(1:6)'+"_V",bes)),'IMPORT:judul', ...
    'Kolom waktu atau tegangan sel tidak dikenali. Judul: %s',strjoin(H,', '));
V = T{:,compose('V%d_V',1:6)};
if ~any(bes=="Vpack_BMS_V"), T.Vpack_BMS_V = sum(V,2); bes(end+1,1)="Vpack_BMS_V"; asal(end+1,1)="jumlah enam sel"; end
if ~any(bes=="Vshunt_mV"), T.Vshunt_mV = 0.75*T.I_INA_raw_A; bes(end+1,1)="Vshunt_mV"; asal(end+1,1)="arus x 0,75 mohm"; end
T.valid_JK = all(isfinite(V),2); T.valid_INA = isfinite(T.I_INA_raw_A) & isfinite(T.Vpack_INA_V);
kol = table(bes,asal,repmat("judul kolom",numel(bes),1),'VariableNames',{'besaran','asal','dasar'}); t = T.t_s;
end

function [T,X,kol,t] = bacaJsonl(L,no)
n = numel(L); T = kosong(n); X = tolakan(); T.baris = no; T.asli = L; buang = false(n,1);
for i = 1:n
    try
        r = jsondecode(L(i)); p = r; if isfield(r,'payload'), p = jsondecode(r.payload); end
        T.t_s(i) = p.uptime_ms; v = p.cell_voltages; if iscell(v), v = nan(6,1); end
        T{i,compose('V%d_V',1:6)} = v(:)'; T.Vpack_BMS_V(i) = p.total_cell_voltage;
        T.valid_JK(i) = p.cell_voltage_valid==1;
        if p.bms_current_valid, T.I_JK_A(i) = p.bms_current_a; end
        T.valid_INA(i) = p.ina_valid==1; T.Vpack_INA_V(i)=p.pack_voltage_v; T.I_INA_raw_A(i)=p.pack_current_a;
        T.Vshunt_mV(i) = p.shunt_voltage_mv; T.alarm(i) = p.alarm_bits;
    catch e
        buang(i) = true; X = [X; table(no(i),"JSON tidak terbaca: "+e.message,L(i),'VariableNames',X.Properties.VariableNames)]; %#ok<AGROW>
    end
end
T(buang,:) = []; t = T.t_s;
kol = table(["t_s";"V sel";"V pack BMS";"V pack INA226";"arus INA226";"arus JK BMS"], ...
    ["uptime_ms";"cell_voltages";"total_cell_voltage";"pack_voltage_v";"pack_current_a";"bms_current_a"], ...
    repmat("nama field",6,1),'VariableNames',{'besaran','asal','dasar'});
end

function [k,s,dasar] = satuanWaktu(t,kol)
a = lower(kol.asal(1)); 
if contains(a,"_ms"), k=1e-3; s="ms"; dasar="nama kolom"; return, end
if endsWith(a,"_s"), k=1; s="s"; dasar="nama kolom"; return, end
d = median(diff(t(isfinite(t))));       % tanpa nama: pilih satuan yang memberi periode 0,05-60 s
c = [1 1e-3 1e-6]; nm = ["s","ms","us"]; ok = d*c>=0.05 & d*c<=60;
assert(nnz(ok)==1,'IMPORT:waktu','Satuan waktu tidak dapat dipastikan (selang median %g).',d);
k = c(ok); s = nm(ok); dasar = compose("selang median %g; hanya %s yang memberi periode wajar",d,s);
end

function [x,s] = arah(x,s)
if isempty(s)
    a = x(abs(x)>1); s = 1; if ~isempty(a) && median(a)<0, s = -1; end
end
x = s*x;
end
