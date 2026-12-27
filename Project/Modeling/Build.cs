using System;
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
 [STAThread] static int Main(){
 try{
 Directory.SetCurrentDirectory(path(@"Modeling\AG03_SW"));
 try{sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");}
 catch{sw=(ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application"));}
 sw.Visible=true;sw.UserControl=true;
 Log("SW "+sw.RevisionNumber());
 string[] names={"01_Fuselage","02_AG03_Wing","03_Horizontal","04_Fin","05_Saddle"};
 double[][] clr={new double[]{.18,.29,.4},new double[]{.75,.84,.9},new double[]{.08,.6,.59},new double[]{.99,.45,.08},new double[]{.95,.67,.2}};
 string am=path("AG03_Glider.SLDASM");
 for(int i=0;i<5;i++){
 string p=path(names[i]+".step"),dst=path(names[i]+".SLDPRT");
 if(File.Exists(dst))continue;
 ModelDoc2 doc=null;
 bool prev=sw.GetUserPreferenceToggle(691);
 try{sw.SetUserPreferenceToggle(691,false);e=0;doc=sw.LoadFile4(p,"r",null,ref e);}
 finally{sw.SetUserPreferenceToggle(691,prev);}
 Check(doc!=null,"import "+p+" "+e);
 Array bs=(Array)((IPartDoc)doc).GetBodies2(0,false);
 Check(bs!=null && bs.Length==1,"solids "+p);
 Log(names[i]+" one solid "+((double[])((IBody2)bs.GetValue(0)).GetMassProperties(1))[3]*1e9);
 doc.MaterialPropertyValues=new double[]{clr[i][0],clr[i][1],clr[i][2],.35,.75,.25,.25,0,0};
 doc.ForceRebuild3(false);View(doc);
 int r=doc.SaveAs3(dst,0,1);Check(File.Exists(dst),"part save "+r);sw.CloseDoc(doc.GetTitle());
 }
 if(!File.Exists(am)){
 ModelDoc2 ad=(ModelDoc2)sw.NewDocument(@"C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2026\templates\gb_assembly.asmdot",0,0,0);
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
 int result=ad.SaveAs3(am,0,1);Check(File.Exists(am),"asm save "+result);
 sw.CloseDoc(ad.GetTitle());
 }
 ModelDoc2 m=sw.OpenDoc6(am,2,1,"",ref e,ref w);
 Log("reopen errors "+e+" warnings "+w);Check(m!=null,"reopen");
 IAssemblyDoc a=(IAssemblyDoc)m;a.ResolveAllLightWeightComponents(false);
 m.ForceRebuild3(false);
 Array components=(Array)a.GetComponents(false);
 Check(components.Length==5,"component count");
 foreach(Component2 c in components){
 double[] tr=(double[])c.Transform2.ArrayData;
 Log(c.Name2+" "+c.IsFixed()+" "+c.IsSuppressed()+" "+string.Join(",",tr));
 Check(!c.IsSuppressed()&&c.IsFixed()&&File.Exists(c.GetPathName())&&c.GetModelDoc2()!=null,"component unresolved");
 Check(Math.Abs(tr[9])+Math.Abs(tr[10])+Math.Abs(tr[11])<1e-7,"transform");
 }
 View(m);Log("preview "+m.SaveBMP(path("SW_preview.bmp"),1250,850));
 var mgr=a.InterferenceDetectionManager;
 mgr.TreatCoincidenceAsInterference=false;
 mgr.GetInterferences();Log("interferences "+mgr.GetInterferenceCount());mgr.Done();
 Log("DONE");return 0;
 }catch(Exception ex){Log(ex.ToString());return 1;}
 }
}
