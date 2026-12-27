using System;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
class Flight{
 static double[][] tab; static double[] alt={.8897,.9381,.9722,1.0128};
 const double rad=Math.PI/180;
 static double mix(double a,double b,double f){return a+(b-a)*f;}
 static double clip(double x,double a,double b){return Math.Min(b,Math.Max(x,a));}
 static double limit(double v,double chord,double mode){
 double re=v*1.2*chord/1.81e-5;
 if(chord>.105)return re<17500?mix(.6388,.7716,clip((re-13500)/4000,0,1)):mix(.7716,.868,clip((re-17500)/5500,0,1));
 double a=mode>0?.865:1.0953,b=mode>0?.8921:1.1685,c=mode>0?.95:1.2345;
 return re<18000?mix(a,b,clip((re-14000)/4000,0,1)):mix(b,c,clip((re-18000)/5000,0,1));}
 static double[] xx={405,391.344,-130,-141,-145,-141,-130,0,395,402.795};
 static double[] zz={-3,99.47,-5.21,-9.25,-13,-16.75,-20.79,-32,-6.206,-4.47};
 static string run(double[] p){
 double m=p[0],x=p[1],z=p[2],I=p[3],tail=p[4],hook=p[5],damp=p[6],v=p[7],g=p[8]*rad,h=p[9],D=p[10],a=p[11]*rad,q=p[12]*rad,E=p[13],dt=p[14];
 double u=0,top=h,vm=v,am=-99,min=99,gm=g,hs=-1,hn=-1,run=-1,tm=0,ini=q/rad,old=100,oldx=0;
 int flag=3;
 double arm=p[15],area=p[16],ch=p[17],mode=p[18],ov=0,maxT=0,h9=99;int outside=0;
 double td=clip((tail+8)/2,0,3.999999);int it=(int)td;double ft=td-it;
 double[] C=new double[7];double[] y={u,h,v,g,a,q},b=new double[6];
 for(int j=0;j*dt<6;j++){
 for(int stage=0;stage<2;stage++){
 u=y[0];h=y[1];v=y[2];g=y[3];a=y[4];q=y[5];
 double A=a/rad;
 if(stage==0){
 tm=j*dt;double ang=g+a,si=Math.Sin(ang),cs=Math.Cos(ang),lo=99,xh=0;
 for(int l=0;l<10;l++){
 double dx=((l==7?hook:xx[l]+(xx[l]>300?arm-330:0))-x)*.001,dz=(zz[l]-z)*.001,H=h-dx*si+dz*cs;
 if(H<lo){lo=H;xh=u-dx*cs-dz*si;}}
 if(u>=9.25&&u<=9.35)h9=Math.Min(lo,h9);if(lo<=0){run=mix(oldx,xh,old/(old-lo));flag=0;goto end;}
 old=lo;oldx=xh;
 if(u>=9.34&&hs<0)hs=lo;if(u>=10&&hn<0)hn=lo;
 top=Math.Max(h,top);vm=Math.Min(vm,v);am=Math.Max(am,A);gm=Math.Max(gm,g);
 if(A< -4||A>12||v*ch*1.2/1.81e-5<14000||v>4.6)outside=1;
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
 if(stage==0&&p.Length>19&&p[19]>0)Console.WriteLine(string.Join(",",new double[]{tm,u,h,A,v,limit(v,ch,mode)-C[5]}));
 if(stage==0)Array.Copy(y,b,6);
 double step=stage==0?dt*.5:dt;
 y[0]=b[0]+step*v*Math.Cos(g);y[1]=b[1]+step*v*Math.Sin(g);
 y[2]=b[2]-step*(acc*(R*(1+E)+D)+9.80665*Math.Sin(g));
 y[3]=b[3]+step*dg;y[4]=b[4]+step*(q-dg);y[5]=b[5]+step*.6*surf*v*v*ch*K/I;
 }}
 end:return string.Join(",",new double[]{flag,run,tm,u,top,vm,am,min,gm/rad,hs,hn,a/rad,v,ov,maxT,h9,outside}.Select(t=>t.ToString("G9")));}
 static double[][] read(string s){return File.ReadAllLines(s+".csv").Select(l=>l.Split(',').Select(double.Parse).ToArray()).ToArray();}
 static void Main(string[] args){tab=read(args[1]);var p=read(args[0]);string[] res=new string[p.Length];Parallel.For(0,p.Length,i=>res[i]=run(p[i]));File.WriteAllLines(args[0]+"_result.csv",res);}
}
