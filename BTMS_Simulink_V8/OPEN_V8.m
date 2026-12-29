function OPEN_V8(nama)
%OPEN_V8  Membuka model V8. OPEN_V8 membuka model utama, OPEN_V8('RC') membuka RC seri.
if nargin<1, nama = 'utama'; end
root = fileparts(mfilename('fullpath')); f = 'BTMS_V8_Main.slx'; if strcmpi(nama,'RC'), f = 'BTMS_V8_RC_Series.slx'; end
p = fullfile(root,'models',f); assert(isfile(p),'OPEN_V8:model','Model %s belum ada. Jalankan START_V8(Bangun=true).',f);
open_system(p); set_param(bdroot,'ZoomFactor','FitSystem');
end
