using System;
using System.IO;
using System.Linq;
using System.Globalization;
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;
class Bay {
 static ISldWorks sw;
 static string dst,src,log;
 static void L(string s){Console.WriteLine(s);File.AppendAllText(log,DateTime.Now.ToString("s")+" "+s+"\r\n");}
 static void Need(bool b,string msg){if(!b)throw new Exception(msg);}
 static void Scan(ModelDoc2 d,List<string> errors){
  int cnt=0;
  for(Feature f=(Feature)d.FirstFeature(); f!=null; f=(Feature)f.GetNextFeature()){
   bool warning; int e=f.GetErrorCode2(out warning); cnt++;
   if(e!=0)errors.Add(Path.GetFileName(d.GetPathName())+" "+f.Name+" "+e+" warning="+warning);
  }
  Need(cnt>0,"No features");
 }
 static ModelDoc2 Open(string path,bool ro,string label){
  int e=0,w=0;
  Need(sw.GetDocumentCount()==0,"Documents present, stop");
  ModelDoc2 m=sw.OpenDoc6(path,2,1+(ro?2:0),"",ref e,ref w);
  L(label+" "+path+" OpenDoc6 err="+e+" warn="+w+" readOnlyRequest="+ro);
  Need(m!=null && e==0 && String.Equals(m.GetPathName(),path,StringComparison.OrdinalIgnoreCase),"Open failed");
  return m;
 }
 static string Audit(ModelDoc2 m,string label){
  var a=(IAssemblyDoc)m;
  a.ResolveAllLightWeightComponents(false);
  var cc=((Array)a.GetComponents(false)).Cast<Component2>().OrderBy(c=>c.Name2).ToList();
  Need(cc.Count==81,"N="+cc.Count);
  string dir=Path.GetDirectoryName(m.GetPathName());
  List<string> fs=new List<string>(); Scan(m,fs);
  List<string> rows=new List<string>{"id,path,nBodies,nCheck3,volume_mm3,area_mm2,x_mm,y_mm,z_mm,xmin,ymin,zmin,xmax,ymax,zmax"};
  int count=0;
  foreach(var c in cc){
   var p=(ModelDoc2)c.GetModelDoc2(); string nm=c.GetPathName();
   Need(String.Equals(Path.GetDirectoryName(nm),dir,StringComparison.OrdinalIgnoreCase)&&p!=null&&String.Equals(p.GetPathName(),nm,StringComparison.OrdinalIgnoreCase)&&c.IsFixed()&&!c.IsSuppressed(),"bad ref "+nm);
   double[] t=(double[])c.Transform2.ArrayData;
   for(int j=0;j<13;j++)Need(Math.Abs(t[j]-((j==0||j==4||j==8||j==12)?1:0))<1e-9,"Transform "+nm);
   Scan(p,fs); var part=(IPartDoc)p;
   string id=Path.GetFileNameWithoutExtension(nm).Substring(4);
   bool film=id.StartsWith("Film");
   Array bs=(Array)part.GetBodies2(film?1:0,false); Need(bs!=null && bs.Length>=1,"no body "+id);
   double[] mp=new double[5];int chk=0;
   foreach(IBody2 b in bs){
    chk+=b.Check3.Count;
    if(film){foreach(IFace2 f in (Array)b.GetFaces()) mp[4]+=f.GetArea();}
    else{Need(bs.Length==1,"solid count");mp=(double[])b.GetMassProperties(1);}
   }
   count+=chk;
   double[] box=(double[])part.GetPartBox(true);
   rows.Add(id+","+nm+","+bs.Length+","+chk+","+String.Join(",",new[]{mp[3]*1e9,mp[4]*1e6,mp[0]*1e3,mp[1]*1e3,mp[2]*1e3}.Concat(box.Select(v=>v*1e3)).Select(v=>v.ToString("R"))));
  }
  File.WriteAllLines(Path.Combine(dst,label+".csv"),rows);
  L(label+" 81/81 fixed, resolved, local, identity. Check3 total="+count+" top-level feature flags="+fs.Count+" NeedsRebuild2="+m.Extension.NeedsRebuild2);
  foreach(string s in fs)L(s);
  Need(count==0,"body error");
  return String.Join("|",fs);
 }
 static void Export(ModelDoc2 m,string n){
  string fp=Path.Combine(dst,n+".step"); Need(!File.Exists(fp),"exists");
  int e=0,w=0; m.ClearSelection2(true);
  bool ok=m.Extension.SaveAs3(fp,0,1,null,null,ref e,ref w);
  L(n+" STEP "+ok+" err="+e+" warn="+w);
  Need(ok&&File.Exists(fp)&&e==0,"STEP");
 }
 [STAThread] static int Main(string[] args){
  CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
  src=Path.GetFullPath(args[0]);dst=Path.GetFullPath(args[1]);
  Need(!Directory.Exists(dst)&&src.EndsWith("03_CAD_R17_R4_1",StringComparison.OrdinalIgnoreCase)&&!dst.StartsWith(src,StringComparison.OrdinalIgnoreCase),"Require new output folder");
  // Stage all 83 files first. Never pass an upstream assembly to Pack and Go.
  Directory.CreateDirectory(dst);log=Path.Combine(dst,"reopen.log");
  string staged=Path.Combine(dst,"scratch","SW");Directory.CreateDirectory(staged);
  foreach(string f in Directory.GetFiles(Path.Combine(src,"SW"))){
    string ext=Path.GetExtension(f).ToLowerInvariant();
    if(!Path.GetFileName(f).StartsWith("~") && (ext==".sldprt"||ext==".sldasm"||ext==".sldmat"))
     File.Copy(f,Path.Combine(staged,Path.GetFileName(f)),false);
  }
  Need(Directory.GetFiles(staged).Length==83,"Incomplete staging");
  src=Path.GetDirectoryName(staged);
  string dir=Path.Combine(dst,"SW");Directory.CreateDirectory(dir);
  string name="R17_FINAL.SLDASM"; string path=Path.Combine(dir,name); bool own=false;
  try{
   sw=(ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application.34"));
   L("Revision "+sw.RevisionNumber()+" initial documents "+sw.GetDocumentCount());
   Need(sw.GetDocumentCount()==0&&!sw.UserControl,"No private session");own=true;
   var orig=Open(Path.Combine(src,"SW",name),true,"source");
   var baseline=Audit(orig,"source");
   var pack=orig.Extension.GetPackAndGo();pack.FlattenToSingleFolder=true;
   Need(pack.SetSaveToName(true,dir+Path.DirectorySeparatorChar),"Pack path");
   Array codes=(Array)orig.Extension.SavePackAndGo(pack);
   L("PackAndGo "+(codes==null?"no status":String.Join(",",codes.Cast<object>())));
   sw.CloseDoc(orig.GetTitle());
   Need(File.Exists(path)&&Directory.GetFiles(dir,"*.sldprt").Length==81,"Pack incomplete");
   if(!File.Exists(Path.Combine(dir,"R17.sldmat"))) File.Copy(Path.Combine(src,"SW","R17.sldmat"),Path.Combine(dir,"R17.sldmat"));
   var first=Open(path,false,"copy");
   Need(Audit(first,"before_save")==baseline,"changed errors");
   int e=0,w=0;
   bool save=first.Save3(1,ref e,ref w); L("assembly-only Save3 "+save+" err="+e+" warn="+w);
   Need(save&&e==0,"save"); sw.CloseDoc(first.GetTitle());
   var m=Open(path,false,"reopen");Need(Audit(m,"reopen")==baseline,"new feature errors");
   var a=(IAssemblyDoc)m;
   var mgr=a.InterferenceDetectionManager; bool old=mgr.TreatCoincidenceAsInterference;
   try{
    mgr.TreatCoincidenceAsInterference=false;Array hits=(Array)mgr.GetInterferences();
    L("Interference count excluding coincident="+(hits==null?0:hits.Length));
    if(hits!=null) foreach(IInterference h in hits)L("volume mm3="+h.Volume*1e9+" "+String.Join(" ",((Array)h.Components).Cast<Component2>().Select(x=>x.Name2)));
   }finally{mgr.TreatCoincidenceAsInterference=old;mgr.Done();}
   Export(m,"R17_FINAL");
   var comps=((Array)a.GetComponents(false)).Cast<Component2>().ToList();
   List<Component2> temp=new List<Component2>();
   foreach(var c in comps){
    string id=Path.GetFileNameWithoutExtension(c.GetPathName()).Substring(4);
    if(new[]{"W","Joiner","Doubler","Seat","Film","Shoe","Pad","Stab","TailSpar","FinKey","FinCollar","Fin"}.Any(s=>id.StartsWith(s))){
     c.SetSuppression2((int)swComponentSuppressionState_e.swComponentSuppressed); Need(c.IsSuppressed(),"suppress "+id);temp.Add(c);
    }
   }
   L("Subset export only, temporary exclusions="+temp.Count);
   Export(m,"R17_Body");
   sw.CloseDoc(m.GetTitle());
   var end=Open(path,true,"post_export");Need(Audit(end,"post_export")==baseline,"changed");
   sw.CloseDoc(end.GetTitle()); L("DONE. No rebuild command. Subset display state discarded.");
   return 0;
  }catch(Exception ex){L(ex.ToString());return 1;}
  finally{if(own && !sw.UserControl){var docs=(object[])sw.GetDocuments();if(docs==null||docs.Cast<ModelDoc2>().All(d=>d.GetPathName().StartsWith(dst+"\\")||d.GetPathName().StartsWith(src+"\\")))sw.ExitApp();}}
 }
}
