$exe='../../../../OpenVSP-3.57.1-win64/vspaero.exe'
foreach($v in 2,4.6){
$n="v$v"
foreach($ext in 'csf','cuts','vkey','vspgeom'){Copy-Item "./model.$ext" "$n.$ext"}
(Get-Content ./model.vspaero -Raw).Replace("Vinf = 3.75","Vinf = $v").Replace("ReCref = 22500","ReCref = $([math]::Round(22500*$v/3.75))")|Set-Content "$n.vspaero" -Encoding ascii
& $exe -omp 2 $n *> "$n.log"
}

