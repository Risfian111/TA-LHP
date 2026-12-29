function mdl = build_discharge_v6
% Six-cell empirical discharge model. NOT OCV/SOC identification or Rint validation.
base=fileparts(mfilename('fullpath'));
L=readtable(fullfile(base,'empirical_lut.csv'));
qBP=L.Q_Ah(:)'; dVLUT=L{:,2:7}';
assert(all(diff(qBP)>0) && all(isfinite(dVLUT(:))),'Invalid LUT');
keys={'cell2','cell4'}; data=cell(2,1); stopT=zeros(2,1);
for k=1:2
    T=readtable(fullfile(base,['test_' keys{k} '.csv']));
    assert(all(diff(T.time_s)>0) && all(T.I_A>0),'Invalid test profile');
    q=cumtrapz(T.time_s,T.I_A)/3600;
    T=T(q<=qBP(end),:); assert(height(T)>1,'No common domain');
    data{k}=T; stopT(k)=T.time_s(end);
end
root='BTMS_V6_6Cell_Empirical'; mdl=root; k=1;
while bdIsLoaded(mdl) || exist([mdl '.slx'],'file') || exist([mdl '.mdl'],'file') || isfolder([mdl '_results'])
    mdl=sprintf('%s_v%d',root,k); k=k+1;
end
outDir=fullfile(pwd,[mdl '_results']); mkdir(outDir);
load_system('simulink'); new_system(mdl); mw=get_param(mdl,'ModelWorkspace');
T=data{1}; assignin(mw,'I_profile',[T.time_s T.I_A]);
assignin(mw,'V_initial',T{1,4:9}); assignin(mw,'Q_BP',qBP); assignin(mw,'dV_LUT',dVLUT);
assignin(mw,'V_measured',[T.time_s sum(T{:,4:9},2)]);
set_param(mdl,'SolverType','Variable-step','Solver','ode45','MaxStep','0.5','RelTol','1e-7','StopTime',num2str(stopT(1),17),'ReturnWorkspaceOutputs','on');
b('Sources/From Workspace','Measured current',[20 250 135 285],'VariableName','I_profile','SampleTime','0','Interpolate','on');
b('Math Operations/Gain','Ah rate',[180 245 255 290],'Gain','1/3600');
b('Continuous/Integrator','Discharged Ah',[295 245 335 290],'InitialCondition','0');
w('Measured current/1','Ah rate/1'); w('Ah rate/1','Discharged Ah/1');
b('Math Operations/Sum','Pack sum',[775 250 815 390],'Inputs','++++++');
b('Signal Routing/Mux','Six cell vector',[775 20 785 200],'Inputs','6');
b('Sinks/To Workspace','Log six cells',[860 70 980 100],'VariableName','Vcells_sim','SaveFormat','Timeseries');
b('Sinks/Scope','Six cell scope',[860 125 920 160]);
w('Six cell vector/1','Log six cells/1');w('Six cell vector/1','Six cell scope/1');
for j=1:6
    y=30+(j-1)*95; name=sprintf('Cell %d',j);
    add_block('built-in/Subsystem',[mdl '/' name],'Position',[440 y 675 y+65]);
    sub=[mdl '/' name];
    add_block('built-in/Inport',[sub '/Q_Ah'],'Position',[25 65 55 79]);
    add_block('simulink/Lookup Tables/1-D Lookup Table',[sub '/Empirical delta V'],'Position',[105 45 230 95],'BreakpointsForDimension1','Q_BP','Table',sprintf('dV_LUT(%d,:)',j),'InterpMethod','Linear point-slope','ExtrapMethod','Clip');
    add_block('simulink/Sources/Constant',[sub '/Initial voltage'],'Position',[105 130 230 165],'Value',sprintf('V_initial(%d)',j));
    add_block('simulink/Math Operations/Sum',[sub '/Cell voltage'],'Position',[285 72 320 112],'Inputs','++');
    add_block('built-in/Outport',[sub '/V_cell'],'Position',[365 85 395 99]);
    add_line(sub,'Q_Ah/1','Empirical delta V/1');add_line(sub,'Empirical delta V/1','Cell voltage/1','autorouting','on');add_line(sub,'Initial voltage/1','Cell voltage/2','autorouting','on');add_line(sub,'Cell voltage/1','V_cell/1');
    w('Discharged Ah/1',[name '/1']);w([name '/1'],sprintf('Pack sum/%d',j));w([name '/1'],sprintf('Six cell vector/%d',j));
end
b('Sources/From Workspace','Measured pack',[775 450 900 480],'VariableName','V_measured','SampleTime','0','Interpolate','on');
b('Signal Routing/Mux','Pack comparison',[965 295 975 390],'Inputs','2');
b('Sinks/Scope','Pack scope',[1020 325 1080 365]);
w('Pack sum/1','Pack comparison/1');w('Measured pack/1','Pack comparison/2');w('Pack comparison/1','Pack scope/1');
b('Sinks/To Workspace','Log pack',[860 245 980 275],'VariableName','Vpack_sim','SaveFormat','Timeseries');w('Pack sum/1','Log pack/1');
save_system(mdl,[mdl '.slx']);
M=table();
for k=1:2
    T=data{k}; t=T.time_s; I=T.I_A; V=T{:,4:9}; actual=sum(V,2); q=cumtrapz(t,I)/3600;
    si=Simulink.SimulationInput(mdl);
    si=si.setVariable('I_profile',[t I],'Workspace',mdl);si=si.setVariable('V_initial',V(1,:),'Workspace',mdl);si=si.setVariable('V_measured',[t actual],'Workspace',mdl);
    si=si.setModelParameter('StopTime',num2str(t(end),17));
    so=sim(si); X=so.get('Vcells_sim'); [tx,ix]=unique(X.Time(:),'last'); xv=squeeze(X.Data);
    if size(xv,1)~=numel(X.Time), xv=xv'; end
    assert(size(xv,2)==6,'Unexpected cell log dimensions');
    pred=interp1(tx,xv(ix,:),t,'linear');assert(all(isfinite(pred(:))),'Incomplete simulation');
    E=pred-V; pack=sum(pred,2); ep=pack-actual;
    U=table(t,I,q,actual,pack,ep,'VariableNames',{'time_s','I_A','Q_Ah','Vpack_meas_sum','Vpack_pred','Error_pack_V'});
    for j=1:6
        U.(sprintf('V%d_meas',j))=V(:,j);U.(sprintf('V%d_pred',j))=pred(:,j);U.(sprintf('V%d_error',j))=E(:,j);
    end
    U.spread_meas_V=max(V,[],2)-min(V,[],2);U.spread_pred_V=max(pred,[],2)-min(pred,[],2);
    writetable(U,fullfile(outDir,[keys{k} '_comparison.csv']));
    err=[E ep]; Y=[V actual]; B=Y(1,:)-Y;
    R=table(repmat(string(keys{k}),7,1),["cell1";"cell2";"cell3";"cell4";"cell5";"cell6";"pack_sum"],repmat(height(T),7,1),sqrt(mean(err.^2,1))',mean(abs(err),1)',mean(err,1)',sqrt(mean(B.^2,1))','VariableNames',{'record','channel','N','RMSE_V','MAE_V','Bias_V','baseline_RMSE_V'});
    if isempty(M), M=R; else, M=[M;R]; end
    f=figure('Color','w');plot(t/60,actual,'k',t/60,pack,'--','LineWidth',1.5);grid on;xlabel('Time (min)');ylabel('Pack voltage (V)');legend('Measured cell sum','Empirical prediction','Location','best');title({['Pack comparison: ' keys{k}],'Initial cell voltages matched; not independent physical validation'});exportgraphics(f,fullfile(outDir,[keys{k} '_pack.png']),'Resolution',300);
    f=figure('Color','w');tiledlayout(3,2);for j=1:6,nexttile;plot(t/60,V(:,j),'k',t/60,pred(:,j),'--','LineWidth',1.2);grid on;title(sprintf('Cell %d',j));xlabel('Time (min)');ylabel('Voltage (V)');if j==1,legend('Measured','Empirical','Location','best');end;end;sgtitle(['Six-cell comparison: ' keys{k}]);exportgraphics(f,fullfile(outDir,[keys{k} '_cells.png']),'Resolution',300);
    f=figure('Color','w');plot(t/60,E,'LineWidth',1.2);grid on;yline(0);xlabel('Time (min)');ylabel('Prediction minus measurement (V)');legend(compose('Cell %d',1:6),'Location','best');title(['Cell residuals: ' keys{k}]);exportgraphics(f,fullfile(outDir,[keys{k} '_residuals.png']),'Resolution',300);
    f=figure('Color','w');plot(t/60,U.spread_meas_V*1000,'k',t/60,U.spread_pred_V*1000,'--','LineWidth',1.5);grid on;xlabel('Time (min)');ylabel('Cell voltage spread (mV)');legend('Measured','Empirical','Location','best');title(['Cell imbalance: ' keys{k}]);exportgraphics(f,fullfile(outDir,[keys{k} '_spread.png']),'Resolution',300);
end
writetable(M,fullfile(outDir,'metrics.csv'));disp(M);
copyfile(fullfile(base,'README.txt'),fullfile(outDir,'LIMITATIONS.txt'));
open_system(mdl);set_param(mdl,'ZoomFactor','FitSystem');fprintf('Saved %s.slx; results: %s\n',mdl,outDir);
    function b(lib,name,pos,varargin)
        add_block(['simulink/' lib],[mdl '/' name],'Position',pos,varargin{:});
    end
    function w(src,dst)
        add_line(mdl,src,dst,'autorouting','on');
    end
end
