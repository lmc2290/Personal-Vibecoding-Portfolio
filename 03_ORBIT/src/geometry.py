import math
import bootstrap
import numpy as np
from beams import ground_distance

R=6371.393e3

def ecef(position,height_m=0):
    lon,lat=np.radians(position[:2])
    return (R+height_m)*np.array([math.cos(lat)*math.cos(lon),math.cos(lat)*math.sin(lon),math.sin(lat)])

def angle_between(a,b):
    denominator=float(np.linalg.norm(a)*np.linalg.norm(b))
    if denominator<1e-20:
        raise ValueError('零向量无夹角定义')
    return math.acos(float(np.clip(np.dot(a,b)/denominator,-1,1)))

def pointing(satpos,nextpos,userpos,height_m):
    virtual=[nextpos[0],satpos[1]]
    a=ground_distance(satpos,virtual)
    b=ground_distance(nextpos,virtual)
    alpha=math.atan2(b,a) if nextpos[1]>=satpos[1] else 2*math.pi-math.atan2(b,a)
    beta=math.radians(180-satpos[1])
    gamma=math.radians(satpos[0])
    ca,sa,cb,sb,cg,sg=math.cos(alpha),math.sin(alpha),math.cos(beta),math.sin(beta),math.cos(gamma),math.sin(gamma)
    t1=np.array([[1,0,0],[0,ca,sa],[0,-sa,ca]])
    t2=np.array([[cb,0,-sb],[0,1,0],[sb,0,cb]])
    t3=np.array([[cg,sg,0],[-sg,cg,0],[0,0,1]])
    v=t1@t2@t3@(ecef(userpos)-ecef(satpos,height_m))
    theta=math.asin(float(np.clip(abs(v[2])/np.linalg.norm(v),-1,1)))*(-1 if v[2]<0 else 1)
    phi=math.acos(float(np.clip(abs(v[0])/math.hypot(v[0],v[1]),-1,1)))*(-1 if v[1]<0 else 1)
    return (0,0) if userpos[0]==0 and userpos[1]==0 else (theta,phi)

def observation(satpos,nextpos,height_m,userpos):
    sat=ecef(satpos,height_m)
    nxt=ecef(nextpos,height_m)
    obs=ecef(userpos)
    direction=sat-obs
    distance=float(np.linalg.norm(direction))
    direction/=distance
    velocity=nxt-sat
    velocity/=np.linalg.norm(velocity)
    theta=math.degrees(math.asin(float(np.clip(abs(np.dot(direction,velocity)),-1,1))))
    phi=math.degrees(math.acos(float(np.clip(abs(np.dot(direction,sat/np.linalg.norm(sat))),-1,1))))
    elevation=math.degrees(math.asin(float(np.clip(round(float(np.dot(direction,obs/R)),10),-1,1))))
    return distance,theta,phi,elevation

def elevation_distance(sat,user):
    sv=ecef(sat,sat[2]*1000)
    uv=ecef(user)
    line=sv-uv
    distance=float(np.linalg.norm(line))
    el=math.degrees(math.asin(float(np.clip(np.dot(line,uv/R)/distance,-1,1))))
    return distance/1000,el
