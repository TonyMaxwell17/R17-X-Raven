using System;using System.IO;using System.Linq;using System.Runtime.InteropServices;using SolidWorks.Interop.sldworks;using SolidWorks.Interop.swconst;
class CloseShell{
static int e,w;static void Check(bool x,string s){if(!x)throw new Exception(s);}
[STAThread]static int Main(){string root=Path.GetFullPath(".."),dir=Path.Combine(root,"01_SOLIDWORKS");var sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");int dbkey=(int)swUserPreferenceStringValue_e.swFileLocationsMaterialDatabases;string olddb=sw.GetUserPreferenceStringValue(dbkey);
try{sw.SetUserPreferenceStringValue(dbkey,olddb+";"+dir);
var m=sw.OpenDoc6(Path.Combine(dir,"AG03_V3.SLDASM"),2,1,"STRUCTURAL_MANUFACTURING",ref e,ref w);m.ShowConfiguration2("STRUCTURAL_MANUFACTURING");var a=(IAssemblyDoc)m;
var all=((object[])a.GetComponents(false)).Cast<Component2>().ToArray();var floor=all.First(c=>c.Name2.Contains("_Floor-"));
foreach(string suffix in new[]{"Floor","Deck","SideL","SideR","NoseClosure","TailClosure"}){
string name="AG03_V3_"+suffix,file=Path.Combine(dir,name+".SLDPRT");bool cap=suffix.Contains("Closure");
var comp=all.FirstOrDefault(c=>c.Name2.StartsWith(name+"-"));ModelDoc2 d=comp==null?null:(ModelDoc2)comp.GetModelDoc2();if(d!=null && ((IPartDoc)d).FeatureByName("Trim_to_XFL_Envelope")!=null)continue;if(cap && comp!=null)continue;
int pref=(int)swUserPreferenceToggle_e.swMultiCAD_Enable3DInterconnect;bool old=sw.GetUserPreferenceToggle(pref);ModelDoc2 src;
string temp=Path.Combine(Path.GetTempPath(),"V3clip_"+Guid.NewGuid().ToString("N")+".step");
File.Copy(Path.Combine(root,"02_STEP",name+".step"),temp);
try{sw.SetUserPreferenceToggle(pref,false);src=sw.LoadFile4(temp,"r",null,ref e);}finally{sw.SetUserPreferenceToggle(pref,old);}
var b=(object[])((IPartDoc)src).GetBodies2(0,false);Check(b!=null&&b.Length==1,"import "+name);
if(!cap){
var copy=(Body2)((Body2)b[0]).Copy();sw.OpenDoc6(file,1,1,"",ref e,ref w);sw.ActivateDoc3(d.GetTitle(),false,0,ref e);var p=(IPartDoc)d;
var orig=(Body2)((object[])p.GetBodies2(0,false))[0];d.ClearSelection2(true);orig.Select2(false,null);Check(d.FeatureManager.InsertDeleteBody2(false)!=null,"replace "+name);
var feat=(Feature)p.CreateFeatureFromBody3(copy,false,0);Check(feat!=null,"trim "+name);feat.Name="Trim_to_XFL_Envelope";
Check(d.Save3(1,ref e,ref w),"save trimmed "+name);sw.CloseDoc(src.GetTitle());sw.CloseDoc(d.GetTitle());
}else{var p=(IPartDoc)src;p.SetMaterialPropertyName2("",Path.Combine(dir,"MMME1050.sldmat"),"Depron");string db;Check(p.GetMaterialPropertyName2("",out db)=="Depron","cap material");
src.Extension.CustomPropertyManager[""].Add3("Stock_mm",30,"5",2);Check(src.SaveAs3(file,0,1)==0,"save closure");
sw.ActivateDoc3(m.GetTitle(),false,0,ref e);var c=a.AddComponent5(file,0,"",false,"",0,0,0);Check(c!=null,"add closure");
c.Select4(false,null,false);if(c.IsFixed())a.UnfixComponent();c.Transform2=(MathTransform)((IMathUtility)sw.GetMathUtility()).CreateTransform(new double[]{1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0});m.ClearSelection2(true);floor.Select4(false,null,false);c.Select4(true,null,false);
int err;var mate=a.AddMate5((int)swMateType_e.swMateLOCK,0,false,0,0,0,1,1,0,0,0,false,false,0,out err);Check(mate!=null&&err==1,"closure mate");sw.CloseDoc(src.GetTitle());}
sw.ActivateDoc3(m.GetTitle(),false,0,ref e);m.Save3(1,ref e,ref w);File.Delete(temp);Console.WriteLine(name);
}
string cover=Path.Combine(dir,"AG03_V3_EasyCoat.SLDPRT");var film=sw.OpenDoc6(cover,1,1,"",ref e,ref w);sw.ActivateDoc3(film.GetTitle(),false,0,ref e);
var line=File.ReadAllLines(Path.Combine(root,"05_Mass_and_CG","Covering.csv"))[1].Split(',');double kg=double.Parse(line[5])*.001;double[] center=line.Skip(6).Take(3).Select(s=>double.Parse(s)*.001).ToArray();
var mp=(MassProperty2)film.Extension.CreateMassProperty2();mp.UseSystemUnits=true;var opt=(MassPropertyOverrideOptions)mp.GetOverrideOptions();opt.OverrideMass=true;opt.SetOverrideMassValue(kg);opt.OverrideCenterOfMass=true;opt.SetOverrideCenterOfMassValue(center,"");mp.SetOverrideOptions(opt,1,null);
Check(film.Save3(1,ref e,ref w),"save surface mass");Console.WriteLine("film mass kg "+mp.Mass);sw.CloseDoc(film.GetTitle());
return 0;}catch(Exception x){Console.WriteLine(x);return 1;}finally{sw.SetUserPreferenceStringValue(dbkey,olddb);}
}}

