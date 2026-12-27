# Optional. Starts a clean SW session, uses only a local, disposable copy of the archived source.
$ErrorActionPreference='Stop'
if(Get-Process SLDWORKS -ErrorAction SilentlyContinue){throw 'A clean SOLIDWORKS session is required by this isolated verifier.'}
$here=$PSScriptRoot
$job=Join-Path $here ('check_'+[guid]::NewGuid().ToString('N').Substring(0,7))
New-Item -ItemType Directory -Path $job | Out-Null
Expand-Archive -LiteralPath (Join-Path $here 'R41_source_after_pack.zip') -DestinationPath $job
$src=Join-Path $job '03_CAD_R17_R4_1'
Import-Csv -LiteralPath (Join-Path $here 'source_delta.csv') | ForEach-Object {
 if((Get-FileHash -LiteralPath (Join-Path $src $_.path)).Hash -ne $_.post_pack_source_sha256){throw $_.path}
}
$lib='C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist'
Copy-Item -LiteralPath "$lib\SolidWorks.Interop.sldworks.dll","$lib\SolidWorks.Interop.swconst.dll" -Destination $job
& 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /platform:x64 /out:"$job\Verify.exe" /reference:"$job\SolidWorks.Interop.sldworks.dll" /reference:"$job\SolidWorks.Interop.swconst.dll" "$here\Verify.cs"
if ($LASTEXITCODE -ne 0){throw 'Compile failed'}
& "$job\Verify.exe" $src "$job\recheck"
if ($LASTEXITCODE -ne 0){throw 'Recheck failed'}

