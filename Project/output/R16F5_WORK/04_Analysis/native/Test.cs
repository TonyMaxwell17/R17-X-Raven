using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
class Test{
[STAThread] static void Main(){
 var sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");
 string p=Path.GetFullPath("../01_CAD/R16F4_FINAL.SLDASM");
 ModelDoc2 m=sw.ActiveDoc as ModelDoc2;
 if(m==null||!String.Equals(m.GetPathName(),p,StringComparison.OrdinalIgnoreCase))throw new Exception("activate F");
 IAssemblyDoc ass=(IAssemblyDoc)m;
 int n=0;
 foreach(Component2 c in (Array)ass.GetComponents(false)){
 var d=(ModelDoc2)c.GetModelDoc2();var part=(IPartDoc)d;
 var bs=(Array)part.GetBodies2(c.Name2.Contains("Film")?1:0,false);if(bs==null||bs.Length!=1)throw new Exception(c.Name2);
 var b=(IBody2)bs.GetValue(0);
 var result=b.Check3.Count; Console.WriteLine(c.Name2+" "+result);n++;
 }
 Console.WriteLine("Verified "+n);
 var mgr=ass.InterferenceDetectionManager;
 bool prev=mgr.TreatCoincidenceAsInterference;
 try{mgr.TreatCoincidenceAsInterference=false;
 var list=(Array)mgr.GetInterferences();Console.WriteLine("Interferences "+(list==null?0:list.Length));
 if(list!=null)foreach(IInterference hit in list){Console.WriteLine(hit.Volume*1e9+" mm3 "+String.Join(" ",((Array)hit.Components).Cast<Component2>().Select(a=>a.Name2)));}
 }finally{mgr.TreatCoincidenceAsInterference=prev;mgr.Done();}
}}



