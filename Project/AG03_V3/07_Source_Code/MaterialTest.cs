using System;using System.IO;using System.Runtime.InteropServices;using SolidWorks.Interop.sldworks;using SolidWorks.Interop.swconst;
class MaterialTest{[STAThread]static void Main(){
var sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");
var dir=Path.GetFullPath("../01_SOLIDWORKS");int k=(int)swUserPreferenceStringValue_e.swFileLocationsMaterialDatabases;
string old=sw.GetUserPreferenceStringValue(k);Console.WriteLine("Search "+old);
try{sw.SetUserPreferenceStringValue(k,old+";"+dir);var doc=(ModelDoc2)sw.NewPart();var p=(IPartDoc)doc;
foreach(string lib in new[]{Path.Combine(dir,"MMME1050.sldmat"),"MMME1050.sldmat","solidworks materials.sldmat"}){
p.SetMaterialPropertyName2("",lib,lib.StartsWith("solidworks")?"Alloy Steel":"Balsa");string db;Console.WriteLine(lib+" => "+p.GetMaterialPropertyName2("",out db)+" "+db);}
sw.CloseDoc(doc.GetTitle());}finally{sw.SetUserPreferenceStringValue(k,old);}}}
