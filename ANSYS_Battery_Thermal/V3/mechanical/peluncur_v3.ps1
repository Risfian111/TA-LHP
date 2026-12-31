# Peluncur V3, dipanggil JALANKAN_ANSYS_V3.bat. Windows PowerShell 5.1, ASCII saja.
param([string]$Pilihan = '')
$ErrorActionPreference = 'Stop'; $V3 = $env:BT_V3; if (-not $V3) { $V3 = Split-Path (Split-Path $MyInvocation.MyCommand.Path) }; $env:BT_V3 = $V3
$TabelLevel = (Get-Content -Raw -LiteralPath "$V3\config\mesh_levels.json" | ConvertFrom-Json).level; $BT = Get-Content -Raw -LiteralPath "$V3\config\resource_limits.json" | ConvertFrom-Json; $Perkiraan = $BT.perkiraan
$inv = [Globalization.CultureInfo]::InvariantCulture; $script:Kode = 0
function Kata($s) { Write-Host $s }
function Angka($v) { [string]::Format($inv, '{0}', $v) }
function Tulis-Teks($p, $s) { [IO.File]::WriteAllText($p, $s, (New-Object Text.ASCIIEncoding)) }

function Baca-Sumber {
    $o = Get-CimInstance Win32_OperatingSystem; $c = @(Get-CimInstance Win32_Processor); $d = New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($V3))
    [pscustomobject]@{ CPU = $c[0].Name.Trim(); Core = ($c | Measure-Object NumberOfCores -Sum).Sum; Utas = ($c | Measure-Object NumberOfLogicalProcessors -Sum).Sum; RamGB = [math]::Round($o.TotalVisibleMemorySize / 1MB, 1); RamBebasGB = [math]::Round($o.FreePhysicalMemory / 1MB, 1); DiskBebasGB = [math]::Round($d.AvailableFreeSpace / 1e9, 1); Drive = $d.Name }
}
function Cari-Ansys {
    $h = @{ Akar = $null; Versi = 0 }
    foreach ($v in Get-ChildItem Env: | Where-Object { $_.Name -match '^AWP_ROOT\d{3}$' }) { $n = [int]$v.Name.Substring(8); if ($n -gt $h.Versi -and (Test-Path -LiteralPath $v.Value)) { $h.Akar = $v.Value; $h.Versi = $n } }
    $h.WB = "$($h.Akar)\Framework\bin\Win64\RunWB2.exe"; $h.SC = "$($h.Akar)\scdm\SpaceClaim.exe"; $h.APDL = "$($h.Akar)\ansys\bin\winx64\ANSYS$($h.Versi).exe"; $h
}
function Butuh($simpul, $nset) { [pscustomobject]@{ Ram = [math]::Round($simpul * $Perkiraan.ram_byte_per_simpul / 1e9, 1); Disk = [math]::Round($simpul * ($Perkiraan.disk_byte_per_simpul_tetap + $nset * $Perkiraan.disk_byte_per_simpul_per_set) / 1e9, 1) } }
function Layak($simpul, $nset, $nama) {
    $s = Baca-Sumber; $b = Butuh $simpul $nset; $ok = ($b.Ram + $BT.cadangan.ram_GB -le $s.RamBebasGB) -and ($b.Disk + $BT.cadangan.disk_GB -le $s.DiskBebasGB)
    Kata ("  {0}: {1:N0} simpul, perkiraan RAM {2} GB (kosong {3}), simpan {4} GB (kosong {5}) -> {6}" -f $nama, $simpul, $b.Ram, $s.RamBebasGB, $b.Disk, $s.DiskBebasGB, $(if ($ok) { 'CUKUP' } else { 'PENDING_RESOURCES' })); return $ok
}
function Catat($jenis, $nama, $status, $simpul, $elemen, $detik, $ram, $mb, $folder) {
    $f = "$V3\resource_monitor\riwayat_ansys.csv"; if (-not (Test-Path -LiteralPath $f)) { Tulis-Teks $f "Waktu,Jenis,Nama,Status,Simpul,Elemen,Waktu_s,RAM_puncak_GB,Berkas_hasil_MB,Folder`r`n" }
    Add-Content -LiteralPath $f -Encoding ASCII -Value (@((Get-Date -Format s), $jenis, $nama, $status, $simpul, $elemen, (Angka $detik), (Angka $ram), (Angka $mb), ('"' + $folder + '"')) -join ',')
}
function Jalankan-Exe($exe, $arg, $dir) {
    # Menunggu sampai selesai sambil mencatat RAM puncak proses ANSYS yang dijalankan di sini.
    $t = Get-Date; $p = Start-Process -FilePath $exe -ArgumentList $arg -WorkingDirectory $dir -PassThru -WindowStyle Hidden; $null = $p.Handle; $m = 0
    while (-not $p.HasExited) { try { $p.Refresh(); if ($p.WorkingSet64 -gt $m) { $m = $p.WorkingSet64 } } catch {}; Start-Sleep -Milliseconds 500 }
    [pscustomobject]@{ Detik = [math]::Round(((Get-Date) - $t).TotalSeconds); RamGB = [math]::Round($m / 1e9, 2); Kode = $p.ExitCode }
}

function Audit {
    $s = Baca-Sumber; $a = Cari-Ansys; $s | Format-List | Out-String | Write-Host; Kata ("ANSYS: " + $(if ($a.Akar) { "v$($a.Versi) di $($a.Akar)" } else { 'tidak ditemukan' }))
    Kata "Lisensi HPC: tidak diperiksa di sini. solve.out mencatat jumlah core yang diizinkan.`n"; $baris = @('Level,Target_elemen,Elemen,Perkiraan_simpul,RAM_GB,Simpan_GB,Status')
    foreach ($n in $TabelLevel.PSObject.Properties.Name) { $e = $TabelLevel.$n.FEM.elemen; $k = [long]($e * 1.03); $ok = Layak $k 50 $n; $b = Butuh $k 50; $baris += "$n,$($TabelLevel.$n.target_elemen),$e,$k,$(Angka $b.Ram),$(Angka $b.Disk),$(if ($ok) { 'CUKUP' } else { 'PENDING_RESOURCES' })" }
    Tulis-Teks "$V3\resource_monitor\kelayakan_level.csv" (($baris -join "`r`n") + "`r`n"); Tulis-Teks "$V3\resource_monitor\komputer.json" (($s | ConvertTo-Json)); Kata "`nDicatat di resource_monitor. Perkiraan kasar, bukan angka resmi ANSYS."
}
function Izin {
    if ($script:Sah) { return }; $script:A = Cari-Ansys; if (-not $A.Akar) { throw 'ANSYS tidak ditemukan di komputer ini (variabel AWP_ROOTxxx kosong).' }; Kata "ANSYS v$($A.Versi): $($A.Akar)"
    if ($A.Versi -lt 241) { Kata 'PERINGATAN: skrip Workbench ditulis untuk 2024 R1 atau lebih baru.' }
    Kata "`nSkrip ini hanya untuk ANSYS berlisensi resmi (kampus atau ANSYS Student)."; if ((Read-Host 'Ketik YA bila lisensi di komputer ini resmi') -ne 'YA') { throw 'Dibatalkan.' }; $script:Sah = $true
}
function Geometri {
    Izin; $g = "$V3\geometry\BTMS_LHP_Thermal_Geometry_V3.scdoc"; if (Test-Path -LiteralPath $g) { Kata 'Geometri .scdoc sudah ada.'; return }; if (-not (Test-Path -LiteralPath $A.SC)) { throw 'SpaceClaim tidak terpasang. Pakai pilihan mesh APDL (4 sampai 10), jalur itu tidak butuh SpaceClaim.' }
    $l = "$V3\logs\spaceclaim_v3.log"; if (Test-Path -LiteralPath $l) { Remove-Item -LiteralPath $l }; Kata 'Menyusun geometri di SpaceClaim, beberapa menit.'; $q = [char]34
    $p = Start-Process -FilePath $A.SC -PassThru -ArgumentList ('/RunScript=' + $q + "$V3\geometry\BUILD_SPACECLAIM_V3.py" + $q), '/Headless=True', '/Splash=False', '/Welcome=False', '/ExitAfterScript=True'
    for ($i = 0; $i -lt 900; $i++) { Start-Sleep 1; if ((Test-Path -LiteralPath $l) -and (Select-String -LiteralPath $l -Pattern '^(DONE|FAILED)' -Quiet)) { break }; if ($p.HasExited) { break } }
    if (-not $p.HasExited) { Start-Sleep 2; if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force } }; if (Test-Path -LiteralPath $l) { Get-Content -LiteralPath $l | ForEach-Object { Kata "  $_" } }
    if (-not (Test-Path -LiteralPath $g)) { throw 'GAGAL di SpaceClaim. Kirim logs\spaceclaim_v3.log. Jalur APDL (4 sampai 10) tetap bisa dipakai.' }
}
function Workbench($jenis, $mode, $mm, $o) {
    Izin; if ($mode -notmatch 'lanjut') { Geometri }; $s = Baca-Sumber; $e = @{ BT_SKENARIO = 'S01_A'; BT_DT = '5'; BT_LAPIS = '2'; BT_LIMIT_K = '0.02'; BT_PROFIL = 'STANDARD'; BT_ARUS = 'CURRENT_JK_BMS'; BT_MAKS_SIMPUL = ''; BT_PAKSA = '' }; foreach ($k in $o.Keys) { $e[$k] = [string]$o[$k] }
    $nama = if ($e.BT_NAME) { $e.BT_NAME } else { "$($jenis)_$(Get-Date -Format yyyyMMdd_HHmmss)" }; $e.BT_NAME = $nama; $e.BT_MODE = $mode; $e.BT_SIZE = Angka $mm; $e.BT_RAM_BEBAS_GB = Angka $s.RamBebasGB; foreach ($k in $e.Keys) { [Environment]::SetEnvironmentVariable($k, $e[$k]) }
    Kata "Mulai $(Get-Date -Format HH:mm:ss), $nama. Jangan tutup jendela ini."; $r = Jalankan-Exe $A.WB ('-B -R "' + "$V3\mechanical\build_project_v3.wbjn" + '"') $V3; $lw = "$V3\logs\workbench_$nama.log"; $lm = "$V3\logs\mechanical_$nama.log"
    if (Test-Path -LiteralPath $lm) { Select-String -LiteralPath $lm -Pattern 'MESH |MUTU |SUMBER DAYA|CEK HASIL|PERINGATAN|PENDING_RESOURCES|Elemen dari' | ForEach-Object { Kata "  $($_.Line)" } }
    $isi = if (Test-Path -LiteralPath $lw) { Get-Content -Raw -LiteralPath $lw } else { '' }; $me = if (Test-Path -LiteralPath $lm) { Get-Content -Raw -LiteralPath $lm } else { '' }
    $st = if ($me -match 'PENDING_RESOURCES') { 'PENDING_RESOURCES' } elseif ($isi -notmatch ' DONE' -or $isi -match ' FAILED') { 'FAIL' } elseif ($mode -match 'mesh') { 'MESH_SAJA' } elseif ($me -match 'CEK HASIL LULUS') { 'PASS' } else { 'FAIL' }
    $m = [regex]::Match($me, 'node (\d+) \| elemen (\d+)'); Catat 'Workbench' $nama $st $m.Groups[1].Value $m.Groups[2].Value $r.Detik $r.RamGB 0 "results\$($e.BT_SKENARIO)\ANSYS\$nama"; Kata "Status: $st ($($r.Detik) s)"
    if ($st -eq 'FAIL') { $script:Kode = 1; Kata 'GAGAL. Kirim isi folder logs.'; if ($isi -match 'license') { Kata 'Lisensi ANSYS di komputer ini tidak aktif. Minta bantuan petugas lab.' } }
    if ($st -eq 'MESH_SAJA') { Kata "Untuk melanjutkan solve: pilih L, lalu ketik $nama" }
}
function Acuan($lv, $arus) { $a = Get-Content -Raw -LiteralPath "$V3\mechanical\acuan_v3.json" | ConvertFrom-Json; $q = $a.$arus.$lv; if (-not $q) { $q = $a.$arus.terhalus }; if (-not $q) { throw "Acuan Python untuk $arus belum ada. Jalankan mesh_independence\SUSUN_STUDI.py lebih dulu." }; $q }
function Siapkan-Dat($lv) {
    $d = "$V3\mechanical\dat\S01_A_V3_$lv.dat"; if (Test-Path -LiteralPath $d) { return $d }; $py = Get-Command python -ErrorAction SilentlyContinue; if (-not $py) { throw "mechanical\dat\S01_A_V3_$lv.dat tidak ada dan Python tidak terpasang. Ambil dari paket zip." }
    Kata "Membuat deck $lv dengan Python."; & $py.Source "$V3\mechanical\TULIS_DAT_V3.py" $lv | Out-Host; if (-not (Test-Path -LiteralPath $d)) { throw 'Deck tidak terbentuk.' }; $d
}
function Apdl($lv, $dt, $arus, $mode, $folder, $nset = 50) {
    # mode: mesh = model saja, penuh = model lalu solve, solve = solve pada folder yang sudah bermesh, lanjut = teruskan solve yang terputus
    Izin; if (-not (Test-Path -LiteralPath $A.APDL)) { throw "Solver APDL tidak ada: $($A.APDL)" }; $s = Baca-Sumber; $np = [math]::Min(4, [math]::Max(2, $s.Core)); $nama = "$($lv)_dt$(Angka $dt)_$($arus -replace 'CURRENT_','')"
    if ($folder) { $k = $folder } else { $k = "$V3\hasil_dat_$(Get-Date -Format yyyyMMdd_HHmmss)\$nama" }; if (-not (Test-Path -LiteralPath $k)) { New-Item -ItemType Directory -Force -Path $k | Out-Null }; Kata "`n[$nama] mode $mode, folder $k"; $arg = '-b nolist -s noread -smp -np ' + $np + ' -j S01_A -dir "' + $k + '" -i {0}.inp -o "' + $k + '\{0}.out"'
    if ($mode -eq 'mesh' -or $mode -eq 'penuh') {
        $kira = [long]($TabelLevel.$lv.FEM.elemen * 1.03); $b = Butuh $kira 1; if ($s.RamBebasGB -lt $kira * 700 / 1e9 + 1 -or $s.DiskBebasGB -lt $kira * 600 / 1e9 + 2) { Catat 'APDL' $nama 'PENDING_RESOURCES' $kira $TabelLevel.$lv.FEM.elemen 0 0 0 $k; Kata '  PENDING_RESOURCES: untuk membentuk mesh saja RAM atau ruang simpan sudah kurang.'; return 'PENDING_RESOURCES' }
        Copy-Item -LiteralPath (Siapkan-Dat $lv) "$k\model.dat"; Tulis-Teks "$k\buat_mesh.inp" "/batch`r`n/config,noeldb,1`r`n/input,model,dat`r`nsave,model,db`r`n/exit,nosave`r`n"; $r = Jalankan-Exe $A.APDL ($arg -f 'buat_mesh') $k
        if (-not (Test-Path -LiteralPath "$k\mesh_ansys.csv")) { Catat 'APDL' $nama 'FAIL' '' '' $r.Detik $r.RamGB 0 $k; $script:Kode = 1; Kata "  GAGAL membentuk mesh. Kirim $k\buat_mesh.out"; return 'FAIL' }
    }
    if (-not (Test-Path -LiteralPath "$k\mesh_ansys.csv")) { throw 'Folder itu belum bermesh.' }
    $g = @(Get-Content -LiteralPath "$k\mesh_ansys.csv")[-1].Split(','); $el = [long][double]::Parse($g[1].Trim(), $inv); $no = [long][double]::Parse($g[2].Trim(), $inv); Kata ("  Mesh dari ANSYS: {0:N0} elemen, {1:N0} simpul" -f $el, $no)
    if ($el -ne $TabelLevel.$lv.FEM.elemen) { Catat 'APDL' $nama 'FAIL' $no $el 0 0 0 $k; $script:Kode = 1; Kata "  GAGAL: jumlah elemen seharusnya $($TabelLevel.$lv.FEM.elemen)"; return 'FAIL' }
    if ($mode -eq 'mesh') { Catat 'APDL' $nama 'MESH_SAJA' $no $el $r.Detik $r.RamGB ([math]::Round((Get-Item -LiteralPath "$k\model.db").Length / 1e6)) $k; return 'MESH_SAJA' }
    if (-not (Layak $no $nset $nama)) { if ($env:BT_PAKSA -ne '1' -and (Read-Host '  Ketik PAKSA untuk tetap solve, Enter untuk berhenti') -ne 'PAKSA') { Catat 'APDL' $nama 'PENDING_RESOURCES' $no $el 0 0 0 $k; Kata '  Mesh tetap tersimpan. Solve ditunda: PENDING_RESOURCES.'; return 'PENDING_RESOURCES' } }
    $c = Acuan $lv $arus; Tulis-Teks "$k\atur.inp" ("BTDT_={0}`r`nBTNS_={1}`r`nBTEQ_=1`r`nBTA1_={2}`r`nBTA2_={3}`r`nBTA3_={4}`r`n" -f (Angka $dt), $nset, (Angka $c[0]), (Angka $c[1]), (Angka $c[2])); Copy-Item -LiteralPath "$V3\mechanical\panas_$arus.inp" "$k\panas.inp" -Force; foreach ($f in 'solusi', 'rekap', 'lanjut') { Copy-Item -LiteralPath "$V3\mechanical\$($f)_v3.inp" "$k\$f.inp" -Force }
    $isi = if ($mode -eq 'lanjut') { "/batch`r`n/input,atur,inp`r`n/input,panas,inp`r`n/input,lanjut,inp`r`n/input,rekap,inp`r`n/exit,nosave`r`n" } else { "/batch`r`n/config,noeldb,1`r`nresume,model,db`r`n/input,atur,inp`r`n/prep7`r`n/input,panas,inp`r`nfinish`r`n/input,solusi,inp`r`n/input,rekap,inp`r`n/exit,nosave`r`n" }
    if (Test-Path -LiteralPath "$k\hasil_S01_A.txt") { Remove-Item -LiteralPath "$k\hasil_S01_A.txt" }; Tulis-Teks "$k\solve.inp" $isi; Kata "  Solve mulai $(Get-Date -Format HH:mm:ss), $np core."; $r = Jalankan-Exe $A.APDL ($arg -f 'solve') $k; $h = "$k\hasil_S01_A.txt"; $rth = Get-ChildItem -LiteralPath $k -Filter 'S01_A*.rth' | Measure-Object Length -Sum
    if (-not (Test-Path -LiteralPath $h)) { Catat 'APDL' $nama 'FAIL' $no $el $r.Detik $r.RamGB 0 $k; $script:Kode = 1; Kata "  GAGAL solve. Kirim $k\solve.out dan S01_A.err. Bila terputus, coba pilihan L."; return 'FAIL' }
    $t = Get-Content -LiteralPath $h; $t | ForEach-Object { Kata "  $_" }; $st = if ($t -match '^\s*LULUS') { 'PASS' } else { 'FAIL' }; $mb = [math]::Round($rth.Sum / 1e6); Catat 'APDL' $nama $st $no $el $r.Detik $r.RamGB $mb $k; $d = "$V3\results\S01_A\ANSYS_APDL\$nama"; New-Item -ItemType Directory -Force -Path $d | Out-Null; foreach ($f in 'rekap.csv', 'mesh_ansys.csv', 'hasil_S01_A.txt') { Copy-Item -LiteralPath "$k\$f" $d -Force }; foreach ($f in Get-ChildItem -LiteralPath $k -Filter 'S01_A*.png') { Copy-Item -LiteralPath $f.FullName $d -Force }
    Tulis-Teks "$d\info.json" ([pscustomobject]@{ solver = "ANSYS Mechanical APDL v$($A.Versi)"; level = $lv; dt_s = $dt; arus = $arus; simpul = $no; elemen = $el; waktu_s = $r.Detik; ram_puncak_GB = $r.RamGB; berkas_hasil_MB = $mb; status = $st; tanggal = (Get-Date -Format s) } | ConvertTo-Json); if ($st -ne 'PASS') { $script:Kode = 1 }; return $st
}
function Mesh-Lalu-Tanya($lv) {
    $k = "$V3\hasil_dat_$(Get-Date -Format yyyyMMdd_HHmmss)\$($lv)_dt5_JK_BMS"; $st = Apdl $lv 5 'CURRENT_JK_BMS' 'mesh' $k; Kata "Status mesh $($lv): $st"; if ($st -eq 'MESH_SAJA') { if ((Read-Host 'Lanjut solve sekarang? Ketik Y, atau Enter untuk berhenti di mesh') -eq 'Y') { Kata "Status solve: $(Apdl $lv 5 'CURRENT_JK_BMS' 'solve' $k)" } else { Kata "Folder mesh: $k. Lanjutkan nanti dengan pilihan L." } }
}
function Python-Jalan($skrip, $arg) { $py = Get-Command python -ErrorAction SilentlyContinue; if (-not $py -or -not (Test-Path -LiteralPath "$V3\..\V2")) { Kata "Python atau folder V2 tidak ada di sini. Salin folder results ke laptop, lalu jalankan: python $skrip $arg"; return }; & $py.Source "$V3\$skrip" @arg | Out-Host }
function Lanjut {
    $n = Read-Host 'Nama proyek Workbench, atau path folder hasil_dat'; if (Test-Path -LiteralPath $n -PathType Container) { $f = Split-Path $n -Leaf; if ($f -notmatch '^(M0[1-8])_dt([\d.]+)_(JK_BMS|INA226)$') { throw 'Nama folder tidak dikenali.' }; $m = $Matches; $rst = @(Get-ChildItem -LiteralPath $n | Where-Object { $_.Name -match '^S01_A\d*\.r\d\d\d$|^S01_A.*\.rdb$|^S01_A.*\.ldhi$' }).Count; Kata "Status: $(Apdl $m[1] ([double]::Parse($m[2], $inv)) ('CURRENT_' + $m[3]) $(if ($rst) { 'lanjut' } else { 'solve' }) $n)" }
    elseif (Test-Path -LiteralPath "$V3\mechanical\proyek\$n.wbpj") { Workbench '' 'lanjut,archive' 6 @{ BT_NAME = $n; BT_SKENARIO = $(if ($n -match '^S01_B') { 'S01_B' } else { 'S01_A' }) } } else { throw 'Proyek atau folder tidak ditemukan.' }
}
function Custom {
    $j = Read-Host 'A = APDL heksahedral (level M01-M08), W = Workbench (ukuran mm)'
    if ($j -eq 'A') { $l = (Read-Host 'Level').ToUpper(); if (-not $TabelLevel.$l) { throw 'Level tidak dikenal.' }; $d = Read-Host 'Langkah waktu maksimum (s) [5]'; if (-not $d) { $d = '5' }; $i = if ((Read-Host 'Arus: J = JK BMS, I = INA226 [J]') -eq 'I') { 'CURRENT_INA226' } else { 'CURRENT_JK_BMS' }; $m = if ((Read-Host 'M = mesh saja, S = mesh dan solve [M]') -eq 'S') { 'penuh' } else { 'mesh' }; Kata "Status: $(Apdl $l ([double]::Parse($d, $inv)) $i $m $null)" }
    elseif ($j -eq 'W') { $mm = [double]::Parse((Read-Host 'Ukuran dasar (mm), misalnya 6'), $inv); $p = (Read-Host 'Profil: STANDARD, HIGH, ULTRA, EXTREME, CUSTOM').ToUpper(); $o = @{ BT_PROFIL = $p; BT_LAPIS = (Read-Host 'Lapis melalui tebal pelat [2]') }; if (-not $o.BT_LAPIS) { $o.BT_LAPIS = '2' }; if ($p -eq 'CUSTOM') { $o.BT_MAKS_SIMPUL = Read-Host 'Batas simpul' }; Workbench "S01_A_V3_$(Angka $mm)mm" $(if ((Read-Host 'M = mesh saja, S = mesh dan solve [M]') -eq 'S') { 'solve,archive' } else { 'mesh' }) $mm $o } else { throw 'Dibatalkan.' }
}

try {
    $tes = "$V3\logs\tes_tulis.tmp"; try { foreach ($f in 'logs', 'results', 'resource_monitor', 'mesh_independence') { New-Item -ItemType Directory -Force -Path "$V3\$f" | Out-Null }; Tulis-Teks $tes 'tes'; Remove-Item -LiteralPath $tes } catch { throw "Folder ini tidak bisa ditulis: $V3. Pindahkan ke Documents atau D:\ANSYS_V3." }
    if (-not $Pilihan) {
        Kata @"

 1 Periksa komputer dan kelayakan tiap level       8 Mesh 30 juta elemen (M08)
 2 Impor dan validasi CAD di SpaceClaim            9 Kebebasan mesh: M01 sampai M04
 3 Mesh baseline Workbench 6 mm, tanpa solve      10 Kebebasan langkah waktu: 20, 10, 5, 2,5, 1 s
 4 Mesh 1 juta elemen (M03)                       11 Run S01-A lengkap di Workbench 6 mm
 5 Mesh 5 juta elemen (M05)                       12 Semua skenario yang datanya ada
 6 Mesh 10 juta elemen (M06)                      13 Susun tabel dan grafik hasil (Python)
 7 Mesh 20 juta elemen (M07)                      14 Mesh atur sendiri
 L Lanjutkan solve dari mesh yang sudah ada
 Pilihan 4-10 memakai solver APDL. Mesh dibuat dulu, lalu ditanya sebelum solve.
"@
        $Pilihan = Read-Host 'Pilih'
    }
    switch ($Pilihan.ToUpper()) {
        '1' { Audit } '2' { Geometri; Kata 'PASS: volume dan jumlah benda cocok dengan tabel CAD.' } '3' { Workbench 'S01_A_V3_6mm_mesh' 'mesh' 6 @{} } '4' { Mesh-Lalu-Tanya 'M03' } '5' { Mesh-Lalu-Tanya 'M05' } '6' { Mesh-Lalu-Tanya 'M06' } '7' { Mesh-Lalu-Tanya 'M07' } '8' { Mesh-Lalu-Tanya 'M08' }
        '9' { $env:BT_PAKSA = '0'; foreach ($l in 'M01', 'M02', 'M03', 'M04') { $st = Apdl $l 5 'CURRENT_JK_BMS' 'penuh' $null; Kata "$($l): $st"; if ($st -ne 'PASS') { break } }; Python-Jalan 'mesh_independence\SUSUN_STUDI.py' @() }
        '10' { foreach ($d in 20, 10, 5, 2.5, 1) { $st = Apdl 'M01' $d 'CURRENT_JK_BMS' 'penuh' $null; Kata "dt $d s: $st"; if ($st -eq 'PENDING_RESOURCES') { break } }; Python-Jalan 'mesh_independence\SUSUN_STUDI.py' @() }
        '11' { Workbench 'S01_A_V3_6mm' 'solve,archive' 6 @{ BT_PROFIL = 'HIGH' } }
        '12' { Workbench 'S01_A_V3_6mm' 'solve,archive' 6 @{ BT_PROFIL = 'HIGH' }; if ($Kode -eq 0) { Workbench 'S01_B_V3_6mm' 'solve,archive' 6 @{ BT_PROFIL = 'HIGH'; BT_SKENARIO = 'S01_B' } }; Kata 'S02 dan S03: PENDING_DATA, belum ada rekaman arus.' }
        '13' { Python-Jalan 'START_THERMAL_V3.py' @('--laporan') } '14' { Custom } 'L' { Lanjut } default { Kata 'Dibatalkan.' }
    }
} catch { Kata "`n$($_.Exception.Message)"; $script:Kode = 1 }
exit $script:Kode
