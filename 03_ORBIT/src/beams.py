"""Scalar translation of tools.generateBeamFoot and user-to-footprint mapping."""
import functools
import math
from pathlib import Path
from mat_reader import load_numeric

RAD=math.pi/180
R=6371.393e3

def sign(x):
    return int(x>0)-int(x<0)

def rotate(v, angle):
    a=angle*RAD
    # MATLAB row vector multiplied by [cos,sin;-sin,cos].
    return (v[0]*math.cos(a)-v[1]*math.sin(a),v[0]*math.sin(a)+v[1]*math.cos(a))

def beam_distance(height_m, angle_rad):
    if angle_rad>=math.asin(R/(R+height_m)):
        return R*math.acos(R/(R+height_m))
    b=2*math.cos(angle_rad)*(R+height_m)
    dc=(b-math.sqrt(max(0,b*b-4*(height_m**2+2*R*height_m))))/2
    x=((R+height_m)**2+R**2-dc**2)/(2*(R+height_m)*R)
    return R*math.acos(max(-1,min(1,x)))

def delta_lon(lat, lon, distance_m):
    a=math.sin(distance_m/2/R)**2
    b=math.cos(lat*RAD)**2
    x=1-2*a/b
    if x < -1-1e-9 or x>1+1e-9:
        raise ValueError('原波位经度公式在此位置无实数解，拒绝生成伪坐标')
    lon+=sign(distance_m)*abs(math.acos(max(-1,min(1,x)))/RAD)
    if lon < -180:
        lon=180-(-180-lon)
    if lon>180:
        lon=-180+(lon-180)
    return lon

def uv_to_lonlat(v, satpos, height_m, angle):
    x,y=rotate(v,angle)
    # Preserve original atan(y/x) behavior, with MATLAB's +/-Inf convention.
    phi=math.atan(y/x) if x else (math.copysign(math.pi/2,y) if y else float('nan'))
    if math.isnan(phi):
        return list(satpos)
    theta=math.asin(max(-1,min(1,abs(x/math.cos(phi)))))
    distance=beam_distance(height_m,theta)
    dx=distance*abs(math.cos(phi))*sign(x)
    dy=distance*abs(math.sin(phi))*sign(y)
    lat=satpos[1]+dy/111.1e3
    if lat>90:
        lat=180-lat
    elif lat<-90:
        lat=-180-lat
    return [delta_lon(lat,satpos[0],dx),lat]

@functools.lru_cache(maxsize=2)
def uv_data(large=False):
    filename='test_data_595.mat' if large else 'UV_angle56.mat'
    m=load_numeric(Path(__file__).parent/'data'/filename)
    uv=m['signal_bf_uv']
    index=m['index47']
    rows=[[uv.at(i,0),uv.at(i,1)] for i in range(uv.dims[0])]
    if not large:
        del rows[255]
        del rows[243]
    indices={int(index.at(i,0)) for i in range(index.dims[0])} if index.dims[1]==1 else {int(index.at(0,i)) for i in range(index.dims[1])}
    return rows,indices

def generate_footprints(satpos,nextpos,height_m,ratio=4,view_deg=56,bf_num=497):
    rows,index47=uv_data(bf_num>500)
    limit=math.sin((view_deg-(.5 if view_deg>45 else 1))*RAD)
    rows=[v for v in rows if math.hypot(*v)<limit]
    if ratio==4:
        offsets=[(x*.25*math.sqrt(2),y*.25*math.sqrt(2)) for x,y in ((1,1),(1,-1),(-1,-1),(-1,1))]
    elif ratio==3:
        offsets=[(0,1/math.sqrt(3)),(.5,-.5/math.sqrt(3)),(-.5,-.5/math.sqrt(3))]
    elif ratio==2:
        offsets=[(0,.5),(0,-.5)]
    else:
        raise ValueError('当前已核对的 TSratio 为 2、3、4；原 ratio=1 分支存在维度歧义')
    move=[nextpos[i]-satpos[i] for i in range(2)]
    norm=math.hypot(*move)
    if not norm:
        raise ValueError('卫星当前和下一位置相同，原旋转公式无定义')
    theta=-sign(move[0])*math.acos(max(-1,min(1,move[0]/norm)))/RAD
    signals=[]
    traffic=[]
    for k,v in enumerate(rows,1):
        if v==[0,0]:
            signals.append(list(satpos))
            points=[(math.sin(2.75*RAD)*x,math.sin(2.75*RAD)*y) for x,y in offsets]
        else:
            signals.append(uv_to_lonlat(v,satpos,height_m,theta))
            vr=rotate(v,theta)
            alpha=-sign(vr[0])*math.acos(max(-1,min(1,vr[0]/math.hypot(*vr))))/RAD
            scale=math.sin((2.75 if k in index47 else 2.25)*RAD)
            points=[]
            for x,y in offsets:
                dx,dy=rotate((x*scale,y*scale),alpha)
                points.append((v[0]+dx,v[1]+dy))
        traffic.append([uv_to_lonlat(p,satpos,height_m,theta) for p in points])
    return traffic,signals

def ground_distance(a,b):
    lon1,lat1=(v*RAD for v in a)
    lon2,lat2=(v*RAD for v in b)
    v=math.sin((lat2-lat1)/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 2*R*math.asin(math.sqrt(max(0,min(1,v))))

def map_user(position,traffic,signals):
    signal=min(range(len(signals)),key=lambda i:ground_distance(position,signals[i]))
    foot=min(range(len(traffic[signal])),key=lambda i:ground_distance(position,traffic[signal][i]))
    return signal+1,foot+1,signal*len(traffic[signal])+foot+1
