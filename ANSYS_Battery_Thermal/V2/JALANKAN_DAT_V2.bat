@echo off
setlocal EnableExtensions DisableDelayedExpansion
title S01-A V2 langsung di solver ANSYS (Mechanical APDL)
set "AKAR=%~dp0"
set "AKAR=%AKAR:~0,-1%"
set "MODEL=S01_A_V2_M01"
if not exist "%AKAR%\mechanical\%MODEL%.dat" goto :belumekstrak
set "EXE="
for /f "tokens=1* delims==" %%A in ('set AWP_ROOT 2^>nul') do for %%F in ("%%B\ansys\bin\winx64\ANSYS2*.exe") do set "EXE=%%~fF"
if not defined EXE goto :tidakada
echo Solver ANSYS: "%EXE%"
echo.
echo File ini hanya untuk ANSYS berlisensi resmi (kampus atau ANSYS Student).
set "OK="
set /p "OK=Ketik YA bila lisensi di komputer ini resmi: "
if /i not "%OK%"=="YA" goto :batal
for /f %%T in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "STAMP=%%T"
set "NP=2"
if %NUMBER_OF_PROCESSORS% GEQ 8 set "NP=4"
:mulai
set "KERJA=%AKAR%\hasil_dat_%STAMP%\%MODEL%"
mkdir "%KERJA%" 2>nul
if not exist "%KERJA%\" goto :tidakbisatulis
echo.
echo Mulai %TIME:~0,8%, model %MODEL%. Perkiraan 30-90 menit. Jendela ini diam selama solve, jangan ditutup.
"%EXE%" -b nolist -s noread -smp -np %NP% -j S01_A -dir "%KERJA%" -i "%AKAR%\mechanical\%MODEL%.dat" -o "%KERJA%\solve.out"
echo Selesai %TIME:~0,8%.
echo.
if exist "%KERJA%\hasil_S01_A.txt" goto :selesai
if "%MODEL%"=="S01_A_V2_M00" goto :gagal
findstr /i /c:"problem size" /c:"size limit" /c:"exceeds" /c:"maximum number of nodes" /c:"maximum number of elements" "%KERJA%\solve.out" "%KERJA%\S01_A.err" >nul 2>nul || goto :gagal
echo Lisensi ini membatasi ukuran model. Lanjut dengan model kecil M00 (108.116 simpul).
set "MODEL=S01_A_V2_M00"
if exist "%AKAR%\mechanical\%MODEL%.dat" goto :mulai
goto :gagal
:selesai
type "%KERJA%\hasil_S01_A.txt"
echo.
echo Gambar PNG, rekap.csv, dan S01_A.rth ada di: "%KERJA%"
goto :akhir
:belumekstrak
echo mechanical\%MODEL%.dat tidak ada. Ekstrak seluruh isi zip dulu, lalu jalankan dari folder hasil ekstrak.
goto :akhir
:tidakbisatulis
echo Folder ini tidak bisa ditulis: "%AKAR%"
echo Pindahkan ke folder lain, misalnya Documents atau D:\ANSYS_V2.
goto :akhir
:tidakada
echo Solver ANSYS tidak ditemukan di komputer ini.
goto :akhir
:batal
echo Dibatalkan.
goto :akhir
:gagal
echo GAGAL. Kirim solve.out dan S01_A.err dari folder ini untuk diperiksa: "%KERJA%"
if exist "%KERJA%\S01_A.err" type "%KERJA%\S01_A.err"
if exist "%KERJA%\S01_A.rth" echo S01_A.rth sudah terbentuk. Jangan dihapus, isinya mungkin masih bisa dibaca.
findstr /i /c:"LICENSE MANAGER ERROR" "%KERJA%\solve.out" >nul 2>nul && echo Lisensi ANSYS di komputer ini tidak aktif. Minta bantuan petugas lab.
:akhir
echo.
pause
