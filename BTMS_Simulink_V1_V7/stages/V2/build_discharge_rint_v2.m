function mdl = build_discharge_rint_v2(ocvFile,Qeff,z0,Rpack)
% Build a Simulink model following revised report (7), section 3.2.5.6.
% No fabricated OCV. Without a CSV, only SOC, Ah and resistive drop run.
% CSV columns: SOC (0..1), OCV_pack_V (V), from rested PACK measurements.
% Usage: build_discharge_rint_v2
%        build_discharge_rint_v2('OCV_pack.csv',22,1,0.024)
% Defaults are theoretical assumptions, not identified cell parameters.
if nargin<1, ocvFile=''; end
if nargin<2, Qeff=22; end
if nargin<3, z0=1; end
if nargin<4, Rpack=0.024; end
validateattributes(Qeff,{'numeric'},{'scalar','real','finite','positive'});
validateattributes(z0,{'numeric'},{'scalar','real','finite','>=',0,'<=',1});
validateattributes(Rpack,{'numeric'},{'scalar','real','finite','nonnegative'});
fullModel = ~isempty(ocvFile);
if fullModel
    T=readtable(ocvFile);
    assert(all(ismember({'SOC','OCV_pack_V'},T.Properties.VariableNames)), ...
        'CSV must contain SOC and OCV_pack_V.');
    [zBP,idx]=sort(T.SOC(:)); vBP=T.OCV_pack_V(idx);
    assert(numel(zBP)>=2 && all(isfinite(zBP)) && all(isfinite(vBP)) && ...
        all(diff(zBP)>0) && all(zBP>=0 & zBP<=1) && all(vBP>0), ...
        'OCV table is invalid. SOC must be unique and between 0 and 1.');
    assert(z0>zBP(1) && z0<=zBP(end),'Initial SOC outside usable OCV domain.');
    zMin=zBP(1);
    mdl='Rint_V2_6S_OCV';
else
    zMin=0;
    assert(z0>zMin,'Initial SOC must be greater than zero.');
    mdl='Rint_V2_6S_Theory';
end
% Preserve existing models and scenario output files by choosing a new name.
baseName = mdl;
counter = 1;
while bdIsLoaded(mdl) || isfile([mdl '.slx']) || ...
        exist([mdl '.slx'],'file') ~= 0 || ...
        exist([mdl '.mdl'],'file') ~= 0 || ...
        ~isempty(dir([mdl '_*A.csv']))
    mdl = sprintf('%s_v%d',baseName,counter);
    counter = counter + 1;
end
fprintf('Building model: %s\n',mdl);
load_system('simulink'); new_system(mdl); open_system(mdl);
mw=get_param(mdl,'ModelWorkspace');
assignin(mw,'I_discharge',8.8); assignin(mw,'Qeff',Qeff);
assignin(mw,'SOC_initial',z0); assignin(mw,'Rpack',Rpack);
assignin(mw,'SOC_min',zMin);
if fullModel
    assignin(mw,'SOC_BP',zBP'); assignin(mw,'OCV_BP',vBP');
end
set_param(mdl,'SolverType','Variable-step','Solver','ode45', ...
    'StopTime','1500','MaxStep','1','RelTol','1e-6','ReturnWorkspaceOutputs','on');
blk('Sources/Constant','Current',[30 110 105 145],'Value','I_discharge','SampleTime','0');
blk('Math Operations/Gain','SOC rate',[155 35 265 75],'Gain','-1/(3600*Qeff)');
blk('Continuous/Integrator','SOC',[310 35 350 75],'InitialCondition','SOC_initial');
blk('Math Operations/Gain','Ohmic drop',[155 120 265 160],'Gain','Rpack');
blk('Math Operations/Gain','Ah rate',[155 210 265 250],'Gain','1/3600');
blk('Continuous/Integrator','Capacity Ah',[310 210 350 250]);
blk('Sources/Constant','SOC lower bound',[295 305 365 335],'Value','SOC_min');
blk('Logic and Bit Operations/Relational Operator','Domain limit',[420 280 470 320],'Operator','<=');
blk('Sinks/Stop Simulation','Stop at domain',[515 280 570 320]);
wire('Current/1','SOC rate/1'); wire('SOC rate/1','SOC/1');
wire('Current/1','Ohmic drop/1'); wire('Current/1','Ah rate/1');
wire('Ah rate/1','Capacity Ah/1'); wire('SOC/1','Domain limit/1');
wire('SOC lower bound/1','Domain limit/2'); wire('Domain limit/1','Stop at domain/1');
if fullModel
    blk('Lookup Tables/1-D Lookup Table','OCV pack',[410 30 530 80], ...
        'BreakpointsForDimension1','SOC_BP','Table','OCV_BP', ...
        'InterpMethod','Linear point-slope','ExtrapMethod','Clip');
    blk('Math Operations/Sum','Terminal voltage',[600 55 630 105],'Inputs','+-');
    blk('Math Operations/Product','Power',[690 135 730 175]);
    blk('Math Operations/Gain','Wh rate',[770 135 835 175],'Gain','1/3600');
    blk('Continuous/Integrator','Energy Wh',[865 135 905 175]);
    wire('SOC/1','OCV pack/1'); wire('OCV pack/1','Terminal voltage/1');
    wire('Ohmic drop/1','Terminal voltage/2'); wire('Terminal voltage/1','Power/1');
    wire('Current/1','Power/2'); wire('Power/1','Wh rate/1'); wire('Wh rate/1','Energy Wh/1');
    sig={'Current','SOC','Ohmic drop','Capacity Ah','OCV pack','Terminal voltage','Power','Energy Wh'};
    vars={'I_A','SOC','Vdrop_V','Qout_Ah','OCV_V','Vpack_V','P_W','E_Wh'};
else
    sig={'Current','SOC','Ohmic drop','Capacity Ah'};
    vars={'I_A','SOC','Vdrop_V','Qout_Ah'};
end
for j=1:numel(sig)
    y=30+65*(j-1);
    blk('Sinks/To Workspace',['Log ' vars{j}],[1020 y 1130 y+30], ...
        'VariableName',vars{j},'SaveFormat','Timeseries');
    wire([sig{j} '/1'],['Log ' vars{j} '/1']);
    blk('Sinks/Scope',['Scope ' vars{j}],[1180 y 1240 y+30]);
    wire([sig{j} '/1'],['Scope ' vars{j} '/1']);
end
save_system(mdl,[mdl '.slx']);
% Run independent scenarios; only model inputs change between runs.
Ilist=[8.8 13.2 17.6]; results=cell(1,3);
for k=1:3
    si=Simulink.SimulationInput(mdl);
    si=si.setVariable('I_discharge',Ilist(k),'Workspace',mdl);
    so=sim(si);
    A=so.get('I_A'); t=A.Time(:);
    U=table(t,A.Data(:),'VariableNames',{'time_s','I_A'});
    for j=2:numel(vars)
        X=so.get(vars{j});
        % All signals are logged on the same major solver steps.
        assert(isequal(X.Time(:),t),'Signal logging timestamps differ.');
        U.(vars{j})=X.Data(:);
    end
    results{k}=U;
    writetable(U,sprintf('%s_%gA.csv',mdl,Ilist(k)));
end
for j=2:numel(vars)
    figure('Name',vars{j}); hold on; grid on;
    for k=1:3
        U=results{k}; plot(U.time_s,U.(vars{j}),'LineWidth',1.4);
    end
    xlabel('Time (s)'); ylabel(vars{j},'Interpreter','none');
    title(['Rint scenario: ' vars{j}],'Interpreter','none');
    legend('0.4C (8.8A)','0.6C (13.2A)','0.8C (17.6A)','Location','best');
end
fprintf('Created %s.slx. Scenario CSVs exported.\n',mdl);
if ~fullModel
    fprintf('No OCV data: terminal voltage, power and energy intentionally omitted.\n');
end
    function blk(lib,name,pos,varargin)
        add_block(['simulink/' lib],[mdl '/' name],'Position',pos,varargin{:});
    end
    function wire(src,dst)
        add_line(mdl,src,dst,'autorouting','on');
    end
end
