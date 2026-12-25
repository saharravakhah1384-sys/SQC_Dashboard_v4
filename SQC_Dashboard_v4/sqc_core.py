import numpy as np, pandas as pd, streamlit as st
from scipy import stats
NAMES=['قاعده ۱','قاعده ۲','قاعده ۳','قاعده ۴']
SPEC=[(3,1,1),(2,3,2),(1,5,4),(0,8,8)]  # (sigma, window, needed)

def we_rules(y,cl,sig,enabled,out=None,z=None):
    y=np.asarray(y,float); z=(y-cl)/max(sig,1e-12) if z is None else np.asarray(z,float)
    res={}
    def add(i,r):
        res[(i,r)]={'idx':i,'مقدار آماره':float(y[i]),'Z':float(z[i]),'قاعده':NAMES[r],'شرح':['خارج از حدود ۳σ','۲ از ۳ در ناحیه A','۴ از ۵ در ناحیه B','۸ نقطه در یک سمت'][r]}
    if enabled[0]:
        for i in np.where(np.abs(z)>3 if out is None else out)[0]: add(int(i),0)
    for r in (1,2,3):
        if not enabled[r]: continue
        k,w,m=SPEC[r]
        for i in range(len(z)-w+1):
            for s in (1,-1):
                hit=s*z[i:i+w]>k
                if hit.sum()>=m:
                    for j in np.where(hit)[0]: add(i+int(j),r)
    return list(res.values())

def arl(sampler,cl,sig,lo,hi,we,reps,seed=1405,cap=100000,z_of=None):
    rng=np.random.default_rng(seed); run=np.full(reps,cap); act=np.arange(reps)
    tail=np.zeros((reps,7)); done=0; B=100
    while len(act) and done<cap:
        y=sampler(rng,(len(act),B)); z=z_of(y) if z_of else (y-cl)/sig
        full=np.concatenate([tail,z],1); sign=np.zeros(z.shape,bool)
        if we[0]: sign|=(y<lo)|(y>hi)
        for r in (1,2,3):
            if not we[r]: continue
            k,w,m=SPEC[r]
            for s in (1,-1):
                c=np.concatenate([np.zeros((len(act),1)),np.cumsum(s*full>k,1)],1)
                sign|=(c[:,8:]-c[:,8-w:-w])>=m
        hit=sign.any(1); run[act[hit]]=done+sign[hit].argmax(1)+1
        tail=full[~hit,-7:]; act=act[~hit]; done+=B
    return run.mean(), run.std(ddof=1)/np.sqrt(reps), len(act)

def arl_section(make,cl,sig,lo,hi,we,key,label,z_of=None):
    st.subheader('ARL: تحلیلی در برابر شبیه‌سازی')
    if not any(we): st.warning('هیچ قاعده‌ای فعال نیست.'); return
    reps=st.number_input('تعداد تکرار',500,20000,3000,500,key=key+'r'); d=st.number_input(label,0.0,3.0,1.0,0.25,key=key+'d')
    if not st.button('محاسبه ARL',key=key+'b'): return
    rows=[]
    for x in sorted({0.0,0.5,1.0,2.0,float(d)}):
        s=make(x); probe=s(np.random.default_rng(7),(400000,))
        p=float(((probe<lo)|(probe>hi)).mean())
        for name,rules in [('فقط قاعده ۱',(True,False,False,False)),('قواعد فعال',we)]:
            m,se,c=arl(s,cl,sig,lo,hi,rules,int(reps),z_of=z_of)
            rows.append({'تغییر':x,'روش':name,'ARL شبیه‌سازی':m,'خطای استاندارد':se,'بازه ۹۵٪':f'{m-1.96*se:.1f} – {m+1.96*se:.1f}','1/p (فقط قاعده ۱)':(1/p if p>0 else np.inf) if name=='فقط قاعده ۱' else None,'سانسورشده':c})
    t=pd.DataFrame(rows); st.dataframe(t,hide_index=True); st.line_chart(t.pivot(index='تغییر',columns='روش',values='ARL شبیه‌سازی'))
    st.caption('بذر ثابت ۱۴۰۵؛ تغییر=۰ همان ARL₀ است. p با ۴۰۰هزار نمونه برآورد شده. حدود ثابت فرض شده‌اند (خطای برآورد پارامترها لحاظ نمی‌شود).')

TIPS={'loc':('تغییر تنظیم دستگاه، مواد اولیه، اپراتور','تنظیمات، بچ مواد و کالیبراسیون را بررسی کنید','تنظیم مجدد و استانداردسازی راه‌اندازی'),
'spread':('فرسودگی، ناپایداری مواد، خطای اندازه‌گیری','تکرارپذیری ابزار و ثبات شرایط را بررسی کنید','تعمیر پیشگیرانه و آموزش روش کار'),
'p':('بچ معیوب، تغییر معیار پذیرش، آموزش ناکافی','اقلام نامنطبق را بر حسب بچ و شیفت تفکیک کنید','اصلاح دستورالعمل بازرسی و کنترل ورودی'),
'c':('آلودگی محیط، فرسودگی ابزار، تغییر روش','محل و نوع عیوب واحد هشداردهنده را ثبت کنید','نظافت، تعویض ابزار و خطاناپذیرسازی')}
def actions(records,idcol,kind,key):
    if not records: return
    st.markdown('**اقدام اصلاحی** (علل، احتمالی‌اند و قطعی نیستند)')
    g=pd.DataFrame(records).groupby(['نمودار','قاعده','شرح'])[idcol].apply(lambda s:', '.join(map(str,sorted(set(s))))).reset_index()
    ks=[kind or ('spread' if n in ('R','S','S²','MR') else 'loc') for n in g['نمودار']]
    for i,c in enumerate(['علل قابل بررسی','بررسی پیشنهادی','اقدام پیشنهادی']): g[c]=[TIPS[k][i] for k in ks]
    g['مفهوم']=np.where(g['قاعده']=='قاعده ۱','انحراف ناگهانی','الگوی غیرتصادفی/تغییر پایدار')
    g['اقدام انجام‌شده']='';g['مسئول']='';g['وضعیت']='باز'
    e=st.data_editor(g,key=key+str(len(g)),hide_index=True,column_config={'وضعیت':st.column_config.SelectboxColumn(options=['باز','در حال انجام','بسته'])})
    st.download_button('دریافت اقدامات CSV',e.to_csv(index=False).encode('utf-8-sig'),'actions.csv',key=key+'dl')

def attr_alerts(y,z,ids,we,kind,key):
    rec=[{'نمودار':kind,'شماره':int(ids[a['idx']]),**{k:a[k] for k in ('قاعده','شرح','Z')}} for a in we_rules(y,0,1,we,z=z)]
    st.markdown('**هشدارهای Western Electric (بر حسب Z)**')
    if rec: st.dataframe(pd.DataFrame(rec),hide_index=True); actions(rec,'شماره',kind,key)
    else: st.success('هشداری ثبت نشد.')

def validate(data):
    need={'Attribute_PNP':['Sample','Sample_Size','Nonconforming'],'Attribute_C':['Inspection_Unit','Defects'],'Attribute_U':['Sample','Exposure','Defects'],'Individual_Normal':['Observation','Value']}
    out={}
    for k,f in data.items():
        cols=need.get(k,['Subgroup']+[c for c in f if str(c).startswith('X')]); err=[];warn=[]
        if any(c not in f for c in cols) or len(cols)<2: err.append('ستون موردنیاز وجود ندارد')
        else:
            a=f[cols].apply(pd.to_numeric,errors='coerce')
            if a.isna().any().any(): err.append('داده خالی یا غیرعددی')
            if a[cols[0]].duplicated().any(): err.append('شماره نمونه تکراری')
            if k in ('Exponential','Weibull') and (a[cols[1:]]<=0).any().any(): err.append('مقدار غیرمثبت')
            if k.startswith('Attribute') and (a[cols[1:]]<0).any().any(): err.append('مقدار منفی')
            for c in ('Sample_Size','Exposure'):
                if c in cols and (a[c]<=0).any(): err.append('اندازه/مواجهه غیرمثبت')
            if len(a)<20: warn.append('کمتر از ۲۰ نمونه')
        out[k]=('غیرقابل تحلیل' if err else 'نیازمند بررسی' if warn else 'معتبر','، '.join(err+warn))
    return out

def pareto(data):
    st.subheader('تحلیل پارتو (از داده اکسل)')
    opts={k:v for k,v in [('c: عیوب هر واحد','Attribute_C'),('u: نرخ عیب','Attribute_U'),('u: تعداد عیب','Attribute_U'),('np: تعداد نامنطبق','Attribute_PNP'),('p: درصد نامنطبق','Attribute_PNP')] if v in data}
    k=st.selectbox('نوع تحلیل',list(opts)); f=data[opts[k]]; idc=f.columns[0]
    st.info('فایل، نوع عیب ندارد؛ پارتوی انواع عیب قابل استخراج نیست. پارتوی زیر بر اساس نمونه‌ها/واحدهاست.')
    a,b=st.slider('بازه نمونه‌ها',int(f[idc].min()),int(f[idc].max()),(int(f[idc].min()),int(f[idc].max())))
    f=f[f[idc].between(a,b)]
    v=f['Defects']/f['Exposure'] if k=='u: نرخ عیب' else 100*f['Nonconforming']/f['Sample_Size'] if k.startswith('p') else f['Nonconforming' if k.startswith('np') else 'Defects']
    _plot(pd.DataFrame({'گروه':f[idc].astype(int).astype(str),'مقدار':v}))
    if k in ('u: نرخ عیب','p: درصد نامنطبق'): st.caption('در حالت نرخ/درصد، «سهم» و تجمعی نسبت به مجموع نرخ‌ها هستند.')
    with st.expander('دسته‌بندی دستی انواع عیب (جدا از داده اکسل)'):
        e=st.data_editor(pd.DataFrame({'گروه':[''],'مقدار':[0]}),num_rows='dynamic',key='manual')
        e['مقدار']=pd.to_numeric(e['مقدار'],errors='coerce'); e=e[(e['گروه'].fillna('').str.strip()!='')&(e['مقدار']>0)]
        if len(e): st.warning('داده دستی کاربر'); _plot(e)

def _plot(t):
    import plotly.graph_objects as go
    t=t.sort_values('مقدار',ascending=False)
    if t['مقدار'].sum()<=0: st.info('داده‌ای برای نمایش نیست.'); return
    t['درصد']=100*t['مقدار']/t['مقدار'].sum(); t['تجمعی']=t['درصد'].cumsum()
    g=go.Figure([go.Bar(x=t['گروه'],y=t['مقدار'],name='مقدار'),go.Scatter(x=t['گروه'],y=t['تجمعی'],name='درصد تجمعی',yaxis='y2')])
    g.update_layout(xaxis_type='category',yaxis2=dict(overlaying='y',side='right',range=[0,105]))
    st.plotly_chart(g); st.dataframe(t,hide_index=True)
