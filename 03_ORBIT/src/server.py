"""Local Python satellite simulation workbench. Standard library only."""
import json
import math
import random
import threading
import uuid
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import ephemeris
from radio import joint_budget, spectral_efficiency, useful_fraction

ROOT = Path(__file__).parent
DATA = ROOT / 'experiments'
DATA.mkdir(exist_ok=True)
LOCK = threading.Lock()

def validate(c):
    if not isinstance(c, dict):
        raise ValueError('场景配置必须是 JSON 对象')
    limits = {'satellites': (24, 2000), 'planes': (1, 40), 'altitude': (200, 2000),
              'inclination': (0, 90), 'users': (10, 1000), 'duration': (1, 600),
              'step': (1, 60), 'elevation': (0, 80), 'frequency': (1, 50),
              'bandwidth': (1, 1000), 'eirp': (0, 80), 'gt': (-10, 30),
              'threshold': (-30, 30), 'seed': (0, 999999),
              'lonMin': (-180, 180), 'lonMax': (-180, 180), 'latMin': (-85, 85), 'latMax': (-85, 85)}
    out = {}
    for k, (lo, hi) in limits.items():
        v = c.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError(f'{k} 必须在 {lo} 到 {hi} 之间')
        out[k] = v
    for k in ('satellites', 'planes', 'users', 'duration', 'step', 'seed'):
        if out[k] != int(out[k]):
            raise ValueError(f'{k} 必须是整数')
        out[k] = int(out[k])
    if out['lonMin'] >= out['lonMax'] or out['latMin'] >= out['latMax']:
        raise ValueError('区域起点必须小于终点')
    if out['planes'] > out['satellites'] or out['step'] > out['duration']:
        raise ValueError('轨道面数不能超过卫星数，步长不能超过总时长')
    frames = math.ceil(out['duration'] / out['step']) + 1
    if frames * out['users'] * out['satellites'] > 12000000:
        raise ValueError('计算规模过大，请减少用户、卫星或时间采样点')
    mode=c.get('mode','circular')
    if mode not in ('circular','stk-link'):
        raise ValueError('不支持的计算模型')
    out['mode']=mode
    if mode=='stk-link':
        name=c.get('ephemeris','168_0.5s_2h.mat')
        if name not in ephemeris.SPECS or ephemeris.SPECS[name][0]!=out['satellites']:
            raise ValueError('卫星数与星历文件不匹配')
        if ephemeris.SPECS[name][1] is None:
            raise ValueError('该星历采样间隔尚未核实，不能运行')
        out['ephemeris']=name
        out['upFrequency']=c.get('upFrequency',29.25)
        out['userEirp']=c.get('userEirp',46)
        for key,low,high in (('upFrequency',1,50),('userEirp',0,80)):
            if not isinstance(out[key],(int,float)) or not math.isfinite(out[key]) or not low<=out[key]<=high:
                raise ValueError('无效参数：'+key)
        m=ephemeris.load(name)
        if out['duration']>(m.dims[1]-1)*ephemeris.SPECS[name][1]:
            raise ValueError('仿真时长超过星历范围')
    return out

def geometry(user_unit, sat_km):
    delta = [sat_km[k] - 6371.393 * user_unit[k] for k in range(3)]
    distance_km = math.sqrt(sum(v*v for v in delta))
    elevation_deg = math.degrees(math.asin(max(-1, min(1, sum(delta[k]*user_unit[k] for k in range(3))/distance_km))))
    return distance_km, elevation_deg

def downlink_snr(distance_km, frequency_ghz, bandwidth_mhz, eirp_dbw, gt_dbk):
    loss_db = 20*math.log10(4*math.pi*distance_km*1000*frequency_ghz*1e9/299792458)
    return eirp_dbw + gt_dbk + 228.6 - 10*math.log10(bandwidth_mhz*1e6) - loss_db

def simulate(c):
    rng = random.Random(c['seed'])
    rad = math.pi / 180
    radius = 6371.393
    users = []
    for i in range(c['users']):
        lon = rng.uniform(c['lonMin'], c['lonMax'])
        lat = math.asin(rng.uniform(math.sin(c['latMin'] * rad), math.sin(c['latMax'] * rad))) / rad
        users.append({'id': i + 1, 'lon': lon, 'lat': lat})
    vectors = [(math.cos(u['lat']*rad)*math.cos(u['lon']*rad), math.cos(u['lat']*rad)*math.sin(u['lon']*rad), math.sin(u['lat']*rad)) for u in users]
    frames = []
    orbit_radius = radius + c['altitude']
    omega = math.sqrt(398600.4418 / orbit_radius**3)
    inc = c['inclination'] * rad
    times = list(range(0, c['duration'], c['step'])) + [c['duration']]
    for t in times:
        sats, xyz = [], []
        actual=ephemeris.positions(c['ephemeris'],t) if c.get('mode')=='stk-link' else None
        for i in range(c['satellites']):
            plane = i % c['planes']
            slot = i // c['planes']
            count = (c['satellites'] - 1 - plane) // c['planes'] + 1
            phase = 2*math.pi*(slot/count + plane/c['planes']/count) + omega*t
            node = 2*math.pi*plane/c['planes'] - 7.2921159e-5*t
            x = math.cos(node)*math.cos(phase)-math.sin(node)*math.sin(phase)*math.cos(inc)
            y = math.sin(node)*math.cos(phase)+math.cos(node)*math.sin(phase)*math.cos(inc)
            z = math.sin(phase)*math.sin(inc)
            if actual is not None:
                lon,lat,height=actual[i]
                x=math.cos(lat*rad)*math.cos(lon*rad)
                y=math.cos(lat*rad)*math.sin(lon*rad)
                z=math.sin(lat*rad)
                current_radius=radius+height
            else:
                current_radius=orbit_radius
            xyz.append((x*current_radius, y*current_radius, z*current_radius))
            sats.append({'id': i+1, 'lon': math.atan2(y,x)/rad, 'lat': math.asin(z)/rad, 'load': 0})
        links = []
        visible_users = 0
        for uv in vectors:
            best = None
            for j, sv in enumerate(xyz):
                distance, el = geometry(uv, sv)
                if el < c['elevation']:
                    continue
                snr = downlink_snr(distance, c['frequency'], c['bandwidth'], c['eirp'], c['gt'])
                up_snr=None
                if actual is not None:
                    snr,up_snr=joint_budget(distance,el,c['frequency'],c['upFrequency'],c['gt'],c['userEirp'],c['bandwidth'])
                    if up_snr<=c['threshold'] or snr<=c['threshold']:
                        # Still track geometric coverage independently.
                        if best is None:
                            best={'sat':j+1,'snr':snr,'upSnr':up_snr,'elevation':el,'distance':distance,'eligible':False}
                        continue
                if best is None or not best.get('eligible',True) or snr > best['snr']:
                    best = {'sat': j+1, 'snr': snr, 'upSnr':up_snr, 'elevation': el, 'distance': distance,'eligible':True}
            if best:
                visible_users += 1
            if best and best.get('eligible',True) and best['snr'] >= c['threshold']:
                sats[best['sat']-1]['load'] += 1
                links.append(best)
            else:
                links.append(None)
        total = 0
        for link in links:
            if link:
                share = sats[link['sat']-1]['load']
                link['rate'] = c['bandwidth']/share * math.log2(1+10**(link['snr']/10))
                if actual is not None:
                    # Isolated link fixture: one pooled 132-RB carrier per satellite.
                    # This is not the original seven-beam BHST scheduler.
                    nrb=132/share
                    fraction=useful_fraction(nrb,True)
                    up_fraction=useful_fraction(nrb,False)
                    link['rate']=nrb*12*120e3*spectral_efficiency(link['snr'])*max(0,fraction)/1e6
                    link['upRate']=nrb*12*120e3*spectral_efficiency(link['upSnr'],False)*max(0,up_fraction)/1e6
                    link['rawUsefulFraction']=fraction
                total += link['rate']
        active = [v for v in links if v]
        frames.append({'time': t, 'satellites': sats, 'links': links,
                       'coverage': visible_users/c['users']*100, 'connected': len(active),
                       'throughput': total, 'snr': sum(v['snr'] for v in active)/len(active) if active else None})
    model='stk-joint-mcs-link-fixture-v1' if c.get('mode')=='stk-link' else 'circular-orbit-fspl-v1'
    return {'id': uuid.uuid4().hex[:12], 'created': datetime.now(timezone.utc).isoformat(),
            'model': model, 'config': c, 'users': users, 'frames': frames}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT/'static'), **kw)

    def respond(self, code, data):
        payload = json.dumps(data, ensure_ascii=False, allow_nan=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path=='/api/sample':
            return self.respond(200,json.loads((ROOT/'samples'/'stk168.json').read_text(encoding='utf-8')))
        if self.path=='/api/catalog':
            return self.respond(200,ephemeris.catalog())
        if self.path=='/api/migration':
            return self.respond(200,json.loads((ROOT/'migration.json').read_text(encoding='utf-8')))
        if self.path=='/api/network-defaults':
            from network import DEFAULTS,REPAIRS,config_support
            return self.respond(200,{'config':DEFAULTS,'behaviorChanges':REPAIRS,'configSupport':config_support()})
        if self.path == '/api/experiments':
            items = []
            for p in sorted(DATA.glob('*.json'), key=lambda p: p.stat().st_mtime, reverse=True):
                d = json.loads(p.read_text(encoding='utf-8'))
                items.append({k: d[k] for k in ('id', 'created', 'config')})
            return self.respond(200, items)
        if self.path.startswith('/api/experiments/'):
            key = self.path.rsplit('/', 1)[-1]
            if len(key) != 12 or any(ch not in '0123456789abcdef' for ch in key):
                return self.respond(404, {'error': '实验不存在'})
            p = DATA / (key+'.json')
            if not p.exists():
                return self.respond(404, {'error': '实验不存在'})
            return self.respond(200, json.loads(p.read_text(encoding='utf-8')))
        super().do_GET()

    def do_POST(self):
        if self.path not in ('/api/run','/api/network','/api/tac-coverage'):
            return self.respond(404, {'error': '接口不存在'})
        if not LOCK.acquire(blocking=False):
            return self.respond(409, {'error': '已有计算任务正在运行，请稍后重试'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length > 16384:
                raise ValueError('配置过大')
            payload=json.loads(self.rfile.read(length))
            if self.path=='/api/tac-coverage':
                from tac import coverage
                if not isinstance(payload,dict) or set(payload)!={'lon','lat','heightKm','viewAngleDeg','minElevationDeg'}:
                    raise ValueError('覆盖查询参数不完整')
                return self.respond(200,coverage(**payload))
            if self.path=='/api/network':
                from network import simulate_network
                result=simulate_network(payload)
            else:
                c = validate(payload)
                result = simulate(c)
            (DATA/(result['id']+'.json')).write_text(json.dumps(result, ensure_ascii=False, allow_nan=False), encoding='utf-8')
            self.respond(200, result)
        except (ValueError, TypeError) as exc:
            self.respond(400, {'error': str(exc)})
        finally:
            LOCK.release()

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    port=parser.parse_args().port
    print(f'Orbit Lab: http://127.0.0.1:{port}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
