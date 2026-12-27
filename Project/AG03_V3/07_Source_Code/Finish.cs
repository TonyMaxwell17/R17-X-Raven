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
var sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");
int pref=(int)swUserPreferenceStringValue_e.swFileLocationsMaterialDatabases;
var prior=sw.GetUserPreferenceStringValue(pref);
try{sw.SetUserPreferenceStringValue(pref,prior+";"+dir);
var rows=File.ReadAllLines(Path.Combine(root,"05_Mass_and_CG","Solid_BOM.csv")).Skip(1).Select(x=>x.Split(',')).ToDictionary(x=>x[0]);
var m=sw.OpenDoc6(afile,2,1,"",ref e,ref w);Check(m!=null,"open asm");var a=(IAssemblyDoc)m;a.ResolveAllLightWeightComponents(false);
var baseConf=m.ConfigurationManager.ActiveConfiguration;baseConf.Name="STRUCTURAL_MANUFACTURING";
var comps=((object[])a.GetComponents(false)).Cast<Component2>().Where(c=>rows.ContainsKey(Path.GetFileNameWithoutExtension(c.GetPathName()))).ToArray();
Check(comps.Length==rows.Count,"resolved count");
using(var f=new StreamWriter(Path.Combine(root,"06_Aerodynamic_Validation","Native_Check.csv"))){
f.WriteLine("Name,Material,Database,Volume_mm3,MeshVolume_mm3,Delta_pct,X_mm,Y_mm,Z_mm,FirstSolidFeature");
foreach(var entry in comps){var comp=entry;
if(comp.IsSuppressed()){
string actual=Path.Combine(dir,Path.GetFileName(comp.GetPathName()));var opened=sw.OpenDoc6(actual,1,1,"",ref e,ref w);Console.WriteLine("repair "+actual+" "+e+" open "+(opened!=null));
sw.ActivateDoc3(m.GetTitle(),false,0,ref w);comp.SetSuppression2(2);
if(comp.GetModelDoc2()==null && opened!=null){m.ClearSelection2(true);Check(comp.Select4(false,null,false),"select unresolved");Check(m.Extension.DeleteSelection2(0),"remove unresolved occurrence");
comp=a.AddComponent5(actual,0,"",false,"",0,0,0);Check(comp!=null,"replace occurrence");comp.Select4(false,null,false);if(comp.IsFixed())a.UnfixComponent();comp.Transform2=(MathTransform)((IMathUtility)sw.GetMathUtility()).CreateTransform(new double[]{1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0});comp.Select4(false,null,false);a.FixComponent();}}var d=(ModelDoc2)comp.GetModelDoc2();Check(d!=null,"unresolved "+comp.Name2);
var p=(IPartDoc)d;var n=Path.GetFileNameWithoutExtension(comp.GetPathName());var r=rows[n];
p.SetMaterialPropertyName2("",Path.Combine(dir,"MMME1050.sldmat"),r[2]);string db;var mat=p.GetMaterialPropertyName2("",out db);Check(mat==r[2],"material "+n);
var mass=(MassProperty)d.Extension.CreateMassProperty();mass.UseSystemUnits=true;
var xyz=(double[])mass.CenterOfMass;double vol=mass.Volume*1e9,target=double.Parse(r[6]);string feat="";
for(var q=(Feature)d.FirstFeature();q!=null;q=(Feature)q.GetNextFeature()){if(new[]{"Boss","Extrusion","Imported"}.Contains(q.GetTypeName2())){feat=q.GetTypeName2();break;}}
f.WriteLine(string.Join(",",n,mat,db,vol,target,100*(vol/target-1),xyz[0]*1000,xyz[1]*1000,xyz[2]*1000,feat));
Check(d.Save3(1,ref e,ref w),"save "+n);
}}
comps=((object[])a.GetComponents(false)).Cast<Component2>().ToArray();var eq=(EquationMgr)m.GetEquationMgr();if(eq.GetCount()==0){
string[] pairs={"WingSpan 680mm","WingChord 110mm","WingIncidence 2deg","SparPosition 31mm","RibThickness 1.6mm","FuselageLength 550mm","FormerThickness 1.6mm","TailArm 340mm","HorizontalTailSpan 280mm","HorizontalTailChord 55mm","HorizontalTailIncidence -2deg","VerticalTailHeight 100mm","VerticalTailRootChord 55mm","VerticalTailTipChord 50mm","FoamBlankThickness 5mm"};
foreach(var line in pairs){var p=line.Split(' ');eq.Add2(-1,"\""+p[0]+"\" = "+p[1],true);}}
string refFile=Path.Combine(dir,"AG03_V3_External_Surface.SLDPRT");
if(!File.Exists(refFile)){
int pref3=(int)swUserPreferenceToggle_e.swMultiCAD_Enable3DInterconnect;bool previous=sw.GetUserPreferenceToggle(pref3);
ModelDoc2 d;try{sw.SetUserPreferenceToggle(pref3,false);d=sw.LoadFile4(Path.Combine(root,"02_STEP","AG03_V3_CFD.step"),"r",null,ref e);}finally{sw.SetUserPreferenceToggle(pref3,previous);}
Check(d!=null,"ref import");Check(d.SaveAs3(refFile,0,1)==0,"ref save");sw.CloseDoc(d.GetTitle());}
sw.ActivateDoc3(m.GetTitle(),false,0,ref w);
if(m.GetConfigurationByName("AERO_REFERENCE")==null){
Check(m.AddConfiguration3("AERO_REFERENCE","","",0)!=null,"aero config");m.ShowConfiguration2("AERO_REFERENCE");
foreach(var comp in comps)comp.SetSuppression2(0);
var part=sw.OpenDoc6(refFile,1,1,"",ref e,ref w);sw.ActivateDoc3(m.GetTitle(),false,0,ref w);
var refComp=a.AddComponent5(refFile,0,"",false,"",0,0,0);Check(refComp!=null,"insert aero");
var tf=(MathTransform)((IMathUtility)sw.GetMathUtility()).CreateTransform(new double[]{1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0});m.ClearSelection2(true);refComp.Select4(false,null,false);if(refComp.IsFixed())a.UnfixComponent();refComp.Transform2=tf;refComp.Select4(false,null,false);a.FixComponent();refComp.ExcludeFromBOM=true;
m.ShowConfiguration2("STRUCTURAL_MANUFACTURING");refComp.SetSuppression2(0);
}
m.ForceRebuild3(false);Check(m.Save3(1,ref e,ref w),"save configs");sw.CloseDoc(m.GetTitle());
m=sw.OpenDoc6(afile,2,1,"STRUCTURAL_MANUFACTURING",ref e,ref w);Check(m!=null,"reopen");a=(IAssemblyDoc)m;a.ResolveAllLightWeightComponents(false);
foreach(var conf in new[]{"AERO_REFERENCE","STRUCTURAL_MANUFACTURING"}){
Check(m.ShowConfiguration2(conf),"activate "+conf);m.ForceRebuild3(false);var live=((object[])a.GetComponents(false)).Cast<Component2>().Where(c=>!c.IsSuppressed()).ToArray();
Console.WriteLine(conf+" resolved "+live.Length);Check(live.Length==(conf=="AERO_REFERENCE"?1:rows.Count) && live.All(c=>File.Exists(c.GetPathName()) && c.GetModelDoc2()!=null),"config references");
}
m.Save3(1,ref e,ref w);var pg=(PackAndGo)m.Extension.GetPackAndGo();pg.SetSaveToName(true,Path.Combine(root,"09_Pack_and_Go","AG03_V3.zip"));var codes=(int[])m.Extension.SavePackAndGo(pg);Check(codes.All(x=>x==0),"Pack and Go");return 0;
}catch(Exception x){Console.WriteLine(x);return 1;}finally{sw.SetUserPreferenceStringValue(pref,prior);}
}}



