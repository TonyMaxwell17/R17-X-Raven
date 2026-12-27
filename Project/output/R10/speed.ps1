$exe='../../../OpenVSP-3.57.1-win64/vspaero.exe'
foreach($v in 2,4.6){
$n="v$v"
foreach($ext in 'csf','cuts','vkey','vspgeom'){Copy-Item "../R4/aero/model.$ext" "$n.$ext"}
(Get-Content ../R4/aero/model.vspaero -Raw).Replace("Vinf = 3.75","Vinf = $v").Replace("ReCref = 27500","ReCref = $([math]::Round(27500*$v/3.75))")|Set-Content "$n.vspaero" -Encoding ascii
& $exe -omp 2 $n *> "$n.log"
}
