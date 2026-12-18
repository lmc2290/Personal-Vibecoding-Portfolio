"""24-bit geographic TAC grid with explicit boundary and index rules.



Uses the source's 25 latitude bands and longitude widths, repairing its

MATLAB zero-index access and undefined polar cases. This is a local grid ID,

not an assignment of public cellular network tracking area codes.

"""

import bisect

import math

import functools

import bootstrap

import numpy as np



EDGES=tuple(i*4.5 for i in range(20))+(86.85,88.2,88.65,89.1,89.55,90.)

WIDTHS=(.45,)*6+(.5,)*3+(.5625,)*3+(.75,)*2+(.9,)+(1.125,)*2+(1.5,2.25,4.5,8,12,12,24,36)



def encode(lon,lat):

    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in (lon,lat)) or not -180<=lon<=180 or not -90<=lat<=90:

        raise ValueError('TAC经纬度必须为有效度数')

    lon=-180. if lon==180 else lon

    band=min(24,bisect.bisect_right(EDGES,abs(lat))-1)

    rows=round((EDGES[band+1]-EDGES[band])/.45)

    row=min(rows-1,int(math.floor((abs(lat)-EDGES[band])/.45+1e-10)))

    col=min(math.ceil(180/WIDTHS[band])-1,int(math.floor(abs(lon)/WIDTHS[band]+1e-10)))

    return f'{int(lat>=0)}{int(lon>=0)}{band:06b}{col:011b}{row:05b}'



def decode(code):

    if not isinstance(code,str) or len(code)!=24 or set(code)-{'0','1'}:

        raise ValueError('TAC必须为24位二进制字符串')

    band=int(code[2:8],2);col=int(code[8:19],2);row=int(code[19:],2)

    if band>=25 or col>=math.ceil(180/WIDTHS[band]) or row>=round((EDGES[band+1]-EDGES[band])/.45):

        raise ValueError('TAC网格字段越界')

    lat=EDGES[band]+(row+.5)*.45

    lon=(col*WIDTHS[band]+min(180,(col+1)*WIDTHS[band]))/2

    return [lon if code[1]=='1' else -lon,lat if code[0]=='1' else -lat]



@functools.lru_cache(maxsize=1)

def grid():

    points=[]

    for band,width in enumerate(WIDTHS):

        for row in range(round((EDGES[band+1]-EDGES[band])/.45)):

            lat=EDGES[band]+(row+.5)*.45

            for sign in (-1,1):

                points.extend((sign*(col*width+min(180,(col+1)*width))/2,ns*lat) for col in range(math.ceil(180/width)) for ns in (-1,1))

    points=np.asarray(points)

    radians=np.radians(points)

    lon,lat=radians[:,0],radians[:,1]

    vectors=np.column_stack((np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)))

    return points,vectors



def coverage(lon,lat,heightKm,viewAngleDeg=56,minElevationDeg=20):

    """Geometric grid-center coverage; no power, traffic or protocol promise."""

    encode(lon,lat)

    for value in (heightKm,viewAngleDeg,minElevationDeg):

        if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value):

            raise ValueError('覆盖参数必须是有限数值')

    if not 100<=heightKm<=50000 or not 0<viewAngleDeg<=90 or not 0<=minElevationDeg<=90:

        raise ValueError('覆盖高度、视角或最低仰角超出范围')

    radius=6371.393;orbit=radius+heightKm

    angle=math.radians(viewAngleDeg);elev=math.radians(minElevationDeg)

    horizon_angle=math.asin(radius/orbit)

    psi_view=math.acos(radius/orbit) if angle>=horizon_angle else math.asin(orbit/radius*math.sin(angle))-angle

    psi_elev=math.acos(radius/orbit*math.cos(elev))-elev

    psi=max(0,min(psi_view,psi_elev))

    points,vectors=grid()

    lonr,latr=math.radians(lon),math.radians(lat)

    direction=np.array([math.cos(latr)*math.cos(lonr),math.cos(latr)*math.sin(lonr),math.sin(latr)])

    selected=points[vectors@direction>=math.cos(psi)-1e-12]

    cells=[{'tac':encode(float(x),float(y)),'lon':float(x),'lat':float(y)} for x,y in selected]

    return {'count':len(cells),'cells':cells,'radiusKm':psi*radius,

            'definition':'卫星视角和最低仰角共同约束下的网格中心几何覆盖，不代表网格全域或用户已接入'}

