function mdl = build_discharge_rint_v5
% Rint sensitivity diagnostic, NOT independent validation.
% Source: measured V4 discharge and illustrative V3 OCV.
base=fileparts(mfilename('fullpath'));
A=readtable(fullfile(base,'replay_analysis.csv'));
O=readtable(fullfile(base,'OCV_used.csv'));
R=readtable(fullfile(base,'apparent_resistance.csv'));
t=A.time_s(:); t=t-t(1); I=A.I_A(:); V=A.Vpack_BMS_V(:);
zBP=O.SOC(:)'; vBP=O.OCV_pack_V(:)'; Qeff=22;
Rs=[0.024,sum(R.R_apparent_mOhm)/1000];
assert(all(isfinite([t;I;V])) && all(diff(t)>0) && all(I>=0) && all(V>0),'Invalid measured data');
assert(all(diff(zBP)>0) && all(diff(vBP)>0),'OCV table must be strictly increasing for initial inversion');
q=cumtrapz(t,I)/3600;
for k=1:2
    target=V(1)+I(1)*Rs(k);
    assert(target>=vBP(1) && target<=vBP(end),'Initial voltage is outside illustrative OCV range');
    z0(k)=interp1(vBP,zBP,target,'linear'); %#ok<AGROW>
    idx{k}=find(z0(k)-q/Qeff>=zBP(1)); %#ok<AGROW>
    assert(numel(idx{k})>=2,'Insufficient SOC domain');
end
root='Rint_Discharge_V5_Sensitivity'; mdl=root; n=1;
while bdIsLoaded(mdl) || exist([mdl '.slx'],'file') || exist([mdl '.mdl'],'file') || isfolder([mdl '_results'])
    mdl=sprintf('%s_v%d',root,n); n=n+1;
end
outDir=fullfile(pwd,[mdl '_results']); mkdir(outDir);
load_system('simulink'); new_system(mdl); mw=get_param(mdl,'ModelWorkspace');
assignin(mw,'I_profile',[t I]); assignin(mw,'V_measured',[t V]);
assignin(mw,'SOC_BP',zBP); assignin(mw,'OCV_BP',vBP); assignin(mw,'Qeff',Qeff);
assignin(mw,'SOC_initial',z0(1)); assignin(mw,'Rpack',Rs(1));
set_param(mdl,'SolverType','Variable-step','Solver','ode45','MaxStep','0.5','RelTol','1e-7','StopTime',num2str(t(idx{1}(end)),17),'ReturnWorkspaceOutputs','on');
b('Sources/From Workspace','Measured current',[20 100 130 135],'VariableName','I_profile','SampleTime','0','Interpolate','on');
b('Math Operations/Gain','SOC rate',[180 35 285 75],'Gain','-1/(3600*Qeff)');
b('Continuous/Integrator','SOC',[330 35 370 75],'InitialCondition','SOC_initial');
b('Lookup Tables/1-D Lookup Table','Illustrative OCV',[425 30 550 80],'BreakpointsForDimension1','SOC_BP','Table','OCV_BP','InterpMethod','Linear point-slope','ExtrapMethod','Clip');
b('Math Operations/Gain','Ohmic drop',[180 140 285 180],'Gain','Rpack');
b('Math Operations/Sum','Predicted voltage',[610 95 645 135],'Inputs','+-');
b('Sources/From Workspace','Measured BMS voltage',[425 215 550 250],'VariableName','V_measured','SampleTime','0','Interpolate','on');
b('Math Operations/Sum','Residual',[705 170 740 210],'Inputs','+-');
b('Signal Routing/Mux','Voltage pair',[760 80 765 125],'Inputs','2');
b('Sinks/Scope','Compare voltage',[815 85 875 120]);
w('Measured current/1','SOC rate/1'); w('SOC rate/1','SOC/1'); w('SOC/1','Illustrative OCV/1');
w('Measured current/1','Ohmic drop/1'); w('Illustrative OCV/1','Predicted voltage/1'); w('Ohmic drop/1','Predicted voltage/2');
w('Predicted voltage/1','Residual/1'); w('Measured BMS voltage/1','Residual/2');
w('Predicted voltage/1','Voltage pair/1'); w('Measured BMS voltage/1','Voltage pair/2'); w('Voltage pair/1','Compare voltage/1');
blocks={'SOC','Predicted voltage','Residual'}; vars={'SOC_sim','V_sim','Residual_V'};
for j=1:3
    b('Sinks/To Workspace',['Log ' vars{j}],[930 35+75*j 1045 65+75*j],'VariableName',vars{j},'SaveFormat','Timeseries');
    w([blocks{j} '/1'],['Log ' vars{j} '/1']);
end
save_system(mdl,[mdl '.slx']);
results=cell(2,1); M=zeros(2,10); E=nan(numel(t),2); pred=E;
for k=1:2
    ix=idx{k}; tk=t(ix); stopT=tk(end);
    si=Simulink.SimulationInput(mdl);
    si=si.setVariable('Rpack',Rs(k),'Workspace',mdl);
    si=si.setVariable('SOC_initial',z0(k),'Workspace',mdl);
    si=si.setModelParameter('StopTime',num2str(stopT,17));
    so=sim(si); X=so.get('V_sim'); Z=so.get('SOC_sim');
    [tx,ixx]=unique(X.Time(:),'last'); xv=X.Data(:); xv=xv(ixx);
    [tz,izz]=unique(Z.Time(:),'last'); zv=Z.Data(:); zv=zv(izz);
    vs=interp1(tx,xv,tk,'linear'); zs=interp1(tz,zv,tk,'linear');
    assert(all(isfinite([vs;zs])),'Unexpected log time coverage');
    e=vs-V(ix); E(ix,k)=e; pred(ix,k)=vs;
    U=table(tk,I(ix),V(ix),vs,zs,e,'VariableNames',{'time_s','I_A','V_BMS_V','V_sim_V','SOC_assumed','error_V'});
    results{k}=U; writetable(U,fullfile(outDir,sprintf('scenario_%d.csv',k)));
    M(k,:)=[Rs(k),z0(k)*100,tk(end)/60,numel(tk),100*numel(tk)/numel(t),sqrt(mean(e.^2)),mean(abs(e)),100*mean(abs(e./V(ix))),mean(e),vs(end)];
end
S=array2table(M,'VariableNames',{'R_ohm','SOC0_assumed_pct','Duration_min','N','Coverage_pct','RMSE_V','MAE_V','MAPE_pct','Bias_V','Vsim_end_V'});
disp(S); writetable(S,fullfile(outDir,'metrics_available_domain.csv'));
common=all(isfinite(E),2); ec=E(common,:); vc=V(common);
C=table(Rs(:),repmat(sum(common),2,1),sqrt(mean(ec.^2,1))',mean(abs(ec),1)',100*mean(abs(ec./vc),1)',mean(ec,1)', 'VariableNames',{'R_ohm','N','RMSE_V','MAE_V','MAPE_pct','Bias_V'});
disp(C); writetable(C,fullfile(outDir,'metrics_common_interval.csv'));
U=table(t,I,V,pred(:,1),pred(:,2),E(:,1),E(:,2),'VariableNames',{'time_s','I_A','V_BMS_V','V_24mOhm','V_Rapp','error_24mOhm','error_Rapp'}); writetable(U,fullfile(outDir,'comparison.csv'));
fig=figure('Color','w'); plot(t/60,V,'k',t/60,pred(:,1),'--',t/60,pred(:,2),'-.','LineWidth',1.5); grid on; xlabel('Time (min)'); ylabel('Pack voltage (V)'); legend('Measured BMS','24 mOhm','181 mOhm apparent','Location','best'); title({'Rint sensitivity: voltage comparison','Illustrative OCV; initial voltage matched; NOT independent validation'}); exportgraphics(fig,fullfile(outDir,'Voltage_comparison.png'),'Resolution',300);
fig=figure('Color','w'); plot(t/60,E,'LineWidth',1.5); grid on; yline(0); xlabel('Time (min)'); ylabel('Predicted minus measured (V)'); legend('24 mOhm','181 mOhm apparent','Location','best'); title({'Residual comparison','Sensitivity only - unequal coverage'}); exportgraphics(fig,fullfile(outDir,'Residuals.png'),'Resolution',300);
fig=figure('Color','w'); hold on; for k=1:2, plot(results{k}.time_s/60,100*results{k}.SOC_assumed,'LineWidth',1.5); end; grid on; xlabel('Time (min)'); ylabel('Assumed model SOC (%)'); legend('24 mOhm','181 mOhm apparent','Location','best'); title({'Model SOC sensitivity','Not measured SOC; truncated at lookup domain'}); exportgraphics(fig,fullfile(outDir,'SOC_sensitivity.png'),'Resolution',300);
fid=fopen(fullfile(outDir,'LIMITATIONS.txt'),'w'); fprintf(fid,'Illustrative OCV, nominal 22 Ah, initial SOC obtained by inverse lookup of first loaded BMS voltage + I*R. Not measured SOC. Apparent resistance is estimated using unloading from same record and includes recovery; not pure ohmic resistance or independent validation. Model predictions stop at last measured sample in SOC domain; no extrapolation. Domain end is not BMS cutoff. Metrics on available and common samples are separate.\n'); fclose(fid);
open_system(mdl); set_param(mdl,'ZoomFactor','FitSystem'); fprintf('Saved %s.slx; results: %s\n',mdl,outDir);
    function b(lib,name,pos,varargin)
        add_block(['simulink/' lib],[mdl '/' name],'Position',pos,varargin{:});
    end
    function w(src,dst)
        add_line(mdl,src,dst,'autorouting','on');
    end
end
