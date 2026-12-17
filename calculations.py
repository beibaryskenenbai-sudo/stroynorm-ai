"""Детерминированные расчёты. Не зависят от сети, Streamlit или ИИ."""
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from math import pi, isfinite
from dataclasses import dataclass, asdict

CENT = Decimal("0.01")
QTY = Decimal("0.000001")

def dec(value):
    try:
        d = Decimal(str(value).replace(" ", "").replace("\u00a0", "").replace("\u202f", "").replace(",", "."))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Введите корректное число.") from None
    if not d.is_finite() or abs(d) > Decimal("1e18"):
        raise ValueError("Число вне допустимого диапазона.")
    return d

def nonnegative(value):
    d = dec(value)
    if d < 0:
        raise ValueError("Значение не может быть отрицательным.")
    return d

def positive(value):
    d = nonnegative(value)
    if d == 0:
        raise ValueError("Значение должно быть больше нуля.")
    return d

def rub(value):
    return dec(value).quantize(CENT, rounding=ROUND_HALF_UP)

def line_amount(quantity, unit_price):
    # Signed quantities are used for material variance; VOR inputs validated separately.
    return rub(dec(quantity) * nonnegative(unit_price))

def quantity_round(value):
    return dec(value).quantize(QTY, rounding=ROUND_HALF_UP)

def money(qty, price):
    return float(line_amount(qty, price))

def tax_summary(amounts, rate, mode):
    """Round each position first, calculate VAT once for the subtotal."""
    amount = sum((rub(a) for a in amounts), Decimal(0))
    rate = nonnegative(rate)
    if rate > 100:
        raise ValueError("Ставка НДС должна быть от 0 до 100%.")
    if mode == "extra":
        net = amount
        vat = rub(net * rate / 100)
        gross = net + vat
    elif mode == "included":
        gross = amount
        vat = rub(gross * rate / (100 + rate))
        net = gross - vat
    elif mode == "none":
        net = gross = amount
        vat = Decimal(0)
    else:
        raise ValueError("Неизвестный режим НДС.")
    return {"net": net, "vat": vat, "gross": gross}

def estimate_total(rows, rate, mode):
    return tax_summary([line_amount(nonnegative(r["Количество"]), r["Цена, ₸"]) for r in rows], rate, mode)

@dataclass(frozen=True)
class Result:
    name: str
    unit: str
    base: float
    quantity: float
    formula: str
    inputs: dict
    assumptions: str
    def snapshot(self):
        return asdict(self)

def calculate_volume(kind, *, length=1, height=1, thickness=1, count=1, openings=0, diameter=12, reserve=0):
    n = positive(count)
    if n != n.to_integral_value():
        raise ValueError("Количество элементов должно быть целым.")
    l = positive(length)
    h = positive(height)
    t = positive(thickness)
    opening = nonnegative(openings)
    d = positive(diameter)
    reserve = nonnegative(reserve)
    if reserve > 1000:
        raise ValueError("Запас не должен превышать 1000%.")
    if kind in ("Бетон", "Кладка", "Отделка") and opening > l*h:
        raise ValueError("Площадь проёмов превышает площадь элемента.")
    if kind == "Арматура":
        base = Decimal(str(pi)) * (d/1000)**2 / 4 * l*n*7850
        unit = "кг"; formula = "m = π × (d/1000)² / 4 × L × n × 7850"
        inputs = {"d, мм": float(d), "L, м": float(l), "n, шт": int(n), "ρ, кг/м³": 7850}
        assumptions = "Теоретическая масса гладкого цилиндра при плотности 7850 кг/м³; нахлёсты, анкеровка и точные спецификации не учтены."
    elif kind == "Опалубка":
        base = 2*(l+t)*h*n
        unit = "м²"; formula = "S = 2 × (L + B) × H × n"
        inputs = {"L, м": float(l), "B, м": float(t), "H, м": float(h), "n, шт": int(n)}
        assumptions = "Четыре вертикальные грани. Дно, верх и отверстия не учтены."
    elif kind == "Отделка":
        base = (l*h-opening)*n
        unit = "м²"; formula = "S = (L × H − Sпроёмов) × n"
        inputs = {"L, м": float(l), "H, м": float(h), "Sпроёмов/элемент, м²": float(opening), "n, шт": int(n)}
        assumptions = "Одна сторона поверхности. Откосы и технологические вычеты учитываются отдельно."
    elif kind in ("Бетон", "Кладка", "Земляные работы"):
        if kind == "Земляные работы":
            if opening: raise ValueError("Для прямоугольной выемки проёмы не применяются.")
            base = l*h*t*n
            formula = "V = L × H × B × n"
            assumptions = "Прямоугольная выемка без откосов, креплений, разрыхления и уплотнения."
        else:
            base = (l*h-opening)*t*n
            formula = "V = (L × H − Sпроёмов) × B × n"
            assumptions = "Прямоугольные элементы постоянной толщины; проёмы проходят на всю толщину."
        unit = "м³"
        inputs = {"L, м": float(l), "B, м": float(t), "H, м": float(h), "n, шт": int(n)}
        if kind != "Земляные работы": inputs["Sпроёмов/элемент, м²"] = float(opening)
    else:
        raise ValueError("Неизвестный тип работ.")
    inputs["Запас, %"] = float(reserve)
    quantity = quantity_round(base*(1+reserve/100))
    return Result(kind, unit, float(base), float(quantity), formula+"; Q = результат × (1 + запас/100)", inputs, assumptions)

def beam(span, load, modulus, width, height, limit):
    L, q, E, b, h, f_limit = map(float, (positive(span), nonnegative(load), positive(modulus), positive(width), positive(height), positive(limit)))
    I = (b/1000)*(h/1000)**3/12
    M = q*L**2/8
    R = q*L/2
    f = 5*q*1000*L**4/(384*E*1e9*I)*1000
    return {"I, м⁴":I,"Mmax, кН·м":M,"R, кН":R,"f, мм":f,"Заданный предел, мм":f_limit,"В пределах заданного предела":f<=f_limit}

def deviation(project, actual, tolerance):
    p, a, t = dec(project), dec(actual), nonnegative(tolerance)
    delta = a-p
    return {"delta":float(delta),"ok":abs(delta)<=t}

def resource_rate(materials, labor, equipment, overhead_pct, profit_pct):
    direct = sum(map(nonnegative,(materials,labor,equipment)),Decimal(0))
    oh = rub(direct*nonnegative(overhead_pct)/100)
    base = direct+oh
    profit = rub(base*nonnegative(profit_pct)/100)
    return {"direct":rub(direct),"overhead":oh,"profit":profit,"rate":rub(base+profit)}

def progress(contract, previous, current, price):
    q, p, c = map(nonnegative,(contract,previous,current))
    return {"done":float(p+c),"remaining":float(q-p-c),"overrun":p+c>q,"period_amount":money(c,price),"cumulative_amount":money(p+c,price)}

def material_usage(volume, norm, actual, price):
    need = nonnegative(volume)*nonnegative(norm)
    delta = nonnegative(actual)-need
    return {"need":float(need),"delta":float(delta),"difference_amount":money(delta,price)}

def local_audit(rows):
    findings = []
    if not rows:
        findings.append("В ВОР нет позиций.")
    for i, r in enumerate(rows,1):
        try:
            q = nonnegative(r["Количество"]); p = nonnegative(r["Цена, ₸"])
            if not q: findings.append(f"Позиция {i}: нулевой объём.")
            if not p: findings.append(f"Позиция {i}: цена не указана.")
            if not str(r.get("Работа","")).strip() or not str(r.get("Ед. изм.","")).strip():
                findings.append(f"Позиция {i}: название или единица отсутствует.")
            if rub(r.get("Сумма, ₸",0)) != line_amount(q,p):
                findings.append(f"Позиция {i}: сумма отличается от количества × цены.")
        except (ValueError, KeyError, TypeError):
            findings.append(f"Позиция {i}: некорректные исходные числа.")
    return findings

# 15 work types. Inputs use metres unless the field explicitly states otherwise.
# Defaults are editable examples, not statutory material consumption norms.
from decimal import ROUND_CEILING

@dataclass(frozen=True)
class Field:
    key: str
    label: str
    default: float
    minimum: float = 0.001
    maximum: float = 10000.0
    step: float = 0.1
    integer: bool = False

L = Field('length','Длина участка, м',6.0)
W = Field('width','Ширина участка / высота стены, м',4.0)
N = Field('count','Одинаковых участков / элементов, шт',1,1,10000,1,True)
O = Field('openings','Площадь проёмов на один участок, м²',0.0,0.0,1000000.0,0.1)
AREA = (L,W,N,O)
PACK = lambda label,default,integer=False: Field('pack',label,default,0,100000,1 if integer else 0.1,integer)
TH = lambda default: Field('thickness','Толщина слоя, м',default,0.001,100,0.01)
MM = lambda default: Field('thickness_mm','Толщина слоя, мм',default,0.1,1000,1.0)
CON = lambda default: Field('consumption','Паспортный расход, кг/(м²·мм)',default,0.001,100,0.1)
PIECE = lambda default_l,default_w: (Field('item_length','Длина изделия, м',default_l,0.001,100,0.01),Field('item_width','Ширина / высота изделия, м',default_w,0.001,100,0.01))
MATERIALS = {
 'Бетон': ('Общестроительные', AREA+(TH(0.2),)),
 'Арматура': ('Общестроительные', (Field('diameter','Диаметр стержня, мм',12.0,1,100,1.0),Field('length','Длина стержня, м',6.0),Field('count','Количество стержней, шт',10,1,10000,1,True))),
 'Кирпичная кладка': ('Общестроительные', AREA+PIECE(0.25,0.065)+(Field('joint_mm','Условная толщина растворного шва, мм',10.0,0,30,1.0),PACK('Кирпичей в поддоне, шт (0 — без упаковок)',0,True))),
 'Кладка из газоблоков': ('Общестроительные', AREA+PIECE(0.6,0.2)+(Field('joint_mm','Условная толщина шва, мм',3.0,0,30,1.0),PACK('Блоков в поддоне, шт (0 — без упаковок)',0,True))),
 'Опалубка': ('Общестроительные', (Field('length','Длина элемента, м',6.0),Field('width','Ширина элемента, м',0.4),Field('height','Высота элемента, м',3.0),N)),
 'Штукатурка': ('Отделочные', AREA+(MM(10.0),CON(1.0),PACK('Масса одного мешка, кг (0 — без упаковок)',25.0))),
 'Покраска': ('Отделочные', AREA+(Field('coats','Количество слоёв, шт',2,1,20,1,True),Field('coverage','Укрывная площадь, м²/л на один слой',10.0,0.01,1000,0.1),PACK('Объём одной банки, л (0 — без упаковок)',10.0))),
 'Стяжка пола': ('Отделочные', AREA+(MM(50.0),CON(2.0),PACK('Масса одного мешка, кг (0 — без упаковок)',25.0))),
 'Керамическая плитка': ('Отделочные', AREA+PIECE(0.6,0.6)+(PACK('Плиток в коробке, шт (0 — без упаковок)',4,True),)),
 'Гипсокартон': ('Отделочные', AREA+PIECE(2.5,1.2)+(Field('coats','Слоёв обшивки одной стороны, шт',1,1,10,1,True),)),
 'Ламинат': ('Отделочные', AREA+(PACK('Полезная площадь пачки, м² (0 — без упаковок)',2.0),)),
 'Земляные работы': ('Другие виды работ', (Field('length','Длина выемки, м',6.0),Field('width','Ширина выемки, м',4.0),Field('thickness','Глубина выемки, м',1.0),N)),
 'Песчано-щебёночная подготовка': ('Другие виды работ', AREA+(TH(0.15),Field('loose_factor','Коэффициент объёма поставки / уплотнённого объёма',1.0,1,3,0.05))),
 'Утепление': ('Другие виды работ', AREA+(TH(0.1),PACK('Площадь одной упаковки при этой толщине, м² (0 — без упаковок)',4.0))),
 'Кровля': ('Другие виды работ', (Field('length','Длина по скату, м',6.0),Field('width','Ширина ската, м',4.0),Field('count','Одинаковых скатов, шт',2,1,1000,1,True),Field('angle','Угол наклона для 3D-схемы, °',30.0,0,80,1.0),PACK('Полезная площадь единицы поставки, м² (0 — без упаковок)',2.0))),
}

@dataclass(frozen=True)
class MaterialResult:
    name: str
    unit: str
    base: float
    quantity: float
    formula: str
    substitution: str
    inputs: dict
    assumptions: str
    area: float | None
    volume: float | None
    packages: int | None
    package_size: float | None
    purchase_quantity: float | None
    geometry: dict
    def snapshot(self):
        return asdict(self)

def _ceil(v):
    return int(v.to_integral_value(rounding=ROUND_CEILING))

def calculate_material(kind, *, reserve=0, **values):
    """Calculate geometry, required material and whole-pack purchase quantity.
    Physical item counts round upward after applying reserve. Pack count always
    rounds upward from the exact unrounded requirement, conserving material.
    """
    if kind not in MATERIALS:
        raise ValueError('Неизвестный вид работ.')
    fields=MATERIALS[kind][1]
    unknown=set(values)-{f.key for f in fields}
    if unknown: raise ValueError('Неизвестные параметры: '+', '.join(sorted(unknown)))
    d={}
    for f in fields:
        v=dec(values.get(f.key,f.default))
        if v<dec(f.minimum) or v>dec(f.maximum) or (f.integer and v!=v.to_integral_value()):
            raise ValueError('Проверьте поле «'+f.label+'».')
        d[f.key]=v
    q=nonnegative(reserve)
    if q>100: raise ValueError('Запас должен быть от 0 до 100%.')
    if kind=='Земляные работы' and q: raise ValueError('Для выемки показывается геометрический объём, без запаса.')
    l=d['length']; n=d['count']; w=d.get('width',Decimal(1)); t=d.get('thickness',Decimal('.02')); o=d.get('openings',Decimal(0))
    if o>l*w: raise ValueError('Проёмы больше поверхности одного элемента.')
    area=(l*w-o)*n if kind not in ('Арматура','Опалубка','Земляные работы') else None
    volume=None; pack=d.get('pack',Decimal(0)); discrete=False
    geometry={'shape':'slab','length':float(l),'width':float(w),'height':float(t)}
    assumptions='Упрощённая геометрия прямоугольного элемента; размеры вводятся пользователем.'
    if kind=='Бетон':
        base=area*t; volume=base; unit='м³'; formula='V = (L × W − Sпроёмов) × n × t'
        expression=f'({l:g} × {w:g} − {o:g}) × {n:g} × {t:g}'
        assumptions='Плита постоянной толщины. Проёмы проходят на всю толщину.'
    elif kind=='Арматура':
        dia=d['diameter']; base=Decimal(str(pi))*(dia/1000)**2/4*l*n*7850; unit='кг'
        formula='m = π × (d/1000)² / 4 × L × n × 7850'; expression=f'π × ({dia:g}/1000)² / 4 × {l:g} × {n:g} × 7850'
        geometry={'shape':'bar','length':float(l),'diameter':float(dia/1000)}
        assumptions='Теоретическая масса круглого стержня; нахлёсты и анкеровка отдельно. Плотность стали 7850 кг/м³.'
    elif kind in ('Кирпичная кладка','Кладка из газоблоков'):
        a=d['item_length']; b=d['item_width']; j=d['joint_mm']/1000
        base=area/((a+j)*(b+j)); unit='шт'; discrete=True
        formula='N = S / ((a + j) × (b + j))'; expression=f'{area:g} / (({a:g} + {j:g}) × ({b:g} + {j:g}))'
        geometry={'shape':'wall','length':float(l),'width':0.18,'height':float(w)}
        assumptions='Один слой кладки по лицевой грани изделия; ориентировочное количество с учётом модульного шва. Перевязка, толщина стены и подрезка требуют отдельной сверки.'
    elif kind=='Опалубка':
        h=d['height']; area=2*(l+w)*h*n; base=area; unit='м²'; formula='S = 2 × (L + W) × H × n'; expression=f'2 × ({l:g} + {w:g}) × {h:g} × {n:g}'
        geometry={'shape':'formwork','length':float(l),'width':float(w),'height':float(h)}
        assumptions='Четыре боковые грани прямоугольного элемента. Верх и дно исключены.'
    elif kind in ('Штукатурка','Стяжка пола'):
        mm=d['thickness_mm']; c=d['consumption']; base=area*mm*c; volume=area*mm/1000; unit='кг'
        formula='m = S × tмм × c'; expression=f'{area:g} × {mm:g} × {c:g}'
        geometry={'shape':'wall' if kind=='Штукатурка' else 'slab','length':float(l),'width':float(mm/1000) if kind=='Штукатурка' else float(w),'height':float(w) if kind=='Штукатурка' else float(mm/1000)}
        assumptions='Расход c — вводимое значение из паспорта конкретной сухой смеси. Значение по умолчанию условное.'
    elif kind=='Покраска':
        coats=d['coats']; coverage=d['coverage']; base=area*coats/coverage; unit='л'
        formula='Vкраски = S × число слоёв / укрывная площадь'; expression=f'{area:g} × {coats:g} / {coverage:g}'
        geometry={'shape':'wall','length':float(l),'width':0.02,'height':float(w)}
        assumptions='Укрывная площадь берётся с упаковки на один слой. Фактический расход зависит от основания и способа нанесения.'
    elif kind in ('Керамическая плитка','Гипсокартон'):
        a=d['item_length']; b=d['item_width']; coats=d.get('coats',Decimal(1)); base=area*coats/(a*b); unit='шт'; discrete=True
        formula='N = S × число слоёв / (a × b)'; expression=f'{area:g} × {coats:g} / ({a:g} × {b:g})'
        if kind=='Гипсокартон': geometry={'shape':'wall','length':float(l),'width':0.0125,'height':float(w)}
        assumptions='Расчёт по площади с округлением вверх. Для точного количества нужна раскладка и учёт подрезки; для ГКЛ — одна сторона обшивки, каркас отдельно.'
    elif kind=='Ламинат':
        base=area; unit='м²'; formula='S = (L × W − Sвычетов) × n'; expression=f'({l:g} × {w:g} − {o:g}) × {n:g}'
        assumptions='Расчёт по чистой площади пола; уточните размер пачки и запас по схеме укладки.'
    elif kind=='Земляные работы':
        base=l*w*t*n; volume=base; unit='м³'; formula='V = L × W × H × n'; expression=f'{l:g} × {w:g} × {t:g} × {n:g}'
        geometry={'shape':'excavation','length':float(l),'width':float(w),'height':float(t)}
        assumptions='Только прямоугольная выемка без откосов, разрыхления и креплений.'
    elif kind=='Песчано-щебёночная подготовка':
        factor=d['loose_factor']; volume=area*t; base=volume*factor; unit='м³'; formula='Vпоставки = S × t × k'; expression=f'{area:g} × {t:g} × {factor:g}'
        assumptions='V геометрический — уплотнённый слой. k — пользовательский коэффициент поставки; 1 означает отсутствие поправки, не норматив.'
    elif kind=='Утепление':
        base=area; volume=area*t; unit='м²'; formula='S = (L × W − Sпроёмов) × n'; expression=f'({l:g} × {w:g} − {o:g}) × {n:g}'
        assumptions='Количество по площади при заданной толщине. Площадь упаковки должна соответствовать толщине изделия.'
    elif kind=='Кровля':
        base=area; unit='м²'; formula='S = L по скату × W × n'; expression=f'{l:g} × {w:g} × {n:g}'
        geometry={'shape':'roof','length':float(l),'width':float(w),'height':0.03,'angle':float(d['angle'])}
        assumptions='Длина измеряется по скату, не горизонтально. Используйте полезную площадь материала с учётом нахлёстов.'
    exact=base*(1+q/100)
    qty=Decimal(_ceil(exact)) if discrete else quantity_round(exact)
    packages=_ceil(exact/pack) if pack>0 else None
    purchase=Decimal(packages)*pack if packages is not None else None
    if purchase is not None and discrete and purchase<qty: raise ValueError('Упаковка не покрывает целое количество изделий.')
    # Nonzero physical quantities should not disappear due to display precision.
    if qty==0 and exact>0: qty=QTY
    inputs={f.label: int(d[f.key]) if f.integer else float(d[f.key]) for f in fields}
    inputs['Запас, %']=float(q)
    return MaterialResult(kind,unit,float(base),float(qty),formula,expression,inputs,assumptions,float(area) if area is not None else None,float(volume) if volume is not None else None,packages,float(pack) if pack>0 else None,float(purchase) if purchase is not None else None,geometry)
