import streamlit as st
import requests, os, json
import pandas as pd
st.set_page_config(page_title='StroyNorm AI',page_icon='🏗️',layout='wide')
st.title('🏗️ StroyNorm AI')
st.caption('BuildAI KZ • РПЗС 25-9 • Прототип 1.0')
PROMPT='Ты учебный инженерный ассистент. Анализируй проектное решение только по предоставленным нормативным выдержкам. Указывай документ и пункт только если они присутствуют в тексте. Если данных недостаточно, сообщи об этом. Извлеки размеры и предложи формулы расчета ВОР, обозначь допущения. Не выдавай заключение о безопасности или окончательном соответствии. Ответ на русском языке.'
with st.sidebar:
 st.header('Настройки ИИ')
 key=st.text_input('Gemini API key',type='password') or os.getenv('GEMINI_API_KEY','')
 model=st.text_input('Модель Gemini','gemini-3.5-flash-lite')
 st.caption('Учебный инструмент. Не заменяет инженерную экспертизу.')
a,b=st.tabs(['ИИ-проверка проекта','Расчёт ВОР'])
with a:
 desc=st.text_area('Описание проектного решения',placeholder='Монолитный фундамент длиной 12 м, шириной 0,6 м и высотой 0,8 м.',height=130)
 docs=st.file_uploader('Нормативные документы (TXT или PDF)',type=['txt','pdf'],accept_multiple_files=True)
 excerpts=st.text_area('Или вставьте нормативные выдержки с номерами пунктов')
 if st.button('Анализировать проект',type='primary'):
  if not key or not desc.strip(): st.error('Введите описание и API-ключ.')
  else:
   try:
    from pypdf import PdfReader
    context=excerpts
    for f in docs:
     content='\n'.join(p.extract_text() or '' for p in PdfReader(f).pages) if f.name.lower().endswith('.pdf') else f.getvalue().decode('utf-8-sig')
     context+='\nДокумент: '+f.name+'\n'+content
    if len(context)>100000: raise ValueError('Слишком большой текст. Загрузите релевантные разделы до 100 000 символов.')
    with st.spinner('ИИ анализирует данные…'):
     r=requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',headers={'x-goog-api-key':key},json={'system_instruction':{'parts':[{'text':PROMPT}]},'contents':[{'parts':[{'text':'Описание: '+desc+'\nНормативные выдержки: '+(context or 'Не предоставлены')}]}]},timeout=90)
     r.raise_for_status(); result='\n'.join(p.get('text','') for p in r.json()['candidates'][0]['content']['parts']); st.session_state['result']=result
   except Exception as e: st.error(f"Ошибка Gemini API: HTTP {e.response.status_code}" if isinstance(e, requests.exceptions.HTTPError) and e.response is not None else type(e).__name__)
 if 'result' in st.session_state:
  st.markdown(st.session_state['result']); st.download_button('Скачать отчёт',st.session_state['result'],'report.txt')
with b:
 kind=st.selectbox('Вид работ',['Бетон','Кладка','Отделка'])
 c1,c2,c3=st.columns(3)
 l=c1.number_input('Длина, м',min_value=0.0,value=12.0); h=c2.number_input('Высота, м',min_value=0.0,value=0.8); t=c3.number_input('Толщина / ширина, м',min_value=0.0,value=0.6,disabled=kind=='Отделка')
 n=st.number_input('Количество одинаковых элементов / поверхностей',min_value=1,value=1,step=1)
 opening=st.number_input('Площадь вычитаемых проёмов на элемент, м²',min_value=0.0,value=0.0)
 if opening>l*h: st.error('Площадь проёмов превышает площадь элемента.')
 else:
  v=(l*h-opening)*n*(1 if kind=='Отделка' else t); unit='м²' if kind=='Отделка' else 'м³'
  st.metric('Расчётный объём',f'{v:.3f} {unit}')
  st.write('Формула: (длина × высота − площадь проёмов) × количество'+(' × толщина' if kind!='Отделка' else ''))
  df=pd.DataFrame([{'Работа':kind,'Ед. изм.':unit,'Количество':round(v,3)}]); st.dataframe(df,hide_index=True); st.download_button('Скачать ВОР (CSV)',df.to_csv(index=False).encode('utf-8-sig'),'VOR.csv')
