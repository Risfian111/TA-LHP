function open_version(n, runFolder)
% Open a generated SLX from a chosen run or the newest run containing it.
validateattributes(n,{'numeric'},{'scalar','integer','>=',1,'<=',6});
root=fileparts(mfilename('fullpath'));
if nargin<2 || isempty(runFolder)
    D=dir(fullfile(root,'runs','Run_*')); D=D([D.isdir]);
    [~,ix]=sort({D.name},'descend'); D=D(ix);
    for k=1:numel(D)
        runFolder=fullfile(D(k).folder,D(k).name);
        if isfile(fullfile(runFolder,'RUN_STATUS.csv'))
            T=readtable(fullfile(runFolder,'RUN_STATUS.csv'),'TextType','string');
            if T.Status(n)=="OK", break; end
        end
        runFolder='';
    end
    assert(exist('runFolder','var') && ~isempty(runFolder),'No successful run found for this version.');
end
T=readtable(fullfile(runFolder,'RUN_STATUS.csv'),'TextType','string');
assert(T.Status(n)=="OK",'Requested version not successfully generated.');
[~,name,ext]=fileparts(char(T.ModelFile(n)));
path=fullfile(runFolder,sprintf('V%d',n),[name ext]);
assert(isfile(path),'Model file not found.');
if bdIsLoaded(name)
    loaded=get_param(name,'FileName');
    assert(strcmpi(loaded,path),'Another model with this name is loaded. Close it manually first.');
end
open_system(path); set_param(name,'ZoomFactor','FitSystem');
end
