import os, io, re, math, json, uuid, hashlib
from urllib.parse import quote_plus
from html import escape
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import streamlit as st
import pandas as pd
from calculations import (money, line_amount, tax_summary, estimate_total, calculate_volume, beam, deviation, resource_rate, progress, material_usage, local_audit, nonnegative)
from gemini_audit import audit, list_models, fingerprint, AuditError
import plotly.graph_objects as go
from pypdf import PdfReader

st.set_page_config(page_title="СтройНорм AI · инженерная среда",page_icon="🏗️",layout="wide",initial_sidebar_state="expanded")
PAGES=['Обзор','Инженерный калькулятор','Балка и прогиб','Контроль отклонений','ВОР и смета','Нормативы и ИИ','Выполнение работ','Учёт материалов','Калькулятор расценок','Импорт сметы','Актирование','Реестр ИД','Дефектные акты','Сравнение КП','График и бюджет','Архив проекта']
ICONS=['⌂','▧','⌁','⊕','▤','✦','◷','▦','₸','⇧','▣','▥','◇','⇄','▰','↧']
st.markdown('''<style>
:root {--ink:#172a35;--muted:#647780;--accent:#c65a32;--nav:#172a35;--paper:#f5f5f0;}
.stApp {background:var(--paper);color:var(--ink);font-family: "Inter","Segoe UI",Arial,sans-serif;}
[data-testid="stHeader"] {background:#f5f5f0;}
[data-testid="stSidebar"] {background:var(--nav);border-right:1px solid #263b45;}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] h3,[data-testid="stSidebar"] summary {color:#e1eaeb;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {color:#9fb4b9;}
[data-testid="stSidebar"] button {background:transparent; border:1px solid transparent;color:#dfe8e8; width:100%; justify-content:flex-start; border-radius:8px;min-height:35px;padding:4px 10px;}
[data-testid="stSidebar"] button p {color:inherit;text-align:left;font-size:13px;}
[data-testid="stSidebar"] button:hover {border-color:#66838b;background:#29434e;color:#fff;}
[data-testid="stSidebar"] button[kind="primary"] {background:#d5653e;color:#fff;font-weight:700;}
[data-testid="stSidebar"] [data-baseweb="input"] input {color:#172a35;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:0.45rem;}
.stApp h1,.stApp h2,.stApp h3 {letter-spacing:-.035em;font-weight:720;color:#172a35;}
.stApp [data-testid="stCaptionContainer"] p {color:#647780;}
.block-container {max-width:1480px;padding:2.6rem 3.2rem 4rem;}
[data-testid="stMetric"] {background:#fff;border:1px solid #dde2df;border-radius:12px;padding:16px 18px;min-height:98px;box-shadow:0 3px 10px #152a3506;}
[data-testid="stMetricValue"] {color:#172a35;font-variant-numeric:tabular-nums;font-size:clamp(1.2rem,2.4vw,2rem);font-weight:670;}
[data-testid="stMetricLabel"] p {color:#647780;font-size:.8rem;}
.stButton button,.stDownloadButton button,[data-testid="stFormSubmitButton"] button {border-radius:8px;border:1px solid #d1d9d8;min-height:40px;font-weight:600;}
.stButton button[kind="primary"],[data-testid="stFormSubmitButton"] button[kind="primary"] {background:#c65a32;border-color:#c65a32;color:white;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#dce3e1;border-radius:12px;background:white;}
.hero {position:relative;overflow:hidden;background:#172a35;color:#f5f5f0;border-radius:18px;padding:36px 38px;min-height:220px;margin-bottom:10px;}
.hero:before {content:"";position:absolute;inset:0;background:linear-gradient(90deg,transparent,#738b8b0c),repeating-linear-gradient(0deg,transparent,transparent 31px,#ffffff0c 31px,#ffffff0c 32px),repeating-linear-gradient(90deg,transparent,transparent 31px,#ffffff0c 31px,#ffffff0c 32px);pointer-events:none;}
.hero h1 {position:relative;color:#fff;font-size:clamp(2rem,4.5vw,3.65rem);line-height:1.05;max-width:72%;margin:0 0 14px;}
.hero p {position:relative;color:#b7c9cb;max-width:66%;font-size:15px;margin:0;}
.hero .mark {position:absolute;right:9%;top:29%;width:110px;height:110px;border:2px solid #df805a;transform:rotate(-30deg) skew(15deg);box-shadow:18px 18px 0 -2px #172a35,18px 18px 0 0 #b3c8ca55,36px 36px 0 -2px #172a35,36px 36px 0 0 #b3c8ca35;}
.hero .mark:before,.hero .mark:after {content:"";position:absolute;background:#df805a;opacity:.7;}
.hero .mark:before {left:50%;top:0;width:1px;height:100%;}
.hero .mark:after {top:50%;left:0;height:1px;width:100%;}
.brand {color:white;font-size:24px;font-weight:780;letter-spacing:-1.2px;line-height:1.1;}
.brand span {color:#ec8b68;}
.brand-sub {font-size:12px;color:#a4b8bd;margin-top:4px;}
.nav-label {font-size:11px;color:#9fb4b9;letter-spacing:.06em;font-weight:650;margin:12px 0 0;}
.pagecrumb {color:#687e86;font-size:12px;font-weight:650;margin-bottom:6px;}
.module-icon {display:inline-block;width:38px;height:38px;line-height:38px;text-align:center;border-radius:9px;background:#f6e6dd;color:#b54c28;font-size:23px;}
.module-name {font-size:17px;font-weight:710;margin:12px 0 4px;color:#172a35;}
.module-desc {font-size:13px;color:#647780;min-height:44px;}
.pipeline {display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:4px 0 12px;}
.pipeline span {border:1px solid #d8e1df;background:white;padding:8px 12px;border-radius:7px;color:#405862;font-weight:600;font-size:13px;}
.pipeline i {font-style:normal;color:#899da0;}
.pipeline .last {border-color:#e5beab;background:#fff8f2;color:#9d4426;}
@media(max-width:800px){.block-container{padding:2rem 1rem;}.hero{padding:24px;min-height:180px;}.hero .mark{display:none}.hero h1,.hero p{max-width:100%;}.module-desc{min-height:0}}
</style>''',unsafe_allow_html=True)
if 'rows' not in st.session_state: st.session_state.rows=[]
if 'nav' not in st.session_state: st.session_state.nav='Обзор'
if 'project_name' not in st.session_state: st.session_state.project_name='Учебный проект'
if 'restore_project_name' in st.session_state: st.session_state.project_name=st.session_state.pop('restore_project_name'); st.session_state.restore_notice=True
if 'tax_mode' not in st.session_state: st.session_state.tax_mode='none'
if 'tax_rate' not in st.session_state: st.session_state.tax_rate=0.0
if 'snapshots' not in st.session_state: st.session_state.snapshots={}
def navigate(destination):
 st.session_state.nav=destination
with st.sidebar:
 st.markdown('<div class="brand">СТРОЙ<span>НОРМ</span> / AI</div><div class="brand-sub">Инженерная рабочая среда</div>',unsafe_allow_html=True)
 project=st.text_input('Объект',key='project_name')
 groups=[('РАСЧЁТЫ',[0,1,2,3,8]),('СМЕТА И ПТО',[4,6,7,9,10,13]),('ДОКУМЕНТЫ',[11,12,14,15]),('ПРОВЕРКА',[5])]
 for title, indices in groups:
  st.markdown(f'<div class="nav-label">{title}</div>',unsafe_allow_html=True)
  for i in indices:
   st.button(ICONS[i]+'  '+('Аудит и нормативы' if i==5 else PAGES[i]),key='nav_'+str(i),on_click=navigate,args=(PAGES[i],),type='primary' if st.session_state.nav==PAGES[i] else 'secondary',use_container_width=True)
 st.caption('Расчётное ядро работает без AI')
page=st.session_state.nav
if st.session_state.pop('restore_notice',False): st.success('Проект восстановлен из архива.')
for r in st.session_state.rows:
 if not isinstance(r.get('id'),str) or not r['id']: r['id']=uuid.uuid4().hex
 r.setdefault('Источник цены',''); r.setdefault('Дата цены','')
 r['Сумма, ₸']=money(r['Количество'],r['Цена, ₸'])

# Stored rows always belong to their original object. Changing the workspace label never rewrites them.
if page!='Обзор':
 st.markdown(f'<div class="pagecrumb">Рабочее пространство / {escape(page if page!=PAGES[5] else "Аудит и нормативы")}</div>',unsafe_allow_html=True)

def remember(label, snapshot):
 st.session_state.snapshots[label]={"Объект":project,**snapshot}

def open_audit(label):
 choices={'volume':'Объёмы и материалы','beam':'Балка и прогиб','control':'Контроль отклонений','rate':'Единичная расценка','estimate':'ВОР и смета (текущая)'}
 st.session_state.audit_target=choices[label]
 st.session_state.nav=PAGES[5]

def audit_link(label):
 st.button('Проверить результат в Gemini →',key='audit_go_'+label,on_click=open_audit,args=(label,),use_container_width=True)

def tax_controls():
 labels={"none":"Без НДС","extra":"Цена без НДС · начислить сверху","included":"НДС уже включён в цену"}
 modes=list(labels)
 mode=st.selectbox('Режим НДС',modes,index=modes.index(st.session_state.tax_mode),format_func=labels.get,key='tax_mode_widget')
 st.session_state.tax_mode=mode
 rate=st.number_input('Ставка НДС, %',min_value=0.0,max_value=100.0,value=float(st.session_state.tax_rate),step=1.0,key='tax_rate_widget',disabled=mode=='none')
 st.session_state.tax_rate=rate
 st.caption('Ставку задаёт пользователь по документам сделки. Режим применяется ко всей ведомости; смешанный НДС по позициям не поддерживается.')
 return mode,rate

def totals_ui(totals):
 a,b,c=st.columns(3)
 a.metric('Без НДС',fmt_money(totals['net'])+' ₸')
 b.metric('НДС',fmt_money(totals['vat'])+' ₸')
 c.metric('К оплате',fmt_money(totals['gross'])+' ₸')

def num(label,value=1.,min_value=0.,**kw):
 kw.setdefault('max_value',1000000000 if isinstance(value,int) else 1000000000.0)
 return st.number_input(label,min_value=int(min_value) if isinstance(value,int) else float(min_value),value=value,**kw)

def plot(fig):
 fig.update_layout(template='plotly_white',paper_bgcolor='#ffffff',plot_bgcolor='#ffffff',margin=dict(l=20,r=20,t=35,b=20),height=370)
 st.plotly_chart(fig,use_container_width=True)

def fmt_money(value):
 return f'{value:,.2f}'.replace(',', ' ').replace('.', ',')

def export_tables(filename,tables):
 buf=io.BytesIO()
 with pd.ExcelWriter(buf,engine='openpyxl') as writer:
  for name,df in tables.items():
   df=df.copy()
   for col in df.select_dtypes(include=['object','string']).columns:
    df[col]=df[col].map(lambda v: "'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v)
   df.to_excel(writer,sheet_name=name,index=False)
   ws=writer.sheets[name]; ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
   for col in ws.columns:
    ws.column_dimensions[col[0].column_letter].width=min(55,max(14,max(len(str(c.value or '')) for c in col)+2))
    if '₸' in str(col[0].value):
     for cell in col[1:]: cell.number_format='#,##0.00'
 st.download_button('Скачать Excel',buf.getvalue(),filename+'.xlsx',key='export_'+filename)

def append_row(name,unit,qty,price,formula,source="",price_date=""):
 st.session_state.rows.append({'id':uuid.uuid4().hex,'Объект':project,'Работа':name,'Ед. изм.':unit,'Количество':float(qty),'Цена, ₸':float(price),'Сумма, ₸':money(qty,price),'Формула и данные':formula,'Источник цены':source,'Дата цены':str(price_date)})
 st.session_state.rev=st.session_state.get('rev',0)+1

def add_row(name,unit,qty,formula):
 price=num('Цена за единицу, ₸',0.,key='price_'+name,step=100.,format='%.2f')
 source=st.text_input('Источник цены (КП или поставщик)',key='source_'+name)
 price_date=st.date_input('Дата цены',value=date.today(),key='date_'+name)
 st.link_button('Найти актуальную цену в Google ↗','https://www.google.com/search?q='+quote_plus(name+' цена Казахстан '+unit))
 st.metric('Стоимость позиции',fmt_money(money(qty,price))+' ₸')
 if price==0: st.warning('Цена не задана: её можно указать позже в ВОР.')
 if st.button('Добавить в ведомость',type='primary',disabled=qty<=0):
  append_row(name,unit,qty,price,formula,source,price_date if price else "")
  st.success('Позиция добавлена в ВОР.')
def registry(name, fields):
 rows=st.session_state.setdefault(name,[])
 with st.form('new_'+name,clear_on_submit=True):
  record={label:st.text_input(label,value=default) for label,default in fields}
  if st.form_submit_button('Добавить запись'):
   if not record[fields[0][0]].strip(): st.error('Заполните первое поле.')
   else: rows.append(record); st.session_state[name+'_rev']=st.session_state.get(name+'_rev',0)+1; st.rerun()
 if rows:
  edited=st.data_editor(pd.DataFrame(rows),num_rows='dynamic',key=name+str(st.session_state.get(name+'_rev',0)),hide_index=True)
  if st.button('Сохранить реестр',key='save_'+name):
   st.session_state[name]=[r for r in edited.fillna('').to_dict('records') if str(r.get(fields[0][0],'')).strip()]; st.session_state[name+'_rev']=st.session_state.get(name+'_rev',0)+1; st.rerun()
  export_tables(name,{'Реестр':pd.DataFrame(st.session_state[name])})
 else: st.info('Реестр пока пуст. Добавьте первую запись.')

def parse_number(v):
 x=Decimal(str(v).replace(' ','').replace('\u00a0','').replace('\u202f','').replace(',','.'))
 return float(nonnegative(x))

if page=='Обзор':
 st.markdown('''<div class="hero"><div class="mark"></div><h1>Строительство.<br>С точным расчётом.</h1><p>Объёмы, сметы и исполнительная документация в одном рабочем пространстве. Сначала формулы — затем независимая проверка.</p></div>''',unsafe_allow_html=True)
 totals=estimate_total(st.session_state.rows,st.session_state.tax_rate,st.session_state.tax_mode)
 a,b,c=st.columns(3); a.metric('Позиций в ВОР',len(st.session_state.rows)); b.metric('Сумма к оплате',fmt_money(totals['gross'])+' ₸'); c.metric('Позиций без цены',sum(not r['Цена, ₸'] for r in st.session_state.rows))
 st.markdown('### Рабочий процесс')
 st.markdown('<div class="pipeline"><span>Исходные данные</span><i>→</i><span>Формулы</span><i>→</i><span>ВОР и отчёты</span><i>→</i><span class="last">Gemini · по желанию</span></div>',unsafe_allow_html=True)
 modules=[('▧','Объёмы и материалы','Бетон, кладка, отделка, опалубка, земляные работы и арматура.',1),('⌁','Расчёт балки','Реакции опор, изгибающий момент и прогиб.',2),('▤','ВОР и смета','Количество, цены, НДС и выгрузка Excel.',4),('⊕','Контроль измерений','Сравнение проектных и фактических значений.',3),('₸','Единичные расценки','Ресурсы, накладные расходы и прибыль.',8),('✦','Аудит Gemini','Замечания к готовым расчётам и поиск по выдержкам.',5)]
 for offset in range(0,len(modules),3):
  for col,(icon,title,desc,i) in zip(st.columns(3),modules[offset:offset+3]):
   with col:
    with st.container(border=True):
     st.markdown(f'<div class="module-icon">{icon}</div><div class="module-name">{title}</div><div class="module-desc">{desc}</div>',unsafe_allow_html=True)
     st.button('Открыть →',key='open_'+str(i),on_click=navigate,args=(PAGES[i],),use_container_width=True)
 st.caption('Остальные разделы ПТО и документации доступны в меню. Данные сохраняются в сессии; сделайте резервную копию в «Архив проекта».')
elif page=='Инженерный калькулятор':
 st.header('Объёмы и материалы')
 kind=st.selectbox('Вид работ',['Бетон','Кладка','Отделка','Опалубка','Земляные работы','Арматура'])
 left,right=st.columns([1,1.25],gap='large')
 with left:
  st.subheader('Исходные размеры')
  if kind=='Арматура':
   d=num('Диаметр стержня, мм',12.,0.1); l=num('Длина стержня, м',6.,0.001); n=num('Количество стержней',10,1,step=1)
   h=t=1.; opening=0.
  else:
   l=num('Длина, м',12.,0.001); h=num('Высота / глубина, м',0.8,0.001); t=num('Ширина / толщина, м',0.6,0.001,disabled=kind=='Отделка')
   n=num('Количество элементов',1,1,step=1); d=12.
   opening=num('Площадь проёмов на элемент, м²',0.) if kind in ['Бетон','Кладка','Отделка'] else 0.
  reserve=num('Запас, %',0.,max_value=1000.)
 try:
  result=calculate_volume(kind,length=l,height=h,thickness=t,count=n,openings=opening,diameter=d,reserve=reserve)
 except ValueError as exc:
  st.error(str(exc)); st.session_state.snapshots.pop('Объёмы и материалы',None); st.stop()
 with right:
  st.subheader('Геометрия элемента')
  if kind=='Арматура':
   r=d/2000; angles=[i*math.pi/12 for i in range(25)]
   fig=go.Figure(go.Surface(x=[[0]*len(angles),[l]*len(angles)],y=[[r*math.cos(a) for a in angles]]*2,z=[[r*math.sin(a) for a in angles]]*2,colorscale=[[0,'#687a81'],[1,'#a9b8ba']],showscale=False))
  else:
   z=h; depth=t if kind!='Отделка' else min(l,h)*.015
   color={'Бетон':'#aebbbd','Кладка':'#b8684d','Отделка':'#d7bb8b','Опалубка':'#ad8458','Земляные работы':'#94734f'}[kind]
   fig=go.Figure(go.Mesh3d(x=[0,l,l,0,0,l,l,0],y=[0,0,depth,depth,0,0,depth,depth],z=[0,0,0,0,z,z,z,z],i=[0,0,4,4,0,0,1,1,2,2,3,3],j=[1,2,5,6,1,5,2,6,3,7,0,4],k=[2,3,6,7,5,4,6,5,7,6,4,7],color=color,opacity=.92,flatshading=True))
   edges=[(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
   coords=list(zip([0,l,l,0,0,l,l,0],[0,0,depth,depth,0,0,depth,depth],[0,0,0,0,z,z,z,z]))
   ex,ey,ez=[],[],[]
   for a,b in edges:
    for arr,i in zip((ex,ey,ez),range(3)): arr.extend([coords[a][i],coords[b][i],None])
   fig.add_trace(go.Scatter3d(x=ex,y=ey,z=ez,mode='lines',line=dict(color='#344b52',width=3),hoverinfo='skip',showlegend=False))
  fig.update_layout(scene=dict(xaxis_title='Длина, м',yaxis_title='Ширина, м',zaxis_title='Высота, м',aspectmode='data',camera=dict(eye=dict(x=1.5,y=1.65,z=1.25))))
  plot(fig)
  st.caption('Схематическая 3D-модель одного элемента. Проёмы и запас учитываются в формуле, но не моделируются.')
 a,b=st.columns(2); a.metric('Чистый объём / масса',f'{result.base:.4f} {result.unit}'); b.metric('К учёту с запасом',f'{result.quantity:.6f} {result.unit}')
 with st.expander('Формула и подстановка',expanded=True):
  st.code(result.formula,language=None)
  st.write(' · '.join(f'{k}: {v:g}' for k,v in result.inputs.items()))
  st.caption(result.assumptions)
  st.caption('Количество ВОР округляется до 6 знаков, денежная сумма — до 2 знаков.')
 remember('Объёмы и материалы',result.snapshot())
 add_row(kind,result.unit,result.quantity,result.formula+' | '+json.dumps(result.inputs,ensure_ascii=False))
 audit_link('volume')

elif page=='Балка и прогиб':
 st.header('Расчёт шарнирно опёртой балки')
 st.caption('Равномерная нагрузка по всему пролёту, линейно-упругая модель Эйлера — Бернулли, прямоугольное сечение.')
 a,b,c=st.columns(3); L=a.number_input('Пролёт, м',min_value=.01,value=6.); q=b.number_input('Полная нагрузка, кН/м',min_value=0.,value=10.); E=c.number_input('Модуль упругости, ГПа',min_value=.001,value=30.)
 b0=num('Ширина сечения, мм',300.,1.); h=num('Высота сечения, мм',500.,1.); limit=num('Заданный предел прогиба, мм',24.,0.001)
 result=beam(L,q,E,b0,h,limit); I=result['I, м⁴']; M=result['Mmax, кН·м']; f=result['f, мм']; R=result['R, кН']
 remember('Балка и прогиб',{'Исходные данные':{'L, м':L,'q, кН/м':q,'E, ГПа':E,'b, мм':b0,'h, мм':h},'Формулы':'I=bh³/12; M=qL²/8; R=qL/2; f=5qL⁴/(384EI), единицы СИ','Результат':result,'Модель':'Шарнирные опоры, равномерная нагрузка; не проверка прочности, устойчивости или нормативного соответствия'})
 a,b,c=st.columns(3); a.metric('M max, кН·м',f'{M:.3f}'); b.metric('Прогиб, мм',f'{f:.3f}'); c.metric('Реакция опоры, кН',f'{R:.3f}')
 st.write(f'Момент инерции: {I:.6g} м⁴. Формулы: M = qL²/8; f = 5qL⁴/(384EI).')
 x=[L*i/100 for i in range(101)]; y=[q*z*(L-z)/2 for z in x]; fig=go.Figure(go.Scatter(x=x,y=y,fill='tozeroy',line=dict(color='#c65a32'))); fig.update_xaxes(title='Координата, м'); fig.update_yaxes(title='Момент, кН·м'); plot(fig)
 (st.success if f<=limit else st.warning)(f'Прогиб {"не превышает" if f<=limit else "превышает"} введённый предел. Это не заключение о безопасности.')
 st.caption('Нагрузка должна включать собственный вес, если он учитывается. Не проверяются прочность, трещины, устойчивость и сочетания нагрузок. Для реального проекта обязательна проверка инженером-конструктором.')
 st.download_button('Скачать расчёт',f'Объект: {project}\nL={L} м; q={q} кН/м; E={E} ГПа; b={b0} мм; h={h} мм\nI={I} м4; M={M} кН·м; f={f} мм; R={R} кН\nЗаданный предел={limit} мм\nУчебная модель.','beam.txt')

 audit_link('beam')

elif page=='Контроль отклонений':
 st.header('Контроль фактических измерений')
 label=st.text_input('Параметр','Ширина элемента'); target=st.number_input('Проектное значение, мм',value=300.); actual=st.number_input('Фактическое значение, мм',value=307.); tol=num('Допустимое абсолютное отклонение, мм',5.); source=st.text_input('Источник допуска (документ, пункт или проект)')
 result=deviation(target,actual,tol); delta=result['delta']; remember('Контроль отклонений',{'Параметр':label,'Проект, мм':target,'Факт, мм':actual,'Допуск, мм':tol,'Источник допуска':source,'Формула':'Δ = факт − проект; |Δ| ≤ допуск','Результат':result}); a,b=st.columns(2); a.metric('Отклонение, мм',f'{delta:+.2f}'); b.metric('Допуск, мм',f'±{tol:g}')
 (st.success if result['ok'] else st.error)('В пределах введённого допуска' if result['ok'] else 'За пределами введённого допуска')
 fig=go.Figure(); fig.add_vrect(x0=target-tol,x1=target+tol,fillcolor='green',opacity=.2,line_width=0); fig.add_trace(go.Scatter(x=[target,actual],y=[0,0],mode='markers+text',text=['Проект','Факт'],textposition='top center',marker=dict(size=15,color=['#60a5fa','#c65a32']))); fig.update_yaxes(visible=False,range=[-1,1]); plot(fig)
 if not source: st.warning('Источник допуска не указан. Нормативное соответствие не установлено.')
 st.download_button('Скачать протокол',f'{project}\n{label}: проект {target} мм; факт {actual} мм; отклонение {delta} мм; допуск ±{tol} мм\nИсточник: {source or "не указан"}\nРезультат сравнения: {result["ok"]}','control.txt')

 audit_link('control')

elif page=='ВОР и смета':
 st.header('Ведомость объёмов работ и смета')
 with st.expander('Добавить позицию вручную',expanded=not st.session_state.rows):
  with st.form('manual',clear_on_submit=True):
   name=st.text_input('Наименование работ'); unit=st.selectbox('Единица',['м³','м²','м','кг','т','шт','компл.','усл.'])
   qty=num('Количество',1.,step=0.001,format='%.6f'); price=num('Цена за единицу, ₸',0.,step=100.,format='%.2f'); source=st.text_input('Источник цены'); price_date=st.date_input('Дата цены',value=date.today())
   if st.form_submit_button('Добавить'):
    if not name.strip() or qty<=0: st.error('Укажите наименование и положительный объём.')
    else:
     append_row(name.strip(),unit,qty,price,'Ручной ввод',source,price_date if price else ''); st.rerun()
 if st.session_state.rows:
  st.caption('Редактируйте количество и цену прямо в таблице. Подтвердите ввод клавишей Enter, затем нажмите «Сохранить изменения».')
  df=pd.DataFrame(st.session_state.rows)
  for col in ['Количество','Цена, ₸','Сумма, ₸']: df[col]=df[col].astype(float)
  with st.form('estimate_edit'):
   edited=st.data_editor(df,hide_index=True,use_container_width=True,key='estimate_'+str(st.session_state.get('rev',0)),disabled=['Объект','Сумма, ₸','Формула и данные','id'],column_config={'id':None,'Количество':st.column_config.NumberColumn(min_value=0.,format='%.6f',required=True),'Цена, ₸':st.column_config.NumberColumn(min_value=0.,format='%.2f',required=True),'Сумма, ₸':st.column_config.NumberColumn(format='%.2f')})
   if st.form_submit_button('Сохранить изменения',type='primary'):
    if edited[['Количество','Цена, ₸']].isna().any().any() or not all(math.isfinite(float(v)) and v>=0 for v in edited[['Количество','Цена, ₸']].to_numpy().ravel()) or any(pd.isna(v) or not str(v).strip() for v in edited[['Работа','Ед. изм.']].to_numpy().ravel()): st.error('Введите корректные неотрицательные числа.')
    else:
     for idx in edited.index:
      edited.at[idx,'Сумма, ₸']=money(edited.at[idx,'Количество'],edited.at[idx,'Цена, ₸'])
      if edited.at[idx,'Количество']!=df.at[idx,'Количество'] or edited.at[idx,'Ед. изм.']!=df.at[idx,'Ед. изм.']:
       edited.at[idx,'Формула и данные']='Объём/единица изменены вручную. Исходный расчёт ранее: '+str(df.at[idx,'Формула и данные'])
      if edited.at[idx,'Цена, ₸']!=df.at[idx,'Цена, ₸'] and edited.at[idx,'Источник цены']==df.at[idx,'Источник цены'] and edited.at[idx,'Дата цены']==df.at[idx,'Дата цены']:
       edited.at[idx,'Источник цены']=''; edited.at[idx,'Дата цены']=''
     edited[['Источник цены','Дата цены']]=edited[['Источник цены','Дата цены']].fillna(''); st.session_state.rows=edited.to_dict('records'); st.session_state.rev=st.session_state.get('rev',0)+1; st.rerun()
  for r in st.session_state.rows: r['Сумма, ₸']=money(r['Количество'],r['Цена, ₸'])
  df=pd.DataFrame(st.session_state.rows).drop(columns=['id'],errors='ignore'); total=sum((Decimal(str(r['Сумма, ₸'])) for r in st.session_state.rows),Decimal(0))
  mode,rate=tax_controls()
  totals=estimate_total(st.session_state.rows,rate,mode); totals_ui(totals)
  if mode=='extra': st.caption('Формула: НДС = сумма позиций × ставка / 100; к оплате = сумма + НДС.')
  elif mode=='included': st.caption('Формула: НДС = сумма позиций × ставка / (100 + ставка); без НДС = сумма − НДС.')
  else: st.caption('НДС не начисляется и не выделяется.')
  findings=local_audit(st.session_state.rows)
  for finding in findings: st.warning(finding)
  summary=pd.DataFrame({'Показатель':['Без НДС','НДС','К оплате'],'Сумма, ₸':[float(totals['net']),float(totals['vat']),float(totals['gross'])]})
  settings=pd.DataFrame([{'Режим':mode,'Ставка, %':rate,'Объект':project}])
  export_tables('VOR',{'ВОР':df,'Итоги':summary,'Настройки':settings})
  audit_link('estimate')
  i=st.selectbox('Удалить позицию',range(len(df)),format_func=lambda i:f'{i+1}. {df.iloc[i]["Работа"]}')
  if st.button('Удалить выбранную'):
   removed=st.session_state.rows.pop(i); st.session_state.get('progress',{}).pop(removed['id'],None); st.session_state.rev=st.session_state.get('rev',0)+1; st.rerun()
 st.caption('Цены вводятся вручную. Записывайте поставщика и дату котировки. Если меняете режим/ставку НДС, проверьте одинаковый налоговый режим всех цен.')

elif page=='Выполнение работ':
 st.header('Накопительная ведомость выполнения')
 st.caption('Рабочий реестр ПТО: договорный объём, предыдущее выполнение, текущий период и остаток. Не официальная форма акта.')
 rows=st.session_state.rows
 if not rows: st.info('Сначала добавьте позиции в ВОР.')
 else:
  for r in rows:
   if not isinstance(r.get('id'),str): r['id']=__import__('uuid').uuid4().hex
  period=st.text_input('Отчётный период','Текущий месяц'); records=[]
  for r in rows:
   with st.expander(f"{r['Работа']} · {r['Количество']} {r['Ед. изм.']}"):
    a,b=st.columns(2); saved=st.session_state.setdefault('progress',{}).get(r['id'],[0.,0.]); prev=a.number_input('Ранее выполнено',min_value=0.,value=float(saved[0]),key='prev_'+r['id']); cur=b.number_input('За период',min_value=0.,value=float(saved[1]),key='cur_'+r['id']); st.session_state.progress[r['id']]=[prev,cur]; calc=progress(r['Количество'],prev,cur,r['Цена, ₸']); remaining=calc['remaining']
    if calc['overrun']: st.error('Превышение договорного объёма.')
    records.append({'Объект':r['Объект'],'Работа':r['Работа'],'Ед. изм.':r['Ед. изм.'],'Договор':r['Количество'],'Ранее':prev,'За период':cur,'Накопительно':calc['done'],'Остаток':round(remaining,6),'Цена, ₸':r['Цена, ₸'],'За период, ₸':calc['period_amount'],'Накопительно, ₸':calc['cumulative_amount']})
  remember('Выполнение работ',{'Формула':'накопительно = ранее + текущий период; остаток = договор − накопительно','Данные':records}); df=pd.DataFrame(records); st.dataframe(df,hide_index=True); st.metric('За период по введённым ценам, ₸',fmt_money(sum(Decimal(str(x['За период, ₸'])) for x in records))); export_tables('Performance',{'Выполнение':df,'Период':pd.DataFrame({'Период':[period]})})

elif page=='Учёт материалов':
 st.header('Учёт расхода материалов')
 st.caption('Рабочая ведомость для подготовки М-29; нормы расхода вводятся по проекту или утверждённым документам.')
 if 'materials' not in st.session_state: st.session_state.materials=[]
 with st.form('mat',clear_on_submit=True):
  name=st.text_input('Материал'); work=st.text_input('Вид работ'); unit=st.text_input('Единица материала','кг'); wu=st.text_input('Единица работ','м³'); source=st.text_input('Источник нормы расхода'); volume=num('Выполненный объём',1.); norm=num('Расход материала на единицу работ',1.); actual=num('Фактический расход',0.); price=num('Цена единицы материала, ₸',0.)
  if st.form_submit_button('Добавить материал'):
   if not name.strip() or not work.strip() or not unit.strip() or not wu.strip(): st.error('Заполните наименования и единицы.')
   else:
    calc=material_usage(volume,norm,actual,price); need=calc['need']; delta=calc['delta']; st.session_state.materials.append({'Объект':project,'Работа':work,'Ед. работ':wu,'Материал':name,'Ед. материала':unit,'Объём работ':volume,'Норма':norm,'Источник':source,'По норме':need,'Факт':actual,'Перерасход (+)':delta,'Цена, ₸':price,'Отклонение, ₸':calc['difference_amount']})
 if st.session_state.materials:
  remember('Учёт материалов',{'Формула':'потребность = объём × норма; перерасход = факт − потребность','Данные':st.session_state.materials}); df=pd.DataFrame(st.session_state.materials); st.dataframe(df,hide_index=True); st.metric('Стоимостное отклонение, ₸',fmt_money(sum(Decimal(str(x)) for x in df['Отклонение, ₸']))); export_tables('Materials',{'Материалы':df})
  i=st.selectbox('Удалить материал',range(len(df)),format_func=lambda i:f'{i+1}. {df.iloc[i]["Материал"]}')
  if st.button('Удалить материал'): st.session_state.materials.pop(i); st.session_state.snapshots.pop('Учёт материалов',None); st.rerun()

elif page=='Калькулятор расценок':
 st.header('Ресурсная калькуляция единичной расценки')
 name=st.text_input('Наименование работы','Монтаж конструкции'); unit=st.text_input('Единица работы','м²'); qty=num('Объём работ',1.)
 a,b,c=st.columns(3); mat=a.number_input('Материалы на единицу, ₸',min_value=0.,value=0.); labor=b.number_input('Оплата труда на единицу, ₸',min_value=0.,value=0.); equip=c.number_input('Механизмы на единицу, ₸',min_value=0.,value=0.)
 overhead=num('Накладные, % от прямых затрат',0.); profit=num('Прибыль, % от затрат с накладными',0.)
 calc=resource_rate(mat,labor,equip,overhead,profit); direct=calc['direct']; oh=calc['overhead']; pr=calc['profit']; rate=calc['rate']
 a,b,c=st.columns(3); a.metric('Прямые затраты',fmt_money(direct)); b.metric('Расценка, ₸',fmt_money(rate)); c.metric('Стоимость, ₸',fmt_money(money(qty,rate)))
 st.dataframe(pd.DataFrame({'Состав расценки':['Материалы','Труд','Механизмы','Накладные','Прибыль'],'₸':[mat,labor,equip,float(oh),float(pr)]}),hide_index=True)
 st.code('Расценка = прямые + накладные + прибыль; стоимость = объём × расценка',language=None)
 st.caption('Пользовательская калькуляция, не государственная сметно-нормативная база. Указывайте ресурсы в одном налоговом режиме.')
 remember('Единичная расценка',{'Работа':name,'Единица':unit,'Объём':qty,'Материалы':mat,'Труд':labor,'Механизмы':equip,'Накладные, %':overhead,'Прибыль, %':profit,'Расчёт':{k:str(v) for k,v in calc.items()},'Стоимость':money(qty,rate)})
 if st.button('Добавить расценку в ВОР',type='primary'):
  if not name.strip() or not unit.strip() or qty<=0: st.error('Укажите работу, единицу и объём.')
  else:
   append_row(name,unit,qty,rate,f'Прямые {direct}; накладные {oh}; прибыль {pr}','Ресурсная калькуляция',date.today()); st.success('Добавлено в ВОР.')
 audit_link('rate')

elif page=='Импорт сметы':
 st.header('Импорт сметы из Excel')
 template=pd.DataFrame({'Работа':['Монтаж'],'Ед. изм.':['м²'],'Количество':[100.0],'Цена, ₸':[2500.0]})
 export_tables('Import_template',{'Смета':template})
 f=st.file_uploader('Excel по шаблону',type=['xlsx'])
 if f:
  try:
   book=pd.ExcelFile(f); sheet=st.selectbox('Лист',book.sheet_names); df=pd.read_excel(book,sheet_name=sheet); records=[]
   for _,r in df.dropna(how='all').iterrows():
    if pd.isna(r['Работа']) or pd.isna(r['Ед. изм.']): raise ValueError('Пустое название или единица')
    q=parse_number(r['Количество']); p=parse_number(r['Цена, ₸']); records.append({'Объект':project,'Работа':str(r['Работа']),'Ед. изм.':str(r['Ед. изм.']),'Количество':q,'Цена, ₸':p,'Сумма, ₸':money(q,p),'Формула и данные':'Импорт Excel','id':uuid.uuid4().hex})
   st.dataframe(pd.DataFrame(records).drop(columns=['id'],errors='ignore')); st.metric('Итого, ₸',fmt_money(sum(Decimal(str(r['Сумма, ₸'])) for r in records)))
   digest=hashlib.sha256(f.getvalue()+sheet.encode()).hexdigest()
   imported=st.session_state.setdefault('imported_files',set())
   if st.button('Добавить в ВОР',disabled=not records or digest in imported):
    st.session_state.rows.extend(records); imported.add(digest); st.session_state.rev=st.session_state.get('rev',0)+1; st.rerun()
   if digest in imported: st.success('Этот лист уже добавлен в текущий проект.')
  except Exception as exc: st.error('Проверьте шаблон и числовые данные: '+str(exc))

elif page=='Актирование':
 st.header('Подготовка данных КС-2 / КС-3')
 st.caption('Рабочие формы, не утверждённые бланки. Объёмы берутся из раздела «Выполнение работ».')
 contract=st.text_input('Договор №'); period=st.text_input('Период'); customer=st.text_input('Заказчик'); contractor=st.text_input('Подрядчик'); mode=st.session_state.tax_mode; vat_rate=st.session_state.tax_rate; st.caption('НДС: настройки из ВОР; ставка '+str(vat_rate)+'%')
 records=[]
 for r in st.session_state.rows:
  rid=r.setdefault('id',uuid.uuid4().hex); prev,cur=st.session_state.get('progress',{}).get(rid,[0,0]); records.append({'Работа':r['Работа'],'Ед. изм.':r['Ед. изм.'],'Договор':r['Количество'],'Ранее':prev,'За период':cur,'Цена, ₸':r['Цена, ₸'],'За период, ₸':money(cur,r['Цена, ₸']),'Накопительно, ₸':money(prev+cur,r['Цена, ₸'])})
 if records:
  df=pd.DataFrame(records); totals=tax_summary([r['За период, ₸'] for r in records],vat_rate,mode); cumulative=tax_summary([r['Накопительно, ₸'] for r in records],vat_rate,mode); st.dataframe(df,hide_index=True); totals_ui(totals)
  if any(progress(r['Договор'],r['Ранее'],r['За период'],r['Цена, ₸'])['overrun'] for r in records): st.error('Есть превышение договорных объёмов. Исправьте выполнение перед экспортом.')
  else: export_tables('Acts_draft',{'КС-2 рабочая':df,'КС-3 рабочая':pd.DataFrame([{'Объект':project,'Договор':contract,'Период':period,'Заказчик':customer,'Подрядчик':contractor,'Без НДС за период, ₸':float(totals['net']),'НДС, ₸':float(totals['vat']),'Итого, ₸':float(totals['gross']),'Накопительно без НДС, ₸':float(cumulative['net'])}])})
 else: st.info('Добавьте позиции в ВОР.')

elif page=='Реестр ИД':
 st.header('Реестр исполнительной документации')
 registry('documents',[('Документ',''),('Номер',''),('Раздел',''),('Дата',str(date.today())),('Ответственный',''),('Статус','На подготовке'),('Примечание','')])

elif page=='Дефектные акты':
 st.header('Дефектная ведомость')
 registry('defects',[('Дефект',''),('Место',''),('Ед. изм.','м²'),('Объём',''),('Способ устранения',''),('Ответственный',''),('Срок',''),('Статус','Открыт')])

elif page=='Сравнение КП':
 st.header('Сравнение коммерческих предложений')
 name=st.text_input('Материал / работа'); qty=num('Объём',1.); offers=[]
 for i in range(3):
  with st.expander(f'Поставщик {i+1}',expanded=True):
   supplier=st.text_input('Название',key=f'supplier{i}'); price=num('Цена за единицу, ₸',0.,key=f'offer{i}'); delivery=num('Доставка, ₸',0.,key=f'delivery{i}'); days=num('Срок, дней',0,step=1,key=f'days{i}')
   if supplier and price>0: offers.append({'Позиция':name,'Поставщик':supplier,'Цена, ₸':price,'Доставка, ₸':delivery,'Срок, дней':days,'Итого, ₸':money(qty,price)+delivery})
 if offers:
  df=pd.DataFrame(offers).sort_values('Итого, ₸'); st.dataframe(df); st.success('Минимальная стоимость: '+str(df.iloc[0]['Поставщик'])); export_tables('Offers',{'КП':df})
 st.caption('Сравнивайте предложения на одинаковых условиях НДС, комплектации и доставки.')

elif page=='График и бюджет':
 st.header('График производства работ и план-факт')
 registry('schedule',[('Работа',''),('Начало',str(date.today())),('Окончание',str(date.today())),('Ответственный',''),('Статус','Запланировано')])
 plan=sum(Decimal(str(money(r['Количество'],r['Цена, ₸']))) for r in st.session_state.rows); fact=num('Фактические затраты, ₸',0.); a,b,c=st.columns(3); a.metric('План, ₸',fmt_money(plan)); b.metric('Факт, ₸',fmt_money(fact)); c.metric('Остаток бюджета, ₸',fmt_money(plan-Decimal(str(fact))))

elif page=='Архив проекта':
 st.header('Сохранение и восстановление проекта')
 keys=['rows','materials','documents','defects','schedule','progress']; data={k:st.session_state.get(k,{} if k=='progress' else []) for k in keys}; data['project']=project; data['tax_mode']=st.session_state.tax_mode; data['tax_rate']=st.session_state.tax_rate; data['version']=6
 st.download_button('Сохранить проект JSON',json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),'stroynorm_project.json',mime='application/json')
 f=st.file_uploader('Восстановить проект',type=['json']); confirm=st.checkbox('Заменить текущие данные проекта')
 if f and st.button('Восстановить',disabled=not confirm):
  try:
   obj=json.load(f); restored={}
   for k in keys:
    val=obj.get(k,{} if k=='progress' else [])
    if k=='progress':
     if not isinstance(val,dict): raise ValueError('Неверный формат выполнения')
     val={str(i):[parse_number(v[0]),parse_number(v[1])] for i,v in val.items() if isinstance(v,list) and len(v)==2}
    elif not isinstance(val,list) or any(not isinstance(r,dict) for r in val): raise ValueError('Неверный формат реестра')
    restored[k]=val
   for r in restored['rows']:
    for k in ['Работа','Ед. изм.','Объект']: r[k]=str(r[k])
    for k in ['Количество','Цена, ₸']: r[k]=parse_number(r[k])
    r['Сумма, ₸']=money(r['Количество'],r['Цена, ₸']); r.setdefault('Формула и данные','Архив'); r.setdefault('id',uuid.uuid4().hex)
   if obj.get('tax_mode','none') not in ('none','extra','included'): raise ValueError('Неверный режим НДС')
   restored_rate=parse_number(obj.get('tax_rate',0))
   if restored_rate>100: raise ValueError('Неверная ставка НДС')
   seen=set()
   for r in restored['rows']:
    if not isinstance(r['id'],str) or not r['id'] or r['id'] in seen: raise ValueError('Повторяющийся или некорректный идентификатор позиции')
    seen.add(r['id'])
   for r in restored['materials']:
    required=['Материал','Отклонение, ₸','По норме','Факт','Цена, ₸','Объём работ','Норма']
    if not all(k in r for k in required): raise ValueError('Неверный формат материалов')
    calc=material_usage(r['Объём работ'],r['Норма'],r['Факт'],r['Цена, ₸']); r['По норме']=calc['need']; r['Перерасход (+)']=calc['delta']; r['Отклонение, ₸']=calc['difference_amount']
   for k,v in restored.items(): st.session_state[k]=v; st.session_state[k+'_rev']=st.session_state.get(k+'_rev',0)+1
   st.session_state.rev=st.session_state.get('rev',0)+1
   st.session_state.tax_mode=obj.get('tax_mode','none'); st.session_state.tax_rate=restored_rate
   st.session_state.snapshots={}; st.session_state.pop('ai_result',None); st.session_state.pop('imported_files',None)
   for k in list(st.session_state.keys()):
    if k.startswith(('prev_','cur_')) or k in ('tax_mode_widget','tax_rate_widget'): st.session_state.pop(k,None)
   st.session_state.restore_project_name=str(obj.get('project') or project); st.rerun()
  except Exception as exc: st.error('Не удалось восстановить: '+str(exc))
 st.caption('Файл хранится у пользователя. Автоматического облачного хранения нет. API-ключ не включается.')

elif page=='Нормативы и ИИ':
 st.header('Аудит расчётов и нормативы')
 st.caption('Gemini подключается только по вашей команде. Числа берутся из расчётного ядра, а ответ ИИ сохраняется отдельно как рекомендации.')
 a,b=st.columns([1,1])
 with a:
  st.subheader('1. Пакет проверки')
  snapshots={k:v for k,v in st.session_state.snapshots.items() if k not in ('Выполнение работ','Учёт материалов')}
  rows=st.session_state.rows
  totals=estimate_total(rows,st.session_state.tax_rate,st.session_state.tax_mode)
  snapshots['ВОР и смета (текущая)']={'Объект':project,'Позиции':[{k:v for k,v in r.items() if k!='id'} for r in rows],'Режим НДС':st.session_state.tax_mode,'Ставка НДС':st.session_state.tax_rate,'Итоги':{k:str(v) for k,v in totals.items()},'Локальные замечания':local_audit(rows)}
  if st.session_state.get('materials'):
   snapshots['Учёт материалов (текущий)']={'Данные':st.session_state.materials,'Формула':'объём × норма; факт − потребность'}
  if rows:
   records=[]
   for r in rows:
    prev,cur=st.session_state.get('progress',{}).get(r['id'],[0,0])
    records.append({'Работа':r['Работа'],'Договор':r['Количество'],'Ранее':prev,'За период':cur,'Результат':progress(r['Количество'],prev,cur,r['Цена, ₸'])})
   snapshots['Выполнение работ (текущее)']={'Данные':records}
  options=list(snapshots)
  target=st.session_state.pop('audit_target','ВОР и смета (текущая)'); chosen=st.selectbox('Что проверить',options,index=options.index(target) if target in options else 0)
  snapshot=snapshots[chosen]
  if chosen=='ВОР и смета (текущая)':
   totals_ui(totals)
   findings=local_audit(rows)
   if findings:
    for finding in findings: st.warning(finding)
   else: st.success('Локальная сверка количества, цены и суммы пройдена. Это не проверка норм.')
  else:
   st.info('Последний рассчитанный результат из указанного модуля. Для новых входных данных вернитесь к расчёту.')
  with st.expander('Посмотреть исходные данные и формулы'):
   st.json(snapshot)
 with b:
  st.subheader('2. Источники и замечания')
  desc=st.text_area('Вопрос или дополнительный контекст',placeholder='Например: проверить учёт проёмов и запаса')
  docs=st.file_uploader('Нормативные документы (PDF с текстом или TXT)',type=['pdf','txt'],accept_multiple_files=True)
  excerpts=st.text_area('Дополнительные выдержки')
  query=st.text_input('Найти слово в загруженных документах')
 sources=[]
 for f in docs:
  try:
   if f.size>15*1024*1024: st.warning(f'{f.name}: файл больше 15 МБ.'); continue
   if f.name.lower().endswith('.pdf'):
    reader=PdfReader(f)
    for i,p in enumerate(reader.pages[:100]):
     txt=p.extract_text() or ''; sources.append((f'{f.name}, стр. {i+1}',txt))
    if len(reader.pages)>100: st.warning(f'{f.name}: прочитаны только первые 100 страниц.')
   else: sources.append((f.name,f.getvalue().decode('utf-8-sig')))
  except Exception: st.warning(f'Не удалось прочитать {f.name}')
 if excerpts.strip(): sources.append(('Введённые выдержки',excerpts))
 if docs and not any(txt.strip() for _,txt in sources): st.warning('В документах не найден текстовый слой. Для сканов требуется OCR.')
 if query.strip():
  hits=0
  for name,txt in sources:
   for m in re.finditer(re.escape(query.strip()),txt,re.I):
    if hits>=20: break
    st.caption(name); st.text(txt[max(0,m.start()-100):m.end()+130]); hits+=1
  if not hits: st.info('Совпадений нет.')
 payload={'Раздел':chosen,'Расчёт':snapshot,'Вопрос':desc,'Выдержки':[{'Источник':n,'Текст':t} for n,t in sources]}
 stamp=fingerprint(payload)
 st.divider()
 st.subheader('3. Дополнительная проверка Gemini')
 try: secret_key=st.secrets.get('GEMINI_API_KEY','')
 except Exception: secret_key=''
 manual_key=st.text_input('API-ключ Gemini (необязательно)',value=st.session_state.get('gemini_session_key',''),type='password',key='audit_api_key'); st.session_state.gemini_session_key=manual_key
 key=manual_key or os.getenv('GEMINI_API_KEY','') or secret_key
 # Account-specific discovery avoids relying on a guessed model identifier.
 if st.button('Проверить ключ и получить доступные модели',disabled=not key):
  try:
   with st.spinner('Получаем список моделей…'):
    st.session_state.available_models=list_models(key)
    st.session_state.models_key_hash=hashlib.sha256(key.encode()).hexdigest()
    st.success('Получен список доступных моделей.')
  except AuditError as exc:
   st.session_state.pop('available_models',None); st.error(str(exc))
 available=st.session_state.get('available_models',[]) if key and st.session_state.get('models_key_hash')==hashlib.sha256(key.encode()).hexdigest() else []
 model=st.selectbox('Доступная модель',available,key='audit_model') if available else st.text_input('Или укажите точный ID модели из Google AI Studio',placeholder='gemini-...',key='audit_manual_model')
 consent=st.checkbox('Разрешаю отправить выбранные расчёты и выдержки в Gemini. Не включаю закрытые данные.')
 if st.button('Запустить аудит',type='primary',disabled=not (key and model and consent)):
  st.session_state.pop('ai_result',None)
  try:
   with st.spinner('Gemini анализирует готовый результат…'):
    reply=audit(key,model,payload)
   st.session_state.ai_result={'stamp':stamp,'text':reply,'model':model}
  except AuditError as exc: st.error(str(exc))
 if not key: st.info('Без ключа доступны все формулы, расчёты, ВОР, локальная проверка и текстовый поиск.')
 saved=st.session_state.get('ai_result')
 if saved:
  if saved['stamp']!=stamp: st.warning('Последний ответ относится к прежним данным. Запустите аудит заново.')
  else:
   st.markdown('### Рекомендации Gemini')
   st.warning('Консультативный текст: он не изменяет ВОР или инженерные результаты. Сверьте каждое замечание.')
   st.text(saved['text'])
   st.download_button('Скачать отчёт проверки',f"Раздел: {chosen}\nМодель: {saved['model']}\n\n{saved['text']}",'audit.txt')

st.divider()
st.caption('СтройНорм AI · расчётное ядро 6.0 · Рабочий инструмент: не заменяет утверждённые нормы, экспертизу и проверку специалистом.')
