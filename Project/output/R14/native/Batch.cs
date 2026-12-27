using System;
using SolidWorks.Interop.sldworks;
using System.Runtime.InteropServices;
using System.IO;
using System.Threading;
using System.Diagnostics;
class Batch {
 [STAThread] static void Main(){
    var current=Process.GetProcessesByName("R14");
    if(current.Length!=1)return;
    var sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");
    var path=Path.GetFullPath("output/R13/SW/T10_R13.SLDASM");
    var doc=(ModelDoc2)sw.GetOpenDocumentByName(path);
    var view=(doc==null)?null:(ModelView)doc.ActiveView;
    var was=sw.CommandInProgress;
    bool had=view!=null&&view.EnableGraphicsUpdate;
    try{
     sw.CommandInProgress=true;
     if(had)view.EnableGraphicsUpdate=false;
     File.WriteAllText("output/R14/SW/batch.log","batch started");
     current[0].WaitForExit(1200000);
    } finally{
     try{if(had)view.EnableGraphicsUpdate=true;}finally{sw.CommandInProgress=was;}
     File.AppendAllText("output/R14/SW/batch.log"," finished");
    }
 }
}
