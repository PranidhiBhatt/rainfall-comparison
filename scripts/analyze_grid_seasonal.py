"""M11: grid-level seasonal rainfall analysis (2015–2023).
Run from project root: python scripts/analyze_grid_seasonal.py
No prior milestone files are written. Existing M11 output is not overwritten.
"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import numpy as np
import pandas as pd
from scipy.stats import rankdata

SEASONS = {'JJAS': ([6,7,8,9],1098), 'OND': ([10,11,12],828), 'annual': (list(range(1,13)),3287)}
THRESHOLDS = (2.5,10,25,65)
EVENTS = (10,25)
WET = 2.5
MIN_WET = {95:20,99:100}
BASE_COMMIT = '09f2d8a7e7598c60ca9e5f220a5f52053ee1af7b'
M9_COMMIT = '1f8ac1661dd15cd4fd17e40afb5e49130aa2de15'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def tag(t):
    return str(t).replace('.', 'p')


def safe_div(a,b):
    return float(a/b) if b != 0 else np.nan


def correlation(a,b):
    a = np.asarray(a,dtype=np.float64); b = np.asarray(b,dtype=np.float64)
    if len(a)<2 or np.ptp(a)==0 or np.ptp(b)==0:
        return np.nan
    da = a-a.mean(); db = b-b.mean()
    return float(np.clip(np.dot(da,db)/np.sqrt(np.dot(da,da)*np.dot(db,db)), -1,1))


def eligible(n,total):
    return 10*n >= 9*total


def cell_stats(x,y):
    """x=IPED, y=IMD; input is one cell's identical paired calendar sample."""
    require(len(x)==len(y) and len(x)>0, 'Empty or mismatched paired sample')
    require(np.isfinite(x).all() and np.isfinite(y).all(), 'Nonfinite paired values')
    n=len(x)
    out={'iped_mean':float(x.mean()),'imd_mean':float(y.mean()),
         'mean_ratio':safe_div(y.mean(),x.mean()),'pearson':correlation(x,y),
         'spearman':correlation(rankdata(x,method='average'),rankdata(y,method='average'))}
    for t in THRESHOLDS:
        k=tag(t); a=x>=t; b=y>=t; i=int(a.sum()); j=int(b.sum())
        out.update({f'iped_count_{k}':i,f'imd_count_{k}':j,
                    f'iped_freq_{k}':100*i/n,f'imd_freq_{k}':100*j/n,
                    f'freq_diff_{k}':100*(j-i)/n})
        if t in EVENTS:
            tp=int((a&b).sum()); fp=int((~a&b).sum()); fn=int((a&~b).sum()); tn=int((~a&~b).sum())
            require(tp+fp+fn+tn==n and tp+fn==i and tp+fp==j,'Contingency identity failed')
            out.update({f'tp_{k}':tp,f'fp_{k}':fp,f'fn_{k}':fn,f'tn_{k}':tn,
                        f'hit_rate_{k}':safe_div(tp,tp+fn),f'far_{k}':safe_div(fp,tp+fp),
                        f'f1_{k}':safe_div(2*tp,2*tp+fp+fn)})
    for name,z in [('iped',x),('imd',y)]:
        wet=z[z>=WET]
        for q,m in MIN_WET.items():
            out[f'{name}_p{q}']=float(np.percentile(wet,q,method='linear')) if len(wet)>=m else np.nan
    return out


FIELDS=list(cell_stats(np.array([0.,5.]),np.array([0.,5.])).keys())
require(len(FIELDS)==43,'Expected 43 scientific fields')


def self_test():
    x=np.array([0.,10.,10.,25.,65.,2.5]); y=np.array([10.,0.,10.,25.,65.,2.49])
    s=cell_stats(x,y)
    assert (s['tp_10'],s['fp_10'],s['fn_10'],s['tn_10'])==(3,1,1,1)
    assert s['iped_count_2p5']==5 and s['imd_count_2p5']==4
    assert s['iped_count_65']==1 and s['imd_count_65']==1
    assert np.isclose(s['freq_diff_2p5'],-100/6)
    assert s['hit_rate_10']==.75 and s['far_10']==.25 and s['f1_10']==.75
    assert np.isclose(s['mean_ratio'],y.mean()/x.mean())
    z=cell_stats(np.zeros(10),np.zeros(10))
    assert all(np.isnan(z[k]) for k in ['mean_ratio','pearson','spearman','hit_rate_10','far_10','f1_10'])
    z=cell_stats(np.zeros(5),np.full(5,10.))
    assert np.isnan(z['hit_rate_10']) and z['far_10']==1 and z['f1_10']==0
    assert correlation([1,2,3],[3,2,1])==-1
    assert np.isclose(cell_stats(np.array([0.,0.,1.,2.]),np.array([0.,1.,2.,2.]))['spearman'], correlation([1.5,1.5,3,4],[1,2,3.5,3.5]))
    a=np.arange(2.5,102.5); s=cell_stats(a,a)
    assert np.isclose(s['iped_p95'],np.percentile(a,95)) and np.isclose(s['iped_p99'],np.percentile(a,99))
    assert np.isnan(cell_stats(a[:19],a[:19])['iped_p95'])
    assert np.isfinite(cell_stats(a[:20],a[:20])['iped_p95'])
    assert np.isnan(cell_stats(a[:99],a[:99])['iped_p99'])
    for _,(_,n) in SEASONS.items():
        m=(9*n+9)//10; assert eligible(m,n) and not eligible(m-1,n)
    dates=pd.date_range('2015-01-01','2023-12-31'); assert len(dates)==3287
    assert all(dates.month.isin(months).sum()==n for months,n in SEASONS.values())
    # Paired missing values are removed before metrics; true zeros retained.
    a=np.array([0.,np.nan,10.]); b=np.array([10.,100.,np.nan]); m=np.isfinite(a)&np.isfinite(b)
    assert cell_stats(a[m],b[m])['fp_10']==1
    # Two cells: exactly 90% coverage versus 80%; excluded cell diagnostics remain.
    a=np.ones((10,1,2)); b=a.copy(); a[0,0,0]=np.nan; a[:2,0,1]=np.nan
    d=analyze(a,b,np.isfinite(a)&np.isfinite(b),np.ones(10,dtype=bool),np.ones((1,2),dtype=bool))
    assert d['eligible'].tolist()==[[1,0]] and d['paired_days'].tolist()==[[9,8]]
    assert d['iped_mean'][0,0]==1 and np.isnan(d['iped_mean'][0,1])
    print('Synthetic statistical and calendar tests: PASS',flush=True)


def git(root,*args):
    return subprocess.check_output(['git',*args],cwd=root,text=True).strip()


def check_git(root):
    require(git(root,'branch','--show-current')=='main','Expected main branch')
    require(git(root,'rev-parse','HEAD')==BASE_COMMIT,'HEAD differs from verified M10 checkpoint')
    require(git(root,'rev-parse','m10-complete^{commit}')==BASE_COMMIT,'M10 checkpoint differs')
    require(git(root,'rev-parse','m9-complete^{commit}')==M9_COMMIT,'M9 checkpoint differs')
    require(not git(root,'diff','--name-status','m10-complete','--'),'Tracked M10 baseline differs')
    require(not git(root,'diff','--cached','--name-status','m10-complete','--'),'Staged M10 baseline differs')


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def protected(root):
    dirs=['data/m9/common_grid','docs/m9','docs/m10','results/m10']
    for d in dirs: require((root/d).is_dir(),f'Missing protected directory: {d}')
    return {p.relative_to(root).as_posix():digest(p) for d in dirs for p in sorted((root/d).rglob('*')) if p.is_file()}


def edges(v):
    v=np.asarray(v,dtype=float); require(len(v)>1 and np.allclose(np.abs(np.diff(v)),.25),'Expected 0.25 degree regular grid')
    require(np.all(np.diff(v)>0) or np.all(np.diff(v)<0),'Coordinates not monotonic')
    return np.r_[v[0]-(v[1]-v[0])/2,(v[1:]+v[:-1])/2,v[-1]+(v[-1]-v[-2])/2]


def areas(lat,lon):
    return np.abs(np.diff(np.sin(np.deg2rad(edges(lat)))))[:,None]*np.abs(np.diff(np.deg2rad(edges(lon))))[None,:]


def load_inputs(root):
    import xarray as xr
    data=root/'data/m9/common_grid'; xs=[]; ys=[]; ms=[]; dt=[]; lat=lon=None; attrs={}
    for year in range(2015,2024):
        with xr.open_dataset(data/f'rainfall_common_{year}.nc') as ds:
            require({'iped_rainfall','imd_rainfall','common_valid','valid_weight_fraction'}<=set(ds.data_vars),f'{year}: missing variables')
            dates=pd.DatetimeIndex(ds.time.values); require(dates.equals(pd.date_range(f'{year}-01-01',f'{year}-12-31')),f'{year}: calendar mismatch')
            if lat is None:
                lat=ds.lat.values.copy(); lon=ds.lon.values.copy()
                attrs={k:{a:v for a,v in ds[k].attrs.items() if a not in ('_FillValue','missing_value','scale_factor','add_offset','bounds')} for k in ('lat','lon')}
            require(np.array_equal(lat,ds.lat.values) and np.array_equal(lon,ds.lon.values),f'{year}: grid mismatch')
            require((len(lat),len(lon))==(121,117),'Unexpected grid')
            a=ds.iped_rainfall.transpose('time','lat','lon').values.astype(np.float64)
            b=ds.imd_rainfall.transpose('time','lat','lon').values.astype(np.float64)
            raw=ds.common_valid.transpose('time','lat','lon').values
            require(np.all(np.isin(raw[np.isfinite(raw)],[0,1])),f'{year}: nonbinary mask values')
            m=raw==1
            require(not np.isinf(a).any() and not np.isinf(b).any(),f'{year}: infinity')
            require(not (a<0).any() and not (b<0).any(),f'{year}: negative rainfall')
            require(np.array_equal(m,np.isfinite(a)&np.isfinite(b)),f'{year}: stored paired mask differs from finite rainfall intersection')
            xs.append(a); ys.append(b); ms.append(m); dt.extend(dates)
            print(f'{year}: calendar/grid/paired mask PASS; paired cell-days={m.sum():,}',flush=True)
    x=np.concatenate(xs); y=np.concatenate(ys); m=np.concatenate(ms); dates=pd.DatetimeIndex(dt)
    require(dates.equals(pd.date_range('2015-01-01','2023-12-31')),'Full calendar mismatch')
    count=m.sum(axis=0); ever=count>0; complete=count==len(dates)
    with xr.open_dataset(data/'common_masks_2015_2023.nc') as ds:
        require(np.array_equal(lat,ds.lat.values) and np.array_equal(lon,ds.lon.values),'Mask coordinate mismatch')
        for k,v in [('common_valid_days',count),('common_ever_valid',ever),('common_complete_mask',complete)]:
            raw=ds[k].transpose('lat','lon').values
            require(np.array_equal(raw==1,v) if k!='common_valid_days' else np.array_equal(raw,v),f'{k}: reconstruction mismatch')
    require(int(count.sum())==14509312 and int(ever.sum())==4417 and int(complete.sum())==4374,'M9 baseline count mismatch')
    area=areas(lat,lon)
    require(np.isclose(area[ever].sum(),.07680681599125264,rtol=1e-7) and np.isclose(area[complete].sum(),.0760532285203248,rtol=1e-7),'M10 spherical area baseline mismatch')
    return x,y,m,dates,lat,lon,area,ever,attrs


def analyze(x,y,m,days,ever):
    total=int(days.sum()); shape=ever.shape; ncell=ever.size
    a=x.reshape(len(x),ncell); b=y.reshape(len(y),ncell); valid=m.reshape(len(m),ncell)
    n=valid[days].sum(axis=0); good=eligible(n,total)&ever.ravel(); candidate=ever.ravel()
    d={k:np.full(ncell,np.nan) for k in FIELDS}
    wet_x=np.zeros(ncell,dtype=np.int32); wet_y=wet_x.copy()
    for i in np.flatnonzero(candidate):
        s=days&valid[:,i]; xx=a[s,i]; yy=b[s,i]
        wet_x[i]=np.count_nonzero(xx>=WET); wet_y[i]=np.count_nonzero(yy>=WET)
        if good[i]:
            for k,v in cell_stats(xx,yy).items(): d[k][i]=v
    d.update(paired_days=n,coverage_pct=100*n/total,eligible=good.astype(np.int8),ever_valid=candidate.astype(np.int8),iped_wet_days=wet_x,imd_wet_days=wet_y)
    return {k:v.reshape(shape) for k,v in d.items()}


def unit(k):
    if k.endswith('_mean'): return 'mm day-1'
    if '_p95' in k or '_p99' in k: return 'mm'
    if k.startswith('freq_diff'): return 'percentage points'
    if '_freq_' in k or k=='coverage_pct': return '%'
    if '_count_' in k or k.startswith(('tp_','fp_','fn_','tn_')) or k.endswith('_days'): return 'days'
    return '1'


def weighted(v,w,mask):
    ok=mask&np.isfinite(v); a=w[ok].sum()
    return (float(np.sum(v[ok]*w[ok])/a) if a>0 else np.nan,int(ok.sum()),float(a))


def summaries(results,area,ever,lat,lon,tables):
    rows=[]; coverage=[]; paired=[]; grid=[]
    for season,d in results.items():
        good=d['eligible']==1; total=SEASONS[season][1]; a=area[good].sum()
        coverage.append(dict(season=season,calendar_days=total,min_paired_days=(9*total+9)//10,ever_valid_cells=int(ever.sum()),eligible_cells=int(good.sum()),partially_valid_eligible_cells=int((good&(d['paired_days']<total)).sum()),eligible_area_sr=a,eligible_area_pct_of_ever_valid=100*a/area[ever].sum(),eligible_paired_cell_days=int(d['paired_days'][good].sum())))
        for k in FIELDS:
            v=d[k]; mean,n,support=weighted(v,area,good)
            ok=good&np.isfinite(v)
            rows.append(dict(season=season,metric=k,unit=unit(k),area_weighted_mean=mean,finite_cells=n,undefined_eligible_cells=int(good.sum())-n,support_area_sr=support,support_pct_of_eligible=100*support/a if a else np.nan,min=float(v[ok].min()) if n else np.nan,max=float(v[ok].max()) if n else np.nan))
        for k in ['mean','p95','p99']+[f'freq_{tag(t)}' for t in THRESHOLDS]:
            ip=d['iped_'+k]; im=d['imd_'+k]; common=good&np.isfinite(ip)&np.isfinite(im)
            p,n,support=weighted(ip,area,common); q,_,_=weighted(im,area,common)
            paired.append(dict(season=season,metric=k,unit=unit('iped_'+k),matched_cells=n,matched_area_sr=support,iped_area_weighted_mean=p,imd_area_weighted_mean=q,imd_minus_iped=q-p))
        ii,jj=np.where(ever)
        frame=pd.DataFrame({'season':season,'lat':lat[ii],'lon':lon[jj]})
        for k,v in d.items(): frame[k]=v[ii,jj]
        frame['cell_area_sr']=area[ii,jj]; grid.append(frame)
    table=pd.DataFrame(rows)
    table.to_csv(tables/'seasonal_summary.csv',index=False)
    pd.DataFrame(coverage).to_csv(tables/'spatial_coverage.csv',index=False)
    pd.DataFrame(paired).to_csv(tables/'matched_support_summary.csv',index=False)
    pd.concat(grid,ignore_index=True).to_csv(tables/'grid_statistics.csv',index=False)
    table[table.metric.str.contains('freq|count')].to_csv(tables/'event_frequency_summary.csv',index=False)
    table[table.metric.str.match(r'^(tp|fp|fn|tn|hit_rate|far|f1)_')].to_csv(tables/'event_agreement_summary.csv',index=False)
    table[table.metric.str.contains(r'_p95|_p99')].to_csv(tables/'wet_day_extremes_summary.csv',index=False)
    print(pd.DataFrame(coverage).to_string(index=False),flush=True)


def make_figures(results,lat,lon,ever,out,only=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import Normalize,TwoSlopeNorm
    plt.rcParams.update({'font.size':10,'axes.titlesize':11,'figure.dpi':120})
    def max_values(keys,default=1.):
        val=np.concatenate([d[k][np.isfinite(d[k])] for d in results.values() for k in keys]); return max(float(val.max()),1e-12) if len(val) else default
    def panel(filename,keys,titles,norms,cmaps,labels,extends=None,diagnostic=False):
        if only is not None and filename not in only:
            return
        fig,ax=plt.subplots(3,len(keys),figsize=(4.5*len(keys),10.3),squeeze=False,layout='constrained')
        for r,(season,d) in enumerate(results.items()):
            for c,k in enumerate(keys):
                a=ax[r,c]; v=d[k].copy(); v=np.where(ever,v,np.nan) if diagnostic else v
                mesh=a.pcolormesh(edges(lon),edges(lat),v,cmap=cmaps[c],norm=norms[c],shading='flat',rasterized=True)
                a.set_facecolor('#eeeeee'); a.set_xlim(min(edges(lon)),max(edges(lon))); a.set_ylim(min(edges(lat)),max(edges(lat)))
                a.set_aspect(1/np.cos(np.deg2rad(float(np.mean(lat))))); a.set_title(f'{season.upper()} | {titles[c]}'); a.set_xlabel('Longitude (°E)'); a.set_ylabel('Latitude (°N)')
                if r==2: fig.colorbar(mesh,ax=ax[:,c],shrink=.85,label=labels[c],extend=(extends[c] if extends else 'neither'))
        fig.suptitle('IPED vs IMD | 2015–2023 | common 0.25° grid',fontsize=15)
        fig.savefig(out/f'{filename}.png',dpi=300,bbox_inches='tight'); plt.close(fig)
    seq='viridis'; div='RdBu_r'; mean=Normalize(0,max_values(['iped_mean','imd_mean']))
    rr=np.concatenate([d['mean_ratio'][np.isfinite(d['mean_ratio'])] for d in results.values()]); upper=max(2.,float(np.percentile(rr,99)) if len(rr) else 2.)
    panel('mean_rainfall_ratio',['iped_mean','imd_mean','mean_ratio'],['IPED mean','IMD mean','IMD / IPED'],[mean,mean,TwoSlopeNorm(vmin=0,vcenter=1,vmax=upper)],[seq,seq,div],['mm/day','mm/day','ratio'],['neither','neither','max' if len(rr) and rr.max()>upper else 'neither'])
    panel('correlations',['pearson','spearman'],['Pearson r','Spearman rho'],[Normalize(-1,1)]*2,[div]*2,['r','rho'])
    for t in THRESHOLDS:
        k=tag(t); f=[f'iped_freq_{k}',f'imd_freq_{k}']; diff=f'freq_diff_{k}'; scale=Normalize(0,max_values(f)); delta=max(1e-12,max((float(np.nanmax(np.abs(d[diff]))) for d in results.values() if np.isfinite(d[diff]).any()),default=1.))
        panel(f'event_frequency_{k}',f+[diff],[f'IPED ≥ {t} mm',f'IMD ≥ {t} mm','IMD − IPED'],[scale,scale,Normalize(-delta,delta)],[seq,seq,div],['%','%','percentage points'])
    for q in (95,99):
        keys=[f'iped_p{q}',f'imd_p{q}']; scale=Normalize(0,max_values(keys))
        panel(f'wetday_p{q}',keys,[f'IPED wet-day P{q}',f'IMD wet-day P{q}'],[scale,scale],[seq,seq],['mm','mm'])
    for t in EVENTS:
        panel(f'event_agreement_{t}',[f'hit_rate_{t}',f'far_{t}',f'f1_{t}'],[f'Hit rate ≥ {t} mm',f'FAR ≥ {t} mm',f'F1 ≥ {t} mm'],[Normalize(0,1)]*3,['viridis','magma','viridis'],['fraction']*3)
    panel('paired_coverage',['coverage_pct'],['Paired calendar coverage'],[Normalize(0,100)],[seq],['%'],diagnostic=True)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--self-test',action='store_true'); args=parser.parse_args()
    self_test()
    if args.self_test: return
    import xarray as xr
    root=Path.cwd(); check_git(root)
    out=root/'results/m11'; docs=root/'docs/m11'
    require(not out.exists() and not docs.exists(),'M11 output directory already exists; preserve it before rerunning')
    before=protected(root); print(f'Hashed {len(before)} protected inputs/outputs',flush=True)
    x,y,m,dates,lat,lon,area,ever,attrs=load_inputs(root)
    results={}
    for season,(months,total) in SEASONS.items():
        days=np.asarray(dates.month.isin(months)); require(days.sum()==total,f'{season}: calendar mismatch')
        print(f'Analyzing {season}: {total} calendar days',flush=True)
        d=analyze(x,y,m,days,ever); require(d['eligible'].sum()>=4374,f'{season}: missing complete-domain cells')
        results[season]=d
        print(f'{season}: eligible cells={d["eligible"].sum():,}',flush=True)
    del x,y,m
    for p in (out/'maps',out/'tables',out/'figures',docs): p.mkdir(parents=True,exist_ok=False)
    for season,d in results.items():
        ds=xr.Dataset({k:(('lat','lon'),v) for k,v in d.items()},coords={'lat':lat,'lon':lon},attrs={'title':'M11 grid-level seasonal analysis','season':season,'period':'2015-2023','calendar_days':SEASONS[season][1],'paired_coverage_minimum_percent':90,'wet_day_threshold_mm':WET,'minimum_wet_days_p95':20,'minimum_wet_days_p99':100,'event_reference':'IPED','temporal_shift_days':0,'source_m10_commit':BASE_COMMIT,'frequency_difference':'IMD minus IPED (percentage points)','mean_ratio':'IMD mean divided by IPED mean','percentile_method':'linear','spearman_ties':'average ranks'})
        for coord in ('lat','lon'): ds[coord].attrs.update(attrs[coord]); ds[coord].attrs.setdefault('units','degrees_north' if coord=='lat' else 'degrees_east')
        ds['cell_area_sr']=(('lat','lon'),area); ds.cell_area_sr.attrs['units']='sr'
        for k in d: ds[k].attrs['units']=unit(k)
        ds.to_netcdf(out/'maps'/f'grid_statistics_{season}.nc')
        ds.close()
    summaries(results,area,ever,lat,lon,out/'tables')
    make_figures(results,lat,lon,ever,out/'figures')
    after=protected(root); require(before==after,'Protected files changed during M11')
    check_git(root)
    (docs/'protected_input_sha256.json').write_text(json.dumps(before,indent=2)+'\n',encoding='utf-8')
    (docs/'methodology.md').write_text('''# M11 approved methodology\n\nDaily paired observations pooled across 2015–2023 on original dates, using M9 conservative common-grid rainfall. JJAS 1,098 days; OND 828 days; annual 3,287 days. Eligible if paired days / seasonal calendar days >= 90%; thresholds 989, 746, 2959. Independent finite rainfall intersection must equal M9 stored mask. Missing rainfall is not zero. Complete-period mask is not required.\n\nMeans use paired days; ratio IMD/IPED; Pearson and Spearman (average ties) undefined for constant series. Events >= 2.5, 10, 25, 65 mm; frequency = 100 * count / paired days; IMD minus IPED in percentage points. Each dataset's wet-day sample is selected separately on paired days, wet >= 2.5 mm; linear P95 requires 20 wet days, P99 requires 100. Small wet samples make tail estimates unstable. Event agreement at 10 and 25 mm with IPED reference: TP both, FP IMD only, FN IPED only, TN neither; HR=TP/(TP+FN), FAR=FP/(TP+FP), F1=2TP/(2TP+FP+FN). All undefined/ineligible scientific fields are NaN; diagnostic counts retained.\n\nSpatial summaries weight finite cells by spherical area, not pooled national correlations. Matched-support tables use the intersection of finite fields for dataset comparisons. Area-weighted ratios are averages of local ratios, not ratios of regional means. Gray map areas represent missing/ineligible cells; no political boundaries are inferred. Ratio plot may saturate above its 99th percentile; full values in NetCDF and CSV. Original physical accumulation-window equivalence remains unconfirmed. No inference of independent accuracy, statistical significance or causal mechanisms.\n''',encoding='utf-8')
    (docs/'statistical_validation.md').write_text('''# M11 batch 2 validation\n\n- Synthetic metric, threshold, ties, constant, undefined, percentile and calendar tests: PASS.\n- M9 paired mask reconstruction, calendar, grid, paired counts, ever-valid and complete masks: PASS.\n- M10 spherical domain area baseline: PASS.\n- Contingency identities for every eligible grid cell and threshold: PASS.\n- Protected M9 common-grid files, M9/M10 docs and M10 results SHA-256 before/after: PASS.\n- M10 tracked baseline unchanged: PASS.\n\nHistorical untracked pilot bytes were not compared with original backup checksums. Final numerical output review, documentation and Git closure remain M11.6.\n''',encoding='utf-8')
    print('M11.2–M11.5 ANALYSIS COMPLETE; final verification and interpretation pending.',flush=True)

if __name__=='__main__': main()
