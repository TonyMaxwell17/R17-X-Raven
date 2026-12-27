using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

class F5_Update {
    static ISldWorks sw;
    static string logPath;
    static CultureInfo IC = CultureInfo.InvariantCulture;

    static void Log(string s) {
        Console.WriteLine(s);
        if (!string.IsNullOrEmpty(logPath)) File.AppendAllText(logPath, s + "\r\n");
    }
    static void Check(bool ok, string msg) {
        if (!ok) throw new Exception("FAIL: " + msg);
    }
    static void Pose(ModelDoc2 m, double yaw, double pitch, string bmpPath) {
        double a = yaw * Math.PI / 180.0, b = pitch * Math.PI / 180.0;
        double x = Math.Cos(a), y = Math.Sin(a), s = Math.Sin(b), c = Math.Cos(b);
        double[] t = { x, y * s, -y * c, -y, x * s, -x * c, 0, c, s, 0, 0, 0, 1, 0, 0, 0 };
        var v = (ModelView)m.ActiveView;
        var util = (MathUtility)sw.GetMathUtility();
        v.Orientation3 = (MathTransform)util.CreateTransform(t);
        m.ViewZoomtofit2();
        m.GraphicsRedraw2();
        m.SaveBMP(bmpPath, 1680, 1080);
    }

    static ModelDoc2 MakeBoxPart(string name, string mat, double rho, double estG, double x0, double y0, double z0, double x1, double y1, double z1, double[] rgb) {
        ModelDoc2 m = (ModelDoc2)sw.NewPart();
        Check(m != null, "NewPart " + name);
        Feature f = (Feature)m.FirstFeature();
        while (f != null && f.GetTypeName2() != "RefPlane") f = (Feature)f.GetNextFeature();
        Check(f != null && f.Select2(false, 0), "Front RefPlane " + name);
        var sk = m.SketchManager;
        sk.InsertSketch(true);
        sk.AddToDB = true;
        sk.CreateCornerRectangle(x0 * 0.001, y0 * 0.001, 0, x1 * 0.001, y1 * 0.001, 0);
        sk.AddToDB = false;
        sk.InsertSketch(true);
        Feature boss = m.FeatureManager.FeatureExtrusion2(
            true, false, false, 0, 0, (z1 - z0) * 0.001, 0,
            false, false, false, false, 0, 0, false, false, false, false,
            true, true, true, 3, Math.Abs(z0) * 0.001, z0 < 0);
        Check(boss != null, "Extrusion " + name);
        boss.Name = name + "_Thickness";
        int w = 0;
        sw.ActivateDoc3(m.GetTitle(), false, 0, ref w);
        var part = (IPartDoc)m;
        Array bs = (Array)part.GetBodies2(0, false);
        Check(bs != null && bs.Length == 1, "body count " + name);
        var body = (IBody2)bs.GetValue(0);
        double[] pr = (double[])body.GetMassProperties(1);
        double vol = pr[3] * 1e9;
        double expVol = (x1 - x0) * (y1 - y0) * (z1 - z0);
        Check(Math.Abs(vol - expVol) < 0.05, name + " vol " + vol + " != " + expVol);
        double cx = pr[0] * 1000, cy = pr[1] * 1000, cz = pr[2] * 1000;
        Check(Math.Abs(cx - (x0 + x1) / 2.0) < 0.01 && Math.Abs(cy - (y0 + y1) / 2.0) < 0.01 && Math.Abs(cz - (z0 + z1) / 2.0) < 0.01, name + " cg mismatch");
        if (rho > 0) m.SetUserPreferenceDoubleValue((int)swUserPreferenceDoubleValue_e.swMaterialPropertyDensity, rho);
        var cp = m.Extension.CustomPropertyManager[""];
        cp.Add3("UNNC_Stock", 30, mat, 2);
        cp.Add3("Estimated_g", 30, estG.ToString("F6", IC), 2);
        cp.Add3("Source", 30, "SolidWorks extrusion (R16-F5)", 2);
        m.MaterialPropertyValues = new double[] { rgb[0], rgb[1], rgb[2], 0.35, 0.77, 0.22, 0.24, 0, 0 };
        return m;
    }

    static void ExtendShoe(string partPath, string name, double yMinMm, double yMaxMm) {
        int e = 0, w = 0;
        ModelDoc2 d = sw.OpenDoc6(partPath, (int)swDocumentTypes_e.swDocPART, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref e, ref w);
        Check(d != null, "open " + name);
        sw.ActivateDoc3(d.GetTitle(), false, 0, ref w);
        var part = (IPartDoc)d;
        Array bs0 = (Array)part.GetBodies2(0, false);
        Check(bs0 != null && bs0.Length == 1, name + " initial body");
        var b0 = (IBody2)bs0.GetValue(0);
        double vol0 = ((double[])b0.GetMassProperties(1))[3] * 1e9;
        // Find XZ plane (Top Plane = 2nd RefPlane in default template; verify normal is (0, +/-1, 0))
        Feature f = (Feature)d.FirstFeature();
        Feature xzPlane = null;
        int refIdx = 0;
        while (f != null) {
            if (f.GetTypeName2() == "RefPlane") {
                refIdx++;
                if (refIdx == 2) { xzPlane = f; break; }
            }
            f = (Feature)f.GetNextFeature();
        }
        Check(xzPlane != null && xzPlane.Select2(false, 0), name + " select Top Plane");
        var sk = d.SketchManager;
        sk.InsertSketch(true);
        var activeSk = (Sketch)sk.ActiveSketch;
        var skToModel = (MathTransform)activeSk.ModelToSketchTransform;
        var util = (MathUtility)sw.GetMathUtility();
        Func<double, double, double, double[]> toSk = (xm, ym, zm) => {
            var pt = (MathPoint)util.CreatePoint(new double[] { xm * 0.001, ym * 0.001, zm * 0.001 });
            pt = (MathPoint)pt.MultiplyTransform(skToModel);
            return (double[])pt.ArrayData;
        };
        double t81 = Math.Tan(8.1 * Math.PI / 180.0);
        // Overlap slightly (+0.2 mm into existing shoe top) to guarantee clean solid merge!
        double zTop110 = -0.95 + 18.0 * t81 + 0.2;
        double zTop128 = -0.95 + 0.2;
        double zBot110 = -5.95 + 18.0 * t81;
        double zBot128 = -5.95;
        var p1 = toSk(110.0, 0, zTop110);
        var p2 = toSk(128.0, 0, zTop128);
        var p3 = toSk(128.0, 0, zBot128);
        var p4 = toSk(110.0, 0, zBot110);
        sk.AddToDB = true;
        sk.CreateLine(p1[0], p1[1], 0, p2[0], p2[1], 0);
        sk.CreateLine(p2[0], p2[1], 0, p3[0], p3[1], 0);
        sk.CreateLine(p3[0], p3[1], 0, p4[0], p4[1], 0);
        sk.CreateLine(p4[0], p4[1], 0, p1[0], p1[1], 0);
        sk.AddToDB = false;
        sk.InsertSketch(true);

        // Determine sketch normal direction in model Y to set offset & extrusion direction accurately
        var n0 = (MathVector)util.CreateVector(new double[] { 0, 0, 1 });
        var modelFromSk = (MathTransform)skToModel.Inverse();
        var nModel = (double[])((MathVector)n0.MultiplyTransform(modelFromSk)).ArrayData;
        double ny = nModel[1]; // +1 or -1
        Check(Math.Abs(Math.Abs(ny) - 1.0) < 1e-4, name + " Top Plane normal not Y: " + ny);
        // Project yMinMm, yMaxMm onto sketch normal s = y * ny
        double s0 = Math.Min(yMinMm * ny, yMaxMm * ny) * 0.001;
        double depth = (yMaxMm - yMinMm) * 0.001;
        // Extrude from offset s0 along +nModel by depth
        Feature boss = d.FeatureManager.FeatureExtrusion2(
            true, false, false, 0, 0, depth, 0,
            false, false, false, false, 0, 0, false, false, false, false,
            true, true, true, 3, Math.Abs(s0), s0 < 0);
        Check(boss != null, name + " extension extrude");
        boss.Name = name + "_F5_Extend5mm";

        Array bs1 = (Array)part.GetBodies2(0, false);
        Check(bs1 != null && bs1.Length == 1, name + " merged body count=" + (bs1 == null ? 0 : bs1.Length));
        var b1 = (IBody2)bs1.GetValue(0);
        Check(b1.Check3.Count == 0, name + " Check3 failed");
        double vol1 = ((double[])b1.GetMassProperties(1))[3] * 1e9;
        double[] box = (double[])part.GetPartBox(true);
        Log(string.Format(IC, "  {0}: vol0={1:F3} -> vol1={2:F3} mm3 (delta={3:F3}, exp 1440.0), bbox X=[{4:F2},{5:F2}] Y=[{6:F2},{7:F2}] Z=[{8:F3},{9:F3}]",
            name, vol0, vol1, vol1 - vol0, box[0]*1000, box[3]*1000, box[1]*1000, box[4]*1000, box[2]*1000, box[5]*1000));
        Check(Math.Abs((vol1 - vol0) - 1440.0) < 0.5, name + " delta volume mismatch");
        Check(Math.Abs(box[2] * 1000.0 - (-5.95)) < 0.02, name + " Zmin mismatch");
        double estG = vol1 * 134.0 * 1e-6;
        d.Extension.CustomPropertyManager[""].Add3("Estimated_g", 30, estG.ToString("F6", IC), 2);
        d.Extension.CustomPropertyManager[""].Add3("Source", 30, "F4 Shoe + 5mm F5 co-pin extension", 2);
        int se = 0, sw2 = 0;
        Check(d.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent, ref se, ref sw2), name + " save err=" + se);
        sw.CloseDoc(d.GetTitle());
    }

    static void MoveHookRef(string partPath) {
        int e = 0, w = 0;
        ModelDoc2 d = sw.OpenDoc6(partPath, (int)swDocumentTypes_e.swDocPART, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref e, ref w);
        Check(d != null, "open HookREF");
        sw.ActivateDoc3(d.GetTitle(), false, 0, ref w);
        var part = (IPartDoc)d;
        Array bs0 = (Array)part.GetBodies2(0, false);
        Check(bs0 != null && bs0.Length == 1, "HookREF body count");
        var b0 = (IBody2)bs0.GetValue(0);
        double vol0 = ((double[])b0.GetMassProperties(1))[3] * 1e9;
        var selMgr = (ISelectionMgr)d.SelectionManager;
        var selData = (SelectData)selMgr.CreateSelectData();
        selData.Mark = 1;
        d.ClearSelection2(true);
        Check(b0.Select2(false, selData), "select HookREF body");
        Feature mv = d.FeatureManager.InsertMoveCopyBody2(-0.194, 0, 0, 0, 0, 0, 0, 0, 0, 0, false, 1);
        Check(mv != null, "MoveCopyBody2 HookREF");
        mv.Name = "F5_Shift_X_minus194";
        Array bs1 = (Array)part.GetBodies2(0, false);
        Check(bs1 != null && bs1.Length == 1, "HookREF moved body count");
        var b1 = (IBody2)bs1.GetValue(0);
        Check(b1.Check3.Count == 0, "HookREF Check3");
        double vol1 = ((double[])b1.GetMassProperties(1))[3] * 1e9;
        double[] box = (double[])part.GetPartBox(true);
        Log(string.Format(IC, "  HookREF: vol={0:F3}->{1:F3}, bbox X=[{2:F2},{3:F2}] Y=[{4:F2},{5:F2}] Z=[{6:F2},{7:F2}]",
            vol0, vol1, box[0]*1000, box[3]*1000, box[1]*1000, box[4]*1000, box[2]*1000, box[5]*1000));
        Check(Math.Abs(box[0]*1000 - (-199.0)) < 0.05 && Math.Abs(box[3]*1000 - (-165.0)) < 0.05, "HookREF X bbox mismatch");
        d.Extension.CustomPropertyManager[""].Add3("Source", 30, "F4 HookREF shifted -194 mm to X=-182 (PROVISIONAL)", 2);
        int se = 0, sw2 = 0;
        Check(d.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent, ref se, ref sw2), "HookREF save");
        sw.CloseDoc(d.GetTitle());
    }

    static void ExportSubsetStep(ModelDoc2 asmDoc, IAssemblyDoc ass, HashSet<string> keepIds, string stepPath) {
        Array comps = (Array)ass.GetComponents(false);
        var toUnsuppress = new List<Component2>();
        foreach (Component2 c in comps) {
            string id = Path.GetFileNameWithoutExtension(c.GetPathName()).Substring(3); // strip F5_
            if (!keepIds.Contains(id)) {
                c.SetSuppression2((int)swComponentSuppressionState_e.swComponentSuppressed);
                toUnsuppress.Add(c);
            }
        }
        int se = 0, sw2 = 0;
        bool ok = asmDoc.Extension.SaveAs3(stepPath, (int)swSaveAsVersion_e.swSaveAsCurrentVersion, (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, null, ref se, ref sw2);
        foreach (var c in toUnsuppress) {
            c.SetSuppression2((int)swComponentSuppressionState_e.swComponentResolved);
        }
        Check(ok && File.Exists(stepPath), "STEP export " + Path.GetFileName(stepPath) + " err=" + se);
        Log("  Exported STEP: " + Path.GetFileName(stepPath) + " (" + new FileInfo(stepPath).Length + " bytes)");
    }

    [STAThread]
    static int Main(string[] args) {
        if (args.Length < 2 || (args[0] != "dry-run" && args[0] != "apply" && args[0] != "verify")) {
            Console.WriteLine("Usage: F5_Update.exe <dry-run|apply|verify> <target_R16F5_FINAL.SLDASM>");
            return 2;
        }
        string mode = args[0];
        string targetAsm = Path.GetFullPath(args[1]);
        string targetCadDir = Path.GetDirectoryName(targetAsm);
        string workRoot = Path.GetFullPath(Path.Combine(targetCadDir, ".."));
        string analysisDir = Path.Combine(workRoot, "04_Analysis");
        string srcCadDir = Path.GetFullPath(Path.Combine(workRoot, "..", "R16F4_FINAL", "01_CAD"));
        string srcAsm = Path.Combine(srcCadDir, "R16F4_FINAL.SLDASM");

        // Strict safety guard: never write into R16F4_FINAL
        Check(!targetCadDir.Equals(srcCadDir, StringComparison.OrdinalIgnoreCase), "Refusing to write into R16F4_FINAL");
        Check(targetCadDir.IndexOf("R16F5", StringComparison.OrdinalIgnoreCase) >= 0, "Target path must belong to R16F5");
        Check(File.Exists(srcAsm), "Missing source F4 assembly: " + srcAsm);

        logPath = Path.Combine(targetCadDir, mode == "dry-run" ? "dry_run.log" : (mode == "verify" ? "verify.log" : "build.log"));
        if (File.Exists(logPath)) File.Delete(logPath);

        string[] f4Parts = Directory.GetFiles(srcCadDir, "F4_*.SLDPRT").OrderBy(s => s).ToArray();
        Check(f4Parts.Length == 67, "Expected 67 F4 parts, found " + f4Parts.Length);
        var modSet = new HashSet<string>(new[] { "BalanceBed", "HookBase", "DriveFrameF", "DriveFrameA", "HookREF", "ShoeR", "ShoeL" });

        Log("=== F5_Update [" + mode + "] ===");
        Log("Source F4 ASM : " + srcAsm);
        Log("Target F5 ASM : " + targetAsm);
        Log("Total F4 parts: " + f4Parts.Length + " (60 geometry-retained, 7 locally modified)");
        foreach (var m in modSet) Log("  MODIFY: F5_" + m + ".SLDPRT");

        try {
            try { sw = (ISldWorks)Marshal.GetActiveObject("SldWorks.Application"); }
            catch { sw = (ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application")); }
            sw.Visible = true;
            sw.UserControl = true;
            Log("SolidWorks Revision: " + sw.RevisionNumber());
            // Check no unsaved user docs will be touched
            object[] openDocs = (object[])sw.GetDocuments();
            Log("Currently open SW documents: " + (openDocs == null ? 0 : openDocs.Length));

            if (mode == "dry-run") {
                Log("DRY-RUN PASS: source verified, target isolated, SW2026 COM responsive.");
                return 0;
            }

            bool wasInProg = sw.CommandInProgress;
            sw.CommandInProgress = true;
            try {
                // Close any leftover F5_* docs from an earlier interrupted run (never touch user docs!)
                object[] curDocs = (object[])sw.GetDocuments();
                if (curDocs != null) {
                    foreach (ModelDoc2 od in curDocs) {
                        string op = od.GetPathName();
                        if (!string.IsNullOrEmpty(op) && (op.IndexOf("R16F5_WORK", StringComparison.OrdinalIgnoreCase) >= 0 || op.IndexOf("R16F5_FINAL", StringComparison.OrdinalIgnoreCase) >= 0 || op.IndexOf("R16F4_FINAL", StringComparison.OrdinalIgnoreCase) >= 0)) {
                            sw.CloseDoc(od.GetTitle());
                        }
                    }
                }
                int e = 0, w = 0, se = 0, sw2 = 0;
                if (mode == "apply") {
                // Clear previous partial outputs in targetCadDir (guarded by R16F5 path check above)
                foreach (var oldf in Directory.GetFiles(targetCadDir)) {
                    if (!oldf.Equals(logPath, StringComparison.OrdinalIgnoreCase)) File.Delete(oldf);
                }
                // 1. Copy F4 assembly + 67 parts into targetCadDir and redirect all 67 references cleanly!
                File.Copy(srcAsm, targetAsm, true);
                foreach (var f4p in f4Parts) {
                    string fn = Path.GetFileName(f4p);
                    string f5p = Path.Combine(targetCadDir, "F5_" + fn.Substring(3));
                    File.Copy(f4p, f5p, true);
                    Check(sw.ReplaceReferencedDocument(targetAsm, f4p, f5p), "ReplaceReferencedDocument " + fn);
                }
                Log("Copied 68 F4 native files into F5 and redirected all 67 assembly references cleanly.");

                // 2. Replace the 4 simple box parts with clean native SW2026 extrusions
                double[] balsaRgb = new[] { 0.94, 0.77, 0.49 };
                double[] birchRgb = new[] { 0.68, 0.34, 0.15 };
                var boxSpecs = new[] {
                    new { Name="BalanceBed", Mat="Balsa", Rho=134.0, X0=-259.0, Y0=-8.0, Z0=-25.0, X1=-194.0, Y1=8.0, Z1=-24.0, Rgb=balsaRgb },
                    new { Name="HookBase",   Mat="Birch", Rho=536.0, X0=-200.0, Y0=-8.0, Z0=-28.0, X1=-164.0, Y1=8.0, Z1=-26.0, Rgb=birchRgb },
                    new { Name="DriveFrameF",Mat="Balsa", Rho=134.0, X0=-194.0, Y0=-8.0, Z0=-25.0, X1=-192.0, Y1=8.0, Z1=-7.0,  Rgb=balsaRgb },
                    new { Name="DriveFrameA",Mat="Balsa", Rho=134.0, X0=-166.0, Y0=-8.0, Z0=-25.0, X1=-164.0, Y1=8.0, Z1=-7.0,  Rgb=balsaRgb },
                };
                foreach (var b in boxSpecs) {
                    string pFile = Path.Combine(targetCadDir, "F5_" + b.Name + ".SLDPRT");
                    double vol = (b.X1 - b.X0) * (b.Y1 - b.Y0) * (b.Z1 - b.Z0);
                    double estG = vol * b.Rho * 1e-6;
                    ModelDoc2 pd = MakeBoxPart(b.Name, b.Mat, b.Rho, estG, b.X0, b.Y0, b.Z0, b.X1, b.Y1, b.Z1, b.Rgb);
                    int rc = pd.SaveAs3(pFile, 0, (int)swSaveAsOptions_e.swSaveAsOptions_Silent);
                    Check(rc == 0 && File.Exists(pFile), "Save box " + b.Name + " rc=" + rc);
                    sw.CloseDoc(pd.GetTitle());
                    Log(string.Format(IC, "  Updated box F5_{0}: vol={1:F1} mm3, est={2:F6} g", b.Name, vol, estG));
                }

                // 3. Shift HookREF by -194 mm in X and extend ShoeR / ShoeL by 5.0 mm downward
                MoveHookRef(Path.Combine(targetCadDir, "F5_HookREF.SLDPRT"));
                ExtendShoe(Path.Combine(targetCadDir, "F5_ShoeR.SLDPRT"), "ShoeR", 152.0, 168.0);
                ExtendShoe(Path.Combine(targetCadDir, "F5_ShoeL.SLDPRT"), "ShoeL", -168.0, -152.0);

                // 4. Open F5 assembly, update custom properties, save, close, and REOPEN to verify 0 errors/warnings
                e = 0; w = 0;
                ModelDoc2 ad = sw.OpenDoc6(targetAsm, (int)swDocumentTypes_e.swDocASSEMBLY, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref e, ref w);
                Check(ad != null, "Open F5 asm err=" + e);
                var ass = (IAssemblyDoc)ad;
                ass.ResolveAllLightWeightComponents(false);
                var pr = ad.Extension.CustomPropertyManager[""];
                pr.Add3("Design", 30, "R16F5 FINAL | Co-pin hook X=-182 Z=-32 | Shoe Z=-5.665 | AG03 155x694", 2);
                pr.Add3("Mass_basis", 30, "Group 04 | HookREF and BlockSPACE PROVISIONAL interface only | use BOM.csv for mass", 2);
                se = 0; sw2 = 0;
                Check(ad.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent, ref se, ref sw2), "Save F5 asm err=" + se);
                sw.CloseDoc(ad.GetTitle());
                } // end apply

                if (mode == "verify") {
                    // Redirect any R16F5_WORK references to targetCadDir before opening (handles clean move to R16F5_FINAL)
                    string workCadDir = Path.GetFullPath(Path.Combine(workRoot, "..", "R16F5_WORK", "01_CAD"));
                    if (!targetCadDir.Equals(workCadDir, StringComparison.OrdinalIgnoreCase)) {
                        int nRelinked = 0;
                        foreach (var f4p in f4Parts) {
                            string f5name = "F5_" + Path.GetFileName(f4p).Substring(3);
                            string oldRef = Path.Combine(workCadDir, f5name);
                            string newRef = Path.Combine(targetCadDir, f5name);
                            if (File.Exists(newRef) && sw.ReplaceReferencedDocument(targetAsm, oldRef, newRef)) nRelinked++;
                        }
                        Log("Relinked " + nRelinked + " assembly references into " + targetCadDir);
                    }
                }
                // 5. Reopen F5 assembly cleanly and run full verification + extraction
                e = 0; w = 0;
                ModelDoc2 m = sw.OpenDoc6(targetAsm, (int)swDocumentTypes_e.swDocASSEMBLY, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref e, ref w);
                Log("Reopen F5 ASM: errors=" + e + " warnings=" + w);
                Check(m != null && e == 0 && w == 0, "Reopen F5 errors=" + e + " warnings=" + w);
                sw.ActivateDoc3(m.GetTitle(), false, 0, ref w);
                var a2 = (IAssemblyDoc)m;
                a2.ResolveAllLightWeightComponents(false);
                Array comps = (Array)a2.GetComponents(false);
                Check(comps.Length == 67, "Component count=" + comps.Length);

                var swMassRows = new List<string> { "id,material,vol_mm3,area_mm2,cx_mm,cy_mm,cz_mm,Ixx_mm5,Iyy_mm5,Izz_mm5,Ixy_mm5,Ixz_mm5,Iyz_mm5,xmin,ymin,zmin,xmax,ymax,zmax,check3,source" };
                var ptsRows = new List<string> { "id,x,y,z" };
                var checkLog = new List<string>();
                var allIds = new HashSet<string>();

                foreach (Component2 c in comps) {
                    string cp = c.GetPathName();
                    Check(Path.GetDirectoryName(cp).Equals(targetCadDir, StringComparison.OrdinalIgnoreCase), "External ref outside F5: " + cp);
                    Check(c.IsFixed() && !c.IsSuppressed() && c.GetModelDoc2() != null, "State invalid: " + c.Name2);
                    double[] tr = (double[])c.Transform2.ArrayData;
                    Check(Math.Abs(tr[9]) + Math.Abs(tr[10]) + Math.Abs(tr[11]) < 1e-7, "Non-identity transform: " + c.Name2);

                    string id = Path.GetFileNameWithoutExtension(cp).Substring(3);
                    allIds.Add(id);
                    bool film = id.StartsWith("Film");
                    var pd = (ModelDoc2)c.GetModelDoc2();
                    var pdoc = (IPartDoc)pd;
                    Array bs = (Array)pdoc.GetBodies2(film ? 1 : 0, false);
                    Check(bs != null && bs.Length == 1, "Body count " + c.Name2);
                    var body = (IBody2)bs.GetValue(0);
                    int chk = body.Check3.Count;
                    checkLog.Add(c.Name2 + " " + chk);
                    Check(chk == 0, "Check3 != 0 on " + c.Name2);

                    string mat = "", src = "", valOut = "", sOut = "";
                    pd.Extension.CustomPropertyManager[""].Get4("UNNC_Stock", false, out valOut, out mat);
                    pd.Extension.CustomPropertyManager[""].Get4("Source", false, out sOut, out src);
                    if (string.IsNullOrEmpty(mat)) mat = valOut ?? "";
                    if (string.IsNullOrEmpty(src)) src = sOut ?? "";

                    double[] box = (double[])pdoc.GetPartBox(true);
                    double vol = 0, area = 0, cx = 0, cy = 0, cz = 0;
                    double ixx = 0, iyy = 0, izz = 0, ixy = 0, ixz = 0, iyz = 0;
                    if (!film) {
                        double[] mp = (double[])body.GetMassProperties(1.0); // [0..2]=CoM(m), [3]=Vol(m3), [4]=Area(m2), [5]=Mass(kg), [6..8]=Lxx,Lyy,Lzz(kg*m2), [9..11]=Lxy,Lzx,Lyz
                        Check(mp.Length >= 12, "Unexpected GetMassProperties length: " + mp.Length);
                        cx = mp[0] * 1000.0; cy = mp[1] * 1000.0; cz = mp[2] * 1000.0;
                        vol = mp[3] * 1e9; area = mp[4] * 1e6;
                        ixx = mp[6] * 1e15; iyy = mp[7] * 1e15; izz = mp[8] * 1e15;
                        ixy = mp[9] * 1e15; ixz = mp[10] * 1e15; iyz = mp[11] * 1e15;
                    } else {
                        // Surface body area from faces
                        Array faces = (Array)body.GetFaces();
                        foreach (IFace2 fc in faces) area += fc.GetArea() * 1e6;
                    }
                    swMassRows.Add(string.Format(IC, "{0},{1},{2:F6},{3:F6},{4:F6},{5:F6},{6:F6},{7:E8},{8:E8},{9:E8},{10:E8},{11:E8},{12:E8},{13:F6},{14:F6},{15:F6},{16:F6},{17:F6},{18:F6},{19},{20}",
                        id, mat, vol, area, cx, cy, cz, ixx, iyy, izz, ixy, ixz, iyz,
                        box[0]*1000, box[1]*1000, box[2]*1000, box[3]*1000, box[4]*1000, box[5]*1000, chk, src.Replace(",", ";")));

                    // Extract tessellation vertices for F5pts.npz (deduplicated at 0.05 mm grid per part)
                    var seen = new HashSet<long>();
                    Array faces2 = (Array)body.GetFaces();
                    if (faces2 != null) {
                        foreach (IFace2 fc in faces2) {
                            float[] tris = (float[])fc.GetTessTriangles(true);
                            if (tris == null) continue;
                            for (int t = 0; t + 2 < tris.Length; t += 3) {
                                double vx = tris[t] * 1000.0, vy = tris[t + 1] * 1000.0, vz = tris[t + 2] * 1000.0;
                                long key = ((long)Math.Round(vx * 20) + 100000L) * 10000000000L + ((long)Math.Round(vy * 20) + 100000L) * 100000L + ((long)Math.Round(vz * 20) + 100000L);
                                if (seen.Add(key)) ptsRows.Add(string.Format(IC, "{0},{1:F3},{2:F3},{3:F3}", id, vx, vy, vz));
                            }
                        }
                    }
                }
                checkLog.Add("Verified " + comps.Length);

                // 6. Interference detection (excluding coincident surfaces)
                var mgr = a2.InterferenceDetectionManager;
                bool prevCoinc = mgr.TreatCoincidenceAsInterference;
                int nInterf = 0;
                try {
                    mgr.TreatCoincidenceAsInterference = false;
                    Array hits = (Array)mgr.GetInterferences();
                    nInterf = hits == null ? 0 : hits.Length;
                    checkLog.Add("Interferences " + nInterf);
                    Log("Interferences (excluding coincident): " + nInterf);
                    if (hits != null) {
                        foreach (IInterference hit in hits) {
                            string pair = string.Join(" ", ((Array)hit.Components).Cast<Component2>().Select(x => x.Name2));
                            string line = string.Format(IC, "INTERFERENCE {0:F4} mm3 : {1}", hit.Volume * 1e9, pair);
                            checkLog.Add(line);
                            Log("  " + line);
                        }
                    }
                } finally {
                    mgr.TreatCoincidenceAsInterference = prevCoinc;
                    mgr.Done();
                }

                File.WriteAllLines(Path.Combine(analysisDir, "native", "check_f5.log"), checkLog);
                File.WriteAllLines(Path.Combine(analysisDir, "f5_sw_parts.csv"), swMassRows);
                File.WriteAllLines(Path.Combine(analysisDir, "f5_pts_raw.csv"), ptsRows);
                Log("Extracted SW mass properties (67 parts) & " + (ptsRows.Count - 1) + " mesh vertices");

                if (mode == "verify") {
                    // Save clean assembly if relinked, without touching parts
                    se = 0; sw2 = 0;
                    m.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent, ref se, ref sw2);
                    sw.CloseDoc(m.GetTitle());
                    Check(nInterf == 0, "Interference check found " + nInterf + " interferences!");
                    Log("F5 CAD VERIFY PASSED (67 parts, 0 errors, 0 warnings, 0 interferences)");
                    return 0;
                }

                // 7. Export 3-views (Plan, Side, Perspective)
                Pose(m, 0, 90, Path.Combine(targetCadDir, "Plan.bmp"));
                Pose(m, 0, 0, Path.Combine(targetCadDir, "Side.bmp"));
                Pose(m, 56, 32, Path.Combine(targetCadDir, "Perspective.bmp"));
                Log("Exported Plan.bmp, Side.bmp, Perspective.bmp");

                // 8. Export 6 STEP assemblies (FINAL, Body, Wing, HT, VT, HookREF) + individual modified part STEPs
                var wingSet = new HashSet<string>(allIds.Where(k => k.StartsWith("W") || k.StartsWith("Joiner") || k.StartsWith("Seat") || k.StartsWith("Film") || k.StartsWith("Shoe") || k.StartsWith("Pad")));
                var htSet = new HashSet<string>(new[] { "Stab", "TailSpar" });
                var vtSet = new HashSet<string>(new[] { "FinKey", "Fin", "FinCollar" });
                var bodySet = new HashSet<string>(allIds.Where(k => !wingSet.Contains(k) && !htSet.Contains(k) && !vtSet.Contains(k)));
                var hookSet = new HashSet<string>(new[] { "HookBase", "HookREF" });

                ExportSubsetStep(m, a2, allIds, Path.Combine(targetCadDir, "R16F5_FINAL.step"));
                ExportSubsetStep(m, a2, bodySet, Path.Combine(targetCadDir, "R16F5_Body.step"));
                ExportSubsetStep(m, a2, wingSet, Path.Combine(targetCadDir, "R16F5_Wing.step"));
                ExportSubsetStep(m, a2, htSet, Path.Combine(targetCadDir, "R16F5_HT.step"));
                ExportSubsetStep(m, a2, vtSet, Path.Combine(targetCadDir, "R16F5_VT.step"));
                ExportSubsetStep(m, a2, hookSet, Path.Combine(targetCadDir, "R16F5_HookREF.step"));

                // Also export updated individual STEP files for the 7 modified parts into 04_Analysis/parts/
                sw.CloseDoc(m.GetTitle());
                foreach (var modId in modSet) {
                    string pFile = Path.Combine(targetCadDir, "F5_" + modId + ".SLDPRT");
                    string sFile = Path.Combine(analysisDir, "parts", modId + ".step");
                    e = 0; w = 0;
                    ModelDoc2 pd = sw.OpenDoc6(pFile, (int)swDocumentTypes_e.swDocPART, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref e, ref w);
                    Check(pd != null, "open for step " + modId);
                    se = 0; sw2 = 0;
                    Check(pd.Extension.SaveAs3(sFile, (int)swSaveAsVersion_e.swSaveAsCurrentVersion, (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, null, ref se, ref sw2), "save part step " + modId);
                    sw.CloseDoc(pd.GetTitle());
                }
                Log("Exported 7 modified part STEPs into 04_Analysis/parts/");
                Check(nInterf == 0, "Interference check found " + nInterf + " interferences!");
                Log("ALL F5 CAD OPERATIONS & VERIFICATION PASSED (0 errors, 0 warnings, 0 interferences)");
                return 0;
            } finally {
                sw.CommandInProgress = wasInProg;
            }
        } catch (Exception ex) {
            Log(ex.ToString());
            return 1;
        }
    }
}
