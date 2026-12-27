using System;
using System.Linq;
using System.IO;
using System.Runtime.InteropServices;
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;
class Finish{
static int e,w; static void Check(bool x,string msg){if(!x)throw new Exception(msg);}
[STAThread]static int Main(){
string root=Path.GetFullPath(".."),dir=Path.Combine(root,"01_SOLIDWORKS"),afile=Path.Combine(dir,"AG03_V3.SLDASM");
ISldWorks sw;try{sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");}catch{sw=(ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application"));}sw.Visible=true;sw.UserControl=true;
int pref=(int)swUserPreferenceStringValue_e.swFileLocationsMaterialDatabases;
var prior=sw.GetUserPreferenceStringValue(pref);
try{sw.SetUserPreferenceStringValue(pref,prior+";"+dir);
var rows=File.ReadAllLines(Path.Combine(root,"05_Mass_and_CG","Solid_BOM.csv")).Skip(1).Select(x=>x.Split(',')).ToDictionary(x=>x[0]);
var m=sw.OpenDoc6(afile,2,1,"",ref e,ref w);Check(m!=null,"open asm");var a=(IAssemblyDoc)m;a.ResolveAllLightWeightComponents(false);
Console.WriteLine("configs "+string.Join(",",(string[])m.GetConfigurationNames())+" active "+m.ConfigurationManager.ActiveConfiguration.Name);foreach(string conf in new[]{"GLUE_INTERFACES","AERO_REFERENCE","STRUCTURAL_MANUFACTURING"}){
Check(m.ConfigurationManager.ActiveConfiguration.Name==conf || m.ShowConfiguration2(conf),"activate "+conf);a=(IAssemblyDoc)m;
var all=((object[])a.GetComponents(false)).Cast<Component2>().ToArray();
foreach(var comp in all){bool external=comp.Name2.Contains("External_Surface");bool suppress=conf=="GLUE_INTERFACES"?!(comp.Name2.Contains("Stabilizer")||comp.Name2.Contains("TailSeat")||comp.Name2.Contains("_Deck-")):external!=(conf=="AERO_REFERENCE");if(comp.IsSuppressed()!=suppress){int status=comp.SetSuppression2(suppress?0:2);if(comp.IsSuppressed()!=suppress)throw new Exception("configuration "+conf+" "+comp.Name2+" status "+status);}}
m.ForceRebuild3(false);Check(m.Save3(1,ref e,ref w),"save "+conf);
}
sw.CloseDoc(m.GetTitle());m=sw.OpenDoc6(afile,2,1,"STRUCTURAL_MANUFACTURING",ref e,ref w);a=(IAssemblyDoc)m;
foreach(var conf in new[]{"GLUE_INTERFACES","AERO_REFERENCE","STRUCTURAL_MANUFACTURING"}){
Check(m.ConfigurationManager.ActiveConfiguration.Name==conf || m.ShowConfiguration2(conf),"show config");a.ResolveAllLightWeightComponents(false);var live=((object[])a.GetComponents(false)).Cast<Component2>().Where(c=>!c.IsSuppressed()).ToArray();
Console.WriteLine(conf+" resolved "+live.Length);Check(live.Length==(conf=="AERO_REFERENCE"?1:conf=="GLUE_INTERFACES"?5:rows.Count+1) && live.All(c=>File.Exists(c.GetPathName()) && c.GetModelDoc2()!=null),"config references");
}
m.ClearSelection2(true);m.ForceRebuild3(false);
using(var f=new StreamWriter(Path.Combine(root,"06_Aerodynamic_Validation","Assembly_References.csv"))){
f.WriteLine("Name,File,Suppressed,Fixed,Mates,Material,Mass_g,Volume_mm3,TransformError,RebuildErrors");
foreach(Component2 c in (object[])a.GetComponents(false)){
if(c.IsSuppressed()){f.WriteLine(c.Name2+","+c.GetPathName()+",True");continue;}
var d=(ModelDoc2)c.GetModelDoc2();var mp=(MassProperty)d.Extension.CreateMassProperty();mp.UseSystemUnits=true;string db;string mat=((IPartDoc)d).GetMaterialPropertyName2("",out db);
var mates=(object[])c.GetMates();double[] tr=(double[])c.Transform2.ArrayData;double err=tr.Zip(new double[]{1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0},(x,y)=>Math.Abs(x-y)).Max();
int errors=0;for(var feat=(Feature)d.FirstFeature();feat!=null;feat=(Feature)feat.GetNextFeature()){bool warn;if(feat.GetErrorCode2(out warn)!=0 && !warn)errors++;}
f.WriteLine(string.Join(",",c.Name2,c.GetPathName(),false,c.IsFixed(),mates==null?0:mates.Length,mat,mp.Mass*1000,mp.Volume*1e9,err,errors));}}
var mgr=a.InterferenceDetectionManager;mgr.TreatCoincidenceAsInterference=false;
try{object[] hits=(object[])mgr.GetInterferences();using(var f=new StreamWriter(Path.Combine(root,"06_Aerodynamic_Validation","Interference_Report.csv"))){f.WriteLine("ComponentA,ComponentB,Volume_mm3");if(hits!=null)foreach(Interference h in hits)f.WriteLine(string.Join(",",((object[])h.Components).Cast<Component2>().Select(c=>c.Name2))+","+h.Volume*1e9);}}finally{mgr.Done();}
m.Save3(1,ref e,ref w);var pg=(PackAndGo)m.Extension.GetPackAndGo();pg.SetSaveToName(true,Path.Combine(root,"09_Pack_and_Go","AG03_V3_Final.zip"));var codes=(int[])m.Extension.SavePackAndGo(pg);Check(codes.All(x=>x==0),"Pack and Go");return 0;
}catch(Exception x){Console.WriteLine(x);return 1;}finally{sw.SetUserPreferenceStringValue(pref,prior);}
}}







