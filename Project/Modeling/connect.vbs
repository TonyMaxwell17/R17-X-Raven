Option Explicit
Dim app
Set app=CreateObject("SldWorks.Application")
app.Visible=True
WScript.Echo app.RevisionNumber
WScript.Echo app.GetDocumentCount
