UNNC AERO1004 Group 04 — R16-F5 FINAL Analysis & Reproduction Guide
===================================================================
1. Native CAD (SolidWorks 2026):
   Compile native/F5_Update.cs with .NET 4.0 csc.exe against SolidWorks 2026 Interop DLLs.
   Run: F5_Update.exe verify "..\01_CAD\R16F5_FINAL.SLDASM"
2. Python Pipeline (Python 3.13 + numpy, pandas, scipy, numba, matplotlib, pillow):
   python f5_mass.py          # -> 03_Assembly/BOM.csv, mass5.json, state5.txt, F5pts.npz
   python f5_analysis.py      # -> modes_f5, cases_f5, sensitivity_f5, F5_MC, F5_stats, summary_f5, F5_trace
   python f5_contact.py       # -> reaction_f5, impulse_f5, F5_clearance, F5_all
   python f5_structure.py     # -> loads_f5, pitch_f5, critical_span_f5
   python f5_manufacturing.py # -> 02_Manufacturing/{B1,B2,B4,P2,M5}.{dxf,svg}, layout.csv, Stock.csv, R16F5_1to1.pdf
   python f5_charts.py        # -> 03_Assembly/{Box,CG_Rail}.png, 04_Analysis/{flight,range,pitch,hero}_f5.png
   python f5_report.py        # -> 03_Assembly/{Assembly.txt,Balance.html}, 05_Report/{Freeze.csv,Preflight.txt,Changelog_F4_to_F5.md,R16F5_FINAL.html}
3. Aerodynamic DB: Reuses frozen R16-F4 new.npz, polar4/, slope4/, side4/, xf/, samples.csv (seed 16064).
