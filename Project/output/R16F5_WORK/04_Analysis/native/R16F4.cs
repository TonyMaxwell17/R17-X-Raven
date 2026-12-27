using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using SolidWorks.Interop.swconst;
using SolidWorks.Interop.sldworks;
class R16F {
 static ISldWorks sw;
 static void log(string s){Console.WriteLine(s); File.AppendAllText("build.log",s+"\r\n");}
 static void check(bool ok,string s){if(!ok)throw new Exception(s);}
 static void view(ModelDoc2 doc){doc.ShowNamedView2("",7);doc.ViewZoomtofit2();doc.GraphicsRedraw2();}
 static void pose(ModelDoc2 m,double yaw,double pitch,string name){
 double a=yaw*Math.PI/180,b=pitch*Math.PI/180,x=Math.Cos(a),y=Math.Sin(a),s=Math.Sin(b),c=Math.Cos(b);
 double[] t={x,y*s,-y*c, -y,x*s,-x*c, 0,c,s, 0,0,0,1,0,0,0};
 var v=(ModelView)m.ActiveView;
 var util=(MathUtility)sw.GetMathUtility();
 v.Orientation3=(MathTransform)util.CreateTransform(t);m.ViewZoomtofit2();m.GraphicsRedraw2();
 m.SaveBMP(full(name+".bmp"),1680,1080);
 }
 [STAThread] static int Main(string[] args){
 Directory.SetCurrentDirectory(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"../../01_CAD"));
 try{
 try{sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");}
 catch{sw=(ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application"));}
 sw.Visible=true;sw.UserControl=true;
 string tpl=sw.GetUserPreferenceStringValue((int)swUserPreferenceStringValue_e.swDefaultTemplateAssembly);
 log("SW "+sw.RevisionNumber()+" "+tpl);
 log("interconnect on entry "+sw.GetUserPreferenceToggle((int)swUserPreferenceToggle_e.swMultiCAD_Enable3DInterconnect));if(args.Length==0)return 0;
 bool was=sw.CommandInProgress;sw.CommandInProgress=true;try{return build(tpl,args);}finally{sw.CommandInProgress=was;}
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
  bool nominal=args[0]=="nominal"; string[][] data=File.ReadAllLines(nominal?"../04_Analysis/native/nominal_list.csv":"../04_Analysis/native/list.csv").Where(s=>s.Length>0).Select(s=>s.Split(',')).ToArray();
  int pref=(int)swUserPreferenceToggle_e.swMultiCAD_Enable3DInterconnect;
  int e=0,w=0;
  string[] files=data.Select(r=>full("F4_"+r[0]+".SLDPRT")).ToArray();
  string am=full(nominal?"R16F4_FINAL.SLDASM":"R16F4_FINAL.SLDASM");log("Assembling "+am);
  for(int i=0;i<data.Length;i++){
   var r=data[i];string id=r[0],mat=r[1],file=files[i];bool film=mat=="Film";
   if(File.Exists(file))continue;
   log("making "+id);
   ModelDoc2 d=null;
   if(r[5]=="1")d=block(r);
   else{
    string step=full("../04_Analysis/"+r[4]);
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
    double rho=mat=="Birch"?536:mat=="MPP"?45:mat=="Reference"?0:134; if(rho>0)d.SetUserPreferenceDoubleValue((int)swUserPreferenceDoubleValue_e.swMaterialPropertyDensity,rho);assigned="density="+d.GetUserPreferenceDoubleValue((int)swUserPreferenceDoubleValue_e.swMaterialPropertyDensity);
   }
   var p=d.Extension.CustomPropertyManager[""];
   p.Add3("UNNC_Stock",30,mat,2);p.Add3("Estimated_g",30,r[2],2);
   p.Add3("Source",30,r[5]=="1"?"SolidWorks extrusion":r[4],2);
   double[] rgb=mat=="Reference"?new[]{.98,.42,.08}:film?new[]{.28,.76,.88}:mat=="Birch"?new[]{.68,.34,.15}:mat=="MPP"?(id=="Fin"?new[]{.96,.38,.10}:new[]{.78,.90,.95}):id.Contains("Spar")?new[]{.78,.43,.17}:new[]{.94,.77,.49};
   d.MaterialPropertyValues=new double[]{rgb[0],rgb[1],rgb[2],.35,.77,.22,.24,film?.68:mat=="Reference"?.45:0,0};
   int rc=d.SaveAs3(file,0,1);check(rc==0&&File.Exists(file),"save "+id+" "+rc);
   log("saved "+id+" "+assigned);sw.CloseDoc(d.GetTitle());
  }
  if(args[0]=="parts")return 0; if(!File.Exists(am)){
   
      string src=full("../../R16F_Final/SW/R16F.SLDASM");
   string tmp=full("F4work.SLDASM");
   File.Copy(src,tmp,false);
   var retained=File.ReadAllLines("../04_Analysis/native/keep.txt").Select(x=>full("F4_"+x+".SLDPRT")).ToArray();
   foreach(var path in retained){
    var orig=Path.Combine(Path.GetDirectoryName(src),Path.GetFileName(path).Replace("F4_","R16F_"));
    check(sw.ReplaceReferencedDocument(tmp,orig,path),"redirect "+path);
   }
   ModelDoc2 ad=sw.OpenDoc6(tmp,2,1,"",ref e,ref w);check(ad!=null,"copy");
   IAssemblyDoc ass=(IAssemblyDoc)ad;ass.ResolveAllLightWeightComponents(false);
   ad.ClearSelection2(true);int kept=0;
   foreach(Component2 co in (Array)ass.GetComponents(false)){
    if(retained.Contains(co.GetPathName(),StringComparer.OrdinalIgnoreCase)){kept++;continue;}
    check(co.Select4(true,null,false),"old selection");
   }
   check(kept==retained.Length,"retained "+kept);log("F relations retained "+kept);
   check(ad.Extension.DeleteSelection2(0),"remove old");
   var fresh=files.Except(retained).ToArray();
   double[] mx={1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0};
   var placed=(object[])ass.AddComponents3(fresh,fresh.SelectMany(n=>mx).ToArray(),fresh.Select(n=>"").ToArray());
   check(placed!=null&&placed.Length==fresh.Length,"placement");
   foreach(Component2 c in placed){ad.ClearSelection2(true);check(c.Select4(false,null,false),"select");ass.FixComponent();}
   ad.ClearSelection2(true);pose(ad,56,32,nominal?"Original":"Perspective");
   var pr=ad.Extension.CustomPropertyManager[""];pr.Add3("Design",30,"R16F4 FINAL | AG03 155 x 694 mm | 3 deg dihedral | HT 3.8 mm +0.55 deg",2);
   pr.Add3("Mass_basis",30,"Group 04 | HookREF and BlockSPACE interface only | use BOM.csv for mass",2);
   int rc=ad.SaveAs3(am,0,1);check(rc==0 && File.Exists(am),"assembly save "+rc);sw.CloseDoc(ad.GetTitle());
  }
  ModelDoc2 m=sw.OpenDoc6(am,2,1,"",ref e,ref w);log("reopen "+e+" warnings "+w);check(m!=null,"reopen");
  var a=(IAssemblyDoc)m;a.ResolveAllLightWeightComponents(false);
  Array cs=(Array)a.GetComponents(false);check(cs.Length==files.Length,"count");
  foreach(Component2 c in cs){
   double[] tr=(double[])c.Transform2.ArrayData;
   check(c.IsFixed()&&!c.IsSuppressed()&&c.GetModelDoc2()!=null&&files.Contains(c.GetPathName(),StringComparer.OrdinalIgnoreCase),"reference "+c.Name2);
   check(Math.Abs(tr[9])+Math.Abs(tr[10])+Math.Abs(tr[11])<1e-7,"placement "+c.Name2);
  }
  log("Resolved "+cs.Length);
  if(!nominal){pose(m,0,90,"Plan");pose(m,0,0,"Side");pose(m,56,32,"Perspective");}
  log("DONE");return 0;
 }
}







