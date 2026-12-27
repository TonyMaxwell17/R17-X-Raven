using System;
using SolidWorks.Interop.sldworks;
using System.Runtime.InteropServices;
using System.IO;
class ReleaseSaved {
 [STAThread] static void Main(){
   var app=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");
   foreach(string n in new string[]{"T10_R13.SLDASM","T10_R13S.SLDASM"}){
    var path=Path.GetFullPath("output/R13/SW/"+n);var doc=(ModelDoc2)app.GetOpenDocumentByName(path);
    if(doc==null||doc.GetSaveFlag())continue;
    bool dirty=false;var a=(IAssemblyDoc)doc;
    foreach(Component2 c in (Array)a.GetComponents(false)){
     var m=(ModelDoc2)c.GetModelDoc2();if(m!=null &&m.GetSaveFlag())dirty=true;
    }
    if(!dirty){app.CloseDoc(doc.GetTitle());Console.WriteLine("Released saved "+n);}
   }
 }
}
