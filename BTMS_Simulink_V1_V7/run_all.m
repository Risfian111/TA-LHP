function report = run_all(versions, UVP_V)
% RUN_ALL  Reproduce BTMS V1-V7 in a separate timestamped directory.
% run_all             - all seven stages
% run_all(3:7)        - selected stages; archived inputs if upstream omitted
% run_all(7, UVP_V)   - optional verified JK BMS cell threshold, offline only
if nargin < 1 || isempty(versions), versions = 1:7; end
if nargin < 2, UVP_V = []; end
validateattributes(versions,{'numeric'},{'vector','integer','>=',1,'<=',7,'finite'});
if ~isempty(UVP_V)
    validateattributes(UVP_V,{'numeric'},{'scalar','real','finite','positive'});
end
versions = unique(versions(:)');
if any(versions<=6)
    assert(~isempty(ver('simulink')),'Simulink is required for V1-V6.');
    load_system('simulink');
end
root = fileparts(mfilename('fullpath'));
originalDir = pwd; restoreDir = onCleanup(@() cd(originalDir)); %#ok<NASGU>
resultsRoot = fullfile(root,'runs');
if ~isfolder(resultsRoot), mkdir(resultsRoot); end
base = fullfile(resultsRoot,['Run_' datestr(now,'yyyymmdd_HHMMSS')]);
runDir=base; k=1;
while isfolder(runDir), runDir=sprintf('%s_%d',base,k); k=k+1; end
mkdir(runDir);
report = table((1:7)',repmat("NOT_SELECTED",7,1),strings(7,1),strings(7,1),strings(7,1),strings(7,1), ...
    'VariableNames',{'Version','Status','ModelFile','ResultsFolder','InputProvenance','Message'});
functionsList={'build_discharge_rint','build_discharge_rint_v2','build_discharge_rint_v3', ...
    'build_discharge_rint_v4','build_discharge_rint_v5','build_discharge_v6','evaluate_discharge_v7'};
for n=versions
    src = fullfile(root,'stages',sprintf('V%d',n));
    dst = fullfile(runDir,sprintf('V%d',n));
    fprintf('\n========== V%d / 7 ==========\n',n);
    try
        mkdir(dst); copyfile(fullfile(src,'*'),dst);
        cd(dst); rehash;
        report.ResultsFolder(n)=string(dst);
        report.InputProvenance(n)="Bundled stage inputs";
        if n==5
            report.InputProvenance(n)="";
            deps=[3 4]; files={{'OCV_used.csv'},{'replay_analysis.csv','apparent_resistance.csv'}};
            for j=1:2
                dep=deps(j);
                if ismember(dep,versions)
                    assert(report.Status(dep)=="OK",'Selected upstream V%d failed; no silent fallback.',dep);
                    for f=files{j}
                        copyfile(fullfile(char(report.ResultsFolder(dep)),f{1}),fullfile(dst,f{1}),'f');
                    end
                    origin=sprintf('fresh V%d; ',dep);
                else
                    origin=sprintf('archived V%d; ',dep);
                end
                report.InputProvenance(n)=report.InputProvenance(n)+string(origin);
            end
        elseif n==6
            report.InputProvenance(n)="Fixed empirical LUT from archived Cell 3; separate bundled Cell 2/4 records";
        elseif n==7
            if ismember(6,versions)
                assert(report.Status(6)=="OK",'Selected V6 failed; no silent fallback.');
                for f={'cell2_comparison.csv','cell4_comparison.csv'}
                    copyfile(fullfile(char(report.ResultsFolder(6)),f{1}),fullfile(dst,f{1}),'f');
                end
                report.InputProvenance(n)="Fresh V6 comparison CSVs";
            else
                report.InputProvenance(n)="Archived V6 comparison CSVs";
            end
        end
        oldFigures=findall(groot,'Type','figure');
        if n==7
            out=feval(functionsList{n},UVP_V);
            report.ResultsFolder(n)=string(out.folder);
        else
            mdl=feval(functionsList{n});
            report.ModelFile(n)=string(fullfile(dst,[mdl '.slx']));
            if n>=3
                report.ResultsFolder(n)=string(fullfile(dst,[mdl '_results']));
            else
                % Legacy scripts display plots but do not export them.
                figs=findall(groot,'Type','figure');
                figs=figs(~ismember(figs,oldFigures));
                for j=1:numel(figs)
                    name=regexprep(get(figs(j),'Name'),'[^a-zA-Z0-9_-]','_');
                    if isempty(name), name=sprintf('Figure_%d',j); end
                    exportgraphics(figs(j),fullfile(dst,[name '.png']),'Resolution',300);
                end
            end
            assert(isfile(char(report.ModelFile(n))),'Model file not found after build.');
        end
        report.Status(n)="OK";
        fprintf('V%d OK\n',n);
    catch ME
        report.Status(n)="FAILED"; report.Message(n)=string(ME.message);
        fid=fopen(fullfile(dst,'ERROR.txt'),'w');
        if fid>=0, fprintf(fid,'%s\n',getReport(ME,'extended','hyperlinks','off')); fclose(fid); end
        fprintf(2,'V%d FAILED: %s\n',n,ME.message);
    end
    cd(root);
    writetable(report,fullfile(runDir,'RUN_STATUS.csv'));
end
fprintf('\nResults folder: %s\n',runDir);
disp(report(:,{'Version','Status','Message'}));
end
