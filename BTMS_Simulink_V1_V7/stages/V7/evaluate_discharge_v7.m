function results = evaluate_discharge_v7(UVP_V)
% Offline evaluation of cell monitoring, NOT a JK BMS simulation.
% No threshold by default. Supply verified configured cell UVP if known.
if nargin < 1, UVP_V = []; end
if ~isempty(UVP_V)
    validateattributes(UVP_V,{'numeric'},{'scalar','real','finite','positive'});
end
root = fileparts(mfilename('fullpath'));
base = fullfile(root,'V7_results'); out = base; k = 1;
while isfolder(out), out = sprintf('%s_%d',base,k); k=k+1; end
mkdir(out);
records = ["cell2";"cell4"];
N = numel(records);
summary = table(records,'VariableNames',{'Record'});
summary.Samples = zeros(N,1); summary.Duration_min = zeros(N,1);
summary.Pack_RMSE_V = zeros(N,1); summary.MinCell_RMSE_V = zeros(N,1);
summary.Spread_RMSE_mV = zeros(N,1);
summary.FinalMinMeasured_V = zeros(N,1); summary.FinalMinPredicted_V = zeros(N,1);
summary.FinalWeakCellMeasured = zeros(N,1); summary.FinalWeakCellPredicted = zeros(N,1);
summary.FinalSpreadMeasured_mV = zeros(N,1); summary.FinalSpreadPredicted_mV = zeros(N,1);
summary.WeakCellAgreement_pct = zeros(N,1);
summary.WeakCellStrictIndex_pct = zeros(N,1);
summary.MeasuredMinimumTieSamples = zeros(N,1);
if ~isempty(UVP_V)
    flags=table(records,repmat(UVP_V,N,1),'VariableNames',{'Record','Threshold_V'});
    flags.FirstMeasured_s=nan(N,1); flags.FirstPredicted_s=nan(N,1);
    flags.MeasuredBelowSamples=zeros(N,1); flags.PredictedBelowSamples=zeros(N,1);
    flags.FalseNegativeSamples=zeros(N,1); flags.FalsePositiveSamples=zeros(N,1);
end
for k=1:N
    T=readtable(fullfile(root, char(records(k)+"_comparison.csv")));
    t=T.time_s(:); M=zeros(height(T),6); P=M;
    for j=1:6
        M(:,j)=T.(sprintf('V%d_meas',j)); P(:,j)=T.(sprintf('V%d_pred',j));
    end
    assert(all(isfinite([t M P]),'all') && all(diff(t)>0),'Invalid data');
    [m,im]=min(M,[],2); [p,ip]=min(P,[],2);
    sm=1000*(max(M,[],2)-m); sp=1000*(max(P,[],2)-p);
    summary.Samples(k)=height(T); summary.Duration_min(k)=(t(end)-t(1))/60;
    summary.Pack_RMSE_V(k)=sqrt(mean((sum(P,2)-sum(M,2)).^2));
    summary.MinCell_RMSE_V(k)=sqrt(mean((p-m).^2));
    summary.Spread_RMSE_mV(k)=sqrt(mean((sp-sm).^2));
    summary.FinalMinMeasured_V(k)=m(end); summary.FinalMinPredicted_V(k)=p(end);
    summary.FinalWeakCellMeasured(k)=im(end); summary.FinalWeakCellPredicted(k)=ip(end);
    summary.FinalSpreadMeasured_mV(k)=sm(end); summary.FinalSpreadPredicted_mV(k)=sp(end);
    % Count a prediction as correct if its selected cell ties the measured minimum.
    idx=sub2ind(size(M),(1:height(T))',ip);
    summary.WeakCellAgreement_pct(k)=100*mean(abs(M(idx)-m)<1e-9);
    summary.WeakCellStrictIndex_pct(k)=100*mean(im==ip);
    summary.MeasuredMinimumTieSamples(k)=nnz(sum(abs(M-m)<1e-9,2)>1);
    D=table(t,m,p,im,ip,sm,sp,'VariableNames',{'time_s','Vmin_meas','Vmin_pred','CellMin_meas','CellMin_pred','Spread_meas_mV','Spread_pred_mV'});
    if ~isempty(UVP_V)
        a=m<=UVP_V; b=p<=UVP_V;
        ia=find(a,1); ib=find(b,1);
        if ~isempty(ia),flags.FirstMeasured_s(k)=t(ia);end
        if ~isempty(ib),flags.FirstPredicted_s(k)=t(ib);end
        flags.MeasuredBelowSamples(k)=nnz(a); flags.PredictedBelowSamples(k)=nnz(b);
        flags.FalseNegativeSamples(k)=nnz(a & ~b); flags.FalsePositiveSamples(k)=nnz(~a & b);
        D.MeasuredAtOrBelowThreshold=a; D.PredictedAtOrBelowThreshold=b;
    end
    writetable(D,fullfile(out,char(records(k)+"_diagnostics.csv")));
    f=figure('Name',char(records(k)+" minimum cell"),'Color','w');
    plot(t/60,m,'k','LineWidth',1.5); hold on; plot(t/60,p,'--','LineWidth',1.5);
    if ~isempty(UVP_V), yline(UVP_V,':','Configured threshold'); end
    grid on; xlabel('Time (min)'); ylabel('Minimum cell voltage (V)');
    title({char(records(k)+" - minimum cell voltage"),'Offline comparison; not BMS validation'});
    legend('Measured','Empirical','Location','best');
    exportgraphics(f,fullfile(out,char(records(k)+"_minimum.png")),'Resolution',300);
end
writetable(summary,fullfile(out,'diagnostics_summary.csv')); disp(summary);
results=struct('summary',summary,'folder',out);
if ~isempty(UVP_V)
    writetable(flags,fullfile(out,'threshold_comparison.csv')); disp(flags); results.threshold=flags;
end
fprintf('Results: %s\n',out);
end
