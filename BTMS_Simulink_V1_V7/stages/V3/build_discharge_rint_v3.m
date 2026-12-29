function mdl = build_discharge_rint_v3(ocvFile,Qeff,z0,Rpack,actualFile)
% Rint + SOC + OCV pack, report revision (7), section 3.2.5.
% build_discharge_rint_v3() runs ILLUSTRATIVE OCV, NOT experimental data.
% build_discharge_rint_v3('OCV_pack.csv',22,1,0.024)
% build_discharge_rint_v3('OCV_pack.csv',22,1,0.024,'discharge.csv')
% OCV CSV: SOC (fraction 0..1), OCV_pack_V (rested pack voltage).
% Discharge CSV: time_s, I_A (positive discharge), Vpack_V.
% For experimental comparison, supply independently identified parameters.
if nargin<1 || isempty(ocvFile), ocvFile='demo'; end
if nargin<2, Qeff=22; end
if nargin<3, z0=1; end
if nargin<4, Rpack=0.024; end
if nargin<5, actualFile=''; end
validateattributes(Qeff,{'numeric'},{'scalar','real','finite','positive'});
validateattributes(z0,{'numeric'},{'scalar','real','finite','>',0,'<=',1});
validateattributes(Rpack,{'numeric'},{'scalar','real','finite','nonnegative'});
isDemo=strcmpi(ocvFile,'demo');
if isDemo
    % Illustrative values only, NOT fitted to LF22K or actual pack.
    zBP=[0 .05 .1 .2 .3 .4 .5 .6 .7 .8 .9 .95 1];
    vBP=6*[2.50 3.00 3.15 3.22 3.25 3.27 3.29 3.30 3.31 3.32 3.34 3.38 3.45];
    baseName='Rint_Discharge_6S_V3_DEMO';
    provenance='ILLUSTRATIVE OCV - NOT VALIDATED';
    assert(isempty(actualFile),'Use independently characterized OCV for experimental comparison.');
    warning('DEMO OCV is illustrative only. Do not report as measured or validated.');
else
    T=readtable(ocvFile);
    assert(all(ismember({'SOC','OCV_pack_V'},T.Properties.VariableNames)), ...
        'OCV CSV requires SOC and OCV_pack_V.');
    [zBP,ix]=sort(T.SOC(:)); vBP=T.OCV_pack_V(ix);
    zBP=zBP(:)'; vBP=vBP(:)';
    baseName='Rint_Discharge_6S_V3_OCV';
    provenance='User-supplied OCV - validation not established';
end
assert(numel(zBP)>=2 && all(isfinite(zBP)) && all(isfinite(vBP)) && ...
    all(diff(zBP)>0) && all(zBP>=0 & zBP<=1) && all(vBP>0), 'Invalid OCV table.');
assert(z0>zBP(1) && z0<=zBP(end),'Initial SOC outside usable OCV domain.');
if ~isempty(actualFile)
    A=readtable(actualFile);
    assert(all(ismember({'time_s','I_A','Vpack_V'},A.Properties.VariableNames)), ...
        'Discharge CSV requires time_s, I_A and Vpack_V.');
    tA=A.time_s(:); iA=A.I_A(:); vA=A.Vpack_V(:);
    assert(numel(tA)>=2 && all(isfinite([tA;iA;vA])) && all(diff(tA)>0) && ...
        all(iA>=0) && all(vA>0),'Invalid experimental samples. Time must increase; discharge current positive.');
    tA=tA-tA(1);
end
mdl=baseName; n=1;
while bdIsLoaded(mdl) || exist([mdl '.slx'],'file') || exist([mdl '.mdl'],'file') || isfolder([mdl '_results'])
    mdl=sprintf('%s_v%d',baseName,n); n=n+1;
end
outDir=fullfile(pwd,[mdl '_results']); mkdir(outDir);
fprintf('Building %s\n',mdl);
load_system('simulink'); new_system(mdl);
mw=get_param(mdl,'ModelWorkspace');
assignin(mw,'I_profile',[0 8.8;1500 8.8]);
assignin(mw,'Qeff',Qeff); assignin(mw,'SOC_initial',z0);
assignin(mw,'Rpack',Rpack); assignin(mw,'SOC_min',zBP(1));
assignin(mw,'SOC_BP',zBP); assignin(mw,'OCV_BP',vBP);
set_param(mdl,'SolverType','Variable-step','Solver','ode45', ...
    'StopTime','1500','MaxStep','1','RelTol','1e-6','ReturnWorkspaceOutputs','on');
blk('Sources/From Workspace','Current',[25 135 125 170],'VariableName','I_profile','SampleTime','0','Interpolate','on');
blk('Math Operations/Gain','SOC rate',[180 35 290 75],'Gain','-1/(3600*Qeff)');
blk('Continuous/Integrator','SOC',[340 35 380 75],'InitialCondition','SOC_initial');
blk('Math Operations/Gain','Ohmic drop',[180 135 290 175],'Gain','Rpack');
blk('Math Operations/Gain','Ah rate',[180 235 290 275],'Gain','1/3600');
blk('Continuous/Integrator','Capacity Ah',[340 235 380 275]);
blk('Lookup Tables/1-D Lookup Table','OCV pack',[450 35 570 80], ...
    'BreakpointsForDimension1','SOC_BP','Table','OCV_BP', ...
    'InterpMethod','Linear point-slope','ExtrapMethod','Clip');
blk('Math Operations/Sum','Terminal voltage',[640 100 675 140],'Inputs','+-');
blk('Math Operations/Product','Power',[735 180 775 220]);
blk('Math Operations/Gain','Wh rate',[825 180 900 220],'Gain','1/3600');
blk('Continuous/Integrator','Energy Wh',[950 180 990 220]);
blk('Sources/Constant','SOC lower bound',[340 350 420 380],'Value','SOC_min');
blk('Logic and Bit Operations/Relational Operator','Domain limit',[480 320 530 360],'Operator','<=');
blk('Sinks/Stop Simulation','Stop at domain',[585 320 640 360]);
wire('Current/1','SOC rate/1'); wire('SOC rate/1','SOC/1');
wire('Current/1','Ohmic drop/1'); wire('Current/1','Ah rate/1');
wire('Ah rate/1','Capacity Ah/1'); wire('SOC/1','OCV pack/1');
wire('OCV pack/1','Terminal voltage/1'); wire('Ohmic drop/1','Terminal voltage/2');
wire('Terminal voltage/1','Power/1'); wire('Current/1','Power/2');
wire('Power/1','Wh rate/1'); wire('Wh rate/1','Energy Wh/1');
wire('SOC/1','Domain limit/1'); wire('SOC lower bound/1','Domain limit/2');
wire('Domain limit/1','Stop at domain/1');
sig={'Current','SOC','Ohmic drop','Capacity Ah','OCV pack','Terminal voltage','Power','Energy Wh'};
vars={'I_A','SOC','Vdrop_V','Qout_Ah','OCV_V','Vpack_V','P_W','E_Wh'};
labels={'Discharge current (A)','SOC (%)','Ohmic voltage drop (V)','Discharged capacity (Ah)', ...
    'Open-circuit voltage (V)','Terminal pack voltage (V)','Discharge power (W)','Discharged energy (Wh)'};
for j=1:numel(sig)
    y=20+65*(j-1);
    blk('Sinks/To Workspace',['Log ' vars{j}],[1100 y 1210 y+30], ...
        'VariableName',vars{j},'SaveFormat','Timeseries');
    wire([sig{j} '/1'],['Log ' vars{j} '/1']);
    blk('Sinks/Scope',['Scope ' vars{j}],[1270 y 1330 y+30]);
    wire([sig{j} '/1'],['Scope ' vars{j} '/1']);
end
% Save the diagram before any simulation, including provenance in model name.
save_system(mdl,[mdl '.slx']); open_system(mdl); set_param(mdl,'ZoomFactor','FitSystem');
meta=fopen(fullfile(outDir,'PARAMETERS.txt'),'w');
fprintf(meta,'%s\nOCV source: %s\nQeff_Ah=%.9g\nSOC_initial=%.9g\nRpack_ohm=%.9g\n', ...
    provenance,char(ocvFile),Qeff,z0,Rpack);
fprintf(meta,'Rint model excludes polarization, hysteresis, thermal effects, individual cell and JK BMS dynamics.\n');
fprintf(meta,'SOC domain stop is not a BMS cutoff. Nominal C-rate uses 22 Ah.\n');
fclose(meta);
writetable(table(zBP(:),vBP(:),'VariableNames',{'SOC','OCV_pack_V'}),fullfile(outDir,'OCV_used.csv'));
Ilist=[8.8 13.2 17.6]; results=cell(1,3); S=zeros(3,9);
for k=1:3
    U=runCase([0 Ilist(k);1500 Ilist(k)],1500);
    results{k}=U;
    writetable(U,fullfile(outDir,sprintf('scenario_%gA.csv',Ilist(k))));
    S(k,:)=[Ilist(k)/22,Ilist(k),U.time_s(end),100*U.SOC(end),U.Qout_Ah(end), ...
        U.Vdrop_V(end),U.Vpack_V(end),U.P_W(end),U.E_Wh(end)];
    fprintf('%.1f A: t=%.2f s, SOC=%.3f%%, Vpack=%.4f V\n',Ilist(k),U.time_s(end),100*U.SOC(end),U.Vpack_V(end));
end
summary=array2table(S,'VariableNames',{'C_rate','I_A','Duration_s','SOC_end_pct','Qout_Ah','Vdrop_V','Vpack_end_V','P_end_W','E_Wh'});
disp(summary); writetable(summary,fullfile(outDir,'summary.csv'));
for j=1:numel(vars)
    fig=figure('Name',vars{j},'Color','w'); hold on; grid on;
    for k=1:3
        U=results{k}; y=U.(vars{j}); if j==2, y=100*y; end
        plot(U.time_s/60,y,'LineWidth',1.6);
    end
    xlabel('Time (min)'); ylabel(labels{j}); title({labels{j},provenance},'Interpreter','none');
    legend('0.4C (8.8 A)','0.6C (13.2 A)','0.8C (17.6 A)','Location','best');
    exportgraphics(fig,fullfile(outDir,[vars{j} '.png']),'Resolution',300);
end
fig=figure('Name','OCV-SOC','Color','w'); plot(100*zBP,vBP,'o-','LineWidth',1.6); grid on;
xlabel('SOC (%)'); ylabel('Pack OCV (V)'); title({'OCV-SOC lookup',provenance},'Interpreter','none');
exportgraphics(fig,fullfile(outDir,'OCV_SOC.png'),'Resolution',300);
if ~isempty(actualFile)
    stopT=min(tA(end),9000);
    U=runCase([tA iA],stopT);
    writetable(U,fullfile(outDir,'replay_simulation.csv'));
    [tu,ix]=unique(U.time_s,'last');
    assert(numel(tu)>=2,'Replay stopped before useful comparison.');
    keep=tA>=tu(1) & tA<=tu(end);
    tv=tA(keep); measured=vA(keep); simulated=interp1(tu,U.Vpack_V(ix),tv,'linear');
    assert(numel(tv)>=2,'Insufficient common samples for comparison.');
    err=simulated-measured;
    C=table(tv,iA(keep),measured,simulated,err,'VariableNames',{'time_s','I_A','Vactual_V','Vsim_V','error_V'});
    writetable(C,fullfile(outDir,'comparison.csv'));
    M=table(numel(tv),sqrt(mean(err.^2)),mean(abs(err)),mean(abs(err./measured))*100,mean(err), ...
        'VariableNames',{'N','RMSE_V','MAE_V','MAPE_pct','Bias_V'});
    disp(M); writetable(M,fullfile(outDir,'comparison_metrics.csv'));
    fig=figure('Name','Experimental comparison','Color','w');
    plot(tv/60,measured,'k',tv/60,simulated,'--','LineWidth',1.5); grid on;
    xlabel('Time (min)'); ylabel('Pack terminal voltage (V)');
    title('Experimental comparison - verify independent parameters and conditions'); legend('Measured','Simulated','Location','best');
    exportgraphics(fig,fullfile(outDir,'comparison.png'),'Resolution',300);
end
fprintf('Saved model: %s.slx\nResults: %s\n',mdl,outDir);
    function U=runCase(profile,stopT)
        si=Simulink.SimulationInput(mdl);
        si=si.setVariable('I_profile',profile,'Workspace',mdl);
        si=si.setModelParameter('StopTime',num2str(stopT,17));
        so=sim(si);
        X=so.get('SOC'); t=X.Time(:);
        U=table(t,'VariableNames',{'time_s'});
        for jj=1:numel(vars)
            X=so.get(vars{jj}); tx=X.Time(:); y=X.Data(:);
            if isequal(tx,t)
                U.(vars{jj})=y;
            else
                [tx,ix]=unique(tx,'last');
                assert(numel(tx)>=2 && t(1)>=tx(1) && t(end)<=tx(end),'Incompatible logging time range.');
                U.(vars{jj})=interp1(tx,y(ix),t,'linear');
            end
        end
        % No extrapolation: discard samples past the SOC lookup domain.
        U=U(U.SOC>=zBP(1)-1e-9 & U.SOC<=zBP(end)+1e-9,:);
        assert(~isempty(U),'No samples inside SOC domain.');
    end
    function blk(lib,name,pos,varargin)
        add_block(['simulink/' lib],[mdl '/' name],'Position',pos,varargin{:});
    end
    function wire(src,dst)
        add_line(mdl,src,dst,'autorouting','on');
    end
end
