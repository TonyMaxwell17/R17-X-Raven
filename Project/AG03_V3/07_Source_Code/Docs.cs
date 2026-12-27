using System;using System.Runtime.InteropServices;using SolidWorks.Interop.sldworks;
class Docs{[STAThread]static void Main(){var sw=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application");foreach(ModelDoc2 d in (object[])sw.GetDocuments())if(d.GetTitle().Contains("LE")||d.GetTitle().StartsWith("V3_")||d.GetPathName()=="")Console.WriteLine(d.GetTitle()+" | "+d.GetPathName());}}
