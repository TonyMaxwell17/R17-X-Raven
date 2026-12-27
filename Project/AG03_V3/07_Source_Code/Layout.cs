using System;using System.Linq;using System.IO;using System.Runtime.InteropServices;using SolidWorks.Interop.sldworks;using SolidWorks.Interop.swconst;
class Layout{
static int e,w;static void Check(bool x,string s){if(!x)throw new Exception(s);}
[STAThread]static int Main(){var sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");string root=Path.GetFullPath(".."),dir=Path.Combine(root,"01_SOLIDWORKS"),file=Path.Combine(dir,"AG03_V3.SLDASM");try{
var m=sw.OpenDoc6(file,2,1,"STRUCTURAL_MANUFACTURING",ref e,ref w);m.ShowConfiguration2("STRUCTURAL_MANUFACTURING");var a=(IAssemblyDoc)m;
var rows=File.ReadAllLines(Path.Combine(root,"05_Mass_and_CG","Solid_BOM.csv")).Skip(1).Select(s=>s.Split(',')).ToDictionary(row=>row[0]);string surf=Path.Combine(dir,"AG03_V3_EasyCoat.SLDPRT");
if(!File.Exists(surf)){
int key=(int)swUserPreferenceToggle_e.swMultiCAD_Enable3DInterconnect;bool old=sw.GetUserPreferenceToggle(key);ModelDoc2 d;
try{sw.SetUserPreferenceToggle(key,false);d=sw.LoadFile4(Path.Combine(root,"02_STEP","AG03_V3_EasyCoat_Surface.step"),"r",null,ref e);}finally{sw.SetUserPreferenceToggle(key,old);}
Check(d!=null,"cover import");if(d.GetType()==2){var facesAsm=(IAssemblyDoc)d;facesAsm.ResolveAllLightWeightComponents(false);var dd=(ModelDoc2)sw.NewPart();var dest=(IPartDoc)dd;foreach(Component2 cc in (object[])facesAsm.GetComponents(true)){var src=(IPartDoc)cc.GetModelDoc2();foreach(IBody2 original in (object[])src.GetBodies2(1,false)){var copy=(IBody2)original.Copy();copy.ApplyTransform(cc.Transform2);Check(dest.CreateFeatureFromBody3(copy,false,0)!=null,"sheet copy");}}sw.CloseDoc(d.GetTitle());d=dd;}var p=(IPartDoc)d;var bodies=(object[])p.GetBodies2(0,false);var sheets=(object[])p.GetBodies2(1,false);
Console.WriteLine("cover solids "+(bodies==null?0:bodies.Length)+" sheets "+(sheets==null?0:sheets.Length));Check((bodies==null || bodies.Length==0) && sheets!=null && sheets.Length>0,"surface-only covering");
var cp=d.Extension.CustomPropertyManager[""];cp.Add3("ArealDensity_g_m2",30,"60",2);cp.Add3("Material",30,"Easy Coat",2);cp.Add3("Mass_g",30,"9.119874",2);
d.MaterialPropertyValues=new double[]{.58,.8,1,.35,.6,.25,.25,.78,0};Check(d.SaveAs3(surf,0,1)==0,"save cover");sw.CloseDoc(d.GetTitle());}
sw.ActivateDoc3(m.GetTitle(),false,0,ref e);var all=((object[])a.GetComponents(false)).Cast<Component2>().ToArray();
if(!all.Any(c=>c.Name2.Contains("EasyCoat"))){
var pd=sw.OpenDoc6(surf,1,1,"",ref e,ref w);sw.ActivateDoc3(m.GetTitle(),false,0,ref e);var c=a.AddComponent5(surf,0,"",false,"",0,0,0);Check(c!=null,"cover instance");c.Select4(false,null,false);if(c.IsFixed())a.UnfixComponent();c.Transform2=(MathTransform)((IMathUtility)sw.GetMathUtility()).CreateTransform(new double[]{1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0});
c.Select4(false,null,false);a.FixComponent();m.Save3(1,ref e,ref w);}
all=((object[])a.GetComponents(false)).Cast<Component2>().ToArray();
var datum=all.First(c=>c.Name2.Contains("_Floor-"));int nmates=0;
foreach(var comp in all.Where(c=>!c.IsSuppressed() && c.Name2!=datum.Name2 && c.IsFixed())){
m.ClearSelection2(true);comp.Select4(false,null,false);a.UnfixComponent();m.ClearSelection2(true);datum.Select4(false,null,false);comp.Select4(true,null,false);
int err;var mate=a.AddMate5((int)swMateType_e.swMateLOCK,0,false,0,0,0,1,1,0,0,0,false,false,0,out err);
if(mate==null||err!=(int)swAddMateError_e.swAddMateError_NoError){m.ClearSelection2(true);comp.Select4(false,null,false);a.FixComponent();Console.WriteLine("fixed "+comp.Name2+" mate status "+err);}else nmates++;
}
Console.WriteLine("lock mates "+nmates);
foreach(var group in all.Where(c=>!c.IsSuppressed()).GroupBy(c=>{var n=Path.GetFileNameWithoutExtension(c.GetPathName());return rows.ContainsKey(n)?rows[n][1]:"06_Covering";})){
m.ClearSelection2(true);foreach(var c in group)c.Select4(true,null,false);Feature folder=m.FeatureManager.InsertFeatureTreeFolder2(2);if(folder!=null)folder.Name=group.Key;}
m.ClearSelection2(true);
if(m.GetConfigurationByName("GLUE_INTERFACES")==null)m.AddConfiguration3("GLUE_INTERFACES","","",0);
foreach(string cfg in new[]{"GLUE_INTERFACES","AERO_REFERENCE","STRUCTURAL_MANUFACTURING"}){
m.ShowConfiguration2(cfg);var allc=((object[])a.GetComponents(false)).Cast<Component2>().ToArray();
foreach(var c in allc){string n=c.Name2;bool external=n.Contains("External_Surface");bool active=cfg=="AERO_REFERENCE"?external:cfg=="GLUE_INTERFACES"?n.Contains("Stabilizer")||n.Contains("TailSeat")||n.Contains("_Deck-"):!external;if(c.IsSuppressed()==active)c.SetSuppression2(active?2:0);}
m.ForceRebuild3(false);Check(m.Save3(1,ref e,ref w),"save "+cfg);}
sw.CloseDoc(m.GetTitle());m=sw.OpenDoc6(file,2,1,"STRUCTURAL_MANUFACTURING",ref e,ref w);a=(IAssemblyDoc)m;
foreach(string cfg in new[]{"AERO_REFERENCE","GLUE_INTERFACES","STRUCTURAL_MANUFACTURING"}){
m.ShowConfiguration2(cfg);a.ResolveAllLightWeightComponents(false);var active=((object[])a.GetComponents(false)).Cast<Component2>().Where(c=>!c.IsSuppressed()).ToArray();Check(active.All(c=>c.GetModelDoc2()!=null && File.Exists(c.GetPathName())),"unresolved");Console.WriteLine(cfg+" "+active.Length);
foreach(var c in active){double[] t=(double[])c.Transform2.ArrayData;Check(Math.Abs(t[9])+Math.Abs(t[10])+Math.Abs(t[11])<1e-7,"offset "+c.Name2);}}
var pg=(PackAndGo)m.Extension.GetPackAndGo();pg.SetSaveToName(true,Path.Combine(root,"09_Pack_and_Go","AG03_V3.zip"));Check(((int[])m.Extension.SavePackAndGo(pg)).All(x=>x==0),"pack");
return 0;}catch(Exception ex){Console.WriteLine(ex);return 1;}}}



