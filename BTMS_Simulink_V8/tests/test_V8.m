classdef test_V8 < matlab.unittest.TestCase
    %TEST_V8  Jalankan dengan: runtests('tests/test_V8.m') dari folder V8.
    properties, C, end
    methods (TestClassSetup)
        function siapkan(t)
            r = fileparts(fileparts(mfilename('fullpath'))); import matlab.unittest.fixtures.PathFixture
            t.applyFixture(PathFixture({fullfile(r,'config'),fullfile(r,'scripts')})); t.C = CONFIG_V8();
        end
    end
    methods (Test)
        function satuanWaktuDikenali(t)
            D = IMPORT_EXPERIMENT(fullfile(t.C.dirRaw,'CELL4(2).csv')); t.verifyEqual(D.mutu.satuan_waktu,"ms"); t.verifyEqual(D.mutu.dt_median_s,2.142,'AbsTol',0.01);
        end
        function formatCsvDanJsonlSama(t)
            A = IMPORT_EXPERIMENT(fullfile(t.C.dirRaw,'S05_0.8C_19mm_ASE_R1_20261220_2005.csv.gz')); B = IMPORT_EXPERIMENT(fullfile(t.C.dirRaw,'s05_raw_frames.jsonl.gz'));
            t.verifyEqual(A.data.V1_V(1),B.data.V1_V(1)); t.verifyEqual(median(A.data.I_JK_A),median(B.data.I_JK_A),'AbsTol',0.05); t.verifyEqual(A.mutu.tanda_JK,-1);
        end
        function dataRusakDitolakBukanDiperbaiki(t)
            f = [tempname '.csv']; h = onCleanup(@() delete(f)); b = @(ms,v) sprintf('%d,%g,3.2,3.2,3.2,3.2,3.2,%g,18.2,7.0',ms,v,v+16);
            writelines(["timestamp_ms,v1_v,v2_v,v3_v,v4_v,v5_v,v6_v,vpack_bms_v,vpack_ina_v,i_a" b(0,3.2) b(1000,3.2) b(1000,3.2) b(2000,0.32) b(500,3.2) b(3000,3.2) "4000,3.2"],f);
            D = IMPORT_EXPERIMENT(f); t.verifyEqual(D.data.t_s',[0 1 3]); t.verifyEqual(height(D.ditolak),4); t.verifyEqual(D.mutu.timestamp_ganda,1);
        end
        function judulTidakDikenalDitolak(t)
            f = [tempname '.csv']; h = onCleanup(@() delete(f)); writelines(["a,b" "1,2"],f); t.verifyError(@() IMPORT_EXPERIMENT(f),'IMPORT:judul');
        end
        function hukumOhmDanKirchhoff(t)
            T = SIM_V8(t.C,'M4',struct('n_res',4),'StopTime',30).T; T = T(end,:); v = T{1,compose('V%d_V',1:6)};
            t.verifyEqual(sum(v),T.Vpack_V,'AbsTol',1e-9); s = t.C.set(2);
            t.verifyEqual(T.I_A,T.OCV_total_V/(3.3/4+sum(s.R_cell)+s.R_path),'RelTol',1e-9);
        end
        function arusCanDiLuarInt16(t)
            T = SIM_V8(t.C,'TEORI',struct('n_res',6,'TxMode',2),'StopTime',15).T; t.verifyGreaterThan(T.I_A(end),t.C.can.I_max); t.verifyEqual(T.CAN103_sah(end),0); t.verifyEqual(T.I_INA_est_A(end),T.I_A(end),'AbsTol',0.05);
        end
        function uvpTercatatPadaKasusDasar(t)
            T = SIM_V8(t.C,'M4',struct('n_res',6),'StopTime',40).T; i = find(T.UVP>0,1);
            t.assertNotEmpty(i); t.verifyEqual(T.t_s(i)-t.C.sim.t_on,t.C.prot.UVP(3),'AbsTol',2);
        end
        function parameterSalahDitolak(t), t.verifyError(@() SIM_V8(t.C,'M4',struct('tidakAda',1)),'SIM_V8:param'); end
        function modelTersambungDanTerkompilasi(t), P = CHECK_MODEL(t.C); t.verifyTrue(all(P.lulus),strjoin(P.pemeriksaan(~P.lulus),'; ')); end
    end
end
