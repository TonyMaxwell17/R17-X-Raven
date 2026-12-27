using System;using System.Runtime.InteropServices;using SolidWorks.Interop.sldworks;
class Docs{[STAThread]static void Main(){var sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");foreach(ModelDoc2 d in (object[])sw.GetDocuments())if(d.GetPathName()=="" && (d.GetTitle()=="AG03_V3_LE.SLDPRT" || d.GetTitle().StartsWith("V3_")))sw.CloseDoc(d.GetTitle());}}
