"""Integrated Python network simulation with explicit protocol and resource traces.



This is a source-informed reimplementation. Numerical kernels have MATLAB fixtures;

the complete state machine is separately versioned and not claimed bit-identical.

"""

import copy

import json

import math

import random

import uuid

from collections import defaultdict

from datetime import datetime,timezone

from pathlib import Path

import bootstrap

import numpy as np

import ephemeris

from population import generate as generate_population

from tac import encode as encode_tac,decode as decode_tac

from antennas import array_gain,dish_gain,satellite_v2

from allocation import allocate

from beams import generate_footprints,map_user,ground_distance

from channels import basic_loss,ground_loss

from geometry import ecef,pointing,angle_between

from protocols import preamble_round,dci_capacity,pci_scheme1,pci_scheme2,ssb_scheme

from radio import joint_budget,satellite_parameters,spectral_efficiency,useful_fraction

from scheduling import pattern,reserve,clusters

from traffic import cycle_arrivals



ROOT=Path(__file__).parent

DEFAULTS=json.loads((ROOT/'original_defaults.json').read_text(encoding='utf-8'))

RECOVERY_DEFAULTS={'selectionTimeoutMs':500,'requestTimeoutMs':1000,'queuePolicy':'preserve'}

REPAIRS=['接入碰撞按完整集合判定，修复逐用户提前成功',

         '空终端组不执行除零，零 RB 不生成 NaN',

         '波束3/5隔离使用实际已分配波位，修复把槽位索引当波位索引',

         '完整四步接入后才进入连接态，不在前导码成功时提前连接',

         '实际吞吐按队列限制；容量与业务吞吐分开记录',

         '原空 BP_Method=2 分支拒绝运行，避免假装实现',

         'PCI方案1修正版：极轨同样搜索全部8个候选，业务PCI列完整生成；原规则仅留在参考测试中',

         '当前网络重实现未完整复制原 TAC 查询、信令碰撞判决和掉线重建细节']



# Every retained source field has an explicit contract. These values are kept

# for traceability, but changing them must never appear to change the engine.

INACTIVE_FIELDS={

    'SatChoose':'星座由所选星历文件确定', 'activePercent':'尚未移植活跃用户抽样',

    'ifWrapAround':'尚未移植环绕区域', 'WrapAroundLayer':'尚未移植环绕层数',

    'WrapExtendValue':'尚未移植环绕扩展', 'layerOfinterf':'当前按同时发送的频带重叠计算干扰',

    'ifAscendUp':'尚未移植升降轨频率调整', 'ifattenuation':'当前业务链路使用基本损耗，未接入此衰减开关',

    'rangeOfBeam':'当前波位范围由angle1与原查表确定', 'typeOfmodel':'当前固定采用本Python组网模型',

    'Pt_dBm_Usr':'当前采用终端ValueOfEIRP与方向图', 'Pt_dBm_serv':'当前采用仰角EIRP插值',

    'Pt_dBm_signal':'当前同步判决使用方向图模型', 'SAT_T_noise':'当前采用卫星G/T插值与固定参考温度',

    'SAT_F_noise':'当前采用卫星G/T插值', 'Usr_F_noise':'当前采用Usr_T_noise与终端G/T',

    'Signal_Offset':'尚未移植信号偏移时序', 'ULFailureProb':'尚未移植上行信令失败概率'}



def config_support():

    return {key:{'status':'inactive' if key in INACTIVE_FIELDS else 'derived' if key=='STKstepInterval' else 'fixed' if key in ('BP_Method','numOfServbeam') else 'active',

                 'note':INACTIVE_FIELDS.get(key,'由星历元数据自动确定' if key=='STKstepInterval' else '当前仅支持原均分方案' if key=='BP_Method' else '当前固定7个业务波束' if key=='numOfServbeam' else '已接入Python计算；完整MATLAB等价尚未验收')}

            for key in DEFAULTS}



def validate_request(request):

    if not isinstance(request,dict):

        raise ValueError('需要场景对象')

    raw=request.get('config',{})

    recovery=request.get('recovery',{})

    if not isinstance(recovery,dict) or set(recovery)-set(RECOVERY_DEFAULTS):

        raise ValueError('恢复配置字段不合法')

    recovery={**RECOVERY_DEFAULTS,**recovery}

    for key in ('selectionTimeoutMs','requestTimeoutMs'):

        value=recovery[key]

        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not 40<=value<=60000:

            raise ValueError(key+' 必须为40–60000毫秒')

    if recovery['queuePolicy'] not in ('preserve','discard'):

        raise ValueError('掉线队列策略必须为preserve或discard')

    if not isinstance(request.get('offlineEnabled',False),bool):

        raise ValueError('offlineEnabled 必须为布尔值')

    if not isinstance(raw,dict) or set(raw)-set(DEFAULTS):

        raise ValueError('原配置存在未知字段')

    c=copy.deepcopy(DEFAULTS)

    c.update(raw)

    # Type/shape checks cover every original configuration field.

    def check(value,reference,path):

        if isinstance(reference,list):

            if not isinstance(value,list) or len(value)!=len(reference):

                raise ValueError(path+' 数组形状不匹配')

            for i,(a,b) in enumerate(zip(value,reference)):

                check(a,b,f'{path}[{i}]')

        elif isinstance(reference,(int,float)):

            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):

                raise ValueError(path+' 必须为有限数值')

        elif not isinstance(value,str):

            raise ValueError(path+' 必须为字符串')

    for key in c:

        check(c[key],DEFAULTS[key],key)

    for key,reason in INACTIVE_FIELDS.items():

        if c[key]!=DEFAULTS[key]:

            raise ValueError(f'{key} 当前不可调整：{reason}')

    for key in ('time','step','bhTime','SchePeriod','UpdatePatternCycle','LightTimeOfSig','powerRatio','SCS'):

        if c[key]<=0:

            raise ValueError(key+' 必须大于零')

    if not .04<=c['time']<=300 or c['step']<c['bhTime'] or c['step']>c['time']:

        raise ValueError('仿真时长应为0.04–300秒，空间步长在跳波束周期与总时长之间')

    for a,b in (('bhTime','SchePeriod'),('UpdatePatternCycle','bhTime')):

        if abs(c[a]/c[b]-round(c[a]/c[b]))>1e-7:

            raise ValueError(a+' 必须是 '+b+' 的整数倍')

    for key,n in (('BH_Method',5),('HO_Decide_Method',3),('RA_Method',2),('CapacitySimu',2),('RSRP',2)):

        if c[key] not in range(1,n+1):

            raise ValueError(key+' 不在已实现范围')

    if c['BP_Method']!=1:

        raise ValueError('原 BP_Method=2 是空分支，目前不允许作为已实现算法运行')

    if c['PCI_Allo'] not in (0,1,2):

        raise ValueError('PCI方案应为0、1或2')

    if request.get('initialAccess','scheduled') not in ('scheduled','prach'):

        raise ValueError('初始接入方式必须为scheduled或prach')

    for key in ('numOfServbeam','ResourceReservation','NumOfPolarSat','PRACH_Configuration_Index'):

        values=c[key] if isinstance(c[key],list) else [c[key]]

        if any(v!=int(v) or v<0 for v in values):

            raise ValueError(key+' 必须为非负整数')

    if c['scenario'] not in (0,1,2) or c['PDCCH_Configuration'] not in (0,1,2):

        raise ValueError('未验证的信道场景或PDCCH配置')

    if c['TSratio'] not in (2,3,4) or c['numOfServbeam']!=7:

        raise ValueError('当前已集成验证2/3/4倍波位和7业务波束')

    if c['SSB_Allo'] not in (0,1) or c['PRACH_Configuration_Index'][0] not in (4,10):

        raise ValueError('未验证的SSB/PRACH配置')

    for field in ('RatioOfGT','diffTrafficUserRatio'):

        if min(c[field])<0 or abs(sum(c[field])-1)>1e-8:

            raise ValueError(field+' 必须为和等于1的非负比例')

    if not 0<=c['activePercent']<=1 or not 0<=c['ULFailureProb']<=1 or not 0<=c['ISLFailureProb']<=1:

        raise ValueError('概率必须在0到1之间')

    region=c['rangeOfInves']

    if not (-180<=region[0][0]<region[0][1]<=180 and -85<=region[1][0]<region[1][1]<=85):

        raise ValueError('区域经纬度不合法')

    if c['UserDistribution'] not in ('Uniform','Cluster'):

        raise ValueError('用户分布应为Uniform或Cluster')

    name=request.get('ephemeris','168_0.5s_2h.mat')

    if name not in ephemeris.SPECS or ephemeris.SPECS[name][1] is None:

        raise ValueError('星历不存在或采样间隔未核实')

    n,dt=ephemeris.SPECS[name]

    if c['NumOfPolarSat'] not in (0,60) or c['NumOfPolarSat']>n or (n==1800 and c['NumOfPolarSat']):

        raise ValueError('当前星历极轨配置支持0或60；1800星文件不含极轨分量')

    if any(v not in (200e6,400e6) for v in c['BandOfLink']):

        raise ValueError('原PDCCH仅支持每波束200或400 MHz带宽')

    for key in ('NRB','freqOfDownLink','freqOfUpLink','Usr_T_noise','ValueOfTrafficExpect','ValueOfUpTrafficExpect'):

        values=c[key] if isinstance(c[key],list) else [c[key]]

        if any(v<=0 for v in values):

            raise ValueError(key+' 必须大于零')

    # File time metadata wins over stale MATLAB default interval.

    c['STKstepInterval']=dt

    if c['step']>dt*(ephemeris.load(name).dims[1]-1):

        raise ValueError('空间步长超过星历可用时长')

    users=request.get('users',50)

    seed=request.get('seed',1)

    if isinstance(users,bool) or not isinstance(users,int) or not 1<=users<=500:

        raise ValueError('网络场景用户数应为1–500')

    if not isinstance(seed,int) or not 0<=seed<=999999:

        raise ValueError('无效随机种子')

    positions=request.get('userPositions')

    population={'mode':'explicit','actualUsers':users}

    mode=request.get('populationMode','explicit')

    if mode not in ('explicit','density'):

        raise ValueError('人口生成方式必须为explicit或density')

    if c['meanUserNum']<0 or c['ifFixedUsrsNum'] not in (0,1):

        raise ValueError('人口密度必须非负，固定人数开关必须为0或1')

    if mode=='density':

        if positions is not None:

            raise ValueError('密度生成与固定用户坐标不能同时使用')

        positions,population=generate_population(region,c['meanUserNum'],c['UserDistribution'],seed,bool(c['ifFixedUsrsNum']))

        users=len(positions)

    if positions is not None:

        if not isinstance(positions,list) or len(positions)!=users:

            raise ValueError('固定用户坐标数量必须等于用户数')

        for p in positions:

            if not isinstance(p,list) or len(p)!=2 or any(not isinstance(v,(float,int)) or not math.isfinite(v) for v in p):

                raise ValueError('固定用户坐标格式错误')

            if not (region[0][0]<=p[0]<=region[0][1] and region[1][0]<=p[1]<=region[1][1]):

                raise ValueError('固定用户坐标必须在考察区域内')

    if math.ceil(c['time']/c['step'])*math.ceil(c['step']/c['bhTime'])*users>150000:

        raise ValueError('当前网络计算规模过大，请减少用户或时长')

    m=ephemeris.load(name)

    if c['time']+dt>(m.dims[1]-1)*dt:

        raise ValueError('星历长度不足')

    return {'config':c,'ephemeris':name,'users':users,'seed':seed,

            'initialAccess':request.get('initialAccess','scheduled'),'offlineEnabled':bool(request.get('offlineEnabled',False)),

            'userPositions':positions,'recovery':recovery,'populationMode':mode,'population':population}



class Engine:

    def __init__(self,request):

        self.request=validate_request(request)

        self.c=self.request['config']

        self.rng=random.Random(self.request['seed'])

        self.shadow_rng=random.Random(self.request['seed']+1000003)

        self.name=self.request['ephemeris']

        m=ephemeris.load(self.name)

        self.orbit=np.frombuffer(m.raw,dtype=m.fmt).reshape(m.dims,order='F')

        self.n=m.dims[0]

        self.users=[]

        self.sats={}

        self.active_sats=set()

        self.trace=[]

        self.frames=[]

        self.t=0.0

        self.events=[]

        self.stats=dict(preambleAttempts=0,preambleSuccess=0,collisions=0,accessCompleted=0,initialConnected=0,

                        handovers=0,handoverSuccess=0,handoverFailureCoverage=0,handoverFailureResources=0,

                        offline=0,reestablished=0,recoverySelectionTimeouts=0,queries=0,savedQueries=0,negativeOverhead=0,

                        deliveredDownBits=0.,deliveredUpBits=0.,signalSyncSuccess=0,signalSyncFailure=0,

                        recoveryRequestTimeouts=0,droppedDownBits=0.,droppedUpBits=0.)

        self.link_cache={}

        self.remain_cache={}

        self.ho_delays=[]

        self.access_delays=[]

        self.group_cache={}

        topology={168:(12,9),492:(24,18),1800:(60,30),1860:(60,30)}

        planes,per_plane=topology.get(self.n,(12,9))

        if self.c['PCI_Allo']==1:

            sig,pci=pci_scheme1(planes,per_plane,self.rng,repair=True)

            ps,pt=pci_scheme1(6,10,self.rng,polar=True,repair=True)

        else:

            sig,pci=pci_scheme2(planes,per_plane)

            ps,pt=pci_scheme2(6,10,1)

        self.signal_pci=(sig+ps)[:self.n] if self.c['PCI_Allo'] else [0]*self.n

        self.traffic_pci=(pci+pt)[:self.n] if self.c['PCI_Allo'] else [[0]*7 for _ in range(self.n)]

        ssb,pssb=ssb_scheme(planes,per_plane,multiple=bool(self.c['SSB_Allo']))

        self.ssb=(ssb+pssb)[:self.n]

        self.generate_users()



    def event(self,kind,user=None,**data):

        self.trace.append({'time':round(self.t,6),'type':kind,'user':user,**data})



    def generate_users(self):

        c=self.c

        (xmin,xmax),(ymin,ymax)=c['rangeOfInves']

        centers=[(self.rng.uniform(xmin,xmax),self.rng.uniform(ymin,ymax)) for _ in range(5)]

        for i in range(self.request['users']):

            if c['UserDistribution']=='Cluster':

                center=self.rng.choice(centers)

                lon=max(xmin,min(xmax,self.rng.gauss(center[0],(xmax-xmin)/20)))

                lat=max(ymin,min(ymax,self.rng.gauss(center[1],(ymax-ymin)/20)))

            else:

                lon=self.rng.uniform(xmin,xmax)

                lat=math.degrees(math.asin(self.rng.uniform(math.sin(math.radians(ymin)),math.sin(math.radians(ymax)))))

            if self.request['userPositions'] is not None:

                lon,lat=self.request['userPositions'][i]

            category=self.rng.choices(range(5),weights=c['RatioOfGT'])[0]

            kind=self.rng.choices(('FTP','Stream','VoIP'),weights=c['diffTrafficUserRatio'])[0]

            expected=2560 if kind=='VoIP' else c['ValueOfTrafficExpect'][category]*(10000 if kind=='Stream' else 1)

            expected_up=2560 if kind=='VoIP' else c['ValueOfUpTrafficExpect'][category]*(10000 if kind=='Stream' else 1)

            arrivals=cycle_arrivals(kind,int(math.ceil(c['time']*1000)),c['bhTime']*1000,self.rng,expected)

            u={'id':i,'position':[lon,lat],'lon':lon,'lat':lat,'GT':c['ValueOfGT'][category],

               'EIRP':c['ValueOfEIRP'][category],'isVSAT':category==2,'trafficType':kind,

               'expectDown':expected,'expectUp':expected_up,'state':'waiting','sat':None,'foot':0,

               'signal':0,'attempts':0,'backoff':0,'queue':0.,'upQueue':0.,'arrival':arrivals,

               'arrivalScaleUp':expected_up/expected if expected else 0,'outage':0.,'accessStart':0.,

               'last':None,'delivered':0.,'upDelivered':0.,'rate':0.,'upRate':0.,'synced':False}

            u['tac']=encode_tac(lon,lat)

            u['tacCenter']=decode_tac(u['tac'])

            self.users.append(u)

        self.user_xyz=np.array([ecef(u['position']) for u in self.users])

        self.unit=self.user_xyz/6371.393e3



    def geometry_state(self,step):

        c=self.c

        frame=min(math.ceil(step*c['step']/c['STKstepInterval']-1e-12),self.orbit.shape[1]-2)

        self.positions=self.orbit[:,frame,:]

        self.nextpositions=self.orbit[:,frame+1,:]

        self.sat_xyz=np.array([ecef(s[:2],s[2]*1000) for s in self.positions])

        delta=self.sat_xyz[None,:,:]-self.user_xyz[:,None,:]

        self.distance=np.linalg.norm(delta,axis=2)/1000

        self.elevation=np.degrees(np.arcsin(np.clip(np.einsum('ijk,ik->ij',delta,self.unit)/(self.distance*1000),-1,1)))

        self.link_cache.clear()

        self.remain_cache.clear()

        for u in self.users:

            # The MATLAB spatial refresh reselects a home satellite for every

            # non-connected user at each new STK state.

            if u.get('recovering') and not u.get('recoveryExpired') and u['sat'] is None:

                continue  # Recovery owns its selection deadline, including spatial refreshes.

            if u['state']=='waiting' or u['sat'] is None:

                old=u['sat']

                candidates=self.candidates(u)

                u['sat']=self.choose(u,candidates,access=True) if candidates else None

                if old!=u['sat']:

                    u['synced']=False

                    self.event('SAT_SELECTED',u['id'],sat=u['sat']+1 if u['sat'] is not None else None)

        self.active_sats={u['sat'] for u in self.users if u['sat'] is not None}

        for s in sorted(self.active_sats):

            self.ensure_sat(s)

        for s in self.active_sats:

            sat=self.sats[s]

            sat['footUsers']=defaultdict(list)

        for u in self.users:

            if u['sat'] is not None:

                self.map(u,u['sat'])

        for s in sorted(self.active_sats):

            sat=self.sats[s]

            connected={f for f,ids in sat['footUsers'].items() if any(self.users[i]['state'] in ('connected','msg2','msg3','msg4','handover') for i in ids)}

            sat['pattern'],sat['reserved']=reserve(sat['pattern'],connected,int(c['ResourceReservation']),self.rng)

            sat['clusters']=clusters(sat['centers'],7,self.request['seed']+step+s) if c['BH_Method'] in (3,4) and sat['centers'] else {}

        self.event('SPATIAL_UPDATE',frame=frame+1,selectedSatellites=len(self.sats))



    def ensure_sat(self,s):

        pos=self.positions[s]

        traffic,signals=generate_footprints(pos[:2],self.nextpositions[s][:2],pos[2]*1000,self.c['TSratio'],self.c['angle1'],self.c['bf_num'])

        previous=self.sats.get(s)

        beams=1 if s>=self.n-self.c['NumOfPolarSat'] else 7

        slots=round(self.c['bhTime']/self.c['SchePeriod'])

        if previous and previous.get('frameTime')==self.t:

            return

        self.sats[s]={'traffic':traffic,'signals':signals,'centers':{i*self.c['TSratio']+j+1:v for i,row in enumerate(traffic) for j,v in enumerate(row)},

                      'footUsers':defaultdict(list),'pattern':previous['pattern'] if previous else np.zeros((beams,slots),dtype=int),

                      'reserved':previous['reserved'] if previous else set(),'frameTime':self.t,'clusters':{}}



    def map(self,u,s):

        sat=self.sats[s]

        sb,tb,foot=map_user(u['position'],sat['traffic'],sat['signals'])

        u['signal'],u['foot']=sb,foot

        sat['footUsers'][foot].append(u['id'])

        center=sat['centers'][foot]

        u['edge']=math.hypot(u['lon']-(center[0]-.5*self.c['waveSlotWidth']),u['lat']-(center[1]-.5*self.c['waveSlotWidth']))>.7*self.c['waveSlotWidth']



    def candidates(self,u):

        i=u['id']

        potential=np.flatnonzero(self.elevation[i]>=self.c['minElevation'])

        out=[]

        for s in potential:

            dl,ul=joint_budget(float(self.distance[i,s]),float(self.elevation[i,s]),self.c['freqOfDownLink']/1e9,self.c['freqOfUpLink']/1e9,u['GT'],u['EIRP'])

            if min(dl,ul)>self.c['SNRdB']:

                out.append(int(s))

        return out



    def remaining(self,u,s):

        key=(u['id'],s,round(self.t/self.c['STKstepInterval']))

        if key not in self.remain_cache:

            start=int(self.t/self.c['STKstepInterval'])

            # Use actual future STK samples instead of source's 8km/s extrapolation.

            orbit=self.orbit[s,start:,:]

            lon,lat=np.radians(orbit[:,0]),np.radians(orbit[:,1])

            radius=(6371.393+orbit[:,2])*1000

            xyz=np.column_stack((np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)))*radius[:,None]

            delta=xyz-self.user_xyz[u['id']]

            elev=np.degrees(np.arcsin(np.clip(demo@example.invalid[u['id']]/np.linalg.norm(delta,axis=1),-1,1)))

            failed=np.flatnonzero(elev<self.c['minElevation'])

            self.remain_cache[key]=float(failed[0] if len(failed) else len(orbit)-1)*self.c['STKstepInterval']

        return self.remain_cache[key]



    def choose(self,u,candidates,access=False):

        method=self.c['RA_Method'] if access else self.c['HO_Decide_Method']

        if (access and method==1) or (not access and method==2):

            return min(candidates,key=lambda s:self.distance[u['id'],s])

        if not access and u['GT']==self.c['ValueOfGT'][-1] and len(candidates)>1:

            source=self.sat_xyz[u['sat']]-self.user_xyz[u['id']]

            matrix=np.array([[math.degrees(angle_between(source,self.sat_xyz[s]-self.user_xyz[u['id']]))**2,self.remaining(u,s),self.elevation[u['id'],s]] for s in candidates]).T

            span=np.ptp(matrix,axis=1)

            normalized=np.divide(matrix-matrix.min(axis=1)[:,None],span[:,None],out=np.zeros_like(matrix),where=span[:,None]>0)

            normalized[0]=1-normalized[0]

            totals=normalized.sum(axis=1)

            probs=np.divide(normalized,totals[:,None],out=np.zeros_like(normalized),where=totals[:,None]>0)

            entropy=-np.sum(probs*np.log(probs+np.finfo(float).eps),axis=1)/math.log(len(candidates))

            weights=1-entropy

            return candidates[int(np.argmax(weights@normalized))]

        return max(candidates,key=lambda s:self.remaining(u,s))



    def process_protocol(self,cycle):

        c=self.c

        for u in self.users:

            if u.get('recovering') and self.t+1e-9>=u.get('recoveryRequestDeadline',math.inf):

                # Python repair: timeout takes precedence over a late response.

                deadline=u.pop('recoveryRequestDeadline')

                u.update(state='penalty',due=self.t+.3,attempts=0,backoff=0,synced=False,recoveryExpired=True)

                self.stats['recoveryRequestTimeouts']+=1

                self.event('REACCESS_REQUEST_TIMEOUT',u['id'],deadline=deadline,delay=.3)

                continue

            if u['state'] in ('msg2','msg3','msg4','handover','penalty') and self.t+1e-9>=u.get('due',math.inf):

                if u['state']=='msg2':

                    u['state']='msg3';u['due']+=.02

                    self.event('MSG2_RECEIVED',u['id'])

                elif u['state']=='msg3':

                    u['state']='msg4';u['due']+=.02

                    self.event('MSG3_SENT',u['id'])

                elif u['state']=='msg4':

                    u['state']='connected';self.stats['accessCompleted']+=1

                    self.access_delays.append(self.t-u['accessStart'])

                    self.event('ACCESS_COMPLETE',u['id'],delay=self.t-u['accessStart'])

                    if u.pop('recovering',False):

                        self.stats['reestablished']+=1

                        self.event('REACCESS_COMPLETE',u['id'],delay=self.t-u.pop('offlineStart'),sat=u['sat']+1)

                        u.pop('recoveryExpired',None)

                        u.pop('selectionDeadline',None)

                        u.pop('recoveryRequestDeadline',None)

                elif u['state']=='handover':

                    old=u['sat'];u['sat']=u.pop('target');u['state']='connected'

                    self.ensure_sat(u['sat']);self.map(u,u['sat'])

                    self.stats['handoverSuccess']+=1

                    u['hoReported']=False

                    self.ho_delays.append(self.t-u['hoStart'])

                    self.event('HANDOVER_COMPLETE',u['id'],source=old+1,target=u['sat']+1,delay=self.t-u['hoStart'])

                else:

                    u['state']='waiting';u['attempts']=0;u['backoff']=0;u['accessStart']=self.t

        for s in sorted(self.active_sats):

            sat=self.sats[s]

            scheduled=set(int(v) for v in sat['pattern'].flat if v>0)

            for foot,ids in sat['footUsers'].items():

                if foot not in scheduled:

                    continue

                pending=[self.users[i] for i in ids if self.users[i]['state']=='waiting' and self.users[i]['sat']==s and self.users[i]['synced']]

                if not pending:

                    continue

                rr=preamble_round(pending,self.rng,int(c['PRACH_Configuration_Index'][1]),int(c['PRACH_Configuration_Index'][2]))

                self.stats['preambleAttempts']+=rr['attempts'];self.stats['preambleSuccess']+=len(rr['success']);self.stats['collisions']+=len(rr['collisions'])

                for i in rr['success']:

                    u=self.users[i];u['state']='msg2';u['due']=self.t+.04

                    if u.get('recovering') and not u.get('recoveryExpired'):

                        u['recoveryRequestDeadline']=self.t+self.request['recovery']['requestTimeoutMs']/1000

                    self.event('PREAMBLE_SUCCESS',i,sat=s+1,foot=foot)

                for i in rr['collisions']:

                    self.event('PREAMBLE_COLLISION',i,attempt=self.users[i]['attempts'])

                for i in rr['failed']:

                    u=self.users[i];u['state']='penalty';u['due']=self.t+.3

                    self.event('ACCESS_RETRY_LIMIT',i)



    def recover_offline(self):

        """Cold re-access fallback; not MATLAB's context-preserving RLF protocol."""

        for u in self.users:

            if not u.get('recovering') or u.get('recoveryExpired') or u['sat'] is not None:

                continue

            # simUsers.m initializes T311 to 500 ms. Expiration is observed

            # at the first Python cycle at/after that deadline; no T301 value

            # is invented for the incomplete source execution branch.

            if self.t+1e-9>=u['selectionDeadline']:

                u['recoveryExpired']=True

                self.stats['recoverySelectionTimeouts']+=1

                self.event('REACCESS_SELECTION_TIMEOUT',u['id'],deadline=u['selectionDeadline'],waitMs=self.request['recovery']['selectionTimeoutMs'])

                continue

            candidates=self.candidates(u)

            if not candidates:

                continue

            u['sat']=self.choose(u,candidates,access=True)

            self.active_sats.add(u['sat'])

            # Do not rebuild an existing satellite: that would erase other users.

            if u['sat'] not in self.sats:

                self.ensure_sat(u['sat'])

            self.map(u,u['sat'])

            self.event('REACCESS_SELECTED',u['id'],sat=u['sat']+1)



    def mark_offline(self,u):

        old=u['sat']

        if self.request['recovery']['queuePolicy']=='discard':

            self.stats['droppedDownBits']+=u['queue'];self.stats['droppedUpBits']+=u['upQueue']

            self.event('OFFLINE_QUEUE_DISCARDED',u['id'],downBits=u['queue'],upBits=u['upQueue'])

            u['queue']=u['upQueue']=0.

        if old in self.sats:

            for ids in self.sats[old]['footUsers'].values():

                ids[:]=[i for i in ids if i!=u['id']]

        u.update(state='waiting',sat=None,attempts=0,backoff=0,outage=0,

                 synced=False,hoReported=False,recovering=True,

                 recoveryExpired=False,selectionDeadline=self.t+self.request['recovery']['selectionTimeoutMs']/1000,

                 offlineStart=self.t,accessStart=self.t,last=None)

        u.pop('target',None)

        u.pop('due',None)

        u.pop('recoveryRequestDeadline',None)

        self.stats['offline']+=1

        self.event('RADIO_LINK_FAILURE',u['id'],source=old+1 if old is not None else None)



    def signal_scan(self):

        c=self.c

        local=self.t%c['step']

        first=int((local+1e-10)/c['LightTimeOfSig'])

        count=max(1,round(c['bhTime']/c['LightTimeOfSig']))

        for u in self.users:

            if u['state']!='waiting' or u['sat'] is None or u['synced']:

                continue

            s=u['sat'];sat=self.sats[s]

            segment=math.ceil(len(sat['signals'])/c['numOfSigbeam'])

            relative=(u['signal']-1)%segment

            if not first<=relative<first+count:

                continue

            interference=0.

            for os in sorted(self.active_sats):

                other=self.sats[os]

                if os==s or self.elevation[u['id'],os]<=c['minElevation'] or self.ssb[os]!=self.ssb[s]:

                    continue

                a,b=self.signal_pci[s],self.signal_pci[os]

                if a%3!=b%3 and a%4!=b%4:

                    continue

                index=min(first,len(other['signals'])-1)

                aim=other['signals'][index]

                transmitter=self.sat_xyz[os]

                source=self.sat_xyz[s]-self.user_xyz[u['id']]

                receive_angle=angle_between(source,transmitter-self.user_xyz[u['id']])

                transmit_angle=angle_between(ecef(aim)-transmitter,self.user_xyz[u['id']]-transmitter)

                f=c['freqOfDownLink']

                gain=satellite_v2(transmit_angle,f)*dish_gain(receive_angle,f,u['GT'],adjusted=True)

                loss=ground_loss(float(self.distance[u['id'],os]),f/1e9,float(self.elevation[u['id'],os]),u['lat'],int(c['scenario']),False,self.shadow_rng,variant=2)

                interference+=gain*10**(-loss/10)

            noise=1.380649e-23*200e6*10**((43.2-u['GT'])/10)

            ratio_db=10*math.log10(max(interference/noise,1e-300))

            u['signalIN']=ratio_db

            u['synced']=ratio_db<-12.2

            self.stats['signalSyncSuccess' if u['synced'] else 'signalSyncFailure']+=1

            self.event('SSB_SYNC' if u['synced'] else 'SSB_COLLISION',u['id'],interferenceToNoiseDb=ratio_db)



    def handovers(self):

        c=self.c

        for u in self.users:

            if u['state']!='connected' or u['sat'] is None:

                continue

            if u.get('hoReported') or self.remaining(u,u['sat'])>1:

                continue

            u['hoReported']=True

            self.stats['handovers']+=1

            candidates=[s for s in self.candidates(u) if s!=u['sat']]

            if not candidates:

                self.stats['handoverFailureCoverage']+=1

                self.event('HANDOVER_NO_COVERAGE',u['id'])

                continue

            self.stats['queries']+=len(candidates)

            if c['IfGroupHandover']:

                key=(u['sat'],tuple(candidates),u['tac'])

                if key in self.group_cache:

                    self.stats['savedQueries']+=len(candidates)

                    target=self.group_cache[key]

                else:

                    target=self.choose(u,candidates);self.group_cache[key]=target

            else:

                target=self.choose(u,candidates)

            if self.rng.random()<c['ISLFailureProb']:

                self.event('HANDOVER_ISL_FAILURE',u['id']);continue

            if target not in self.sats:

                self.ensure_sat(target)

            self.active_sats.add(target)

            sat=self.sats[target]

            sb,tb,foot=map_user(u['position'],sat['traffic'],sat['signals'])

            flat=sat['pattern'].flatten(order='F')

            if foot not in flat:

                free=[i for i,v in enumerate(flat) if v==0]

                if not free:

                    self.stats['handoverFailureResources']+=1

                    self.event('HANDOVER_NO_RESOURCE',u['id']);continue

                flat[free[0]]=foot;sat['pattern']=flat.reshape(sat['pattern'].shape,order='F')

            u['state']='handover';u['target']=target;u['hoStart']=self.t

            delay=c['antennaDelay']+(0 if c['IfHandoverOpt'] else c['bhTime'])

            if u['GT']==c['ValueOfGT'][-1]:

                delay+=c['handovertimer_Configuration'][1]*angle_between(self.sat_xyz[u['sat']]-self.user_xyz[u['id']],self.sat_xyz[target]-self.user_xyz[u['id']])/math.pi

            if c['HO_Decide_Method']==3:

                delay+=.01

            u['due']=self.t+delay

            self.event('HANDOVER_START',u['id'],source=u['sat']+1,target=target+1,delay=delay)



    def radio_slot(self,slot):

        c=self.c

        transmissions=[]

        for s in sorted(self.active_sats):

            sat=self.sats[s]

            for beam,foot in enumerate(sat['pattern'][:,slot]):

                ids=[i for i in sat['footUsers'].get(int(foot),[]) if self.users[i]['state']=='connected' and self.users[i]['sat']==s]

                if not ids:

                    continue

                # Source DCI aggregation rule: <=-2.5dB uses AL16, otherwise AL8.

                center=sat['centers'][int(foot)]

                source=self.sat_xyz[s]-ecef(center)

                center_distance=float(np.linalg.norm(source))/1000

                center_el=math.degrees(math.asin(float(np.clip(np.dot(source,ecef(center)/6371.393e3)/np.linalg.norm(source),-1,1))))

                if center_el<=0:

                    continue

                frequency=c['freqOfDownLink']

                # The original atmospheric helper supports only exact 20/30GHz.

                if frequency/1e9>=20 and frequency/1e9 not in (20,30):

                    center_loss=basic_loss(center_distance,frequency/1e9,center_el,int(c['scenario']),self.shadow_rng)

                else:

                    center_loss=ground_loss(center_distance,frequency/1e9,center_el,center[1],int(c['scenario']),False,self.shadow_rng)

                carrier=satellite_v2(0,frequency)*dish_gain(0,frequency,6,adjusted=True)*10**(-center_loss/10)

                center_snr=10*math.log10(max(carrier/(1.380649e-23*c['BandOfLink'][beam]*c['Usr_T_noise']),1e-300))

                aggregation=16 if center_snr<=-2.5 else 8

                symbols=int(c['PDCCH_Configuration']) or (1 if dci_capacity(c['BandOfLink'][beam],1,c['RatioOfGT'],aggregation,c['SchePeriod'])>=len(ids) else 2)

                limit=int(dci_capacity(c['BandOfLink'][beam],symbols,c['RatioOfGT'],aggregation,c['SchePeriod']))

                ids=ids[:limit]

                allocations=allocate([self.users[j] for j in ids],c['BandOfLink'][beam],c['band2DownLink'][beam],c['band2UpLink'][beam],c['powerRatio'],c['RSRP']==1)

                for i in ids:

                    u=self.users[i]

                    al=allocations[i]

                    if al['nrb']==0 or al['power']<=0:

                        continue

                    transmissions.append({'user':i,'sat':s,'beam':beam,'foot':int(foot),'allocation':al,'count':len(ids),'dciSymbols':symbols,'dciCapacity':limit})

        physical=[]

        for tx in transmissions:

            i,s,al=tx['user'],tx['sat'],tx['allocation']

            u=self.users[i]

            pos=self.positions[s]

            inv=pointing(pos[:2],self.nextpositions[s][:2],u['position'],pos[2]*1000)

            frequency=sum(al['band'])/2

            frequency_up=sum(al['upBand'])/2

            elevation=float(self.elevation[i,s])

            if elevation<=0:

                physical.append(None);continue

            gt_sat_eirp,gt_sat=satellite_parameters(elevation)

            gain_dl=dish_gain(0,frequency,u['GT']) if u['isVSAT'] else array_gain(inv,inv,frequency,False)

            gain_ul=dish_gain(0,frequency_up,u['GT'],True) if u['isVSAT'] else array_gain(inv,inv,frequency_up,False)

            gain_sat_ul=array_gain(inv,inv,frequency_up,True)

            loss_dl=basic_loss(float(self.distance[i,s]),frequency/1e9,elevation,int(c['scenario']),self.shadow_rng)

            loss_ul=basic_loss(float(self.distance[i,s]),frequency_up/1e9,elevation,int(c['scenario']),self.shadow_rng)

            signal_dl=10**(gt_sat_eirp/10)*al['power']*gain_dl*10**(-loss_dl/10)

            signal_ul=10**((u['EIRP']-(39.7 if u['isVSAT'] else 37))/10)*gain_ul*gain_sat_ul*10**(-loss_ul/10)

            noise_dl=al['bandwidth']*1.38e-23*10**((43.2-u['GT'])/10)

            noise_ul=al['upBandwidth']*1.38e-23*10**((30-gt_sat)/10)

            physical.append({'signalDown':signal_dl,'signalUp':signal_ul,'noiseDown':noise_dl,'noiseUp':noise_ul,'inv':inv})

        down_bits=up_bits=0.

        for tx,phys in zip(transmissions,physical):

            if phys is None:

                continue

            u=self.users[tx['user']];s=tx['sat'];i=tx['user'];al=tx['allocation']

            interf_dl=interf_ul=0.

            for other,op in zip(transmissions,physical):

                if op is None or other['user']==i:

                    continue

                oa=other['allocation'];os=other['sat'];oi=other['user']

                overlap=max(0,min(al['band'][1],oa['band'][1])-max(al['band'][0],oa['band'][0]))

                overlap_up=max(0,min(al['upBand'][1],oa['upBand'][1])-max(al['upBand'][0],oa['upBand'][0]))

                if overlap>0 and self.elevation[i,os]>0:

                    source=self.sat_xyz[s]-self.user_xyz[i]

                    interfering=self.sat_xyz[os]-self.user_xyz[i]

                    angle=angle_between(source,interfering)

                    f=(max(al['band'][0],oa['band'][0])+min(al['band'][1],oa['band'][1]))/2

                    receive=dish_gain(angle,f,u['GT']) if u['isVSAT'] else array_gain(pointing(self.positions[s][:2],self.nextpositions[s][:2],u['position'],self.positions[s][2]*1000),pointing(self.positions[os][:2],self.nextpositions[os][:2],u['position'],self.positions[os][2]*1000),f,False)

                    center=self.sats[os]['centers'][other['foot']]

                    inv=pointing(self.positions[os][:2],self.nextpositions[os][:2],u['position'],self.positions[os][2]*1000)

                    aim=pointing(self.positions[os][:2],self.nextpositions[os][:2],center,self.positions[os][2]*1000)

                    gain=array_gain(inv,aim,f,True)

                    peak=array_gain(aim,aim,f,True)

                    eirp,_=satellite_parameters(float(self.elevation[i,os]))

                    loss=basic_loss(float(self.distance[i,os]),f/1e9,float(self.elevation[i,os]),int(c['scenario']),self.shadow_rng)

                    interf_dl+=10**(eirp/10)*oa['power']*overlap/oa['bandwidth']*gain/max(peak,1e-100)*receive*10**(-loss/10)

                if overlap_up>0 and self.elevation[oi,s]>0:

                    f=(max(al['upBand'][0],oa['upBand'][0])+min(al['upBand'][1],oa['upBand'][1]))/2

                    other_u=self.users[oi]

                    receive=array_gain(pointing(self.positions[s][:2],self.nextpositions[s][:2],other_u['position'],self.positions[s][2]*1000),phys['inv'],f,True)

                    theta=angle_between(self.sat_xyz[os]-self.user_xyz[oi],self.sat_xyz[s]-self.user_xyz[oi])

                    transmit=dish_gain(theta,f,other_u['GT'],True) if other_u['isVSAT'] else array_gain(op['inv'],pointing(self.positions[s][:2],self.nextpositions[s][:2],other_u['position'],self.positions[s][2]*1000),f,False)

                    loss=basic_loss(float(self.distance[oi,s]),f/1e9,float(self.elevation[oi,s]),int(c['scenario']),self.shadow_rng)

                    power=10**((other_u['EIRP']-(39.7 if other_u['isVSAT'] else 37))/10)

                    interf_ul+=power*transmit*receive*overlap_up/oa['upBandwidth']*10**(-loss/10)

            snr=phys['signalDown']/phys['noiseDown'];snr_up=phys['signalUp']/phys['noiseUp']

            sinr=phys['signalDown']/(phys['noiseDown']+interf_dl);sinr_up=phys['signalUp']/(phys['noiseUp']+interf_ul)

            db=lambda x:10*math.log10(max(x,1e-300))

            nrb=c['NRB'][tx['beam']]/tx['count']

            fd=useful_fraction(nrb,True,c['UpdatePatternCycle']);fu=useful_fraction(nrb,False,c['UpdatePatternCycle'])

            self.stats['negativeOverhead']+=int(fd<0 or fu<0)

            selected=snr if c['CapacitySimu']==1 else sinr

            selected_up=snr_up if c['CapacitySimu']==1 else sinr_up

            bits=c['SchePeriod']*nrb*12*c['SCS']*spectral_efficiency(db(selected))*max(0,fd)

            up=c['SchePeriod']*nrb*12*c['SCS']*spectral_efficiency(db(selected_up),False)*max(0,fu)

            down_bits+=bits;up_bits+=up

            actual=min(u['queue'],bits) if db(sinr)>c['SNRdB'] else 0

            actual_up=min(u['upQueue'],up) if db(sinr_up)>c['SNRdB'] else 0

            u['queue']-=actual;u['upQueue']-=actual_up;u['delivered']+=actual;u['upDelivered']+=actual_up

            u['cycleDelivered']+=actual;u['cycleUpDelivered']+=actual_up

            self.stats['deliveredDownBits']+=actual;self.stats['deliveredUpBits']+=actual_up

            u['capacityBits']+=bits;u['upCapacityBits']+=up

            u['last']={'sat':s+1,'snr':db(snr),'upSnr':db(snr_up),'sinr':db(sinr),'upSinr':db(sinr_up),

                       'distance':float(self.distance[i,s]),'elevation':float(self.elevation[i,s]),'foot':tx['foot'],'beam':tx['beam']+1,

                       'nrb':al['nrb'],'power':al['power'],'band':al['band'],'upBand':al['upBand'],

                       'dciSymbols':tx['dciSymbols'],'dciCapacity':tx['dciCapacity'],

                       'pci':self.traffic_pci[s][min(tx['beam'],len(self.traffic_pci[s])-1)],'ssb':self.ssb[s],

                       'interferenceDownW':interf_dl,'interferenceUpW':interf_ul,'rate':0.,'upRate':0.}

        return down_bits,up_bits



    def run(self):

        c=self.c

        # MATLAB main uses ceil(time/step) spatial states, each with

        # ceil(step/bhTime) beam-hopping cycles. The final state can therefore

        # extend slightly beyond Config.time when the ratios are not integral.

        cycles_per_state=math.ceil(c['step']/c['bhTime'])

        num_states=math.ceil(c['time']/c['step'])

        cycles=cycles_per_state*num_states

        current_step=-1

        for cycle in range(cycles):

            self.t=cycle*c['bhTime']

            step=cycle//cycles_per_state

            if step!=current_step:

                self.geometry_state(step);current_step=step

            for u in self.users:

                u['cycleDelivered']=u['cycleUpDelivered']=u['capacityBits']=u['upCapacityBits']=0.

                u['last']=None

                arrival=u['arrival'][cycle] if cycle<len(u['arrival']) else 0

                u['queue']+=arrival;u['upQueue']+=arrival*u['arrivalScaleUp']

            if cycle>0:

                self.recover_offline()

                self.signal_scan()

                self.process_protocol(cycle)

            if cycle%round(c['UpdatePatternCycle']/c['bhTime'])==0:

                for s in sorted(self.active_sats):

                    sat=self.sats[s]

                    # Original initPattern is random regardless of BH_Method;

                    # the selected algorithm applies to subsequent refreshes.

                    sat['pattern']=pattern(sat['pattern'],sat['footUsers'],self.users,1 if cycle==0 else c['BH_Method'],self.rng,sat['centers'],self.positions[s][:2],self.positions[s][2],() if cycle==0 else sat['reserved'],sat['clusters'],c['Isolation_Angle'],initial=cycle==0)

                if cycle==0 and self.request['initialAccess']=='scheduled':

                    for u in self.users:

                        if u['sat'] is not None and u['foot'] in self.sats[u['sat']]['pattern']:

                            u['state']='connected';self.stats['initialConnected']+=1;self.event('INITIAL_CONNECTED',u['id'])

            if cycle==0:

                self.signal_scan()

                self.process_protocol(cycle)

            self.handovers()

            cap_down=cap_up=0.

            for slot in range(round(c['bhTime']/c['SchePeriod'])):

                dl,ul=self.radio_slot(slot);cap_down+=dl;cap_up+=ul

            links=[]

            loads=[0]*self.n

            for u in self.users:

                if u['state']=='connected' and u['sat'] is not None:

                    loads[u['sat']]+=1

                link=copy.deepcopy(u['last']) if u['state']=='connected' and u['last'] else None

                if link:

                    link['rate']=u['capacityBits']/c['bhTime']/1e6

                    link['upRate']=u['upCapacityBits']/c['bhTime']/1e6

                    link['actualRate']=u['cycleDelivered']/c['bhTime']/1e6

                    link['actualUpRate']=u['cycleUpDelivered']/c['bhTime']/1e6

                links.append(link)

                if self.request['offlineEnabled'] and u['state']=='connected':

                    u['outage']=0 if link and link['sinr']>c['SNRdB'] else u['outage']+c['bhTime']

                    if u['outage']>=c['offlinetimer_Configuration'][0]:

                        self.mark_offline(u)

                        links[-1]=None

                        if link:

                            loads[link['sat']-1]-=1

            self.frames.append({'time':round(self.t+c['bhTime'],6),'coverage':float(np.mean(np.any(self.elevation>=c['minElevation'],axis=1))*100),

                                'connected':sum(u['state']=='connected' for u in self.users),

                                'throughput':cap_down/c['bhTime']/1e6,'upThroughput':cap_up/c['bhTime']/1e6,

                                'actualThroughput':sum(u['cycleDelivered'] for u in self.users)/c['bhTime']/1e6,

                                'actualUpThroughput':sum(u['cycleUpDelivered'] for u in self.users)/c['bhTime']/1e6,

                                'snr':sum(l['snr'] for l in links if l)/sum(l is not None for l in links) if any(links) else None,

                                'links':links,'states':[u['state'] for u in self.users],

                                'satellites':[{'id':s+1,'lon':float(p[0]),'lat':float(p[1]),'height':float(p[2]),'load':loads[s]} for s,p in enumerate(self.positions)],

                                'patterns':{str(s+1):self.sats[s]['pattern'].tolist() for s in sorted(self.active_sats)}})

        normalized={'satellites':self.n,'users':len(self.users),'duration':c['time'],'step':c['bhTime'],

                    'lonMin':c['rangeOfInves'][0][0],'lonMax':c['rangeOfInves'][0][1],

                    'latMin':c['rangeOfInves'][1][0],'latMax':c['rangeOfInves'][1][1],

                    'seed':self.request['seed'],'mode':'network','ephemeris':self.name}

        return {'id':uuid.uuid4().hex[:12],'created':datetime.now(timezone.utc).isoformat(),'model':'stk-network-reimplementation-v2',

                'config':normalized,'originalConfig':c,'request':self.request,'stats':self.stats,'trace':self.trace,

                'accessDelays':self.access_delays,'handoverDelays':self.ho_delays,'behaviorChanges':REPAIRS,

                'fullMatlabEquivalenceVerified':False,'configSupport':config_support(),'frames':self.frames,

                'users':[{k:u[k] for k in ('id','lon','lat','tac','tacCenter','GT','EIRP','isVSAT','trafficType','delivered','upDelivered','queue','upQueue')} for u in self.users]}



def simulate_network(request):

    return Engine(request).run()

