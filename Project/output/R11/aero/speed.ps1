$vsp=(Resolve-Path '../../../../OpenVSP-3.57.1-win64').Path
foreach($v in 2,3,4.5,3.75) {
$n=if($v -eq 3.75){'side'}else{"v$v"}
foreach($ext in 'csf','cuts','vkey','vspgeom'){Copy-Item "model.$ext" "$n.$ext"}
$inp=(Get-Content model.vspaero -Raw).Replace("Vinf = 3.75","Vinf = $v").Replace("ReCref = 22500","ReCref = $([math]::Round(22500*$v/3.75))")
if($n -eq "side"){$inp=$inp.Replace("AoA = 2, 3.5, 5, 6.5","AoA = 5").Replace("Beta = 0 ","Beta = -2, 2 ")}
$inp|Set-Content "$n.vspaero" -Encoding ascii
& "$vsp/vspaero.exe" -omp 2 $n *> "$n.log"
}
