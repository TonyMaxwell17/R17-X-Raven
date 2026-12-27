using System;
using System.Linq;using System.Collections.Generic;
using System.Globalization;
using SolidWorks.Interop.swconst;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
class Build {
 static ISldWorks sw;
 static int e,w;
 static void Check(bool b,string t){if(!b)throw new Exception(t);}
 static void Log(string a){Console.WriteLine(a);File.AppendAllText("native.log",a+"\r\n");}
 static string path(string a){return Path.GetFullPath(a);}
 static void View(ModelDoc2 d){d.ShowNamedView2("",7);d.ViewZoomtofit2();d.GraphicsRedraw2();}
 [STAThread] static int Main(string[] args){
 try{
 string root=AppDomain.CurrentDomain.BaseDirectory;
 root=Path.GetFullPath(Path.Combine(root,".."));
 string input=Path.Combine(root,"02_STEP");
 string[][] manifest=File.ReadAllLines(Path.Combine(root,"05_Mass_and_CG","Solid_BOM.csv")).Skip(1).Select(line=>line.Split(',')).OrderBy(row=>row[0].EndsWith("LE")?1:0).ToArray();
 string[] names=manifest.Select(row=>row[0]).ToArray();
 string output=Path.Combine(root,"01_SOLIDWORKS");
 Directory.SetCurrentDirectory(output);
 try{sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");}
 catch{sw=(ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application"));}
 sw.Visible=true;sw.UserControl=true;
 Log("SW "+sw.RevisionNumber());
 sw.CommandInProgress=false;
 string template=sw.GetUserPreferenceStringValue((int)swUserPreferenceStringValue_e.swDefaultTemplateAssembly);
 Check(File.Exists(template),"Configure a default assembly template.");
 int pref=(int)swUserPreferenceToggle_e.swMultiCAD_Enable3DInterconnect;
 double[][] clr={new double[]{.86,.64,.35},new double[]{.66,.86,.96}};
 string am=path("AG03_V3.SLDASM");
 for(int i=0;i<names.Length;i++){
 string p=Path.Combine(input,names[i]+".step"),dst=path(names[i]+".SLDPRT");
 if(File.Exists(dst))continue;
 string staged=null;ModelDoc2 doc=null;
 if(manifest[i][1]=="02_Main_Wing" || names[i].EndsWith("Horizontal_Stabilizer")){
 var group=names[i].Substring(8);bool horizontal=group=="Horizontal_Stabilizer";double chord=horizontal?55:110;
 double angle=(horizontal?-2:2)*Math.PI/180,ca=Math.Cos(angle),sa=Math.Sin(angle);
 double start=-340,depth=680,left=0,right=110;
 if(horizontal){left=0;right=55;start=-140;depth=280;}
 if(group=="LE")right=3.2;
 if(group=="TE")left=101;
 if(group=="Spar"){left=31;right=34.2;}
 if(group.StartsWith("Rib")){double[] ys={-339.2,-297,-255,-213,-171,-129,-87,-45,-6,6,45,87,129,171,213,255,297,339.2};start=ys[int.Parse(group.Substring(3,2))]-.8;depth=1.6;left=group.EndsWith("Front")?3.2:34.2;right=group.EndsWith("Front")?31:101;}
 var air=File.ReadAllLines(Path.Combine(root,"03_Airfoils",horizontal?"NACA0006.dat":"AG03.dat")).Skip(1).Where(line=>line.Trim()!="").Select(line=>line.Split((char[])null,StringSplitOptions.RemoveEmptyEntries).Select(x=>double.Parse(x,CultureInfo.InvariantCulture)*chord).ToArray()).ToArray();
 int nose=Array.FindIndex(air,q=>q[0]==air.Min(j=>j[0]));left=Math.Max(left,air[nose][0]);
 doc=(ModelDoc2)sw.NewPart();Feature plane=(Feature)doc.FirstFeature();int planes=0;
 while(plane!=null){if(plane.GetTypeName2()=="RefPlane" && ++planes==2)break;plane=(Feature)plane.GetNextFeature();}
 Check(plane.Select2(false,0),"top plane");var sk=doc.SketchManager;sk.InsertSketch(true);sk.AddToDB=true;
 var ends=new List<double[]>();
 foreach(var side in new[]{air.Take(nose+1).Reverse().ToArray(),air.Skip(nose).ToArray()}){
 Func<double,double[]> at=x=>{int j=1;while(j<side.Length-1 && side[j][0]<x)j++;var a1=side[j-1];var a2=side[j];return new[]{x,a1[1]+(a2[1]-a1[1])*(x-a1[0])/(a2[0]-a1[0])};};
 var points=new[]{at(left)}.Concat(side.Where(q=>q[0]>left+1e-8 && q[0]<right-1e-8)).Concat(new[]{at(right)}).Select(q=>{double x=q[0]+(horizontal?.3:0);return new[]{((horizontal?340:0)+ca*x+sa*q[1])*.001,(sa*x-ca*q[1])*.001,0};}).ToArray();
 if(points.Length==2)sk.CreateLine(points[0][0],points[0][1],0,points[1][0],points[1][1],0);
 else Check(sk.CreateSpline2(points.SelectMany(q=>q).ToArray(),false)!=null,"spline");
 ends.Add(points.First());ends.Add(points.Last());
 }
 for(int k=0;k<2;k++){var a1=ends[k];var a2=ends[k+2];if(Math.Abs(a1[0]-a2[0])+Math.Abs(a1[1]-a2[1])>1e-9)sk.CreateLine(a1[0],a1[1],0,a2[0],a2[1],0);}
 sk.AddToDB=false;sk.InsertSketch(true);
 Feature boss=doc.FeatureManager.FeatureExtrusion2(true,false,false,0,0,depth*.001,0,false,false,false,false,0,0,false,false,false,false,true,true,true,3,Math.Abs(start)*.001,start<0);
 Check(boss!=null,"native profile "+names[i]);boss.Name=group+"_Span";
 }else{
 staged=Path.Combine(Path.GetTempPath(),"V3_"+Guid.NewGuid().ToString("N")+".step");File.Copy(p,staged);p=staged;
 bool prev=sw.GetUserPreferenceToggle(pref);
 try{sw.SetUserPreferenceToggle(pref,false);e=0;doc=sw.LoadFile4(p,"r",null,ref e);}
 finally{sw.SetUserPreferenceToggle(pref,prev);}
 Check(doc!=null,"import "+p+" "+e);
 sw.ActivateDoc3(doc.GetTitle(),false,0,ref w);doc.ForceRebuild3(false);Array bs=(Array)((IPartDoc)doc).GetBodies2(0,false);
 Log(names[i]+" "+doc.GetTitle()+" bodies "+(bs==null?0:bs.Length)+" surfaces "+(((Array)((IPartDoc)doc).GetBodies2(1,false))??new object[0]).Length);Check(bs!=null && bs.Length==1,"solids "+p);
 double volume=((double[])((IBody2)bs.GetValue(0)).GetMassProperties(1))[3]*1e9;
}
 string lib=Path.Combine(output,"MMME1050.sldmat");
 ((IPartDoc)doc).SetMaterialPropertyName2(doc.ConfigurationManager.ActiveConfiguration.Name,lib,manifest[i][2]);
 string db; string assigned=((IPartDoc)doc).GetMaterialPropertyName2(doc.ConfigurationManager.ActiveConfiguration.Name,out db);
 Log("material readback "+assigned+" db "+db);
 var custom=doc.Extension.CustomPropertyManager[""];
 custom.Add3("Stock_mm",30,manifest[i][3],2);
 custom.Add3("Grain",30,manifest[i][2]=="Depron"?"N/A":names[i].Contains("Rib")?"Chordwise":manifest[i][1]=="02_Main_Wing"?"Spanwise":names[i].Contains("Former")?"Cross section":"Longitudinal",2);
 Log("saved material "+names[i]+" "+assigned);
 doc.MaterialPropertyValues=new double[]{clr[manifest[i][2]=="Balsa"?0:1][0],clr[manifest[i][2]=="Balsa"?0:1][1],clr[manifest[i][2]=="Balsa"?0:1][2],.35,.75,.25,.25,0,0};
 doc.ForceRebuild3(false);View(doc);
 int r=doc.SaveAs3(dst,0,1);Check(r==0 && File.Exists(dst),"part save "+r);sw.CloseDoc(doc.GetTitle());
 }
 if(!File.Exists(am)){
 ModelDoc2 ad=(ModelDoc2)sw.NewDocument(template,0,0,0);
 Check(ad!=null,"template");
 IAssemblyDoc asm=(IAssemblyDoc)ad;
 string title=ad.GetTitle();
 string[] files=names.Select(n=>path(n+".SLDPRT")).ToArray();
 double[] matrix={1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0};
 var placed=(object[])asm.AddComponents3(files,files.SelectMany(n=>matrix).ToArray(),files.Select(n=>"").ToArray());
 Check(placed!=null && placed.Length==files.Length,"batch placement");
 foreach(Component2 comp in placed){ad.ClearSelection2(true);Check(comp.Select4(false,null,false),"select");asm.FixComponent();}
 ad.ForceRebuild3(false);View(ad);
 int result=ad.SaveAs3(am,0,1);Check(result==0 && File.Exists(am),"asm save "+result);
 sw.CloseDoc(ad.GetTitle());
 }
 ModelDoc2 m=sw.OpenDoc6(am,2,1,"",ref e,ref w);
 Log("reopen errors "+e+" warnings "+w);Check(m!=null,"reopen");
 IAssemblyDoc a=(IAssemblyDoc)m;a.ResolveAllLightWeightComponents(false);
 m.ForceRebuild3(false);
 Array components=(Array)a.GetComponents(false);
 Check(components.Length==names.Length,"component count");
 foreach(Component2 c in components){
 double[] tr=(double[])c.Transform2.ArrayData;
 Log(c.Name2+" "+c.IsFixed()+" "+c.IsSuppressed()+" "+string.Join(",",tr));
 Check(!c.IsSuppressed()&&c.IsFixed()&&File.Exists(c.GetPathName())&&c.GetModelDoc2()!=null,"component unresolved");
 Check(Math.Abs(tr[9])+Math.Abs(tr[10])+Math.Abs(tr[11])<1e-7,"transform");
 }
 foreach(var view in new[]{1,2,5,7}){m.ShowNamedView2("",view);m.ViewZoomtofit2();m.SaveBMP(Path.Combine(root,"08_Preview","View_"+view+".bmp"),1280,900);}
 var mgr=a.InterferenceDetectionManager;mgr.TreatCoincidenceAsInterference=false;
 try{object[] hits=(object[])mgr.GetInterferences();using(var f=new StreamWriter(Path.Combine(root,"06_Aerodynamic_Validation","Interference_Report.csv"))){f.WriteLine("ComponentA,ComponentB,Volume_mm3");if(hits!=null)foreach(Interference h in hits){f.WriteLine(string.Join(",",((object[])h.Components).Cast<Component2>().Select(c=>c.Name2))+","+h.Volume*1e9);}}}finally{mgr.Done();}
 m.ShowNamedView2("",7);m.ViewZoomtofit2();
 var ext=m.Extension;var pg=(PackAndGo)ext.GetPackAndGo();
 pg.SetSaveToName(true,Path.Combine(root,"09_Pack_and_Go","AG03_V3.zip"));var codes=(int[])ext.SavePackAndGo(pg);Check(codes!=null && codes.All(x=>x==0),"pack and go");
 sw.CommandInProgress=false;
 Log("DONE");return 0;
 }catch(Exception ex){if(sw!=null)sw.CommandInProgress=false;Log(ex.ToString());return 1;}
 }
}








