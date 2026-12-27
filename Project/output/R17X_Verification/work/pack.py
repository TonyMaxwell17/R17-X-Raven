import numpy as np,os,itertools,sys,json
from pathlib import Path
from scipy.spatial.transform import Rotation
from scipy.optimize import minimize
p=np.load('work/hull.npy')
box=np.array([700.,700.,250.])
rot=lambda a:Rotation.from_euler('xyz',a,degrees=True).as_matrix()
def solve(a):
 xyz=p@rot(a).T
 t=(box-xyz.max(0)-xyz.min(0))/2
 q=xyz+t-box/2
 return q,t
def corners(deg,n):return rot(np.array(list(itertools.product(np.linspace(-deg,deg,n),repeat=3))))
c=corners(1,2)
def limits(a):
 q,t=solve(a)
 m=np.max(np.abs(q@c.transpose(0,2,1)),axis=(0,1))
 return box/2-m
for a in [[-13,.8,44.8],[0,0,45],[-12.8,.8,44.8],[-12.8,1,44.8],[-12.8,1,45],[-12.8,0,45],[-12.8,.8,45],[-12.85,.8,44.75],[-12.8,0,44.8],[-12.8,0,45.0],[-12.8,0,44.9]]:
 print(a,limits(a).round(3),np.min(limits(a))-9.965)
result=minimize(lambda a:-a[3],[-12.8,.8,44.8,17],method='SLSQP',constraints={'type':'ineq','fun':lambda a:limits(a[:3])-a[3]},options={'ftol':1e-9,'maxiter':50})
print(result.x,limits(result.x[:3]))
for a in [[0,0,45],[-13,0,45],[-12.8,0,45],[-12.8,.8,44.8],np.round(result.x[:3],1),[-12.5,0,45]]:
 q,t=solve(a)
 print(a,"t",t.round(4),"W",np.ptp(q,0).round(4),"gap", (box/2-np.max(abs(q),0)).round(4))
 for deg in [.5,1]:
  rotlist=corners(deg,17)
  clearance=box/2-np.abs(q@rotlist.transpose(0,2,1)).max((0,1))
  allowance=2.75+420*np.deg2rad(.25)+4
  guard=np.linalg.norm(q,axis=1).max()*3*np.deg2rad(deg)/16
  print(deg,clearance.round(4),allowance,guard, (clearance-allowance-guard).round(3))
 print("R",rot(a).round(5),"landmarks: nose, tail tip, belly hook, tipLE+,tipLE-, CG")
 print((np.array([[-326,0,-18],[365.6,0,15.8],[-182,0,-37],[22.24,419.42,20.38],[22.24,-419.42,20.38],[46.25,0,2.035]])@rot(a).T+t).round(1))

