$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$mass=Import-Csv ../05_Mass_and_CG/Mass_CG.csv | Where-Object Group -eq 'Dry_total'
$base=Get-Content ../../VSP6/AG03/run.vspscript -Raw
$air=$base.Replace('0.034342',([double]$mass.X_mm/1000).ToString('F9')).Replace('-0.004426',([double]$mass.Z_mm/1000).ToString('F9')).Replace('4.615','4.0').Replace('33842','29147').Replace('0.0025)','0.0025)').Replace('0.3403,-2','0.340299817,-2').Replace('if(fin){','if(n=="Htail"){SetParmVal(w,"Z_Rel_Location","XForm",0.00001047);}if(fin){')
Copy-Item ../03_Airfoils/AG03.dat main.dat
Copy-Item ../03_Airfoils/NACA0006.dat tail.dat
Set-Content baseline.vspscript $air -Encoding ascii
& '../../../OpenVSP-3.57.1-win64/vspscript.exe' -script baseline.vspscript *> baseline.log
Get-Content baseline.log -Tail 8

