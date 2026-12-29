function mdl = build_discharge_rint_v4(dataDir)
% V4: measured six-cell replay; NOT an identified predictive battery model.
% Keep V3 as theoretical Rint scenario. No synthetic cell parameters.
if nargin<1, dataDir=fileparts(mfilename('fullpath')); end
A=readtable(fullfile(dataDir,'cell3_discharge_clean.csv'));
F=readtable(fullfile(dataDir,'cell3_full_clean.csv'));
t=A.time_s; I=A.I_A; V=A{:,{'V1_V','V2_V','V3_V','V4_V','V5_V','V6_V'}};
assert(all(diff(t)>0) && all(I>1) && all(isfinite([t I V]),'all'),'Invalid active data');
base='Rint_V4_6S_MEASURED_REPLAY'; mdl=base; n=1;
while bdIsLoaded(mdl) || exist([mdl '.slx'],'file') || exist([mdl '.mdl'],'file') || isfolder([mdl '_results'])
    mdl=sprintf('%s_v%d',base,n); n=n+1;
end
outDir=fullfile(pwd,[mdl '_results']); mkdir(outDir);
load_system('simulink'); new_system(mdl); mw=get_param(mdl,'ModelWorkspace');
assignin(mw,'I_record',[t I]); assignin(mw,'V_record',[t V]);
assignin(mw,'INA_record',[t A.Vpack_INA_V]); assignin(mw,'BMS_record',[t A.Vpack_BMS_V]);
set_param(mdl,'SolverType','Variable-step','Solver','ode45','MaxStep','0.5', ...
    'StopTime',num2str(t(end),'%.12g'),'RelTol','1e-6','ReturnWorkspaceOutputs','on');
blk('Sources/From Workspace','Six measured cells',[30 55 160 100],'VariableName','V_record','SampleTime','0','Interpolate','on');
blk('Signal Routing/Demux','Individual cell signals',[210 25 215 220],'Outputs','6');
wire('Six measured cells/1','Individual cell signals/1');
blk('Math Operations/Sum','Sum six cells',[325 35 370 165],'Inputs','++++++');
blk('Math Operations/MinMax','Minimum cell',[325 200 385 320],'Function','min','Inputs','6');
blk('Math Operations/MinMax','Maximum cell',[325 350 385 470],'Function','max','Inputs','6');
for j=1:6
    s=sprintf('Individual cell signals/%d',j);
    wire(s,sprintf('Sum six cells/%d',j)); wire(s,sprintf('Minimum cell/%d',j)); wire(s,sprintf('Maximum cell/%d',j));
end
blk('Math Operations/Sum','Cell imbalance',[465 285 505 325],'Inputs','+-');
wire('Maximum cell/1','Cell imbalance/1'); wire('Minimum cell/1','Cell imbalance/2');
blk('Sources/From Workspace','Measured current',[30 510 160 545],'VariableName','I_record','SampleTime','0','Interpolate','on');
blk('Sources/From Workspace','INA pack voltage',[30 590 160 625],'VariableName','INA_record','SampleTime','0','Interpolate','on');
blk('Sources/From Workspace','BMS pack voltage',[30 670 160 705],'VariableName','BMS_record','SampleTime','0','Interpolate','on');
blk('Math Operations/Sum','BMS minus INA',[465 650 505 690],'Inputs','+-');
wire('BMS pack voltage/1','BMS minus INA/1');wire('INA pack voltage/1','BMS minus INA/2');
blk('Math Operations/Gain','Ah rate',[240 505 315 545],'Gain','1/3600');
blk('Continuous/Integrator','Discharged Ah',[380 505 420 545]);
wire('Measured current/1','Ah rate/1');wire('Ah rate/1','Discharged Ah/1');
blk('Math Operations/Gain','Nominal SOC decrease percent',[465 500 575 550],'Gain','100/22');
wire('Discharged Ah/1','Nominal SOC decrease percent/1');
blk('Math Operations/Product','INA power',[245 585 285 625]);
wire('Measured current/1','INA power/1');wire('INA pack voltage/1','INA power/2');
blk('Math Operations/Gain','Wh rate',[330 585 405 625],'Gain','1/3600');
blk('Continuous/Integrator','Discharged Wh',[460 585 500 625]);
wire('INA power/1','Wh rate/1');wire('Wh rate/1','Discharged Wh/1');
sig={'Six measured cells','Sum six cells','Minimum cell','Maximum cell','Cell imbalance','Measured current','INA pack voltage','BMS pack voltage','BMS minus INA','Discharged Ah','Nominal SOC decrease percent','INA power','Discharged Wh'};
vars={'Vcells_V','Vsum_V','Vmin_V','Vmax_V','DeltaV_V','I_A','Vina_V','Vbms_V','Vdifference_V','Qout_Ah','SOC_decrease_pct','P_W','E_Wh'};
for j=1:numel(sig)
    y=20+55*(j-1);
    blk('Sinks/To Workspace',['Log ' vars{j}],[700 y 820 y+30],'VariableName',vars{j},'SaveFormat','Timeseries');
    blk('Sinks/Scope',['Scope ' vars{j}],[870 y 925 y+30]);
    wire([sig{j} '/1'],['Log ' vars{j} '/1']); wire([sig{j} '/1'],['Scope ' vars{j} '/1']);
end
save_system(mdl,[mdl '.slx']); open_system(mdl); set_param(mdl,'ZoomFactor','FitSystem');
S=sim(mdl); save(fullfile(outDir,'simulink_replay.mat'),'S');
% Native recorded times retained for plots and numeric analysis, not solver-grid resampling.
q=cumtrapz(t,I)/3600; power=A.Vpack_INA_V.*I; e=cumtrapz(t,power)/3600;
D=table(t,I,A.Vpack_BMS_V,A.Vpack_INA_V,sum(V,2),min(V,[],2),max(V,[],2),max(V,[],2)-min(V,[],2),q,100*q/22,power,e, ...
    'VariableNames',{'time_s','I_A','Vpack_BMS_V','Vpack_INA_V','Vsum_V','Vmin_V','Vmax_V','DeltaV_V','Qout_Ah','SOC_decrease_nominal_pct','P_W','E_Wh'});
writetable([D A(:,{'V1_V','V2_V','V3_V','V4_V','V5_V','V6_V'})],fullfile(outDir,'replay_analysis.csv'));
plotSave(t/60,V,'Six measured cell voltages','Voltage (V)','Vcells',compose('Cell %d',1:6));
plotSave(t/60,[A.Vpack_BMS_V A.Vpack_INA_V],'Pack measurement comparison','Voltage (V)','Vpack',{'BMS','INA226'});
plotSave(t/60,D.DeltaV_V*1000,'Cell voltage spread','Spread (mV)','DeltaV',{});
plotSave(t/60,I,'Measured discharge current','Current (A)','Current',{});
plotSave(t/60,q,'Discharged capacity','Capacity (Ah)','Capacity',{});
plotSave(t/60,power,'Power at INA measurement point','Power (W)','Power',{});
plotSave(t/60,e,'Energy at INA measurement point','Energy (Wh)','Energy',{});
plotSave(t/60,D.SOC_decrease_nominal_pct,'Nominal SOC decrease (not absolute SOC)','Decrease (percentage points)','SOC_decrease',{});
% Event is observed, not simulated BMS firmware. First post-load sample only.
k=height(A); assert(F.timestamp_ms(k)==A.timestamp_ms(end) && F.I_A(k+1)<1,'Event mismatch');
VF=F{:,{'V1_V','V2_V','V3_V','V4_V','V5_V','V6_V'}};
pre=k; post=k+1; dt=(F.timestamp_ms(post)-F.timestamp_ms(pre))/1000; di=F.I_A(pre)-F.I_A(post);
r=1000*(VF(post,:)-VF(pre,:))/di;
R=table((1:6)',VF(pre,:)',VF(post,:)',r',repmat(dt,6,1),'VariableNames',{'Cell','V_before_V','V_after_V','R_apparent_mOhm','Sample_gap_s'});
writetable(R,fullfile(outDir,'apparent_resistance.csv'));
sel=F.time_s>=F.time_s(post)-30; eventT=F.time_s(sel)-F.time_s(post);
f=figure('Color','w'); tiledlayout(2,1); nexttile;plot(eventT,F.I_A(sel),'LineWidth',1.5);grid on;ylabel('Current (A)');xline(0,'--');
nexttile;plot(eventT,VF(sel,:),'LineWidth',1.3);grid on;ylabel('Cell voltage (V)');xlabel('Time relative to observed unload (s)');xline(0,'--');legend(compose('Cell %d',1:6),'Location','best');
sgtitle('Measured unloading event - cause not established');exportgraphics(f,fullfile(outDir,'unload_event.png'),'Resolution',300);
fprintf('Replay complete: %s\nDuration %.3f s; mean current %.4f A; Q %.5f Ah; E %.5f Wh\n',mdl,t(end),mean(I),q(end),e(end));disp(R);
    function blk(path,name,pos,varargin)
        add_block(['simulink/' path],[mdl '/' name],'Position',pos,varargin{:});
    end
    function wire(a,b)
        add_line(mdl,a,b,'autorouting','on');
    end
    function plotSave(x,y,ttl,yl,name,leg)
        fig=figure('Name',name,'Color','w');plot(x,y,'LineWidth',1.4);grid on;xlabel('Time (min)');ylabel(yl);title({ttl,'Measured replay - not predictive validation'});
        if ~isempty(leg),legend(leg,'Location','best');end
        exportgraphics(fig,fullfile(outDir,[name '.png']),'Resolution',300);
    end
end
