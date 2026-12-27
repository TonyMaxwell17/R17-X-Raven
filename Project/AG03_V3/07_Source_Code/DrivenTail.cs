using System;using System.IO;using System.Linq;using System.Runtime.InteropServices;using SolidWorks.Interop.sldworks;using SolidWorks.Interop.swconst;
class DrivenTail{
static Feature Rotate(ModelDoc2 d,double deg,string name){var p=(IPartDoc)d;var body=(Body2)((object[])p.GetBodies2(0,false))[0];
d.ClearSelection2(true);var sd=((SelectionMgr)d.SelectionManager).CreateSelectData();sd.Mark=1;if(!body.Select2(false,sd))throw new Exception("select tail body");
var f=d.FeatureManager.InsertMoveCopyBody2(0,0,0,0,.340,0,0,0,deg*Math.PI/180,0,false,1);if(f==null)throw new Exception("body rotation "+name);f.Name=name;return f;}
[STAThread]static int Main(){var sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");int e=0,w=0;string dir=Path.GetFullPath("../01_SOLIDWORKS");
var m=sw.OpenDoc6(Path.Combine(dir,"AG03_V3.SLDASM"),2,1,"STRUCTURAL_MANUFACTURING",ref e,ref w);m.ShowConfiguration2("STRUCTURAL_MANUFACTURING");
var a=(IAssemblyDoc)m;var all=((object[])a.GetComponents(false)).Cast<Component2>().Where(c=>!c.IsSuppressed()).ToArray();
int repaired=0;foreach(var c in all.Where(c=>!c.Name2.Contains("_Floor-") && c.IsFixed())){var mates=(object[])c.GetMates();if(mates!=null && mates.Length>0){m.ClearSelection2(true);c.Select4(false,null,false);a.UnfixComponent();repaired++;}}
Console.WriteLine("removed redundant fixed constraints "+repaired);m.ForceRebuild3(false);m.Save3(1,ref e,ref w);
string file=Path.Combine(dir,"AG03_V3_Horizontal_Stabilizer.SLDPRT");var d=sw.OpenDoc6(file,1,1,"",ref e,ref w);sw.ActivateDoc3(d.GetTitle(),false,0,ref e);
Feature f1=null,f2=null;
try{if(((IPartDoc)d).FeatureByName("Tail_Installation")!=null)return 0;
var pm=(MassProperty)d.Extension.CreateMassProperty();pm.UseSystemUnits=true;var orig=(double[])pm.CenterOfMass;
f1=Rotate(d,2,"Uninstalled_Airfoil");f2=Rotate(d,-2,"Tail_Installation");
string dimension=null;for(var dd=(DisplayDimension)f2.GetFirstDisplayDimension();dd!=null;dd=(DisplayDimension)f2.GetNextDisplayDimension(dd)){var p=(Dimension)dd.GetDimension2(0);Console.WriteLine("parameter "+p.FullName+" "+p.SystemValue);
if(Math.Abs(Math.Abs(p.SystemValue)-2*Math.PI/180)<1e-7)dimension=p.FullName.Split('@')[0]+"@"+f2.Name;}
if(dimension==null)dimension="Tail_Installation / Rotation Y";d.ForceRebuild3(false);pm=(MassProperty)d.Extension.CreateMassProperty();pm.UseSystemUnits=true;var now=(double[])pm.CenterOfMass;double delta=now.Zip(orig,(x,y)=>Math.Abs(x-y)).Sum();if(delta>1e-7)throw new Exception("tail pose drift "+delta);
if(!d.Save3(1,ref e,ref w))throw new Exception("save tail");Console.WriteLine("driven "+dimension+" pose delta m "+delta);
return 0;}catch(Exception x){Console.WriteLine(x);foreach(var f in new[]{f2,f1})if(f!=null){d.ClearSelection2(true);f.Select2(false,0);d.Extension.DeleteSelection2(0);}d.ForceRebuild3(false);return 1;}
finally{sw.CloseDoc(d.GetTitle());sw.ActivateDoc3(m.GetTitle(),false,0,ref e);}}
}


