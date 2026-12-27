using System;
using System.IO;
using System.Diagnostics;
using System.Runtime.InteropServices.ComTypes;
using System.Linq;
using System.Runtime.InteropServices;
using SolidWorks.Interop.swconst;
using SolidWorks.Interop.sldworks;
class R14 {
 static ISldWorks sw;
 static void log(string s){Console.WriteLine(s); File.AppendAllText("prep.log",s+"\r\n");}
 static void check(bool ok,string s){if(!ok)throw new Exception(s);}
 static void view(ModelDoc2 doc){doc.ShowNamedView2("",7);doc.ViewZoomtofit2();doc.GraphicsRedraw2();}
 [DllImport("ole32.dll")] static extern int GetRunningObjectTable(uint r,out IRunningObjectTable t);
 [DllImport("ole32.dll")] static extern int CreateBindCtx(uint r,out IBindCtx c);
 static ISldWorks find(int pid){
  IRunningObjectTable rot;GetRunningObjectTable(0,out rot);IBindCtx ctx;CreateBindCtx(0,out ctx);
  IEnumMoniker iter;rot.EnumRunning(out iter);
  IMoniker[] item=new IMoniker[1];
  while(iter.Next(1,item,IntPtr.Zero)==0){
    string n;try{item[0].GetDisplayName(ctx,null,out n);}catch{continue;}
    if(n.EndsWith("SolidWorks_PID_"+pid,StringComparison.OrdinalIgnoreCase)||n.EndsWith("SldWorks_PID_"+pid,StringComparison.OrdinalIgnoreCase)){
     object o;rot.GetObject(item[0],out o);return (ISldWorks)o;
    }
  }
  return null;
 }
 [STAThread] static int Main(string[] args){
 Directory.SetCurrentDirectory(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"../stage"));
 try{
 var ids=System.Diagnostics.Process.GetProcessesByName("SLDWORKS").Select(q=>q.Id).ToArray();
 if(args.Length==0)return 1;
 int pid=int.Parse(args[0]);log("Target "+pid);
 for(int i=0;i<75;i++){sw=find(pid);if(sw!=null)break;System.Threading.Thread.Sleep(1000);}
 if(sw==null){log("secondary not registered");return 2;}
 if(sw.GetProcessID()!=pid || sw.GetDocumentCount()!=0)return 3;

 log("secondary "+sw.GetProcessID());
 sw.UserControl=false;sw.Visible=false;
 sw.CommandInProgress=true;
 try{
  string tpl=sw.GetUserPreferenceStringValue((int)swUserPreferenceStringValue_e.swDefaultTemplateAssembly);
 log("SW "+sw.RevisionNumber()+" "+tpl);
 if(args.Length==0)return 0;
 return build(tpl,args);
 }finally{sw.CommandInProgress=false;if(sw.GetDocumentCount()==0)sw.ExitApp();}
 }catch(Exception ex){log(ex.ToString());return 1;}}
 static ModelDoc2 block(string[] r){
  ModelDoc2 m=(ModelDoc2)sw.NewPart();
  Feature f=(Feature)m.FirstFeature();
  while(f!=null && f.GetTypeName2()!="RefPlane")f=(Feature)f.GetNextFeature();
  check(f.Select2(false,0),"plane");var sk=m.SketchManager;sk.InsertSketch(true);sk.AddToDB=true;
  double[] a=r.Skip(6).Select(p=>Double.Parse(p,System.Globalization.CultureInfo.InvariantCulture)*.001).ToArray();
  sk.CreateCornerRectangle(a[0],a[1],0,a[3],a[4],0);sk.AddToDB=false;sk.InsertSketch(true);
  Feature boss=m.FeatureManager.FeatureExtrusion2(true,false,false,0,0,a[5]-a[2],0,false,false,false,false,0,0,false,false,false,false,true,true,true,3,Math.Abs(a[2]),a[2]<0);
  check(boss!=null,r[0]+" extrusion");boss.Name=r[0]+"_Thickness";
  return m;
 }
 static string full(string s){return Path.GetFullPath(s);}
 static int build(string tpl,string[] args){
  string[][] data=File.ReadAllLines("../native/S_list.csv").Where(s=>s.Length>0).Select(s=>s.Split(',')).ToArray();
  int pref=(int)swUserPreferenceToggle_e.swMultiCAD_Enable3DInterconnect;
  int e=0,w=0;
  string[] files=data.Select(r=>full("R14_"+r[0]+".SLDPRT")).ToArray();
  string am=full("T15_R14S.SLDASM");
  for(int i=data.Length-1;i>=0;i--){
   var r=data[i];string id=r[0],mat=r[1],file=files[i];bool film=mat=="Film";
   string dest=full("../SW/"+Path.GetFileName(file));
   if(!id.StartsWith("Core")&&!id.StartsWith("WL_")&&id!="FilmL"&&id!="Joiner")continue;
   if(File.Exists(file)||File.Exists(dest)||File.ReadAllLines("../SW/build.log").Contains("making "+id))continue;
   log("making "+id);
   ModelDoc2 d=null;
   if(r[5]=="1")d=block(r);
   else{
    string step=full("../"+r[4]);
    bool prev=sw.GetUserPreferenceToggle(pref);
    try{sw.SetUserPreferenceToggle(pref,false);e=0;d=sw.LoadFile4(step,"r",null,ref e);}
    finally{sw.SetUserPreferenceToggle(pref,prev);}
   }
   check(d!=null,"import "+id+" "+e);
   sw.ActivateDoc3(d.GetTitle(),false,0,ref w);
   var part=(IPartDoc)d;Array bs=(Array)part.GetBodies2(film?1:0,false);
   check(bs!=null && bs.Length==1,"body count "+id);
   var body=(IBody2)bs.GetValue(0);
   string db="";string assigned="surface";
   if(!film){
    double[] pr=(double[])body.GetMassProperties(1);
    double vol=pr[3]*1e9,expected=Double.Parse(r[3],System.Globalization.CultureInfo.InvariantCulture);
    log(id+" volume "+vol+" expected "+expected+" cg "+pr[0]*1000+" "+pr[1]*1000+" "+pr[2]*1000);
    check(Math.Abs(vol-expected)<Math.Max(.05,.02*expected),"volume "+id);
    if(r[5]=="1")for(int j=0;j<3;j++)check(Math.Abs(pr[j]*1000-(double.Parse(r[j+6])+double.Parse(r[j+9]))/2)<.001,"box position "+id);
    part.SetMaterialPropertyName2(d.ConfigurationManager.ActiveConfiguration.Name,full("R14.sldmat"),mat);
    assigned=part.GetMaterialPropertyName2(d.ConfigurationManager.ActiveConfiguration.Name,out db);
   }
   var p=d.Extension.CustomPropertyManager[""];
   p.Add3("UNNC_Stock",30,mat,2);p.Add3("Estimated_g",30,r[2],2);
   p.Add3("Source",30,r[5]=="1"?"SolidWorks extrusion":r[4],2);
   double[] rgb=film?new[]{.28,.76,.88}:mat=="Birch"?new[]{.68,.34,.15}:mat=="MPP"?(id=="Fin"?new[]{.96,.38,.10}:new[]{.78,.90,.95}):id.Contains("Spar")?new[]{.78,.43,.17}:new[]{.94,.77,.49};
   d.MaterialPropertyValues=new double[]{rgb[0],rgb[1],rgb[2],.35,.77,.22,.24,film?.68:0,0};
   int rc=d.SaveAs3(file,0,1);check(rc==0&&File.Exists(file),"save "+id+" "+rc);
   log("saved "+id+" "+assigned);sw.CloseDoc(d.GetTitle());
  
   if(!File.Exists(dest)&&!File.ReadAllLines("../SW/build.log").Contains("making "+id))File.Copy(file,dest,false);
  }
  return 0;
 }
}
