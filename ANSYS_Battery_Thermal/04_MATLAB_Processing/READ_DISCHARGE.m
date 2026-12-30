function [r, rejected] = READ_DISCHARGE(s, cfg)
%READ_DISCHARGE Simpan jejak pembacaan perangkat dan alasan penolakan.
file = fullfile(cfg.rawDir,s.file);
if s.format == "JSONL"
    tmp = string(tempname); mkdir(tmp);
    cleanup = onCleanup(@() rmdir(tmp,"s"));
    f = gunzip(file,tmp);
    L = readlines(f{1},"EmptyLineRule","skip");
else
    L = readlines(file,"EmptyLineRule","skip");
end
lineNo = (1:numel(L))';
if s.format == "DATASTREAMER"
    h = startsWith(erase(L,char(65279)),"#!");
    L = L(~h); lineNo = lineNo(~h);
end
n = numel(L);
r = table(lineNo,nan(n,1),nan(n,1),nan(n,1),nan(n,1),nan(n,1), ...
    nan(n,1),nan(n,1),nan(n,1),nan(n,1),nan(n,1),nan(n,1),nan(n,1), ...
    'VariableNames',["Baris","Uptime_ms","Server_ms","Seq","I_JK_A","I_INA_A", ...
    "V_INA_V","V_BMS_V","Status_sel_OK","Status_alarm_OK","Alarm_bits","CAN_online","Shunt_mV"]);
V = nan(n,6); T = nan(n,6); why = strings(n,1);
if s.format == "JSONL"
    for k = 1:n
        m = jsondecode(L(k)); p = jsondecode(m.payload);
        assert(string(m.session_id)==s.id && string(m.device_id)=="BTMS_ESP32S3" && ...
            string(p.device_id)=="BTMS_ESP32S3" && string(p.source)=="esp32_can", ...
            "Identitas sesi atau perangkat tidak sesuai, baris %d.",k);
        r.Server_ms(k) = m.ts_ms; r.Uptime_ms(k) = p.uptime_ms; r.Seq(k) = p.seq;
        r.CAN_online(k) = p.can_connected;
        if p.bms_current_valid && p.can_connected, r.I_JK_A(k) = p.bms_current_a; end
        if p.ina_shunt_valid
            r.I_INA_A(k) = p.pack_current_a; r.Shunt_mV(k) = p.shunt_voltage_mv;
        end
        if p.ina_pack_valid, r.V_INA_V(k) = p.pack_voltage_v; end
        r.Status_sel_OK(k) = p.cell_voltage_valid;
        if p.cell_voltage_valid
            V(k,:) = p.cell_voltages(:)';
            r.V_BMS_V(k) = p.total_cell_voltage;
        end
        r.Status_alarm_OK(k) = p.alarm_valid;
        if p.alarm_valid, r.Alarm_bits(k) = p.alarm_bits; end
        temp = p.temperatures_c;
        for j = 1:6
            if iscell(temp), v = temp{j}; else, v = temp(j); end
            if p.temperature_valid(j) && ~isempty(v), T(k,j) = v; end
        end
    end
    assert(all(diff(r.Server_ms)>0),"Timestamp server ganda atau mundur.");
    assert(all(diff(r.Uptime_ms)>=0),"Perangkat reset. Pisahkan sesi sebelum diproses.");
elseif s.format == "DATASTREAMER"
    % Pemetaan sesuai BTMS_Simulink_V1_V7/stages/V4 dan V6, indeks MATLAB.
    P = arrayfun(@(x) split(x,","), L, "UniformOutput",false);
    nCol = cellfun(@numel,P); want = 28 + 8*(s.id=="CELL4");
    why(nCol~=want) = "jumlah kolom tidak sesuai";
    for k = find(nCol==want)'
        x = P{k}; z = str2double(x);
        r.Uptime_ms(k) = z(1); r.Status_sel_OK(k) = x(2)=="OK";
        r.Status_alarm_OK(k) = x(15)=="OK";
        if r.Status_sel_OK(k)
            V(k,:) = z(3:8)'; r.V_BMS_V(k) = z(9);
        end
        if r.Status_alarm_OK(k), r.Alarm_bits(k) = z(22); end
        r.V_INA_V(k) = z(24); r.Shunt_mV(k) = z(25); r.I_INA_A(k) = z(26);
        if x(23)~="OK" || any(~isfinite(z([1 24 25 26])))
            why(k) = "status atau angka INA226 rusak";
        elseif abs(z(26)-z(25)/cfg.ina.shunt_mOhm)>0.02
            why(k) = "arus INA226 tidak sesuai tegangan shunt";
        elseif r.Status_sel_OK(k) && (any(~isfinite(z(3:9))) || any(z(3:8)<1.5 | z(3:8)>4.3) || abs(sum(z(3:8))-z(9))>0.02)
            why(k) = "tegangan sel di luar rentang atau tidak konsisten dengan pack";
        end
    end
else
    error("Format file tidak dikenali.");
end
% Untuk CSV yang rusak tolak baris parsial, tanpa mengurutkan ulang.
a = find(why==""); t = r.Uptime_ms(a);
assert(all(isfinite(t)) && all(t>=0),"Periksa satuan dan nilai uptime perangkat.");
last = [-Inf; cummax(t(1:end-1))];
why(a(t<last)) = "timestamp mundur atau terpotong";
why(a(t==last)) = "timestamp duplikat";
r.V_INA_dalam_12_24V = r.V_INA_V>=12 & r.V_INA_V<=24;
r.Sel_dalam_2_4V = all(V>=2 & V<=4,2) & abs(sum(V,2)-r.V_BMS_V)<=0.02;
r = [r,array2table(V,'VariableNames',"Cell"+(1:6)+"_V"), ...
    array2table(T,'VariableNames',"TT0"+(1:6)+"_C")];
bad = why~="";
rejected = table(repmat(s.id,nnz(bad),1),lineNo(bad),why(bad),L(bad), ...
    'VariableNames',["Sesi","Baris","Alasan","Isi"]);
r = r(~bad,:);
assert(height(r)>=2 && all(diff(r.Uptime_ms)>0),"Waktu tidak naik ketat.");
end
