Option Explicit
Dim sw,doc,folder,fs,names,colors,i,p,errn,warn,ok,old,asm,comp,pts,res,act,title,arr,v,partPath,am,ids,bds,log,oldlinks
Set fs=CreateObject("Scripting.FileSystemObject")
folder=fs.GetParentFolderName(WScript.ScriptFullName) & "\AG03_SW\"
Set log=fs.CreateTextFile(folder & "sw_build.log",True)
Sub report(msg)
 WScript.Echo msg
 log.WriteLine msg
End Sub
Sub stopBuild(msg)
 report "STOP " & msg
 WScript.Quit 1
End Sub
On Error Resume Next
Set sw=GetObject(,"SldWorks.Application")
If Err.Number<>0 Then
 Err.Clear
 Set sw=CreateObject("SldWorks.Application")
End If
On Error GoTo 0
sw.Visible=True
sw.UserControl=True
report "SW " & sw.RevisionNumber
names=Array("01_Fuselage","02_AG03_Wing","03_Horizontal","04_Fin","05_Saddle")
colors=Array(Array(.14,.28,.38),Array(.79,.86,.92),Array(.12,.58,.60),Array(.95,.46,.12),Array(.98,.69,.18))
am=folder & "AG03_Glider.SLDASM"
If fs.FileExists(am) Then stopBuild "assembly already exists"
For i=0 To 4
 partPath=folder & names(i) & ".SLDPRT"
 If Not fs.FileExists(partPath) Then
  p=folder & names(i) & ".step"
  errn=CLng(0)
  old=sw.GetUserPreferenceToggle(691)
  ok=sw.SetUserPreferenceToggle(691,False)
  On Error Resume Next
  Err.Clear
  Set doc=sw.LoadFile4(CStr(p),"r",Nothing,errn)
  res=Err.Number & " " & Err.Description
  Err.Clear
  ok=sw.SetUserPreferenceToggle(691,old)
  On Error GoTo 0
  report "import " & p & " code " & errn & " COM " & res
  If Not IsObject(doc) Then stopBuild "no document"
  If doc Is Nothing Then stopBuild "import failed"
  bds=doc.GetBodies2(0,False)
  If IsEmpty(bds) Then stopBuild "no solid"
  report "solids " & (UBound(bds)+1)
  If UBound(bds)<>0 Then stopBuild "unexpected solid count"
  On Error Resume Next
  arr=doc.MaterialPropertyValues
  v=colors(i)
  arr(0)=CDbl(v(0)):arr(1)=CDbl(v(1)):arr(2)=CDbl(v(2))
  doc.MaterialPropertyValues=arr
  doc.ShowNamedView2 "",7
  doc.ViewZoomtofit2
  On Error GoTo 0
  doc.ForceRebuild3 False
  res=doc.SaveAs3(partPath,0,1)
  report "save " & names(i) & " " & res
  If Not fs.FileExists(partPath) Then stopBuild "part not saved"
  sw.CloseDoc doc.GetTitle
 End If
Next
Set asm=sw.NewDocument("C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2026\templates\gb_assembly.asmdot",0,0,0)
If asm Is Nothing Then stopBuild "no template"
title=asm.GetTitle
For i=0 To 4
 partPath=folder & names(i) & ".SLDPRT"
 errn=CLng(0):warn=CLng(0)
 Set doc=sw.OpenDoc6(partPath,1,1,"",errn,warn)
 If doc Is Nothing Then stopBuild "open part " & errn
 Set act=sw.ActivateDoc3(title,False,0,errn)
 Set comp=asm.AddComponent5(partPath,0,"",False,"",0,0,0)
 If comp Is Nothing Then stopBuild "add part " & i
 asm.ClearSelection2 True
 ok=comp.Select4(False,Nothing,False)
 If Not ok Then stopBuild "selection"
 If comp.IsFixed Then asm.UnfixComponent
 arr=comp.Transform2.ArrayData
 arr(9)=CDbl(0):arr(10)=CDbl(0):arr(11)=CDbl(0)
 Set comp.Transform2=sw.GetMathUtility.CreateTransform(arr)
 asm.ClearSelection2 True
 ok=comp.Select4(False,Nothing,False)
 If Not ok Then stopBuild "fix selection"
 asm.FixComponent
 report "placed " & comp.Name2 & " fixed=" & comp.IsFixed
 asm.ClearSelection2 True
 sw.CloseDoc doc.GetTitle
Next
asm.ForceRebuild3 False
asm.ShowNamedView2 "",7
asm.ViewZoomtofit2
res=asm.SaveAs3(am,0,1)
report "assembly save " & res
If Not fs.FileExists(am) Then stopBuild "save assembly"
sw.CloseDoc asm.GetTitle
errn=CLng(0):warn=CLng(0)
Set asm=sw.OpenDoc6(am,2,1,"",errn,warn)
If asm Is Nothing Then stopBuild "reopen"
report "reopen " & errn & " warnings " & warn
asm.ResolveAllLightWeightComponents False
ids=asm.GetComponents(False)
report "components " & (UBound(ids)+1)
For i=0 To UBound(ids)
 Set comp=ids(i)
 arr=comp.Transform2.ArrayData
 report comp.Name2 & " origin " & arr(9) & " " & arr(10) & " " & arr(11) & " fixed=" & comp.IsFixed & " suppressed=" & comp.IsSuppressed & " " & comp.GetPathName
Next
asm.ShowNamedView2 "",7
asm.ViewZoomtofit2
asm.GraphicsRedraw2
ok=asm.SaveBMP(folder & "SW_preview.bmp",1250,850)
report "preview " & ok
log.Close

