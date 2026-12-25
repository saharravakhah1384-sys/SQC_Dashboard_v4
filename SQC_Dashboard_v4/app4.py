# -*- coding: utf-8 -*-
from pathlib import Path
import math
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from scipy import stats
from sqc_core import *

st.set_page_config(page_title='SQC | کنترل کیفیت آماری',page_icon='📊',layout='wide')
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800&display=swap');
:root{--navy:#102a43;--teal:#0f766e;--ink:#172b4d;--muted:#64748b;--line:#e2e8f0;}
html,body,[class*="css"],[data-testid="stAppViewContainer"]{font-family:'Vazirmatn',sans-serif;}
.stApp,[data-testid="stSidebar"],.block-container{direction:rtl;text-align:right;}
.block-container{max-width:1540px;padding-top:1.2rem;padding-bottom:3rem;}
[data-testid="stSidebar"]{background:#f7fafc;border-left:1px solid var(--line);}
[data-testid="stMetric"]{background:linear-gradient(145deg,#f8fbfd,#eef5f7);padding:14px 16px;border:1px solid #e3edf0;border-right:4px solid var(--teal);border-radius:14px;box-shadow:0 3px 12px rgba(16,42,67,.04);}
[data-testid="stMetricLabel"]{font-size:.84rem;font-weight:600;color:#526477;}
[data-testid="stMetricValue"]{font-weight:800;color:var(--navy);direction:ltr;unicode-bidi:isolate;text-align:right;}
.stButton>button,.stDownloadButton>button{border-radius:10px;font-weight:700;min-height:2.6rem;}
.stTabs [data-baseweb="tab"]{font-family:'Vazirmatn',sans-serif;font-weight:600;}
.stDataFrame,.stTable{direction:rtl;}
/* متن فارسی و عبارت‌های لاتین در یک خط، جهت مستقل داشته باشند */
.ltr,.latin,.formula{direction:ltr!important;unicode-bidi:isolate;text-align:left!important;display:inline-block;}
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{line-height:1.9;}
[data-testid="stPlotlyChart"]{background:#fff;border:1px solid #e8eef2;border-radius:14px;padding:8px;}
.hero{background:linear-gradient(115deg,#102a43 0%,#124e5a 55%,#0f766e 100%);padding:26px 30px;border-radius:18px;color:white;box-shadow:0 12px 30px rgba(16,42,67,.15);margin-bottom:18px;}
.hero-kicker{font-size:11px;letter-spacing:1.8px;opacity:.78;direction:ltr;text-align:left;}
.hero-title{font-size:28px;font-weight:800;margin:7px 0 2px;}
.hero-sub{font-size:13px;color:#d8e9ed;}
.section-head{font-size:18px;font-weight:800;color:var(--navy);padding:5px 0 10px;border-bottom:1px solid var(--line);margin:14px 0;}
div[data-testid="stExpander"]{border:1px solid var(--line);border-radius:12px;}
</style>""",unsafe_allow_html=True)
FILE = Path("C:\\Users\pc\Downloads\SQC_Dashboard_Project\داده های داشبورد.xlsx")
if not FILE.exists(): st.error('فایل داده های داشبورد.xlsx باید کنار app.py باشد.'); st.stop()
@st.cache_data
def load():
    x=pd.ExcelFile(FILE); return {s:pd.read_excel(FILE,sheet_name=s) for s in x.sheet_names if s!='راهنما'}
try: DATA=load()
except Exception: st.error('فایل اکسل خوانده نشد؛ سالم‌بودن فایل را بررسی کنید.'); st.stop()
LABEL={'Normal_Subgroup':'نرمال – زیرگروهی','Norma_Shift':'نرمال با تغییر میانگین','Exponential':'نمایی','Weibull':'وایبول','Individual_Normal':'نرمال – انفرادی','Attribute_PNP':'اقلام نامنطبق','Attribute_C':'تعداد عیوب (c)','Attribute_U':'عیوب به‌ازای واحد (u)'}
# A2,D3,D4,A3,B3,B4,c4,d2; standard subgroup constants n=2..10
K={2:(1.880,0,3.267,2.659,0,3.267,.7979,1.128),3:(1.023,0,2.574,1.954,0,2.568,.8862,1.693),4:(.729,0,2.282,1.628,0,2.266,.9213,2.059),5:(.577,0,2.114,1.427,0,2.089,.9400,2.326),6:(.483,0,2.004,1.287,.030,1.970,.9515,2.534),7:(.419,.076,1.924,1.182,.118,1.882,.9594,2.704),8:(.373,.136,1.864,1.099,.185,1.815,.9650,2.847),9:(.337,.184,1.816,1.032,.239,1.761,.9693,2.970),10:(.308,.223,1.777,.975,.284,1.716,.9727,3.078)}

def fig_chart(y,cl,lo,hi,title,ids=None,alerts=None):
    y=np.asarray(y,float); ids=np.arange(1,len(y)+1) if ids is None else np.asarray(ids)
    f=go.Figure(); f.add_trace(go.Scatter(x=ids,y=y,mode='lines+markers',name='آماره',line=dict(color='#0f766e',width=2)))
    sd=(hi-lo)/6 if hi>lo else 0
    if sd>0:
        f.add_hrect(y0=cl-3*sd,y1=cl+3*sd,fillcolor='rgba(245,158,11,.05)',line_width=0,layer='below')
        f.add_hrect(y0=cl-2*sd,y1=cl+2*sd,fillcolor='rgba(59,130,246,.05)',line_width=0,layer='below')
        f.add_hrect(y0=cl-sd,y1=cl+sd,fillcolor='rgba(16,185,129,.05)',line_width=0,layer='below')
    f.add_hline(y=cl,line_color='blue',annotation_text=f'CL={cl:.5g}'); f.add_hline(y=lo,line_color='red',line_dash='dash',annotation_text=f'LCL={lo:.5g}'); f.add_hline(y=hi,line_color='red',line_dash='dash',annotation_text=f'UCL={hi:.5g}')
    bad=(y<lo)|(y>hi)
    if bad.any():f.add_trace(go.Scatter(x=ids[bad],y=y[bad],mode='markers',name='خارج از حدود',marker=dict(color='red',size=12,symbol='x')))
    if alerts:
        ii=sorted(set(a['idx'] for a in alerts)); f.add_trace(go.Scatter(x=ids[ii],y=y[ii],mode='markers',name='هشدار قواعد',marker=dict(color='#f59e0b',size=11,symbol='diamond-open')))
    f.update_layout(title=title,height=390,template='plotly_white',xaxis_title='شماره اصلی نمونه/زیرگروه',yaxis_title='آماره',hovermode='x unified')
    return f,bad

def fig_variable_chart(ids,values,center,lower,upper,title,ytitle):
    ids=np.asarray(ids); values=np.asarray(values,float); lower=np.asarray(lower,float); upper=np.asarray(upper,float)
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=ids,y=values,mode='lines+markers',name='آماره',line=dict(color='#0f766e',width=2)))
    fig.add_trace(go.Scatter(x=ids,y=upper,mode='lines',name='حد بالای کنترل',line=dict(color='#dc2626',dash='dash')))
    fig.add_trace(go.Scatter(x=ids,y=lower,mode='lines',name='حد پایین کنترل',line=dict(color='#dc2626',dash='dash'),fill='tonexty',fillcolor='rgba(15,118,110,.04)'))
    fig.add_hline(y=center,line_color='#2563eb',annotation_text=f'CL = {center:.5g}')
    bad=(values<lower)|(values>upper)
    if bad.any(): fig.add_trace(go.Scatter(x=ids[bad],y=values[bad],mode='markers',name='خارج از حدود',marker=dict(color='#dc2626',size=12,symbol='x')))
    fig.update_layout(title=title,height=380,template='plotly_white',xaxis_title='شماره نمونه اصلی',yaxis_title=ytitle,hovermode='x unified',legend=dict(orientation='h',y=1.12))
    return fig,bad

def showlim(cl,lo,hi):
    a,b,c=st.columns(3); a.metric('LCL',f'{lo:.5g}');b.metric('CL',f'{cl:.5g}');c.metric('UCL',f'{hi:.5g}')

def fit_dist(x,name):
    x=np.asarray(x,float)
    if np.any(x<=0):raise ValueError('داده‌های نمایی/وایبول باید مثبت باشند؛ صفر یا مقدار منفی وجود دارد.')
    if name=='Exponential':return stats.expon(loc=0,scale=float(x.mean())),{'توزیع':'نمایی','مقیاس/میانگین':float(x.mean())}
    sh,loc,sc=stats.weibull_min.fit(x,floc=0);return stats.weibull_min(c=sh,loc=0,scale=sc),{'توزیع':'وایبول','شکل k':float(sh),'مقیاس λ':float(sc)}

def sim_limits(x,n,statname,distname):
    dist,pars=fit_dist(x,distname); rng=np.random.default_rng(1405); a=dist.rvs(size=(30000,n),random_state=rng)
    if statname=='mean':v=a.mean(1); cl=float(dist.mean())
    elif statname=='range':v=np.ptp(a,axis=1);cl=float(v.mean())
    elif statname=='std':v=a.std(1,ddof=1);cl=float(v.mean())
    else:v=a.var(1,ddof=1);cl=float(v.mean())
    lo,hi=np.quantile(v,[.00135,.99865]);return cl,float(lo),float(hi),pars

def sim_limits_from_distribution(dist,n,statname):
    rng=np.random.default_rng(1405)
    sample=dist.rvs(size=(50000,n),random_state=rng)
    if statname=='mean': values=sample.mean(axis=1); center=float(dist.mean())
    elif statname=='range': values=np.ptp(sample,axis=1); center=float(values.mean())
    elif statname=='std': values=sample.std(axis=1,ddof=1); center=float(values.mean())
    else: values=sample.var(axis=1,ddof=1); center=float(values.mean())
    lower,upper=np.quantile(values,[.00135,.99865])
    return center,float(lower),float(upper)

st.markdown("""<div class="hero"><div class="hero-kicker">INDUSTRIAL ENGINEERING · STATISTICAL QUALITY CONTROL</div><div class="hero-title">داشبورد کنترل کیفیت آماری</div><div class="hero-sub">پایش فرایند · تحلیل نمودارهای کنترل · ارزیابی هشدارها · تحلیل عیوب</div></div>""",unsafe_allow_html=True)
with st.sidebar:
    st.header('تنظیمات تحلیل')
    ds=st.selectbox('مجموعه داده',list(DATA),format_func=lambda x:LABEL.get(x,x))
    phase=st.radio('فاز',['فاز اول','فاز دوم'])
    if ds in ['Normal_Subgroup','Norma_Shift','Exponential','Weibull']:
        chart=st.selectbox('نمودار',['X̄-R','X̄-S','S²','مقایسه X̄-R و X̄-S'])
        s2m=st.radio('روش S²',['حدود احتمال کای‌دو','تقریب سه‌سیگما'])
    elif ds=='Individual_Normal':chart='I-MR';s2m=''
    elif ds=='Attribute_PNP':chart=st.selectbox('نمودار وصفی',['p','np','p استانداردشده']);s2m=''
    elif ds=='Attribute_C':chart='c';s2m=''
    else:chart='u';s2m=''
    st.markdown('**قواعد Western Electric**')
    we=(st.checkbox('قاعده ۱: یک نقطه خارج ۳σ',True),st.checkbox('قاعده ۲: دو از سه در ناحیه A',True),st.checkbox('قاعده ۳: چهار از پنج در ناحیه B',True),st.checkbox('قاعده ۴: هشت نقطه در یک سمت',True))
ctx=f'{ds}|{chart}|{phase}|{s2m}'
if st.session_state.get('ctx')!=ctx:st.session_state['ctx']=ctx;st.session_state['removed']=[];st.session_state['log']=[]
removed=set(st.session_state.get('removed',[]));log=st.session_state.get('log',[])
def track(limits):
    h=st.session_state.setdefault('hist',{}).setdefault(ctx,[])
    row={'حذف‌شده‌ها':str(sorted(removed)),**limits}
    if phase=='فاز اول' and (not h or h[-1]!=row): h.append(row)
    if len(h)>1: st.markdown('**تاریخچه حدود در فاز اول**'); st.dataframe(pd.DataFrame(h),hide_index=True)
# نمای کلی و مقایسه مجموعه‌داده‌ها
with st.expander('نمای کلی و مقایسه مجموعه‌داده‌ها', expanded=False):
    summary=[]
    for key, frame in DATA.items():
        if key in ['Normal_Subgroup','Norma_Shift','Exponential','Weibull']:
            cc=[c for c in frame.columns if str(c).startswith('X')]
            arr=frame[cc].to_numpy(float).ravel()
        elif key=='Individual_Normal': arr=frame['Value'].to_numpy(float)
        elif key=='Attribute_PNP': arr=(frame['Nonconforming']/frame['Sample_Size']).to_numpy(float)
        elif key=='Attribute_C': arr=frame['Defects'].to_numpy(float)
        else: arr=(frame['Defects']/frame['Exposure']).to_numpy(float)
        summary.append({'مجموعه‌داده':LABEL.get(key,key),'تعداد مقادیر':len(arr),'میانگین':float(np.mean(arr)),'انحراف معیار':float(np.std(arr,ddof=1)),'کمینه':float(np.min(arr)),'بیشینه':float(np.max(arr))})
    st.dataframe(pd.DataFrame(summary),use_container_width=True,hide_index=True)
    st.caption('مقادیر مجموعه‌های وصفی، نسبت نامنطبق یا نرخ عیب به‌ازای واحد را نشان می‌دهند؛ بنابراین مقایسه میانگین آن‌ها با داده‌های اندازه‌گیری مستقیم، مقایسه هم‌واحد نیست.')
st.markdown(f"### {LABEL.get(ds,ds)}  ·  {chart}  ·  {phase}")
VALID=validate(DATA); status,msg=VALID[ds]
st.caption(f'وضعیت اعتبار داده: {status} {msg}')
if status=='غیرقابل تحلیل': st.error(msg); st.stop()
df=DATA[ds].copy()
try:
 if ds in ['Normal_Subgroup','Norma_Shift','Exponential','Weibull']:
    cols=[c for c in df.columns if str(c).startswith('X')]; allmat=df[cols].to_numpy(float); ids=df['Subgroup'].to_numpy(int); n=allmat.shape[1]
    if n<2:raise ValueError('اندازه زیرگروه کمتر از ۲ است.')
    if ds in ['Normal_Subgroup','Norma_Shift'] and chart!='S²' and n not in K:raise ValueError('ثابت‌های معتبر این نمودار برای n انتخابی موجود نیستند (دامنه ۲ تا ۱۰).')
    keep=np.array([i not in removed for i in ids]); mat=allmat[keep]; rid=ids[keep]
    if len(mat)<2:raise ValueError('حداقل دو زیرگروه باید باقی بماند.')
    means=mat.mean(1); ranges=np.ptp(mat,axis=1); ss=mat.std(1,ddof=1); vv=ss**2
    st.subheader('شاخص‌های کل داده و داده‌های باقی‌مانده')
    c1,c2=st.columns(2)
    for c,a,title in [(c1,allmat.ravel(),'کل اولیه'),(c2,mat.ravel(),'پس از حذف')]:
        c.markdown('**'+title+'**'); q=c.columns(4); q[0].metric('تعداد',len(a));q[1].metric('میانگین',f'{np.mean(a):.4f}');q[2].metric('انحراف معیار',f'{np.std(a,ddof=1):.4f}');q[3].metric('واریانس',f'{np.var(a,ddof=1):.4f}')
    nonnorm=ds in ['Exponential','Weibull']
    if nonnorm:
        dist,pars=fit_dist(mat.ravel(),ds)
        st.info('روش غیرنرمال: حدود کنترل با شبیه‌سازی از توزیع برازش‌شده محاسبه می‌شوند.')
        a,b=st.columns(2);a.metric('میانگین داده',f'{mat.mean():.4f}');b.metric('تعداد داده',mat.size)
        st.dataframe(pd.DataFrame([{'پارامتر':k,'برآورد':v} for k,v in pars.items() if isinstance(v,(int,float))]),use_container_width=True,hide_index=True)
        gof=stats.goodness_of_fit(stats.expon if ds=='Exponential' else stats.weibull_min,mat.ravel(),known_params={'loc':0},statistic='ks',n_mc_samples=499,random_state=1405)
        a,b=st.columns(2);a.metric('آماره آزمون کلموگروف–اسمیرنوف',f'{gof.statistic:.4f}');b.metric('مقدار احتمال بوت‌استرپ',f'{gof.pvalue:.4g}')
    else:
        if len(mat.ravel())>=8:
            nr=stats.normaltest(mat.ravel());a,b,c=st.columns(3);a.metric('آماره نرمالیت',f'{nr.statistic:.3f}');b.metric('مقدار احتمال (p-value)',f'{nr.pvalue:.4g}');c.metric('چولگی',f'{stats.skew(mat.ravel()):.3f}')
    A2,D3,D4,A3,B3,B4,c4,d2=K.get(n,(None,)*8)
    xcl=float(means.mean());rcl=float(ranges.mean());scl=float(ss.mean());vcl=float(vv.mean())
    if phase.startswith('فاز دوم') and not nonnorm:
        st.subheader('پارامترهای مرجع | فاز دوم')
        xcl=st.number_input('میانگین مرجع μ',value=xcl,format='%.6f')
        if chart in ['X̄-R','مقایسه X̄-R و X̄-S']:rcl=st.number_input('R̄ مرجع',min_value=.000001,value=max(rcl,.000001),format='%.6f')
        if chart in ['X̄-S','مقایسه X̄-R و X̄-S']:scl=st.number_input('S̄ مرجع',min_value=.000001,value=max(scl,.000001),format='%.6f')
        if chart=='S²':vcl=st.number_input('واریانس مرجع σ²',min_value=.000001,value=max(vcl,.000001),format='%.6f')
    stats_map={}
    if nonnorm:
        if phase.startswith('فاز دوم'):
            st.markdown('**پارامترهای توزیع مرجع**')
            if ds=='Exponential':
                ref_scale=st.number_input('میانگین مرجع توزیع نمایی',min_value=0.000001,value=float(mat.mean()),format='%.6f',key='exp_ref_scale')
                ref_dist=stats.expon(loc=0,scale=ref_scale)
            else:
                ref_shape=st.number_input('پارامتر شکل مرجع (k)',min_value=0.05,value=float(fit_dist(mat.ravel(),ds)[1]['شکل k']),format='%.5f',key='wei_ref_shape')
                ref_scale=st.number_input('پارامتر مقیاس مرجع (λ)',min_value=0.000001,value=float(fit_dist(mat.ravel(),ds)[1]['مقیاس λ']),format='%.5f',key='wei_ref_scale')
                ref_dist=stats.weibull_min(c=ref_shape,loc=0,scale=ref_scale)
            st.caption('حدود فاز دوم از توزیع مرجع واردشده محاسبه می‌شوند و با داده‌های پایش بازبرآورد نمی‌شوند.')
        else:
            ref_dist=None
        for nm,typ,vals in [('X̄','mean',means),('R','range',ranges),('S','std',ss),('S²','var',vv)]:
            if ref_dist is None:
                cl,lo,hi,pars=sim_limits(mat.ravel(),n,typ,ds)
            else:
                cl,lo,hi=sim_limits_from_distribution(ref_dist,n,typ)
            stats_map[nm]=(vals,cl,lo,hi)
        stats_map['X̄-S']=stats_map['X̄']
        st.caption('حدود کنترل بر اساس صدک‌های ۰٫۱۳۵٪ و ۹۹٫۸۶۵٪ توزیع آماره شبیه‌سازی‌شده محاسبه شده‌اند.')
    else:
        if chart in ['X̄-R','مقایسه X̄-R و X̄-S']:stats_map['X̄']=(means,xcl,xcl-A2*rcl,xcl+A2*rcl);stats_map['R']=(ranges,rcl,D3*rcl,D4*rcl)
        if chart in ['X̄-S','مقایسه X̄-R و X̄-S']:stats_map['X̄-S']=(means,xcl,xcl-A3*scl,xcl+A3*scl);stats_map['S']=(ss,scl,B3*scl,B4*scl)
        if chart=='S²':
            if s2m=='حدود احتمال کای‌دو':lo=max(0,vcl*stats.chi2.ppf(.00135,n-1)/(n-1));hi=vcl*stats.chi2.ppf(.99865,n-1)/(n-1)
            else:se=vcl*np.sqrt(2/(n-1));lo=max(0,vcl-3*se);hi=vcl+3*se
            stats_map['S²']=(vv,vcl,lo,hi)
    if chart=='X̄-R':keys=['X̄','R']
    elif chart=='X̄-S':keys=['X̄-S','S']
    elif chart=='S²':keys=['S²']
    else:keys=['X̄','R','X̄-S','S']
    flags=set();records=[];st.subheader('نمودارهای کنترل و حدود آن‌ها')
    for nm in keys:
        y,cl,lo,hi=stats_map[nm];sig=max((hi-lo)/6,1e-10);zz=None
        if nm=='S²' and s2m=='حدود احتمال کای‌دو' and not nonnorm: zz=stats.norm.ppf(np.clip(stats.chi2.cdf(y*(n-1)/cl,n-1),1e-12,1-1e-12))
        elif nonnorm:
            base_d=ref_dist if ref_dist is not None else fit_dist(mat.ravel(),ds)[0]; sm=base_d.rvs((50000,n),random_state=1405)
            fun={'X̄':np.mean,'X̄-S':np.mean,'R':np.ptp,'S':np.std,'S²':np.var}[nm]
            ref=np.sort(fun(sm,axis=1,**({'ddof':1} if nm in ('S','S²') else {})))
            zz=stats.norm.ppf((np.searchsorted(ref,y)+.5)/(len(ref)+1))
        enabled=we if nm in ['X̄','X̄-S','S²'] else (we[0],False,False,False)
        al=we_rules(y,cl,sig,enabled,out=(y<lo)|(y>hi),z=zz); f,bad=fig_chart(y,cl,lo,hi,nm,rid,al);st.plotly_chart(f,use_container_width=True);showlim(cl,lo,hi)
        for a in al:
            records.append({'شماره اصلی زیرگروه':int(rid[a['idx']]),'نمودار':nm,'قاعده':a['قاعده'],'شرح':a['شرح'],'مقدار آماره':a['مقدار آماره']})
            if a['قاعده']=='قاعده ۱':flags.add(int(rid[a['idx']]))
    track({f'{k} {t}':float(stats_map[k][i]) for k in keys for i,t in ((1,'CL'),(2,'LCL'),(3,'UCL'))})
    st.subheader('جدول آماره‌های محاسبه‌شده')
    st.dataframe(pd.DataFrame({'شماره اصلی':rid,'میانگین':means,'دامنه R':ranges,'انحراف معیار S':ss,'واریانس S²':vv}),use_container_width=True,hide_index=True)
    # نمودارهای پراکندگی برای بررسی رابطه میان شاخص‌های زیرگروهی
    sc1=go.Figure(go.Scatter(x=means,y=ranges,mode='markers+text',text=rid,textposition='top center',marker=dict(size=9,color='#0f766e'),name='زیرگروه'))
    sc1.update_layout(title='پراکندگی میانگین زیرگروه و دامنه (X̄ در برابر R)',xaxis_title='میانگین زیرگروه (X̄)',yaxis_title='دامنه زیرگروه (R)',template='plotly_white',height=330)
    st.plotly_chart(sc1,use_container_width=True)
    sc2=go.Figure(go.Scatter(x=means,y=ss,mode='markers+text',text=rid,textposition='top center',marker=dict(size=9,color='#2563eb'),name='زیرگروه'))
    sc2.update_layout(title='پراکندگی میانگین زیرگروه و انحراف معیار (X̄ در برابر S)',xaxis_title='میانگین زیرگروه (X̄)',yaxis_title='انحراف معیار زیرگروه (S)',template='plotly_white',height=330)
    st.plotly_chart(sc2,use_container_width=True)
    sc3=go.Figure(go.Scatter(x=means,y=vv,mode='markers',marker=dict(size=9,color='#8b5cf6'),name='زیرگروه'))
    sc3.update_layout(title='پراکندگی میانگین و واریانس زیرگروه‌ها',xaxis_title='میانگین زیرگروه (X̄)',yaxis_title='واریانس زیرگروه (S²)',template='plotly_white',height=330)
    st.plotly_chart(sc3,use_container_width=True)
    if records:st.dataframe(pd.DataFrame(records),use_container_width=True,hide_index=True)
    else:st.success('هشدار قاعده‌ای ثبت نشد.')
    if phase.startswith('فاز اول'):
        st.subheader('حذف دستی فقط از میان نقاط خارج از حدود – فاز اول')
        chosen=st.multiselect('زیرگروه‌های خارج از حدود برای حذف',sorted(flags))
        reason=st.text_input('علت قابل انتساب و شواهد حذف',placeholder='خرابی دستگاه، تغییر مواد اولیه، خطای اندازه‌گیری...')
        if st.button('تأیید حذف و محاسبه مجدد',disabled=not chosen or not reason.strip()):
            for sid in chosen:
                row=df.loc[df.Subgroup==sid].iloc[0];log.append({'شماره اصلی':sid,'مقادیر خام':str(row.to_dict()),'علت و شواهد':reason,'مرحله':len(log)+1})
            st.session_state['removed']=sorted(removed.union(chosen));st.session_state['log']=log;st.rerun()
    if removed:st.info(f'حذف‌شده: {sorted(removed)} | باقی‌مانده: {len(mat)} از {len(allmat)}');st.dataframe(pd.DataFrame(log),use_container_width=True,hide_index=True)
    if not nonnorm:
        st.subheader('مقایسه روش‌های محاسبه S²')
        l1=max(0,vcl*stats.chi2.ppf(.00135,n-1)/(n-1));u1=vcl*stats.chi2.ppf(.99865,n-1)/(n-1);se=vcl*np.sqrt(2/(n-1));l2=max(0,vcl-3*se);u2=vcl+3*se
        st.dataframe(pd.DataFrame([{'روش':'حدود احتمال کای‌دو','CL':vcl,'LCL':l1,'UCL':u1,'هشدار':int(((vv<l1)|(vv>u1)).sum())},{'روش':'تقریب سه‌سیگما','CL':vcl,'LCL':l2,'UCL':u2,'هشدار':int(((vv<l2)|(vv>u2)).sum())}]),use_container_width=True,hide_index=True)
    actions(records,'شماره اصلی زیرگروه',None,ctx)
    nm=keys[0];y,cl,lo,hi=stats_map[nm];sig=max((hi-lo)/6,1e-9)
    def make(d):
        if nm=='S²': return lambda r,size: vcl*(1+d)**2*r.chisquare(n-1,size)/(n-1)
        if nonnorm:
            bd=ref_dist if ref_dist is not None else fit_dist(mat.ravel(),ds)[0]
            pool=bd.rvs((100000,n),random_state=11).mean(1)
            return lambda r,size: r.choice(pool,size)+d*pool.std()
        return lambda r,size: cl+sig*(r.standard_normal(size)+d)
    zf=None
    if nm=='S²' and s2m=='حدود احتمال کای‌دو' and not nonnorm: zf=lambda v: stats.norm.ppf(np.clip(stats.chi2.cdf(v*(n-1)/vcl,n-1),1e-12,1-1e-12))
    arl_section(make,cl,sig,lo,hi,we,ctx,'افزایش نسبی σ (۱ یعنی دو برابر)' if nm=='S²' else 'جابه‌جایی میانگین (بر حسب σ آماره)',zf)
 elif ds=='Individual_Normal':
    yall=df.Value.to_numpy(float);ids=df.Observation.to_numpy(int);keep=np.array([i not in removed for i in ids]);y=yall[keep];rid=ids[keep]
    if len(y)<3:raise ValueError('حداقل سه مشاهده لازم است.')
    mr=abs(np.diff(y));xcl=float(y.mean());mcl=float(mr.mean())
    if phase.startswith('فاز دوم'):xcl=st.number_input('μ مرجع',value=xcl);mcl=st.number_input('MR مرجع',min_value=.000001,value=max(mcl,.000001))
    allrec=[];flag=set()
    for nm,v,cl,lo,hi,labs in [('I',y,xcl,xcl-2.66*mcl,xcl+2.66*mcl,rid),('MR',mr,mcl,0,3.267*mcl,rid[1:])]:
        sig=max((hi-lo)/6,1e-9);al=we_rules(v,cl,sig,we if nm=='I' else (we[0],False,False,False));f,b=fig_chart(v,cl,lo,hi,nm,labs,al);st.plotly_chart(f,use_container_width=True);showlim(cl,lo,hi)
        for a in al:
            allrec.append({'شماره مشاهده اصلی':int(labs[a['idx']]),'نمودار':nm,'قاعده':a['قاعده'],'شرح':a['شرح']})
            if a['قاعده']=='قاعده ۱':flag.add(int(labs[a['idx']]))
    actions(allrec,'شماره مشاهده اصلی',None,ctx)
    arl_section(lambda d:(lambda r,size:xcl+mcl/1.128*(r.standard_normal(size)+d)),xcl,mcl*2.66/3,xcl-2.66*mcl,xcl+2.66*mcl,we,ctx,'جابه‌جایی میانگین (σ)')
    st.metric('تعداد مشاهدات باقی‌مانده',len(y))
    if allrec:st.dataframe(pd.DataFrame(allrec),use_container_width=True,hide_index=True)
    if phase.startswith('فاز اول'):
        chosen=st.multiselect('مشاهدات خارج از حدود برای حذف',sorted(flag));reason=st.text_input('علت قابل انتساب حذف')
        if st.button('تأیید حذف مشاهدات',disabled=not chosen or not reason.strip()):
            log += [{'شماره مشاهده اصلی':i,'مقدار مشاهده':float(yall[np.where(ids==i)[0][0]]),'نمودار':'I-MR','علت و شواهد':reason} for i in chosen];st.session_state['removed']=sorted(removed.union(chosen));st.session_state['log']=log;st.rerun()
 else:
    if ds=='Attribute_PNP':
        ids=df.Sample.to_numpy(int);n=df.Sample_Size.to_numpy(float);d=df.Nonconforming.to_numpy(float)
        if np.any(n<=0) or np.any(d<0) or np.any(d>n):raise ValueError('اندازه نمونه باید مثبت و تعداد نامنطبق بین صفر و n باشد.')
        eligible=np.ones(len(ids),bool)
        if chart=='np':
            vals,cnt=np.unique(n,return_counts=True);mode=vals[np.argmax(cnt)];eligible=n==mode;st.info(f'np فقط روی زیرمجموعه اندازه ثابت n={mode:g} اجرا می‌شود؛ {eligible.sum()} نمونه از {len(n)} نمونه.')
        keep=np.array([(i not in removed) and eligible[j] for j,i in enumerate(ids)]);rid=ids[keep];nn=n[keep];dd=d[keep]
        if len(rid)==0:raise ValueError('هیچ نمونه‌ای برای تحلیل باقی نمانده است.')
        pbar=float(dd.sum()/nn.sum())
        if phase.startswith('فاز دوم'):pbar=st.number_input('نسبت نامنطبق مرجع p₀',min_value=.000001,max_value=.999999,value=pbar)
        pi=dd/nn;se=np.sqrt(pbar*(1-pbar)/nn)
        if chart=='np':cl=float(nn[0]*pbar);s=np.sqrt(nn[0]*pbar*(1-pbar));lo=max(0,cl-3*s);hi=cl+3*s;v=dd;yl='تعداد نامنطبق'
        elif chart=='p':cl=pbar;lo=np.maximum(0,pbar-3*se);hi=np.minimum(1,pbar+3*se);v=pi;yl='نسبت نامنطبق'
        else:cl=0.;v=(pi-pbar)/se;lo=np.full(len(v),-3.);hi=np.full(len(v),3.);yl='آماره استانداردشده (Z)'
        if chart=='p استانداردشده':lo=-3;hi=3
        if chart=='p':
            f,bad=fig_variable_chart(rid,v,cl,lo,hi,'نمودار نسبت اقلام نامنطبق (p)','نسبت نامنطبق');st.plotly_chart(f,use_container_width=True);showlim(cl,float(np.min(lo)),float(np.max(hi)))
        else:
            bad=(v<lo)|(v>hi);f,bad=fig_chart(v,cl,float(np.min(lo)) if np.ndim(lo) else lo,float(np.max(hi)) if np.ndim(hi) else hi,chart,rid);st.plotly_chart(f,use_container_width=True);showlim(cl,float(np.min(lo)) if np.ndim(lo) else lo,float(np.max(hi)) if np.ndim(hi) else hi)
        st.dataframe(pd.DataFrame({'شماره نمونه':rid,'n':nn,'نامنطبق':dd,'pᵢ':pi,'Zᵢ (استانداردشده)':(pi-pbar)/se,'LCLᵢ':np.broadcast_to(lo,len(rid)),'UCLᵢ':np.broadcast_to(hi,len(rid))}),use_container_width=True,hide_index=True)
        if chart in ['p','np','p استانداردشده']:
            nref=int(round(nn.mean()));center=nref*pbar;sd=np.sqrt(nref*pbar*(1-pbar));lc=max(0,math.ceil(center-3*sd));uc=min(nref,math.floor(center+3*sd));grid=np.linspace(0,min(.5,max(.2,pbar*4)),100);oc=[stats.binom.cdf(uc,nref,q)-stats.binom.cdf(lc-1,nref,q) for q in grid]
            of=go.Figure(go.Scatter(x=grid,y=oc,mode='lines'));of.update_layout(title='منحنی OC (تقریب بر مبنای اندازه نمونه متوسط)',xaxis_title='نسبت واقعی اقلام نامنطبق',yaxis_title='احتمال عدم صدور هشدار',template='plotly_white',height=330);st.plotly_chart(of,use_container_width=True)
            alt=st.slider('نسبت جایگزین برای ARL₁',.001,.5,min(.2,max(.02,pbar*2)),.001);ps0=1-(stats.binom.cdf(uc,nref,pbar)-stats.binom.cdf(lc-1,nref,pbar));ps1=1-(stats.binom.cdf(uc,nref,alt)-stats.binom.cdf(lc-1,nref,alt));a,b=st.columns(2);a.metric('ARL₀ تحلیلی تک‌نمونه‌ای',f'{1/max(ps0,1e-12):.2f}');b.metric('ARL₁ تحلیلی',f'{1/max(ps1,1e-12):.2f}')
        attr_alerts(pi,(pi-pbar)/se,rid,we,'p',ctx)
        nr=int(round(nn.mean())); s0=np.sqrt(pbar*(1-pbar)/nr)
        arl_section(lambda d:(lambda r,size:r.binomial(nr,min(.999,pbar+d*s0),size)/nr),pbar,s0,max(0,pbar-3*s0),min(1,pbar+3*s0),we,ctx+'a','تغییر p (بر حسب σ، n متوسط)')
        if phase.startswith('فاز اول'):
            flag=rid[bad] if len(bad)==len(rid) else [];chosen=st.multiselect('نمونه‌های خارج از حدود برای حذف',list(map(int,flag)));reason=st.text_input('علت قابل انتساب حذف نمونه')
            if st.button('تأیید حذف نمونه‌ها',disabled=not chosen or not reason.strip()):log += [{'شماره نمونه اصلی':i,'اندازه نمونه':float(df.loc[df.Sample==i,'Sample_Size'].iloc[0]),'تعداد نامنطبق':float(df.loc[df.Sample==i,'Nonconforming'].iloc[0]),'علت و شواهد':reason} for i in chosen];st.session_state['removed']=sorted(removed.union(chosen));st.session_state['log']=log;st.rerun()
    elif ds=='Attribute_C':
        ids=df.Inspection_Unit.to_numpy(int);d=df.Defects.to_numpy(float);keep=np.array([i not in removed for i in ids]);rid=ids[keep];v=d[keep];cl=float(v.mean())
        if phase.startswith('فاز دوم'):cl=st.number_input('c̄ مرجع',min_value=.000001,value=cl)
        lo=max(0,cl-3*np.sqrt(cl));hi=cl+3*np.sqrt(cl);f,bad=fig_chart(v,cl,lo,hi,'نمودار تعداد عیوب (c)',rid);st.plotly_chart(f,use_container_width=True);showlim(cl,lo,hi)
        attr_alerts(v,(v-cl)/np.sqrt(cl),rid,we,'c',ctx)
        arl_section(lambda d:(lambda r,size:r.poisson(cl+d*np.sqrt(cl),size)),cl,np.sqrt(cl),lo,hi,we,ctx+'a','تغییر c (بر حسب σ)')
        alt=st.number_input('میانگین عیب جایگزین برای ARL₁',min_value=.001,value=max(.1,cl*1.5));l=max(0,math.ceil(cl-3*np.sqrt(cl)));u=math.floor(cl+3*np.sqrt(cl));ps0=1-(stats.poisson.cdf(u,cl)-stats.poisson.cdf(l-1,cl));ps1=1-(stats.poisson.cdf(u,alt)-stats.poisson.cdf(l-1,alt));a,b=st.columns(2);a.metric('ARL₀ پواسون',f'{1/max(ps0,1e-12):.2f}');b.metric('ARL₁ پواسون',f'{1/max(ps1,1e-12):.2f}')
        lam_grid=np.linspace(max(0.01,cl*0.25),max(cl*3,cl+2),100)
        oc_vals=[stats.poisson.cdf(u,lam)-stats.poisson.cdf(l-1,lam) for lam in lam_grid]
        ocf=go.Figure(go.Scatter(x=lam_grid,y=oc_vals,mode='lines',line=dict(color='#0f766e',width=3)))
        ocf.update_layout(title='منحنی مشخصه عملکرد (OC) نمودار c',xaxis_title='میانگین واقعی تعداد عیوب',yaxis_title='احتمال عدم صدور هشدار',yaxis=dict(range=[0,1]),template='plotly_white',height=320)
        st.plotly_chart(ocf,use_container_width=True)
        if phase.startswith('فاز اول'):
            chosen=st.multiselect('واحدهای خارج از حدود برای حذف',list(map(int,rid[bad])));reason=st.text_input('علت حذف')
            if st.button('تأیید حذف واحدها',disabled=not chosen or not reason.strip()):log += [{'شماره واحد بازرسی':i,'تعداد عیب':float(df.loc[df.Inspection_Unit==i,'Defects'].iloc[0]),'علت و شواهد':reason} for i in chosen];st.session_state['removed']=sorted(removed.union(chosen));st.session_state['log']=log;st.rerun()
    else:
        ids=df.Sample.to_numpy(int);e=df.Exposure.to_numpy(float);d=df.Defects.to_numpy(float)
        if np.any(e<=0) or np.any(d<0):raise ValueError('میزان مواجهه باید مثبت و تعداد عیوب نامنفی باشد.')
        keep=np.array([i not in removed for i in ids]);rid=ids[keep];ee=e[keep];dd=d[keep];v=dd/ee;cl=float(dd.sum()/ee.sum())
        if phase.startswith('فاز دوم'):cl=st.number_input('ū مرجع',min_value=.000001,value=cl)
        se=np.sqrt(cl/ee);lo=np.maximum(0,cl-3*se);hi=cl+3*se;f,bad=fig_variable_chart(rid,v,cl,lo,hi,'نمودار عیب به‌ازای واحد (u)','عیب به‌ازای واحد');st.plotly_chart(f,use_container_width=True);showlim(cl,float(lo.min()),float(hi.max()));st.dataframe(pd.DataFrame({'شماره نمونه':rid,'میزان مواجهه':ee,'تعداد عیوب':dd,'uᵢ':v,'LCLᵢ':lo,'UCLᵢ':hi}),use_container_width=True,hide_index=True)
        attr_alerts(v,(v-cl)/se,rid,we,'c',ctx)
        em=ee.mean(); su=np.sqrt(cl/em)
        arl_section(lambda d:(lambda r,size:r.poisson((cl+d*su)*em,size)/em),cl,su,max(0,cl-3*su),cl+3*su,we,ctx+'a','تغییر u (بر حسب σ، مواجهه متوسط)')
        alt=st.number_input('میانگین عیب جایگزین در واحد مرجع',min_value=.001,value=max(.1,cl*1.5));lam0=cl*ee.mean();lam1=alt*ee.mean();l=max(0,math.ceil(lam0-3*np.sqrt(lam0)));u=math.floor(lam0+3*np.sqrt(lam0));ps0=1-(stats.poisson.cdf(u,lam0)-stats.poisson.cdf(l-1,lam0));ps1=1-(stats.poisson.cdf(u,lam1)-stats.poisson.cdf(l-1,lam1));a,b=st.columns(2);a.metric('ARL₀ تقریبی',f'{1/max(ps0,1e-12):.2f}');b.metric('ARL₁ تقریبی',f'{1/max(ps1,1e-12):.2f}')
        lam_grid=np.linspace(max(0.01,cl*0.25),max(cl*3,cl+2),100)
        # احتمال عدم هشدار با حدود متناظر با مواجهه مرجع متوسط
        nref=float(ee.mean());lam_ref=cl*nref;low_ref=max(0,math.ceil(lam_ref-3*np.sqrt(lam_ref)));up_ref=math.floor(lam_ref+3*np.sqrt(lam_ref))
        oc_vals=[stats.poisson.cdf(up_ref,rate*nref)-stats.poisson.cdf(low_ref-1,rate*nref) for rate in lam_grid]
        ocf=go.Figure(go.Scatter(x=lam_grid,y=oc_vals,mode='lines',line=dict(color='#0f766e',width=3)))
        ocf.update_layout(title='منحنی مشخصه عملکرد (OC) نمودار u',xaxis_title='نرخ واقعی عیب به‌ازای واحد',yaxis_title='احتمال عدم صدور هشدار',yaxis=dict(range=[0,1]),template='plotly_white',height=320)
        st.plotly_chart(ocf,use_container_width=True)
        if phase.startswith('فاز اول'):
            chosen=st.multiselect('نمونه‌های خارج از حدود برای حذف',list(map(int,rid[(v<lo)|(v>hi)])));reason=st.text_input('علت حذف نمونه')
            if st.button('تأیید حذف نمونه‌ها',disabled=not chosen or not reason.strip()):log += [{'شماره نمونه اصلی':i,'میزان مواجهه':float(df.loc[df.Sample==i,'Exposure'].iloc[0]),'تعداد عیوب':float(df.loc[df.Sample==i,'Defects'].iloc[0]),'علت و شواهد':reason} for i in chosen];st.session_state['removed']=sorted(removed.union(chosen));st.session_state['log']=log;st.rerun()
except ValueError as e:
    st.error(f'ورودی یا داده نامعتبر است: {e}');st.stop()
except Exception:
    st.error('تحلیل انجام نشد؛ داده و پارامترهای واردشده را بررسی کنید.');st.stop()

st.markdown('---')
pareto(DATA)
with st.expander('چارچوب علت‌ومعلول (۶M)'):
    cs=st.columns(3)
    for i,k in enumerate(['نیروی انسانی','ماشین‌آلات','مواد','روش','اندازه‌گیری','محیط']):cs[i%3].text_area(k,key='cause_'+k)
if st.session_state.get('log'):
    st.subheader('سوابق حذف')
    ld=pd.DataFrame(st.session_state['log']);st.dataframe(ld,use_container_width=True,hide_index=True);st.download_button('دریافت سوابق حذف CSV',ld.to_csv(index=False).encode('utf-8-sig'),'سوابق_حذف_SQC.csv','text/csv')
    if st.button('بازگردانی همه داده‌ها و پاک‌کردن سوابق'):st.session_state['removed']=[];st.session_state['log']=[];st.rerun()
with st.expander('تعریف قواعد Western Electric و محدودیت‌ها'):
    st.markdown('''- قاعده ۱: یک نقطه خارج از حدود ۳σ.
- قاعده ۲: حداقل دو از سه نقطه در یک سمت و در ناحیه A یا فراتر (≥۲σ).
- قاعده ۳: حداقل چهار از پنج نقطه در یک سمت و در ناحیه B یا فراتر (≥۱σ).
- قاعده ۴: هشت نقطه متوالی در یک سمت خط مرکزی.
- نواحی A، B و C به‌ترتیب ۲–۳σ، ۱–۲σ و ۰–۱σ هستند. فعال‌کردن قواعد چندنقطه‌ای احتمال هشدار کاذب را افزایش می‌دهد.
- برای داده‌های نمایی و وایبول، حدود کنترل از توزیع برازش‌شده و شبیه‌سازی پارامتری به‌دست می‌آیند.
- ARL نمودارهای کمی با شبیه‌سازی مونت‌کارلو و ARL نمودارهای وصفی با توزیع‌های دوجمله‌ای یا پواسون برآورد می‌شود.
- منحنی OC نمودار p بر مبنای اندازه نمونه متوسط محاسبه می‌شود؛ برای نمودار u نیز مواجهه مرجع متوسط به‌کار می‌رود.
- فایل اکسل نوع عیب ندارد؛ پارتوی واقعی تنها پس از ورود داده تفکیکی واقعی قابل تولید است.
- در فاز اول حذف فقط با انتخاب و تأیید کاربر انجام می‌شود؛ داده خام تغییر نمی‌کند. در فاز دوم حدود بر اساس پارامترهای مرجع تعیین می‌شوند.
- ضرایب نمودارهای نرمال زیرگروهی برای اندازه زیرگروه‌های ۲ تا ۱۰ تعریف شده‌اند.''')
st.caption('داشبورد کنترل کیفیت آماری  |  منبع داده: فایل اکسل تمرین')
