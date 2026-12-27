param([string]$InteropDir="",[switch]$FuselageOnly)
$ErrorActionPreference="Stop"
Set-Location -LiteralPath $PSScriptRoot
if (!$InteropDir) {
 $dll=Get-ChildItem -LiteralPath "$env:ProgramFiles\SOLIDWORKS Corp" -Filter SolidWorks.Interop.sldworks.dll -Recurse -ErrorAction SilentlyContinue | Where-Object {Test-Path (Join-Path $_.DirectoryName 'SolidWorks.Interop.swconst.dll')} | Sort-Object @{Expression={$_.FullName -match 'api\\redist'};Descending=$true} | Select-Object -First 1
 if(!$dll){throw "Pass -InteropDir with your SOLIDWORKS api redist folder."}
 $InteropDir=$dll.DirectoryName
}
$csc="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$ref1=Join-Path $InteropDir "SolidWorks.Interop.sldworks.dll"
$ref2=Join-Path $InteropDir "SolidWorks.Interop.swconst.dll"
foreach($ref in @($ref1,$ref2)){ if(!(Test-Path (Split-Path $ref -Leaf))){Copy-Item -LiteralPath $ref -Destination $PSScriptRoot} }
$out="Builder_"+[Guid]::NewGuid().ToString("N")+".exe"
& $csc /nologo /platform:x64 /target:exe "/reference:$ref1" "/reference:$ref2" "/out:$out" Build.cs
if($LASTEXITCODE -ne 0){throw "Build.cs compilation failed."}
if($FuselageOnly){& (Join-Path $PSScriptRoot $out) fuselage}else{& (Join-Path $PSScriptRoot $out) full}
if($LASTEXITCODE -ne 0){throw "See newest Native_*\native.log"}
