@echo off

chcp 65001 >nul

cd /d "E:\Project moon"
echo ======================
echo Create New Folder
echo ======================
set /p "newfolder=Create New Folder : "
mkdir "%newfolder%"

echo.
echo ======================
echo Build %newfolder%
cd /d "E:\Project moon\%newfolder%"
mkdir "BP"
mkdir "RP"

echo.
echo ----------------------
echo Build BP
echo Build RP
clr
echo ----------------------
echo Build Completed
echo ----------------------

echo.
echo ======================
echo Select Folder
echo ----------------------
echo.
cd /d "E:\Project moon"
dir /b /ad
set /p "target=Select Folder : "
if exist "%target%\" (
    cd /d "%target%"
    move "E:\Project moon\%newfolder%" "E:\Project\%target%\"
    echo Move to : %cd% Done!
) echo (
    echo Folder not found "%target%"
    echo --------------------------
    echo.
    echo Build New Folder = %target%
    mkdir %target%
    move "E:\Project moon\%newfolder%" "E:\Project\%target%\"
)


echo ======================

pause