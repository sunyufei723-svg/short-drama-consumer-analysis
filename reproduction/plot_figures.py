"""仅用统一分类的论文数表生成六幅矢量图，避免改写旧PPT图片。"""
from pathlib import Path
import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'
FIG=OUT/'figures'
COLORS={'C01':'#b85537','C05':'#257e84','C07':'#aa7642','C08':'#83529b'}

def short(name):return name.replace('穿越/重生','穿越重生').replace('刑侦/谍战/悬疑','悬疑等').replace('仙侠/玄幻/奇幻','仙侠等')

def main():
    FIG.mkdir(parents=True,exist_ok=True)
    for font in ['times.ttf','simsun.ttc']:font_manager.fontManager.addfont(str(Path('C:/Windows/Fonts')/font))
    plt.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':10.5,'axes.unicode_minus':False,
                         'pdf.fonttype':42,'ps.fonttype':42,'axes.labelsize':10.5})
    g=pd.read_csv(OUT/'统一口径题材指标.csv')
    influence=pd.read_csv(OUT/'论文累计排序逐类诊断.csv')
    s=pd.read_csv(OUT/'论文中位热度重抽样区间.csv')
    points=[];checks=[];width=160/25.4
    def save(fig,name):
        fig.canvas.draw();renderer=fig.canvas.get_renderer();w,h=fig.canvas.get_width_height()
        for ax in fig.axes:
            for text in [*ax.texts,*ax.get_xticklabels(),*ax.get_yticklabels(),ax.xaxis.label,ax.yaxis.label,ax.title]:
                if not text.get_text():continue
                b=text.get_window_extent(renderer)
                assert b.x0>=-.5 and b.y0>=-.5 and b.x1<=w+.5 and b.y1<=h+.5,(name,text.get_text(),b.bounds)
        for ext in ['pdf','png']:fig.savefig(FIG/(name+'.'+ext),dpi=190)
        checks.append(dict(name=name,width_mm=float(fig.get_figwidth()*25.4),height_mm=float(fig.get_figheight()*25.4),text_inside_canvas=True))
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(width,45/25.4));x=np.arange(8)
    for pos,field,label,color in [(x-.18,'like_pct','喜欢','#638b9c'),(x+.18,'frequent_pct','经常观看','#b85537')]:
        ax.bar(pos,g[field],.36,label=label,color=color)
        for xp,value in zip(pos,g[field]):ax.text(xp,value+.6,f'{value:.1f}',ha='center',va='bottom',fontsize=8)
        points.extend(dict(figure='喜欢与常看',id=r.id,metric=field,value=float(getattr(r,field))) for r in g.itertuples())
    ax.set_xticks(x,[short(n) for n in g.name],rotation=25,ha='right');ax.set_ylabel('用户占比（%）')
    ax.set_ylim(0,55);ax.set_yticks(range(0,51,10));ax.legend(frameon=False,ncol=2,loc='upper right')
    ax.spines[['top','right']].set_visible(False);fig.subplots_adjust(left=.12,right=.99,bottom=.34,top=.98)
    save(fig,'喜欢与常看')

    def compact(name,columns,labels):
        fig,ax=plt.subplots(figsize=(82.4/25.4,74/25.4))
        ax.set_xlim(-1.05,3.05);ax.set_ylim(8.6,.4);ax.set_yticks(range(1,9));ax.tick_params(labelsize=9)
        ax.set_title('名次（1为最高）',loc='left',fontsize=9,pad=9)
        ax.grid(axis='y',color='#e6e9ec',lw=.6);ax.spines[['top','right']].set_visible(False)
        for r in g.itertuples():
            values=[getattr(r,k) for k in columns];color=COLORS.get(r.id,'#9aa6b0')
            ax.plot([0,1,2],values,'o-',color=color,lw=1.5 if r.id in COLORS else 1,ms=3.8)
            ax.text(-.06,values[0],short(r.name),ha='right',va='center',fontsize=8.8,color=color if r.id in COLORS else '#586773')
            ax.text(2.06,values[-1],short(r.name),ha='left',va='center',fontsize=8.8,color=color if r.id in COLORS else '#586773')
            points.extend(dict(figure=name,id=r.id,metric=k,rank=float(v)) for k,v in zip(columns,values))
        ax.set_xticks([0,1,2],labels,fontsize=9)
        fig.subplots_adjust(left=.09,right=.99,bottom=.18,top=.89)
        save(fig,name)
    compact('喜欢常看与累计排序',['like_pct_rank','frequent_pct_rank','heat_total_rank'],['CSM\n喜欢','CSM\n常看','累计\n热度'])
    compact('常看累计与中位排序',['frequent_pct_rank','heat_total_rank','heat_median_rank'],['CSM\n常看','累计\n热度','单剧\n中位数'])

    fig,(a,b)=plt.subplots(1,2,figsize=(width,76/25.4));y=np.arange(8)
    fig.subplots_adjust(left=.17,right=.975,bottom=.15,top=.90,wspace=.23)
    for ax,field,title,limit,ticks in [(a,'frequent_pct','自报常看占比（%）',60,[0,20,40,60]),(b,'n','本批作品数量（部）',1080,[0,300,600,900])]:
        values=g[field].to_numpy();ax.barh(y,values,color=[COLORS.get(k,'#638b9c') for k in g.id],height=.6)
        ax.set_xlim(0,limit);ax.set_xticks(ticks);ax.set_ylim(7.6,-.6);ax.set_title(title,fontsize=10)
        ax.set_yticks(y,[short(n) for n in g.name] if ax is a else [])
        for i,v in enumerate(values):ax.text(v+limit*.015,i,f'{v:g}',va='center',fontsize=9)
        ax.spines[['top','right']].set_visible(False);ax.grid(axis='x',alpha=.18);ax.set_axisbelow(True)
        points.extend(dict(figure='常看与作品数量',id=r.id,metric=field,value=float(getattr(r,field))) for r in g.itertuples())
    save(fig,'常看与作品数量')

    fig,(left,right)=plt.subplots(1,2,figsize=(width,62/25.4))
    fig.subplots_adjust(left=.12,right=.99,bottom=.19,top=.86,wspace=.52)
    left.barh(y,influence.delta_rho,color=['#83529b' if k=='C08' else '#a8b4bd' for k in influence.excluded_id],height=.58)
    left.set_yticks(y,[short(n) for n in influence.excluded_name],fontsize=8.5);left.invert_yaxis()
    left.set_xlim(-.62,.59);left.set_xticks([-.4,-.2,0,.2,.4]);left.tick_params(labelsize=8.5)
    left.axvline(0,color='#66747d',lw=.6);left.set_xlabel('移出该类后ρ的变化',fontsize=9)
    left.set_title('逐一移出八类',fontsize=10,pad=9)
    for i,r in enumerate(influence.itertuples()):
        v=0. if abs(r.delta_rho)<1e-10 else r.delta_rho
        left.text(v+(.015 if v>=0 else -.015),i,f'{v:+.3f}',ha='left' if v>=0 else 'right',va='center',fontsize=8)
        points.append(dict(figure='类别影响与七类排序',id=r.excluded_id,metric='delta_rho',value=float(v)))
    seven=g[g.id.ne('C08')].copy()
    seven['freq_rank']=seven.frequent_pct.rank(ascending=False,method='average')
    seven['total_rank']=seven.heat_total.rank(ascending=False,method='average')
    right.set_xlim(-1.0,2.0);right.set_ylim(7.5,.5);right.set_yticks(range(1,8));right.tick_params(labelsize=8)
    right.set_xticks([0,1],['CSM常看','累计热度'],fontsize=8.5);right.set_title('移出仙侠等后的七类',fontsize=10,pad=9)
    for r in seven.itertuples():
        color=COLORS.get(r.id,'#9aa6b0')
        right.plot([0,1],[r.freq_rank,r.total_rank],'o-',color=color,lw=1.2,ms=3)
        right.text(-.06,r.freq_rank,short(r.name),ha='right',va='center',fontsize=8.5)
        right.text(1.06,r.total_rank,short(r.name),ha='left',va='center',fontsize=8.5)
        points.extend(dict(figure='类别影响与七类排序',id=r.id,metric=k,rank=float(getattr(r,k))) for k in ['freq_rank','total_rank'])
    for ax in [left,right]:ax.spines[['top','right','left']].set_visible(False);ax.tick_params(length=0,pad=3)
    right.grid(axis='y',color='#e6e9ec',lw=.5)
    save(fig,'类别影响与七类排序')

    fig,(a,b)=plt.subplots(1,2,figsize=(width,85/25.4))
    fig.subplots_adjust(left=.17,right=.97,bottom=.17,top=.88,wspace=.25)
    for i,r in enumerate(s.itertuples()):
        color=COLORS.get(r.id,'#285d79')
        a.plot([r.q1,r.q3],[i,i],color='#c5cbd0',lw=5,solid_capstyle='butt');a.plot(r.median,i,'o',color=color,ms=4)
        b.plot([r.ci_low,r.ci_high],[i,i],color=color,lw=1.7);b.plot(r.median,i,'o',color=color,ms=4)
        b.text(1642,i,f'{r.median:g}',va='center',ha='left',fontsize=8.7)
        points.extend(dict(figure='作品分布与中位区间',id=r.id,metric=k,value=float(getattr(r,k))) for k in ['q1','q3','median','ci_low','ci_high'])
    a.set_yticks(y,[short(n) for n in s.name]);b.set_yticks(y,[])
    for ax in [a,b]:
        ax.set_ylim(7.6,-.6);ax.grid(axis='x',alpha=.18);ax.set_axisbelow(True)
        ax.spines[['top','right']].set_visible(False);ax.set_xlabel('展示热度（万）')
    a.set_title('作品中间50%区间',fontsize=10);b.set_title('中位数与95%重抽样区间',fontsize=10)
    a.set_xlim(1150,2950);a.set_xticks([1200,1800,2400]);b.set_xlim(1200,1770);b.set_xticks([1250,1400,1550,1700])
    save(fig,'作品分布与中位区间')
    (OUT/'论文图表数据核验.json').write_text(json.dumps(dict(figures=checks,points=points),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('统一口径论文六幅图已生成')

if __name__=='__main__':main()
