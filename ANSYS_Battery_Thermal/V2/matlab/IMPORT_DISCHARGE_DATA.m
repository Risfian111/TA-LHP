function D = IMPORT_DISCHARGE_DATA(skenario)
%IMPORT_DISCHARGE_DATA Baca rekaman mentah BTMS untuk satu skenario V2.
%   D = IMPORT_DISCHARGE_DATA("S01_A") membaca berkas yang ditunjuk config/scenarios.json,
%   memeriksa sesi, waktu, arah arus, dan jumlah resistor, lalu mengembalikan tabel.
%   Rekaman tidak diubah. Arus tidak dihaluskan, diskala, atau diisi saat berbeban.
arguments, skenario (1,1) string = "S01_A", end
v2 = fileparts(fileparts(mfilename("fullpath")));
semua = jsondecode(fileread(fullfile(v2,"config","scenarios.json"))).skenario;
assert(isfield(semua,skenario),"Skenario %s tidak ada di scenarios.json.",skenario);
s = semua.(skenario);
if s.status_data == "PENDING_DATA"
    error("V2:PENDING_DATA","%s: PENDING_DATA. %s",skenario,s.catatan);
end
R_beban = 3.3;                                       % ohm per resistor wirewound, nilai nominal
file = fullfile(fileparts(v2),"03_Raw_Experimental_Data",s.rekaman.berkas);
tmp = string(tempname); mkdir(tmp); bersih = onCleanup(@() rmdir(tmp,"s"));
L = readlines(string(gunzip(file,tmp)),"EmptyLineRule","skip"); n = numel(L);

D = struct("skenario",skenario,"sesi",string(s.rekaman.sesi),"berkas",string(s.rekaman.berkas), ...
    "resistor_metadata",s.rekaman.jumlah_resistor,"R_beban_ohm",s.R_beban_ohm);
[ms,up,ijk,iina,vina,vbms,alarm] = deal(nan(n,1)); vsel = nan(n,6); ntc = nan(n,6);
for k = 1:n
    m = jsondecode(L(k)); p = jsondecode(m.payload);
    assert(string(m.session_id) == D.sesi,"Baris %d bukan sesi %s.",k,D.sesi);
    ms(k) = m.ts_ms; up(k) = p.uptime_ms;
    if p.bms_current_valid && p.can_connected, ijk(k) = -p.bms_current_a; end    % discharge dibuat positif
    if p.ina_shunt_valid, iina(k) = -p.pack_current_a; end
    if p.ina_pack_valid, vina(k) = p.pack_voltage_v; end
    if p.cell_voltage_valid, vsel(k,:) = p.cell_voltages(:)'; vbms(k) = p.total_cell_voltage; end
    if p.alarm_valid, alarm(k) = p.alarm_bits; end
    for j = 1:6
        if iscell(p.temperatures_c), v = p.temperatures_c{j}; else, v = p.temperatures_c(j); end
        if p.temperature_valid(j) && ~isempty(v), ntc(k,j) = v; end
    end
end
ntc(:,s.rekaman.ntc_ditolak) = NaN;                  % kanal yang sudah dinyatakan rusak pada audit V1
t = (up-up(1))/1000;
assert(all(diff(t) > 0) && max(diff(t)) <= 5,"Waktu perangkat mundur, ganda, atau bercelah lebih dari 5 s.");
awal = find(isfinite(ijk),1); I = ijk;
assert(all(abs(iina(1:awal-1)) < 0.05),"Arus sebelum telemetri JK aktif tidak nol.");
I(1:awal-1) = 0;                                     % hanya pra-beban, dibuktikan INA226 < 0,05 A
assert(all(isfinite(I)),"Arus JK hilang saat berbeban. Jangan diisi.");
assert(~any(I < -0.5),"Ada arus pengisian. Bukan uji discharge.");
beban = I > 0.5; assert(any(beban),"Tidak ada arus beban.");

% Jumlah resistor aktif dari V/I. Hambatan kabel dan sambungan membuat V/I lebih besar dari nominal.
Rt = nan(n,1); Rt(beban) = vbms(beban)./I(beban); aktif = zeros(n,1); aktif(beban) = round(R_beban./Rt(beban));
stabil = beban & [false; abs(diff(I)) < 0.2] & [abs(diff(I)) < 0.2; false];
D.resistor_teramati = unique(aktif(stabil))'; D.R_total_median_ohm = median(Rt(stabil & aktif == max(aktif(stabil))));
assert(max(D.resistor_teramati) == D.resistor_metadata,"Jumlah resistor dari V/I (%d) berbeda dari metadata (%d).", ...
    max(D.resistor_teramati),D.resistor_metadata);

D.data = table(t,ms,I,ijk,iina,vina,vbms,vsel(:,1),vsel(:,2),vsel(:,3),vsel(:,4),vsel(:,5),vsel(:,6),alarm,aktif, ...
    ntc(:,1),ntc(:,2),ntc(:,3),ntc(:,4),ntc(:,5),ntc(:,6),'VariableNames',["Time_s","Server_ms","Current_A","I_JK_A","I_INA226_A", ...
    "V_pack_INA226_V","V_pack_BMS_V","Cell"+(1:6)+"_V","Alarm_bits","Resistor_aktif","TT0"+(1:6)+"_C"]);
i1 = find(beban,1); i2 = find(beban,1,"last");
D.mulai_utc = datetime(ms(1)/1000,"ConvertFrom","posixtime","TimeZone","UTC","Format","yyyy-MM-dd HH:mm:ss");
D.mulai_beban_s = t(i1); D.lepas_beban_s = NaN; if i2 < n, D.lepas_beban_s = t(i2+1); end
D.dua_resistor_s = t(find(aktif == D.resistor_metadata & stabil,1)); D.durasi_s = t(end); D.jumlah_sampel = n;
D.V_sel_min_V = min(vsel(beban,:),[],"all"); D.beda_sel_maks_V = max(max(vsel(beban,:),[],2)-min(vsel(beban,:),[],2));
D.alarm_non_nol = nnz(alarm > 0); u = beban & isfinite(iina);
D.rasio_JK_INA226 = I(u)\iina(u); D.selisih_INA226_JK_maks_A = max(abs(iina(u)-I(u)));
ok = beban & isfinite(vbms) & isfinite(vina); D.selisih_V_INA_BMS_median_V = median(vina(ok)-vbms(ok));
fprintf("%s: sesi %s, %d sampel, %.1f s, beban %.1f s sampai %.1f s, resistor teramati %s, V/I median %.3f ohm\n", ...
    skenario,D.sesi,n,D.durasi_s,D.mulai_beban_s,D.lepas_beban_s,mat2str(D.resistor_teramati),D.R_total_median_ohm);
end
