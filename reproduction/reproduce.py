"""独立复现：固定标题/标签分类、排序检验、日期分层重抽样及逐日留一。"""
from pathlib import Path
import argparse
import csv
import hashlib
import itertools
import json
import math
import re
import sys
import numpy as np
import scipy
from scipy import stats

HERE=Path(__file__).resolve().parent
PERMS={}


def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def write_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def classify(title,tags,genre):
    # 热度不作为分类函数的输入；明确标签不会被辅助规则的相反线索撤销。
    if set(genre['direct_tags']) & tags:return 1
    for rule in genre['title_rules']:
        if rule.get('pattern') and not re.search(rule['pattern'],title):continue
        if rule.get('tags_all') and not set(rule['tags_all'])<=tags:continue
        if rule.get('requires_any_tags') and not set(rule['requires_any_tags'])&tags:continue
        if set(rule.get('blocked_by_tags',[]))&tags:continue
        if any(rule.get(k) and re.search(rule[k],title) for k in ['exclude_title','blocked_by_title']):continue
        return 1
    return 0


def exact_corr(x,y):
    x=np.asarray(x,float);y=np.asarray(y,float);n=len(x)
    xr=stats.rankdata(x);yr=stats.rankdata(y);xr-=xr.mean();yr-=yr.mean()
    den=np.linalg.norm(xr)*np.linalg.norm(yr);rho=float(xr@yr/den)
    if n not in PERMS:PERMS[n]=np.array(list(itertools.permutations(range(n))),dtype=np.int16)
    perms=PERMS[n];rr=yr[perms]@xr/den
    a,b=np.triu_indices(n,1);xs=np.sign(x[b]-x[a]);ys=np.sign(y[b]-y[a])
    tau_den=math.sqrt(np.count_nonzero(xs)*np.count_nonzero(ys));tau=float(xs@ys/tau_den)
    yp=y[perms];taus=np.sign(yp[:,b]-yp[:,a])@xs/tau_den
    return dict(n=n,rho=rho,tau=tau,p=float(np.mean(np.abs(rr)>=abs(rho)-1e-10)),
                tau_p=float(np.mean(np.abs(taus)>=abs(tau)-1e-10)),permutations=len(perms))


def holm(values):
    p=np.asarray(values,float);order=np.argsort(p,kind='stable');out=np.empty(len(p));high=0.
    for i,j in enumerate(order):high=max(high,(len(p)-i)*p[j]);out[j]=min(1.,high)
    return out


def compare_outputs(out):
    checks=[]
    for ref in sorted((HERE/'reference').glob('*.csv')):
        actual=out/ref.name;expected=read_csv(ref);observed=read_csv(actual)
        if len(expected)!=len(observed):raise AssertionError((ref.name,'row count',len(expected),len(observed)))
        for i,(a,b) in enumerate(zip(expected,observed),1):
            if set(a)!=set(b):raise AssertionError((ref.name,'columns',set(a),set(b)))
            for k in a:
                try:
                    av=float(a[k]);bv=float(b[k]);ok=math.isclose(av,bv,rel_tol=1e-10,abs_tol=1e-9)
                except ValueError:ok=a[k]==b[k]
                if not ok:raise AssertionError((ref.name,i,k,a[k],b[k]))
        checks.append(dict(file=ref.name,rows=len(observed),matched=True))
    return checks


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',default='outputs');parser.add_argument('--verify',action='store_true');args=parser.parse_args()
    out=HERE/args.output;out.mkdir(parents=True,exist_ok=True)
    conf=json.loads((HERE/'classification_rules.json').read_text(encoding='utf-8'))
    records=read_csv(HERE/'all_records.csv');survey={r['genre']:r for r in read_csv(HERE/'survey.csv')}
    ids=[g['id'] for g in conf['genres']];names=[g['name'] for g in conf['genres']]
    assert len(records)==3170 and len({r['work_key'] for r in records})==3170
    records.sort(key=lambda r:(r['release_date'],int(r['sample_rank'])))
    flags=np.array([[classify(r['title'],set(r['tags_raw'].split('·')),g) for g in conf['genres']] for r in records],int)
    classes=[dict(work_key=r['work_key'],**{k:int(flags[i,j]) for j,k in enumerate(ids)}) for i,r in enumerate(records)]
    write_csv(out/'classification.csv',classes)
    heat=np.array([float(r['heat_wan']) for r in records]);masks=flags.astype(bool)
    freq=np.array([float(survey[n]['frequent_pct']) for n in names]);like=np.array([float(survey[n]['like_pct']) for n in names])
    total=heat@masks;median=np.array([np.median(heat[masks[:,k]]) for k in range(8)]);n=masks.sum(axis=0)
    g=[dict(id=ids[k],name=names[k],n=int(n[k]),frequent_pct=float(freq[k]),like_pct=float(like[k]),
            heat_total=float(total[k]),heat_median=float(median[k]),heat_mean=float(total[k]/n[k])) for k in range(8)]
    for field in ['frequent_pct','like_pct','n','heat_total','heat_median']:
        rank=stats.rankdata(-np.array([r[field] for r in g]),method='average')
        for r,value in zip(g,rank):r[field+'_rank']=float(value)
    write_csv(out/'统一口径题材指标.csv',g)
    primary=[dict(metric=field,**exact_corr(freq,values)) for field,values in [('heat_total',total),('heat_median',median)]]
    for r,value in zip(primary,holm([r['p'] for r in primary])):r['holm_two']=float(value)
    write_csv(out/'论文主检验.csv',primary)
    category=[]
    for k in range(8):
        keep=np.arange(8)!=k;t=exact_corr(freq[keep],total[keep])
        category.append(dict(excluded_id=ids[k],excluded_name=names[k],delta_rho=t['rho']-primary[0]['rho'],**t))
    for r,value in zip(category,holm([r['p'] for r in category])):r['holm_eight']=float(value)
    write_csv(out/'论文累计排序逐类诊断.csv',category)
    dates=sorted({r['release_date'] for r in records});date=np.array([r['release_date'] for r in records])
    groups=[np.flatnonzero(date==d) for d in dates];B=20000;seed=20261210;rng=np.random.default_rng(seed)
    med=np.empty((B,8));tot=np.empty((B,8))
    for b in range(B):
        idx=np.concatenate([rng.choice(z,len(z),replace=True) for z in groups]);h=heat[idx];m=masks[idx]
        tot[b]=h@m;med[b]=[np.median(h[m[:,k]]) for k in range(8)]
    ranks=stats.rankdata(-med,axis=1,method='average');total_ranks=stats.rankdata(-tot,axis=1,method='average')
    summaries=[]
    for k in range(8):
        h=heat[masks[:,k]];lo,hi=np.quantile(med[:,k],[.025,.975],method='linear');rl,rh=np.quantile(ranks[:,k],[.025,.975],method='linear')
        summaries.append(dict(id=ids[k],name=names[k],n=int(n[k]),median=float(median[k]),q1=float(np.quantile(h,.25)),q3=float(np.quantile(h,.75)),ci_low=float(lo),ci_high=float(hi),observed_rank=g[k]['heat_median_rank'],rank_ci_low=float(rl),rank_ci_high=float(rh),top_or_tied_share=float(np.mean(med[:,k]==med.max(axis=1))),total_rank_low=float(np.quantile(total_ranks[:,k],.025)),total_rank_high=float(np.quantile(total_ranks[:,k],.975))))
    write_csv(out/'论文中位热度重抽样区间.csv',summaries)
    pairs=[]
    for i,j in itertools.combinations(range(8),2):
        lo,hi=np.quantile(med[:,i]-med[:,j],[.025,.975],method='linear')
        pairs.append(dict(id_a=ids[i],id_b=ids[j],name_a=names[i],name_b=names[j],difference=float(median[i]-median[j]),ci_low=float(lo),ci_high=float(hi),crosses_zero=bool(lo<=0<=hi)))
    write_csv(out/'论文中位数成对差值区间.csv',pairs)
    date_rows=[];date_metrics=[]
    for d in dates:
        keep=date!=d;h=heat[keep];m=masks[keep];t=h@m;v=np.array([np.median(h[m[:,k]]) for k in range(8)]);tr=stats.rankdata(-t);mr=stats.rankdata(-v)
        date_rows.append(dict(excluded_date=d,remaining_n=int(keep.sum()),total_rho=float(stats.spearmanr(freq,t).statistic),median_rho=float(stats.spearmanr(freq,v).statistic),fantasy_total_rank=float(tr[6]),family_median_rank=float(mr[5]),rebirth_median_rank=float(mr[0])))
        for k in range(8):date_metrics.append(dict(excluded_date=d,id=ids[k],name=names[k],n=int(m[:,k].sum()),total=float(t[k]),median=float(v[k]),total_rank=float(tr[k]),median_rank=float(mr[k])))
    write_csv(out/'论文逐日留一摘要.csv',date_rows);write_csv(out/'论文逐日留一题材指标.csv',date_metrics)
    preference=exact_corr(freq,like)
    write_csv(out/'调查喜欢与常看检验.csv',[preference])
    (out/'调查喜欢与常看检验.json').write_text(json.dumps(preference,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    checks=compare_outputs(out) if args.verify else []
    result=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,records=len(records),classified=int(masks.any(axis=1).sum()),seed=seed,bootstrap_repetitions=B,verification=checks,
                inputs_sha256={p:hashlib.sha256((HERE/p).read_bytes()).hexdigest() for p in ['all_records.csv','survey.csv','classification_rules.json']})
    (out/'复现核验.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(records=len(records),classified=result['classified'],primary=primary,verified_files=len(checks)),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
