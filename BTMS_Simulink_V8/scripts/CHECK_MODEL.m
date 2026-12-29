function P = CHECK_MODEL(C)
%CHECK_MODEL  Kompilasi, sambungan, dokumentasi, dan ketergantungan variabel kedua model.
P = table('Size',[0 3],'VariableTypes',["string" "logical" "string"],'VariableNames',{'pemeriksaan','lulus','rincian'});
for m = {C.model,C.modelRC}
    n = m{1}; load_system(fullfile(C.dirModel,[n '.slx'])); ket = "tanpa peringatan"; ok = true;
    lastwarn('');
    try, feval(n,[],[],[],'compile'); feval(n,[],[],[],'term'); w = lastwarn; if ~isempty(w), ket = string(w); end
    catch e, ok = false; ket = string(e.message); end
    P(end+1,:) = {n+": kompilasi",ok,ket}; %#ok<*AGROW>
    g = find_system(n,'FindAll','on','LookUnderMasks','none','FollowLinks','off','Type','line'); s = arrayfun(@(h) get_param(h,'SrcPortHandle')==-1 || any(get_param(h,'DstPortHandle')==-1),g);
    pt = find_system(n,'FindAll','on','LookUnderMasks','none','FollowLinks','off','Type','port'); u = arrayfun(@(h) get_param(h,'Line')==-1,pt); 
    P(end+1,:) = {n+": semua blok dan garis tersambung",~any(s)&&~any(u),sprintf('%d garis, %d port, %d terputus',numel(g),numel(pt),nnz(s)+nnz(u))};
    v = Simulink.findVars(n); a = isempty(v) || all(ismember({v.SourceType},{'model workspace','mask workspace'}));
    P(end+1,:) = {n+": tidak ada variabel dari base workspace",a,numel(v)+" variabel, dari Model Workspace dan mask blok bawaan"};
    b = find_system(n,'LookUnderMasks','none','FollowLinks','off','BlockType','SubSystem'); b = b(cellfun(@(x) isempty(get_param(x,'MaskType')) && strcmp(get_param(x,'SFBlockType'),'NONE'),b));
    if ~isempty(b), d = cellfun(@(x) ~isempty(get_param(x,'Description')),b); P(end+1,:) = {n+": setiap subsystem punya keterangan",all(d),sprintf('%d subsystem',numel(b))}; end
end
end
