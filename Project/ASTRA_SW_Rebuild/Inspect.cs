using System;
using System.Linq;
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
 string input=Path.Combine(root,"parts");
 string[][] manifest=File.ReadAllLines(Path.Combine(root,"parts.txt")).Select(line=>line.Split(' ')).ToArray();
 bool fuselageOnly=args.Contains("fuselage");
 if(fuselageOnly)manifest=manifest.Where(row=>File.ReadAllLines(Path.Combine(root,"fuselage_parts.txt")).Contains(row[0])).ToArray();
 Check(manifest.Length>0,"empty manifest");
 string[] names=manifest.Select(row=>row[0]).ToArray();
 string output=Path.Combine(root,"Native_"+DateTime.Now.ToString("yyyyMMdd_HHmmss_fff"));
 output=Directory.GetDirectories(root,"Native_*").OrderBy(x=>x).Last();Directory.CreateDirectory(output);
 Directory.SetCurrentDirectory(output);
 try{sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");}
 catch{sw=(ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application"));}
 sw.Visible=true;sw.UserControl=true;
 Log("SW "+sw.RevisionNumber());
 
 string template=sw.GetUserPreferenceStringValue((int)swUserPreferenceStringValue_e.swDefaultTemplateAssembly);
 Check(File.Exists(template),"Configure a default assembly template.");
 int pref=(int)swUserPreferenceToggle_e.swMultiCAD_Enable3DInterconnect;
 double[][] clr={new double[]{.86,.64,.35},new double[]{.66,.86,.96}};
 string am=path(fuselageOnly?"Fuselage_V2.SLDASM":"AG03_V2.SLDASM");
 for(int i=0;i<names.Length;i++){
 string p=Path.Combine(input,names[i]+".step"),dst=path(names[i]+".SLDPRT");
 if(File.Exists(dst))continue;
 ModelDoc2 doc=null;
 bool prev=sw.GetUserPreferenceToggle(pref);
 try{sw.SetUserPreferenceToggle(pref,false);e=0;doc=sw.LoadFile4(p,"r",null,ref e);}
 finally{sw.SetUserPreferenceToggle(pref,prev);}
 Check(doc!=null,"import "+p+" "+e);
 Array bs=(Array)((IPartDoc)doc).GetBodies2(0,false);
 Check(bs!=null && bs.Length==1,"solids "+p);
 double volume=((double[])((IBody2)bs.GetValue(0)).GetMassProperties(1))[3]*1e9;
 Log("source "+names[i]+" "+volume+" manifest "+manifest[i][2]);
 Log(names[i]+" one solid "+((double[])((IBody2)bs.GetValue(0)).GetMassProperties(1))[3]*1e9);
 IBody2 source=(IBody2)bs.GetValue(0);
  double xx,lo,zz,hi;
 source.GetExtremePoint(0,-1,0,out xx,out lo,out zz);source.GetExtremePoint(0,1,0,out xx,out hi,out zz);
 Face2 face=((object[])source.GetFaces()).Cast<Face2>().First(f=>{double[] norm=(double[])f.Normal; if(norm==null || Math.Abs(norm[1])<.999999)return false;double[] pt=(double[])((Surface)f.GetSurface()).PlaneParams;return Math.Abs(pt[4]-lo)<1e-8;});
 ModelDoc2 original=doc;
 doc=(ModelDoc2)sw.NewPart();Check(doc!=null,"new part");
 Feature plane=(Feature)doc.FirstFeature();int planes=0;
 while(plane!=null){if(plane.GetTypeName2()=="RefPlane" && ++planes==2)break;plane=(Feature)plane.GetNextFeature();}
 Check(plane.Select2(false,0),"top plane");doc.SketchManager.InsertSketch(true);
 doc.SketchManager.AddToDB=true;
 foreach(Loop2 loop in (object[])face.GetLoops())foreach(Edge edge in (object[])loop.GetEdges()){
 Curve cr=(Curve)edge.GetCurve();CurveParamData cp=edge.GetCurveParams3();
 int steps=cr.IsLine()?1:48;double[] coords=new double[(steps+1)*3];
 for(int k=0;k<=steps;k++){double[] q=(double[])cr.Evaluate2(cp.UMinValue+(cp.UMaxValue-cp.UMinValue)*k/steps,0);coords[3*k]=q[0];coords[3*k+1]=-q[2];}
 if(steps==1)doc.SketchManager.CreateLine(coords[0],coords[1],0,coords[3],coords[4],0);else doc.SketchManager.CreateSpline2(coords,false);
 }
 doc.SketchManager.AddToDB=false;doc.SketchManager.InsertSketch(true);
 Feature boss=doc.FeatureManager.FeatureExtrusion2(true,false,false,0,0,hi-lo,0,false,false,false,false,0,0,false,false,false,false,true,true,true,3,Math.Abs(lo),lo<0);
 Check(boss!=null,"extrude "+names[i]);boss.Name=names[i]+"_Thickness";
 Array rebuilt=(Array)((IPartDoc)doc).GetBodies2(0,false);Check(rebuilt!=null && rebuilt.Length==1,"rebuilt body");
 double fresh=((double[])((IBody2)rebuilt.GetValue(0)).GetMassProperties(1))[3]*1e9;
 Check(Math.Abs(fresh/volume-1)<.001,"rebuilt volume "+fresh+" target "+volume);sw.CloseDoc(original.GetTitle());
 doc.MaterialPropertyValues=new double[]{clr[manifest[i][1]=="Balsa"?0:1][0],clr[manifest[i][1]=="Balsa"?0:1][1],clr[manifest[i][1]=="Balsa"?0:1][2],.35,.75,.25,.25,0,0};
 doc.ForceRebuild3(false);View(doc);
 int r=doc.SaveAs3(dst,0,1);Check(r==0 && File.Exists(dst),"part save "+r);sw.CloseDoc(doc.GetTitle());
 }
 if(!File.Exists(am)){
 ModelDoc2 ad=(ModelDoc2)sw.NewDocument(template,0,0,0);
 Check(ad!=null,"template");
 IAssemblyDoc asm=(IAssemblyDoc)ad;
 string title=ad.GetTitle();
 foreach(string n in names){
 string file=path(n+".SLDPRT");
 ModelDoc2 part=sw.OpenDoc6(file,1,1,"",ref e,ref w);
 Check(part!=null,"part "+n);
 sw.ActivateDoc3(title,false,0,ref e);
 Component2 comp=asm.AddComponent5(file,0,"",false,"",0,0,0);
 Check(comp!=null,"add "+n);
 ad.ClearSelection2(true);
 Check(comp.Select4(false,null,false),"select");
 if(comp.IsFixed())asm.UnfixComponent();
 comp.Transform2=(MathTransform)((IMathUtility)sw.GetMathUtility()).CreateTransform(new double[]{1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0});
 ad.ClearSelection2(true);Check(comp.Select4(false,null,false),"select2");asm.FixComponent();ad.ClearSelection2(true);
 Log("placed "+n+" "+comp.IsFixed());
 sw.CloseDoc(part.GetTitle());
 }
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
 View(m);Log("preview "+m.SaveBMP(path("SW_preview.bmp"),1250,850));
 var mgr=a.InterferenceDetectionManager;
 mgr.TreatCoincidenceAsInterference=false;
 try {object[] hits=(object[])mgr.GetInterferences();if(hits!=null)foreach(Interference hit in hits){Log("contact "+string.Join(" / ",((object[])hit.Components).Cast<Component2>().Select(c=>c.Name2))+" mm3 "+hit.Volume*1e9);}int count=mgr.GetInterferenceCount();Log("interferences "+count);Check(count==0,"review overlaps");}finally{mgr.Done();}
 sw.CloseDoc(m.GetTitle());Log("DONE");return 0;
 }catch(Exception ex){Log(ex.ToString());return 1;}
 }
}




