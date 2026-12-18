"""Source channel models with explicit injected normal samples for verification."""
import math
import json
from pathlib import Path
from radio import fspl

TABLE=json.loads((Path(__file__).parent/'channel_tables.json').read_text(encoding='utf-8'))

def all_loss(elevation_deg):
    return 5 if elevation_deg>=75 else 6 if elevation_deg>=45 else 8.5 if elevation_deg>=30 else 10

def basic_loss(distance_km,frequency_ghz,elevation_deg,scenario=0,rng=None,z=None):
    if not 0<=scenario<=2 or not 0<=elevation_deg<=90:
        raise ValueError('信道场景或仰角不合法')
    band='S' if frequency_ghz<20 else 'Ka'
    row=TABLE[band][str(scenario)][str(max(1,math.ceil(elevation_deg/10)))]
    sigma=row['sigma']
    if z is None:
        if rng is None:
            raise ValueError('随机阴影衰落需要独立随机流')
        z=(rng.gauss(0,1),rng.gauss(0,1)) if scenario==2 else (rng.gauss(0,1),0)
    shadow=z[0]*sigma[0] if scenario!=2 else .7*z[0]*sigma[0]+.3*z[1]*sigma[1]
    return fspl(distance_km,frequency_ghz)+shadow+(row['cl'] if scenario==2 else 0)+all_loss(elevation_deg)

def scintillation(frequency_ghz,elevation_deg,latitude_deg):
    if frequency_ghz<20:
        return 2.2 if abs(latitude_deg)<=20 else 0
    return [1.08,.48,.30,.22,.17,.13,.12,.12,.12][max(0,min(8,math.ceil(elevation_deg/10)-1))]

def atmosphere(frequency_ghz,elevation_deg):
    if frequency_ghz==20:
        numerator=5.24*.0109+1.99*.0957
    elif frequency_ghz==30:
        numerator=5.21*.0197+1.69*.0732
    else:
        raise ValueError('原大气吸收模型仅定义 20 和 30 GHz；不对其他频率擅自外推')
    if elevation_deg<=0:
        raise ValueError('大气路径要求正仰角')
    return numerator/math.sin(math.radians(elevation_deg))

def ground_loss(distance_km,frequency_ghz,elevation_deg,latitude_deg,scenario=0,rain=False,rng=None,z=None,variant=1):
    base=basic_loss(distance_km,frequency_ghz,elevation_deg,scenario,rng,z)
    scatter=scintillation(frequency_ghz,elevation_deg,latitude_deg)
    extra=0
    if rain and frequency_ghz>=(20 if variant==1 else 19):
        if frequency_ghz not in (20,30):
            raise ValueError('原固定雨衰仅定义 20/30 GHz')
        extra=20 if frequency_ghz==20 else 30
    return base+scatter+extra+(all_loss(elevation_deg) if variant==2 else atmosphere(frequency_ghz,elevation_deg) if frequency_ghz>=20 else 0)

def rain_attenuation(frequency_ghz,elevation_deg,longitude_deg,latitude_deg):
    """Reproduce original RainAttenuation.m arithmetic; known unit issues recorded."""
    if not (0<=latitude_deg<77.9 and elevation_deg>0):
        raise ValueError('原雨衰模型仅在其北半球正雨高范围内定义')
    f=frequency_ghz*1e9
    el=math.radians(elevation_deg)
    lat,lon=math.radians(latitude_deg),math.radians(longitude_deg)
    rain_height=3+.028*latitude_deg if latitude_deg<36 else 4-.075*(latitude_deg-36)
    if rain_height<=.857:
        raise ValueError('原雨衰模型雨高低于站高，拒绝产生非实数结果')
    ls=(rain_height-.857)/math.sin(el)
    lg=ls*math.cos(el)
    if 20<=frequency_ghz<=21:
        first=(.09164,.09611,1.0568,.9847)
    elif 30<=frequency_ghz<=31:
        first=(.2403,.2291,.9485,.9129)
    else:
        raise ValueError('原雨衰仅定义 20–21 / 30–31 GHz')
    second=(.2588,.2465,.9392,.9055)
    def coefficients(v):
        kh,kv,ah,av=v
        k=(kh+kv)/2
        return k,(kh*ah+kv*av)/(2*k)
    k1,a1=coefficients(first)
    k2,a2=coefficients(second)
    # Preserve source's 20/21 GHz interpolation baseline even in 30 GHz branch.
    ratio=math.log10(f/20e9)/math.log10(21/20)
    k=10**(math.log10(k1)+(math.log10(k2)-math.log10(k1))*ratio)
    a=a1+(a2-a1)*ratio
    rainfall=(55*(120-lon)*(40-lat)+65*(40-lat)*(lon-110)+35*(lat-30)*(120-lon)+45*(lat-30)*(lon-110))/100
    attenuation=k*rainfall**a
    r=1/(1+.78*math.sqrt(lg*attenuation/f)-.38*(1-math.exp(-2*lg)))
    gamma=36-abs(lat) if abs(lat)<36 else 0
    lr=lg*r/math.cos(el) if math.atan((rain_height-.857)/(lg*r))>el else (rain_height-.857)/math.sin(el)
    v=1/(1+math.sqrt(math.sin(el))*(31*(1-math.exp(-el/(1+gamma)))*math.sqrt(lr*attenuation)/f**2-.45))
    return attenuation*lr*v
