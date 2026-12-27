from pathlib import Path
s=Path('../R10D/flight.cs').read_text()
def sub(a,b,t):
 global s
 i=s.index(a);j=s.index(b,i);s=s[:i]+t+s[j:]
sub(' static double[] vv',' const double','')
sub(' static double limit',' static double[] xx',''' static double limit(double v,double chord,double mode){
 double re=v*1.2*chord/1.81e-5;
 if(chord>.105)return re<17500?mix(.6388,.7716,clip((re-13500)/4000,0,1)):mix(.7716,.868,clip((re-17500)/5500,0,1));
 double a=mode>0?.865:1.0953,b=mode>0?.8921:1.1685,c=mode>0?.95:1.2345;
 return re<18000?mix(a,b,clip((re-14000)/4000,0,1)):mix(b,c,clip((re-18000)/5000,0,1));}
''')
sub(' double td=', ' for(int j=',''' double arm=p[15],area=p[16],ch=p[17],mode=p[18],ov=0,maxT=0,h9=99;int outside=0;
 double td=clip((tail+8)/2,0,3.999999);int it=(int)td;double ft=td-it;
 double[] C=new double[7];double[] y={u,h,v,g,a,q},b=new double[6];
''')
s=s.replace('new double[7];double[] y','new double[7];double[] y').replace('if(lo<=0)', 'if(u>=9.25&&u<=9.35)h9=Math.Min(lo,h9);if(lo<=0)').replace('hook:xx[l]','hook:xx[l]+(xx[l]>300?arm-330:0)')
sub(' if(A< -4',' if(stage==0)Array.Copy',''' if(A< -4||A>12||v*ch*1.2/1.81e-5<14000||v>4.6)outside=1;
 if(v<.5||Math.Abs(A)>89){flag=2;goto end;}}
 double r=clip(A+4,0,15.999999);int ia=(int)r;double fa=r-ia;
 int k=it*17+ia;
 for(int i=0;i<7;i++)C[i]=mix(mix(tab[k][i],tab[k+1][i],fa),mix(tab[k+17][i],tab[k+18][i],fa),ft);
 double surf=.68*ch,arm0=ch>.105?326.55:300,ar0=ch>.105?15400:8000;
 double di=damp*q*(arm+250*ch-x)*.001/v/rad;
 double ct=C[6]+.068*di,tl=ct*area/(surf*1e6),baseT=C[6]*ar0/(surf*1e6);
 double deficit=Math.Max(0,C[5]-limit(v,ch,mode));
 if(stage==0){min=Math.Min(min,limit(v,ch,mode)-C[5]);if(deficit>0)ov+=dt;maxT=Math.Max(maxT,Math.Abs(ct));}
 double lost=deficit*.85,L=C[0]+tl-baseT-lost;
 double R=C[1]+(area-ar0)/(surf*1e6)*.04+deficit*(.18+.6*deficit);
 double K=C[2]+(x*C[4]-z*C[3])/(1000*ch)+((x-250*ch)*(tl-baseT-lost)+baseT*arm0-tl*arm)/(1000*ch);
 if(A>12||A< -4){
 double w=clip((A>12?A-12:-4-A)/12,0,1);
 L=mix(L,Math.Sin(2*a),w);R=mix(R,.08+1.7*Math.Sin(a)*Math.Sin(a),w);
 K=mix(K,-.22*Math.Sin(2*a)-.005*di,w);}
 double acc=600*surf*v*v/m;
 double dg=(acc*L-9.80665*Math.Cos(g))/v;
 if(stage==0&&p.Length>19&&p[19]>0)Console.WriteLine(string.Join(",",new double[]{tm,u,h,A,v,limit(v,ch,mode)-C[5],loTrace}));
'''.replace(',loTrace',''))
s=s.replace('C[1]*(1+E)','R*(1+E)').replace('.04488*v*v*.11*K/I','.6*surf*v*v*ch*K/I').replace('hn,a/rad,v}', 'hn,a/rad,v,ov,maxT,h9,outside}').replace('if(args.Length>1)peak=alt;tab=read("table")','tab=read(args[1])')
Path('flight.cs').write_text(s)
