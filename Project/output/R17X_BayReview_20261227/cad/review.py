from pathlib import Path
import sys,os
import win32com.client as com
from win32com.client import VARIANT
import pythoncom
sys.path.insert(0,str(Path.home()/'.codex/skills/solidworks-automation-skill/scripts'))
from sw_review import run_review
root=Path(__file__).resolve().parent/'A'; asm=root/'SW/R17_FINAL.SLDASM'
i=lambda:VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4,0)
def call(x,key):
 a=getattr(x,key)
 return a() if callable(a) and not hasattr(a,'_oleobj_') else a
sw=com.DispatchEx('SldWorks.Application.34')
assert not sw.UserControl and not call(sw,'GetDocumentCount')
e,w=i(),i()
try:
 m=sw.OpenDoc6(str(asm),2,3,'',e,w)
 assert m is not None and e.value==0 and Path(call(m,'GetPathName'))==asm
 print('read only',e.value,w.value)
 report,path=run_review(m,root/'preview',basename='bay',expected_outputs=list(map(str,[asm,root/'R17_FINAL.step',root/'R17_Body.step'])))
 print(report['evaluation'])
 sw.CloseDoc(call(m,'GetTitle'))
finally:
 if not sw.UserControl and not call(sw,'GetDocumentCount'):call(sw,'ExitApp')
