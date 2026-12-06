import os, io, re, math, json, uuid
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title='STROYNORM | Construction & Engineering',page_icon='📐',layout='wide')
PAGES=['Обзор','Инженерный калькулятор','ВОР и смета','Мониторинг цен','Выполнение работ']
ICONS=['◈','▦','▤','₸','▣']
st.markdown('''<style>

:root {color-scheme:light; --ink:#172b40; --muted:#52667a; --accent:#c65313;}
.stApp {background:#f3f5f8;color:var(--ink);font-family:Arial,system-ui,sans-serif;}
[data-testid="stHeader"] {background:#f3f5f8;}
[data-testid="stSidebar"] {background:#142b43;border-right:1px solid #243e57;}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2 {color:#edf3f9!important;}
[data-testid="stSidebar"] .stRadio label {padding:9px 6px;border-radius:5px;}
[data-testid="stSidebar"] .stRadio label:hover {background:#29465f;}
.stApp h1,.stApp h2,.stApp h3 {color:#172b40;letter-spacing:-.025em;font-weight:700;}
.stApp label,.stApp p {color:#263d52;}
.stApp [data-testid="stCaptionContainer"] p {color:#52667a;}
.block-container {max-width:1440px;padding-top:3rem;padding-bottom:3rem;}
[data-testid="stMetric"] {background:white;border:1px solid #dce3eb;border-left:4px solid #c65313;border-radius:6px;padding:18px;}
[data-testid="stMetricValue"] {color:#172b40;font-variant-numeric:tabular-nums;font-size:clamp(1.2rem,2.4vw,2rem);}
.stButton button,.stDownloadButton button,[data-testid="stFormSubmitButton"] button,.stLinkButton a {border-radius:5px;border:1px solid #aab9c8;background:white;color:#172b40;min-height:42px;}
.stButton button:hover,.stDownloadButton button:hover,.stLinkButton a:hover {border-color:#c65313;color:#a33d08;}
.stButton button[kind="primary"],[data-testid="stFormSubmitButton"] button[kind="primary"] {background:#b94a0d;color:white;border-color:#b94a0d;font-weight:700;}
.stButton button[kind="primary"] p,[data-testid="stFormSubmitButton"] button[kind="primary"] p {color:white;}
[data-baseweb="input"],[data-baseweb="select"] > div,[data-baseweb="textarea"] {background:white;border-radius:5px;}
[data-baseweb="input"] input,[data-baseweb="textarea"] textarea,[data-baseweb="select"] {color:#172b40;}
.hero {position:relative;overflow:hidden;padding:36px;border-radius:8px;background:linear-gradient(110deg,#142b43 0%,#254861 100%);margin:0 0 20px;border-bottom:5px solid #ed792e;}
.hero h1 {margin:12px 0;font-size:clamp(2rem,4vw,3.3rem);line-height:1.12;color:white!important;}
.hero p {max-width:60%;color:#e1eaf2!important;margin:12px 0 0;}
.eyebrow {color:#a33d08;font-size:11px;letter-spacing:.14em;font-weight:700;}
.hero .eyebrow,[data-testid="stSidebar"] .eyebrow {color:#ffad70;}
.hero-art {position:absolute;right:3%;top:8%;width:34%;height:84%;opacity:.8;}
.brand {font-size:25px;font-weight:800;letter-spacing:-1px;color:white;}
.brand b {color:#ff9854;}
.module-icon {font-size:29px;color:#b94a0d;line-height:1;}
.module-name {font-weight:700;font-size:17px;margin:10px 0 4px;color:#172b40;}
.module-desc {font-size:13px;color:#52667a;min-height:48px;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#dce3eb;border-radius:6px;background:white;}
@media(max-width:800px){.hero-art{display:none}.hero{padding:22px}.hero p{max-width:100%}.block-container{padding-top:2rem;}}
</style>''',unsafe_allow_html=True)
if 'rows' not in st.session_state: st.session_state.rows=[]
if st.session_state.get('nav') not in PAGES: st.session_state.nav='Обзор'
def navigate(destination):
 st.session_state.nav=destination
with st.sidebar:
 st.markdown('<div class="brand">STROY<b>NORM</b></div><div class="eyebrow">CONSTRUCTION & ENGINEERING</div>',unsafe_allow_html=True)
 st.divider()
 page=st.radio('РАБОЧЕЕ ПРОСТРАНСТВО',PAGES,key='nav',format_func=lambda x:ICONS[PAGES.index(x)]+'  '+x)
 st.divider()
 project=st.text_input('Название объекта',key='project_name',value=st.session_state.get('project_name','Учебный проект'))
 st.caption('Инженерная платформа · Казахстан')
 st.caption('Учебный проект · РПЗС 25-9')
if page=='Обзор':
 st.markdown('''<div class="hero"><div class="eyebrow">CONSTRUCTION MANAGEMENT / KZ</div><h1>Строительство.<br>Под контролем.</h1><p>Расчёт объёмов, сметная стоимость, поиск поставщиков и контроль выполнения работ в едином пространстве.</p><svg class="hero-art" viewBox="0 0 300 200" fill="none" stroke="#ed792e" stroke-width="1.2"><path d="M30 70L160 20L270 70L140 120Z M30 70V145L140 190L270 145V70 M140 120V190 M160 20V95L270 145 M160 95L30 145 M65 57V132 M100 43V118 M195 36V110 M230 52V128 M30 107L140 152L270 107"/><path stroke-dasharray="4 5" d="M15 160L140 210L285 155 M15 65V160 M285 65V155"/><circle cx="140" cy="120" r="5"/><circle cx="160" cy="20" r="4"/></svg></div>''',unsafe_allow_html=True)
else:
 st.markdown(f'<div class="eyebrow">STROYNORM / 0{PAGES.index(page)+1} / ENGINEERING STUDIO</div>',unsafe_allow_html=True)
st.caption('Учебный прототип · Не заменяет проектирование, экспертизу и проверку действующих норм.')

def num(label,value=1.,min_value=0.,**kw):
 return st.number_input(label,min_value=min_value,value=value,**kw)

def plot(fig):
 fig.update_layout(template='plotly_white',paper_bgcolor='#ffffff',plot_bgcolor='#ffffff',margin=dict(l=20,r=20,t=35,b=20),height=340)
 st.plotly_chart(fig,use_container_width=True)

def model3d(kind,l,h,t,n,qty,unit,opening=0):
 colors={'Бетон':'#a0a6ad','Кладка':'#b95e42','Отделка':'#e3d5b5','Опалубка':'#c18b50','Земляные работы':'#92704d','Арматура':'#63778c'}
 color=colors[kind]; fig=go.Figure()
 if kind=='Арматура':
  # One cylindrical representative bar, true diameter and length.
  angles=[2*math.pi*i/32 for i in range(33)]
  x=[[0]*33,[l]*33]; y=[[t/2*math.cos(a) for a in angles]]*2; z=[[t/2*math.sin(a) for a in angles]]*2
  fig.add_trace(go.Surface(x=x,y=y,z=z,colorscale=[[0,color],[1,color]],showscale=False,hoverinfo='skip'))
  for end in [0,l]:
   fig.add_trace(go.Mesh3d(x=[end]*34,y=[0]+y[0],z=[0]+z[0],i=[0]*32,j=list(range(1,33)),k=list(range(2,34)),color=color,hoverinfo='skip',showlegend=False))
 else:
  depth=t if kind!='Отделка' else min(l,h)*0.015
  x=[0,l,l,0,0,l,l,0]; y=[0,0,depth,depth,0,0,depth,depth]; z=[0,0,0,0,h,h,h,h]
  faces=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
  if kind not in ['Опалубка','Отделка']: faces += [(0,3,2,1),(4,5,6,7)]
  if kind=='Отделка': faces=faces[:1]
  tris=[tri for a,b,c,d in faces for tri in [(a,b,c),(a,c,d)]]
  fig.add_trace(go.Mesh3d(x=x,y=y,z=z,i=[v[0] for v in tris],j=[v[1] for v in tris],k=[v[2] for v in tris],color=color,opacity=.55 if kind=='Земляные работы' else .96,flatshading=True,lighting=dict(ambient=.65,diffuse=.8,specular=.15),hoverinfo='skip',showlegend=False))
  for a,b,c,d in faces:
   ids=[a,b,c,d,a]; fig.add_trace(go.Scatter3d(x=[x[i] for i in ids],y=[y[i] for i in ids],z=[z[i] for i in ids],mode='lines',line=dict(color='#34495e',width=3),hoverinfo='skip',showlegend=False))
  if kind=='Кладка':
   # Illustrative joints only, not a brick quantity calculation.
   for row in range(1,min(40,int(h/.075)+1)):
    zz=row*.075
    if zz<h: fig.add_trace(go.Scatter3d(x=[0,l],y=[-depth*.002]*2,z=[zz]*2,mode='lines',line=dict(color='#ead7c8',width=2),hoverinfo='skip',showlegend=False))
  fig.add_trace(go.Scatter3d(x=[l/2, l/2, l],y=[-depth*.12,depth/2,depth*1.12],z=[0,h*1.08,h/2],mode='text',text=[f'Длина {l:g} м',f'Толщина {t:g} м' if kind!='Отделка' else '',f'Высота {h:g} м'],textfont=dict(color='#172b40',size=13),hoverinfo='skip',showlegend=False))
 fig.update_layout(template='plotly_white',paper_bgcolor='white',height=490,margin=dict(l=0,r=0,t=10,b=0),showlegend=False,uirevision='geometry-'+kind,scene=dict(aspectmode='data',dragmode='orbit',camera=dict(eye=dict(x=1.5,y=-1.8,z=1.1)),xaxis=dict(title='Длина, м',backgroundcolor='#f0f4f8',showbackground=True),yaxis=dict(title='Ширина, м',backgroundcolor='#f0f4f8',showbackground=True),zaxis=dict(title='Высота, м',backgroundcolor='#f0f4f8',showbackground=True)))
 st.markdown('### 3D · Инженерная модель')
 a,b,c=st.columns(3); a.metric('Материал / работа',kind); b.metric('Количество элементов',n); c.metric('Расчёт без запаса',f'{qty:.3f} {unit}')
 st.plotly_chart(fig,use_container_width=True,config={'scrollZoom':True,'displaylogo':False,'responsive':True},key='engineering_3d')
 st.caption('Вращение: перетаскивание мышью · Масштаб: колесо или жест двумя пальцами · Панель графика: перемещение и сброс вида. Показан один элемент в масштабе; цвет материала условный.')
 if opening: st.warning(f'Проёмы {opening:g} м² на элемент вычтены из расчёта, но не показаны геометрически: их размеры и положение не заданы.')
 if kind=='Отделка': st.caption('Показана отделываемая поверхность, а не объём материала.')
 if kind=='Земляные работы': st.caption('Прямоугольный объём выемки без откосов.')

def money(qty, price):
 return float((Decimal(str(qty))*Decimal(str(price))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

def vat_amounts(qty,price,mode,rate):
 cent=Decimal('0.01'); rnd=lambda x:x.quantize(cent,rounding=ROUND_HALF_UP)
 base=rnd(Decimal(str(qty))*Decimal(str(price))); r=Decimal(str(rate))/100
 if mode=='Включён':
  net=rnd(base/(1+r)); return net,base-net,base
 if mode=='Сверх цены':
  tax=rnd(base*r); return base,tax,base+tax
 return base,Decimal(0),base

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

def add_row(name,unit,qty,formula):
 price=num('Цена за единицу, ₸',0.,key='price_'+name, step=100., format='%.2f')
 st.metric('Стоимость позиции, ₸',fmt_money(money(round(qty,6),price)))
 if price==0: st.warning('Цена не задана. Её можно указать позже в ВОР.')
 if st.button('Добавить в ведомость',type='primary'):
  st.session_state.rows.append({'Объект':project,'Работа':name,'Ед. изм.':unit,'Количество':round(qty,6),'Цена, ₸':price,'Сумма, ₸':money(round(qty,6),price),'Формула и данные':formula})
  st.session_state.rev=st.session_state.get('rev',0)+1
  st.success('Позиция добавлена в ВОР.')

def registry(name, fields):
 rows=st.session_state.setdefault(name,[])
 with st.form('new_'+name):
  record={label:st.text_input(label,value=default) for label,default in fields}
  if st.form_submit_button('Добавить запись'):
   if not record[fields[0][0]].strip(): st.error('Заполните первое поле.')
   else: rows.append(record); st.rerun()
 if rows:
  edited=st.data_editor(pd.DataFrame(rows),num_rows='dynamic',key=name+str(st.session_state.get(name+'_rev',0)),hide_index=True)
  if st.button('Сохранить реестр',key='save_'+name):
   st.session_state[name]=edited.fillna('').to_dict('records'); st.session_state[name+'_rev']=st.session_state.get(name+'_rev',0)+1; st.rerun()
  export_tables(name,{'Реестр':pd.DataFrame(rows)})

def parse_number(v):
 x=Decimal(str(v).replace(' ','').replace('\u00a0','').replace('\u202f','').replace(',','.'))
 if not x.is_finite() or x<0: raise ValueError('Некорректное число')
 return float(x)


def solid(fig,x,y,z,color='#a7b3bf',name='Бетон',opacity=1):
    faces=[(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)]
    fig.add_trace(go.Mesh3d(x=x,y=y,z=z,i=[a for a,b,c in faces],j=[b for a,b,c in faces],k=[c for a,b,c in faces],color=color,opacity=opacity,flatshading=True,name=name,showlegend=False))
    for a,b in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]:
        fig.add_trace(go.Scatter3d(x=[x[a],x[b]],y=[y[a],y[b]],z=[z[a],z[b]],mode='lines',line=dict(color='#40566b',width=2),showlegend=False,hoverinfo='skip'))

def cuboid(fig,x,y,z,l,w,h,color='#a7b3bf',name='Бетон',opacity=1):
    solid(fig,[x,x+l,x+l,x,x,x+l,x+l,x],[y,y,y+w,y+w,y,y,y+w,y+w],[z]*4+[z+h]*4,color,name,opacity)

def geometry(kind,L,W,H,T=0,N=1,R=0):
    if min(L,W,H)<=0: raise ValueError('Размеры должны быть положительными.')
    if kind=='Ленточный фундамент':
        if not 0<T<min(L,W)/2: raise ValueError('Ширина ленты должна быть меньше половины меньшей стороны.')
        A=L*W-(L-2*T)*(W-2*T); P=2*(L+W)+2*(L+W-4*T)
        return [('Бетон','м³',A*H),('Опалубка боковых граней','м²',P*H)]
    if kind=='Монолитная плита': return [('Бетон','м³',L*W*H),('Опалубка торцов','м²',2*(L+W)*H)]
    if kind=='Колонны': return [('Бетон','м³',L*W*H*N),('Опалубка','м²',2*(L+W)*H*N)]
    if kind=='Двускатная кровля': return [('Кровельное покрытие','м²',2*L*math.hypot(W/2,H)),('Длина стропила','м',math.hypot(W/2,H))]
    if kind=='Прямая лестница':
        if N<2: raise ValueError('Не менее двух подъёмов.')
        return [('Бетон ступенчатого массива','м³',L*W*H*(N+1)/(2*N)),('Высота подъёма','м',H/N),('Глубина ступени','м',L/N)]
    if kind=='Стена с проёмом':
        if not 0<=R<L or not 0<=T<H: raise ValueError('Проём должен быть меньше стены.')
        return [('Кладка','м³',(L*H-R*T)*W),('Отделка одной стороны','м²',L*H-R*T)]
    raise ValueError('Неизвестный тип')

def advanced():
    kind=st.selectbox('Конструкция',['Ленточный фундамент','Монолитная плита','Колонны','Двускатная кровля','Прямая лестница','Стена с проёмом'])
    left,right=st.columns([1,2]); fig=go.Figure()
    with left:
        L=num('Длина / горизонтальный ход, м',10.,.001,key=kind+'L'); W=num('Ширина / толщина, м',.3 if kind=='Стена с проёмом' else 8.,.001,key=kind+'W'); H=num('Высота / подъём, м',.8,.001,key=kind+'H')
        T=num('Ширина ленты, м',.4,.001,key=kind+'T') if kind=='Ленточный фундамент' else num('Высота проёма, м',.5,key=kind+'T') if kind=='Стена с проёмом' else 0
        R=num('Ширина проёма, м',1.,key=kind+'R') if kind=='Стена с проёмом' else 0
        N=num('Количество колонн' if kind=='Колонны' else 'Количество подъёмов',10,2 if kind=='Прямая лестница' else 1,max_value=100,step=1,key=kind+'N') if kind in ['Колонны','Прямая лестница'] else 1
        reserve=num('Запас материалов, %',5.,max_value=100.,key=kind+'reserve')
        view=st.selectbox('Вид',['Изометрия','Сверху','Спереди','Сбоку'])
    try: results=geometry(kind,L,W,H,T,N,R)
    except ValueError as e: st.error(str(e)); return
    if kind=='Ленточный фундамент':
        for x,y,l,w in [(0,0,L,T),(0,W-T,L,T),(0,T,T,W-2*T),(L-T,T,T,W-2*T)]: cuboid(fig,x,y,0,l,w,H)
    elif kind=='Двускатная кровля':
        for y0,y1,z0,z1 in [(0,W/2,0,H),(W/2,W,H,0)]:
            fig.add_trace(go.Mesh3d(x=[0,L,L,0],y=[y0,y0,y1,y1],z=[z0,z0,z1,z1],i=[0,0],j=[1,2],k=[2,3],color='#b95e42',flatshading=True))
    elif kind=='Прямая лестница':
        for i in range(N): cuboid(fig,i*L/N,0,0,L/N,W,(i+1)*H/N)
    elif kind=='Стена с проёмом':
        a=(L-R)/2; b=(H-T)/2
        for x,z,l,h in [(0,0,a,H),(a+R,0,a,H),(a,0,R,b),(a,b+T,R,b)]:
            if l>0 and h>0: cuboid(fig,x,0,z,l,W,h,'#b95e42','Кладка')
    else: cuboid(fig,0,0,0,L,W,H)
    eyes={'Изометрия':dict(x=1.5,y=-1.8,z=1.2),'Сверху':dict(x=0,y=0,z=2.5),'Спереди':dict(x=0,y=-2.5,z=0),'Сбоку':dict(x=2.5,y=0,z=0)}
    fig.update_layout(template='plotly_white',height=480,margin=dict(l=0,r=0,t=0,b=0),showlegend=False,scene=dict(aspectmode='data',dragmode='orbit',camera=dict(eye=eyes[view],up=dict(x=0,y=1,z=0) if view=='Сверху' else dict(x=0,y=0,z=1)),xaxis_title='Длина, м',yaxis_title='Ширина, м',zaxis_title='Высота, м'))
    with right:
        st.plotly_chart(fig,use_container_width=True,config={'scrollZoom':True,'displaylogo':False},key='advanced_'+kind+view)
        st.caption('Геометрическая модель в метрах. Колонны: показан один элемент. Лестница: сплошной ступенчатый массив, не расчёт несущей плиты. Кровля: без свесов.')
    st.subheader('Спецификация и результаты')
    rows=[{'Наименование':name,'Ед. изм.':unit,'Количество':round(q,6),'С запасом':round(q*(1+reserve/100),6) if name not in ['Длина стропила','Высота подъёма','Глубина ступени'] else None} for name,unit,q in results]
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
    eligible=[r for r in rows if r['С запасом'] is not None]
    if st.button('Перенести материалы в ВОР',type='primary'):
        for r in eligible:
            st.session_state.rows.append({'Объект':project,'Работа':kind+' — '+r['Наименование'],'Ед. изм.':r['Ед. изм.'],'Количество':r['С запасом'],'Цена, ₸':0.,'Сумма, ₸':0.,'Формула и данные':f'{kind}: L={L}, W={W}, H={H}, T={T}, N={N}, R={R}, запас={reserve}%'})
        st.session_state.rev=st.session_state.get('rev',0)+1; st.success('Материалы добавлены в ВОР. Укажите цены в смете.')
    export_tables('geometry',{'Спецификация':pd.DataFrame(rows),'Размеры':pd.DataFrame([dict(L=L,W=W,H=H,T=T,N=N,R=R)])})
    st.caption('Предварительный геометрический расчёт, без проверки несущей способности, армирования и нормативного проектирования.')

if page=='Обзор':
 st.subheader('Панель проекта')
 st.caption(project)
 a,b,c=st.columns(3); a.metric('Рабочие модули',len(PAGES)-1); b.metric('Позиций ВОР',len(st.session_state.rows)); c.metric('Смета с НДС, ₸',fmt_money(sum((vat_amounts(r['Количество'],r['Цена, ₸'],r.get('НДС режим','Без НДС'),r.get('НДС %',16))[2] for r in st.session_state.rows),Decimal(0))))
 st.markdown('### Инженерные инструменты')
 modules=[(ICONS[i],PAGES[i],d,PAGES[i]) for i,d in enumerate(['','Объёмы и материалы с формулами.','Расценки, НДС и Excel.','Поиск и проверка предложений.','Договорные объёмы и остатки.']) if i]
 for offset in range(0,len(modules),2):
  cols=st.columns(2)
  for col,(icon,title,desc,dest) in zip(cols,modules[offset:offset+2]):
   with col:
    with st.container(border=True):
     st.markdown(f'<div class="module-icon">{icon}</div><div class="module-name">{title}</div><div class="module-desc">{desc}</div>',unsafe_allow_html=True)
     st.button('Открыть →',key='open_'+dest,on_click=navigate,args=(dest,),use_container_width=True)
 st.divider()
 st.caption('Инженерные расчёты и сметы работают независимо от внешних сервисов.')

elif page=='Инженерный калькулятор':
 st.header('Расчёт объёмов и материалов')
 mode=st.radio('Режим калькулятора',['Конструкции 3D','Базовые объёмы'],horizontal=True)
 if mode=='Конструкции 3D':
  advanced()
 else:
  kind=st.selectbox('Вид работ',['Бетон','Кладка','Отделка','Опалубка','Земляные работы','Арматура'])
  if kind=='Арматура':
   d=num('Диаметр стержня, мм',12.,0.1); l=num('Длина одного стержня, м',6.,0.001); n=num('Количество стержней',10,1,step=1)
   qty=math.pi*(d/1000)**2/4*l*n*7850; unit='кг'; formula=f'π × ({d}/1000)² / 4 × {l} × {n} × 7850'; st.caption('Теоретическая масса при плотности стали 7850 кг/м³; без нахлёстов и отходов.')
   model3d(kind,l,d/1000,d/1000,n,qty,unit)
  else:
   a,b,c=st.columns(3)
   l=a.number_input('Длина, м',min_value=0.001,value=12.); h=b.number_input('Высота / глубина, м',min_value=0.001,value=0.8); t=c.number_input('Ширина / толщина, м',min_value=0.001,value=0.6,disabled=kind=='Отделка')
   n=num('Количество элементов',1,1,step=1)
   opening=num('Площадь проёмов на элемент, м²',0.) if kind in ['Бетон','Кладка','Отделка'] else 0.
   if opening>l*h: st.error('Проёмы превышают площадь элемента.'); st.stop()
   if kind=='Отделка': qty=(l*h-opening)*n; unit='м²'; formula=f'({l} × {h} − {opening}) × {n}'
   elif kind=='Опалубка': qty=2*(l+t)*h*n; unit='м²'; formula=f'2 × ({l} + {t}) × {h} × {n}'; st.caption('Четыре вертикальные грани прямоугольного элемента, без дна и верха.')
   else: qty=(l*h-opening)*t*n; unit='м³'; formula=f'({l} × {h} − {opening}) × {t} × {n}'
   model3d(kind,l,h,t,n,qty,unit,opening)
  reserve=num('Запас, %',0.); base=qty; qty*=1+reserve/100; formula+=f' × (1 + {reserve}/100)'
  a,b=st.columns(2); a.metric('Чистый объём / масса',f'{base:.3f} {unit}'); b.metric('С учётом запаса',f'{qty:.3f} {unit}'); st.code(formula); add_row(kind,unit,qty,formula)

elif page=='ВОР и смета':
 st.header('Ведомость объёмов работ и смета')
 with st.expander('Добавить позицию вручную',expanded=not st.session_state.rows):
  with st.form('manual'):
   name=st.text_input('Наименование работ'); unit=st.selectbox('Единица',['м³','м²','м','кг','т','шт','компл.','усл.'])
   qty=num('Количество',1.,step=0.001,format='%.6f'); price=num('Цена за единицу, ₸',0.,step=100.,format='%.2f')
   if st.form_submit_button('Добавить'):
    if not name.strip() or qty<=0: st.error('Укажите наименование и положительный объём.')
    else:
     st.session_state.rows.append({'Объект':project,'Работа':name,'Ед. изм.':unit,'Количество':qty,'Цена, ₸':price,'Сумма, ₸':money(qty,price),'Формула и данные':'Ручной ввод'}); st.session_state.rev=st.session_state.get('rev',0)+1; st.rerun()
 if st.session_state.rows:
  st.caption('Редактируйте количество и цену прямо в таблице. Подтвердите ввод клавишей Enter. Итоги пересчитываются автоматически и показаны ниже.')
  for r in st.session_state.rows:
   if not isinstance(r.get('id'),str): r['id']=uuid.uuid4().hex
  for r in st.session_state.rows:
   r.setdefault('НДС режим','Без НДС'); r.setdefault('НДС %',16.); r.setdefault('Категория','СМР')
  df=pd.DataFrame(st.session_state.rows)
  for col in ['Количество','Цена, ₸','Сумма, ₸']: df[col]=df[col].astype(float)
  with st.container():
   edited=st.data_editor(df,hide_index=True,use_container_width=True,key='estimate_'+str(st.session_state.get('rev',0)),disabled=['Объект','Сумма, ₸','Формула и данные','id'],column_config={'id':None,'Количество':st.column_config.NumberColumn(min_value=0.,format='%.6f',required=True),'Цена, ₸':st.column_config.NumberColumn(min_value=0.,format='%.2f',required=True),'Сумма, ₸':None,'НДС режим':st.column_config.SelectboxColumn(options=['Без НДС','Сверх цены','Включён'],required=True),'НДС %':st.column_config.NumberColumn(min_value=0.,max_value=100.,required=True),'Категория':st.column_config.SelectboxColumn(options=['Материалы','СМР','Механизмы'],required=True)})
   if st.button('Сохранить изменения',type='primary') or not edited.equals(df):
    if edited[['Количество','Цена, ₸','НДС %']].isna().any().any() or (edited['НДС %']>100).any() or not all(math.isfinite(float(v)) and v>=0 for v in edited[['Количество','Цена, ₸','НДС %']].to_numpy().ravel()): st.error('Введите корректные неотрицательные числа.')
    else:
     for idx in edited.index:
      edited.at[idx,'Сумма, ₸']=money(edited.at[idx,'Количество'],edited.at[idx,'Цена, ₸'])
     st.session_state.rows=edited.to_dict('records'); st.session_state.rev=st.session_state.get('rev',0)+1; st.rerun()
  for r in st.session_state.rows: r['Сумма, ₸']=money(r['Количество'],r['Цена, ₸'])
  df=pd.DataFrame(st.session_state.rows).drop(columns=['id'],errors='ignore'); total=sum((Decimal(str(r['Сумма, ₸'])) for r in st.session_state.rows),Decimal(0))
  st.caption('Режим НДС задаётся отдельно для каждой позиции. Для цен из мониторинга используется исходный налоговый режим.')
  totals=[Decimal(0),Decimal(0),Decimal(0)]; out=[]
  for r in st.session_state.rows:
   n,t,g=vat_amounts(r['Количество'],r['Цена, ₸'],r['НДС режим'],r['НДС %'])
   totals=[a+b for a,b in zip(totals,[n,t,g])]
   out.append({**r,'Без НДС, ₸':float(n),'НДС, ₸':float(t),'С НДС, ₸':float(g)})
  net,vat,gross=totals
  a,b,c=st.columns(3); a.metric('Без НДС',fmt_money(net)+' ₸'); b.metric('НДС',fmt_money(vat)+' ₸'); c.metric('Итого',fmt_money(gross)+' ₸')
  if (df['Цена, ₸']==0).any(): st.warning('Есть позиции без цены. Итог неполный.')
  df=pd.DataFrame(out).drop(columns=['id','Сумма, ₸'],errors='ignore')
  st.dataframe(df,hide_index=True,use_container_width=True)
  export_tables('VOR',{'ВОР':df,'Итоги':pd.DataFrame({'Показатель':['Без НДС','НДС','Итого'],'Сумма, ₸':[float(net),float(vat),float(gross)]})})
  i=st.selectbox('Удалить позицию',range(len(df)),format_func=lambda i:f'{i+1}. {df.iloc[i]["Работа"]}')
  if st.button('Удалить выбранную'): st.session_state.rows.pop(i); st.session_state.rev=st.session_state.get('rev',0)+1; st.rerun()
 st.caption('Расценки и ставка НДС задаются пользователем. Не начисляйте НДС повторно. Данные текущей сессии.')

elif page=='Выполнение работ':
 st.header('Накопительная ведомость выполнения')
 st.caption('Стоимость выполнения ниже рассчитана по введённой единичной цене (до отдельного начисления НДС, если применимо).')
 st.caption('Рабочий реестр ПТО: договорный объём, предыдущее выполнение, текущий период и остаток. Не официальная форма акта.')
 rows=st.session_state.rows
 if not rows: st.info('Сначала добавьте позиции в ВОР.')
 else:
  for r in rows:
   if not isinstance(r.get('id'),str): r['id']=__import__('uuid').uuid4().hex
  period=st.text_input('Отчётный период','Текущий месяц'); records=[]
  for r in rows:
   with st.expander(f"{r['Работа']} · {r['Количество']} {r['Ед. изм.']}"):
    a,b=st.columns(2); saved=st.session_state.setdefault('progress',{}).get(r['id'],[0.,0.]); prev=a.number_input('Ранее выполнено',min_value=0.,value=float(saved[0]),key='prev_'+r['id']); cur=b.number_input('За период',min_value=0.,value=float(saved[1]),key='cur_'+r['id']); st.session_state.progress[r['id']]=[prev,cur]; remaining=r['Количество']-prev-cur
    if remaining < -1e-8: st.error('Превышение договорного объёма.')
    records.append({'Объект':r['Объект'],'Работа':r['Работа'],'Ед. изм.':r['Ед. изм.'],'Договор':r['Количество'],'Ранее':prev,'За период':cur,'Накопительно':prev+cur,'Остаток':round(remaining,6),'Цена, ₸':r['Цена, ₸'],'За период, ₸':money(cur,r['Цена, ₸']),'Накопительно, ₸':money(prev+cur,r['Цена, ₸'])})
  df=pd.DataFrame(records); st.dataframe(df,hide_index=True); st.metric('Выполнение за период, ₸',fmt_money(sum(Decimal(str(x['За период, ₸'])) for x in records))); export_tables('Performance',{'Выполнение':df,'Период':pd.DataFrame({'Период':[period]})})

elif page=='Мониторинг цен':
 st.header('Рынок строительных материалов')
 st.caption('Прямой поиск в Google и сравнение проверенных предложений поставщиков.')
 fields=['Регион','Категория','Наименование','Ед. изм.','Поставщик','Источник','Дата','Цена, ₸','НДС режим','НДС %','Тип цены']
 quotes=st.session_state.setdefault('price_quotes',[])
 def validate_quote(r):
  x={k:str(r[k]).strip() for k in fields}
  for k in fields:
   if not x[k]: raise ValueError('Пустое поле: '+k)
  x['Цена, ₸']=parse_number(x['Цена, ₸']); x['НДС %']=parse_number(x['НДС %'])
  if x['Цена, ₸']<=0 or x['НДС %']>100: raise ValueError('Проверьте цену и НДС')
  if x['НДС режим'] not in ['Включён','Сверх цены','Без НДС']: raise ValueError('Неизвестный режим НДС')
  if x['Тип цены'] not in ['Рыночная','Договорная','Себестоимость','Нормативная']: raise ValueError('Неизвестный тип цены')
  d=date.fromisoformat(x['Дата'][:10]); x['Дата']=d.isoformat()
  if d>date.today(): raise ValueError('Дата предложения в будущем')
  return x
 def quote_net(r):
  return money(1,Decimal(str(r['Цена, ₸']))/(1+Decimal(str(r['НДС %']))/100)) if r['НДС режим']=='Включён' else r['Цена, ₸']
 from urllib.parse import urlencode
 with st.container(border=True):
  st.subheader('Поиск поставщиков в Google')
  st.caption('Введите характеристики. Поиск откроется в новой вкладке; цены проверяются вручную.')
  sr=st.text_input('Регион поиска','Астана, Казахстан')
  sn=st.text_input('Материал или работа',placeholder='Бетон В20 М250')
  su=st.selectbox('Единица измерения',['м³','м²','м','кг','т','шт','компл.','час','усл.'])
  query=f'{sr.strip()} {sn.strip()} цена за {su} тенге'
  st.link_button('🔎 Открыть поиск в Google','https://www.google.com/search?'+urlencode({'q':query}),disabled=not bool(sr.strip() and sn.strip()),use_container_width=True)
  st.caption('Проверьте цену, дату, НДС и доставку на сайте поставщика. Данные поиска автоматически подставятся в форму ниже.')
 st.subheader('Сравнение поставщиков')
 st.caption('1. Найдите материал в Google. 2. Внесите цену поставщика. 3. Добавьте следующее предложение.')
 st.metric('Предложений в реестре',len(quotes))
 if st.session_state.pop('quote_saved_notice',False): st.success('Предложение сохранено. Можно добавить следующее.')
 with st.container(border=True):
  st.markdown('**Новое предложение**')
  st.write(f'{sr} · {sn or "Укажите материал в поиске выше"} · {su}')
  category=st.selectbox('Категория',['Материалы','СМР','Механизмы'],key='quote_category')
  mode=st.selectbox('НДС',['Включён','Сверх цены','Без НДС'],key='quote_mode')
  rate=0. if mode=='Без НДС' else num('Ставка НДС, %',16.,max_value=100.,key='quote_rate')
  with st.form('quote_add_'+str(st.session_state.get('quote_form_rev',0))):
   supplier=st.text_input('Поставщик / организация')
   price=num('Цена за единицу, ₸',0.,format='%.2f')
   source=st.text_input('Ссылка на сайт или номер КП')
   with st.expander('Дополнительные параметры'):
    day=st.date_input('Дата предложения',max_value=date.today())
    kind=st.selectbox('Тип цены',['Рыночная','Договорная','Себестоимость','Нормативная'])
   if st.form_submit_button('Добавить предложение',type='primary',use_container_width=True):
    try:
     record=validate_quote(dict(zip(fields,[sr,category,sn,su,supplier,source,day,price,mode,rate,kind])))
     quotes.append(record)
     st.session_state.quote_form_rev=st.session_state.get('quote_form_rev',0)+1
     st.session_state.quote_saved_notice=True
     st.rerun()
    except ValueError as e: st.error(str(e))
 if quotes:
  with st.expander('Редактировать или удалить предложение'):
   idx=st.selectbox('Выберите запись',list(range(len(quotes))),format_func=lambda i:f"{i+1}. {quotes[i]['Поставщик']} — {quotes[i]['Наименование']} — {quotes[i]['Цена, ₸']} ₸")
   old=quotes[idx]
   with st.form('quote_edit_'+str(idx)+'_'+str(st.session_state.get('quote_edit_rev',0))):
    es=st.text_input('Поставщик',old['Поставщик']); ep=num('Цена, ₸',float(old['Цена, ₸']),format='%.2f'); eu=st.text_input('Источник',old['Источник'])
    em=st.selectbox('НДС',['Включён','Сверх цены','Без НДС'],index=['Включён','Сверх цены','Без НДС'].index(old['НДС режим'])); er=num('Ставка, %',float(old['НДС %']),max_value=100.)
    if st.form_submit_button('Сохранить изменения'):
     try:
      quotes[idx]=validate_quote({**old,'Поставщик':es,'Цена, ₸':ep,'Источник':eu,'НДС режим':em,'НДС %':0 if em=='Без НДС' else er}); st.session_state.quote_edit_rev=st.session_state.get('quote_edit_rev',0)+1; st.rerun()
     except ValueError as e: st.error(str(e))
   confirm=st.checkbox('Подтверждаю удаление',key='quote_confirm_'+str(idx))
   if st.button('Удалить запись',disabled=not confirm):
    quotes.pop(idx); st.session_state.quote_edit_rev=st.session_state.get('quote_edit_rev',0)+1; st.rerun()
  st.dataframe(pd.DataFrame(quotes)[['Поставщик','Наименование','Регион','Ед. изм.','Цена, ₸','НДС режим','Дата','Источник']],hide_index=True,use_container_width=True)
 with st.expander('Импорт прайс-листа Excel'):
  export_tables('price_template',{'Прайс':pd.DataFrame(columns=fields)})
  f=st.file_uploader('Заполненный шаблон XLSX',type=['xlsx'],key='price_import')
  if f and st.button('Импортировать предложения'):
   try:
    incoming=[validate_quote(r) for r in pd.read_excel(f,keep_default_na=False).to_dict('records')]; quotes.extend(incoming); st.success(f'Добавлено: {len(incoming)}')
   except Exception as e: st.error(str(e))
 if quotes:
  df=pd.DataFrame([validate_quote(r) for r in quotes]); df['Без НДС, ₸']=[quote_net(r) for r in df.to_dict('records')]; df['Возраст, дней']=[(date.today()-date.fromisoformat(d)).days for d in df['Дата']]
  groups=['Регион','Категория','Наименование','Ед. изм.','Тип цены']; options=list(df[groups].drop_duplicates().itertuples(index=False,name=None)); chosen=st.selectbox('Сопоставимые предложения',options,format_func=lambda x:' / '.join(x)); subset=df.copy()
  for col,val in zip(groups,chosen): subset=subset[subset[col]==val]
  days=st.slider('Максимальный возраст цены, дней',1,365,30); fresh=subset[subset['Возраст, дней']<=days].sort_values('Дата').drop_duplicates('Поставщик',keep='last')
  st.dataframe(subset,hide_index=True,use_container_width=True)
  if fresh.empty: st.warning('Нет предложений в выбранном периоде.')
  else:
   a,b,c=st.columns(3); a.metric('Минимум без НДС',fmt_money(fresh['Без НДС, ₸'].min())); b.metric('Среднее без НДС',fmt_money(fresh['Без НДС, ₸'].mean())); c.metric('Максимум без НДС',fmt_money(fresh['Без НДС, ₸'].max())); st.caption(f'Поставщиков: {len(fresh)}. Среднее арифметическое последних предложений; доставка и комплектация должны быть сопоставимы.')
   best=fresh.loc[fresh['Без НДС, ₸'].idxmin()]; st.info(f"Минимальная цена без НДС: {best['Поставщик']} — {fmt_money(best['Без НДС, ₸'])} ₸. Проверьте доставку и комплектацию.")
   if len(fresh)<3: st.warning('Менее трёх поставщиков: выборка ограничена.')
   selection=st.selectbox('Расценка для ВОР',list(fresh.index),format_func=lambda i:f"{fresh.loc[i,'Поставщик']} — {fmt_money(fresh.loc[i,'Без НДС, ₸'])} ₸ без НДС")
   qty=num('Объём для ВОР',1.,step=0.001,format='%.6f')
   if st.button('Перенести предложение в ВОР',disabled=qty<=0):
    r=fresh.loc[selection]; p=float(r['Цена, ₸']); st.session_state.rows.append({'id':uuid.uuid4().hex,'Объект':project,'Работа':r['Наименование'],'Ед. изм.':r['Ед. изм.'],'Количество':qty,'Цена, ₸':p,'Сумма, ₸':money(qty,p),'НДС режим':r['НДС режим'],'НДС %':float(r['НДС %']),'Категория':r['Категория'],'Формула и данные':f"{r['Тип цены']} | {r['Поставщик']} | {r['Дата']} | {r['Источник']}"}); st.session_state.rev=st.session_state.get('rev',0)+1; st.success('Расценка зафиксирована в ВОР.')
  history=subset.groupby('Дата')['Без НДС, ₸'].mean().sort_index(); st.line_chart(history); st.caption('История средних зарегистрированных предложений по датам, не рыночный индекс.')
  export_tables('price_monitor',{'Предложения':df})
 else: st.info('Добавьте реальное предложение или импортируйте прайс-лист. Условных рыночных цен нет.')
 st.caption('Выгружайте реестр в Excel перед закрытием сессии. Проверяйте источник, доставку, спецификацию и налоговый режим перед использованием.')
