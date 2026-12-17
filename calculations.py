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
