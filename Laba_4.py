from functools import partial


# Уровень 1. Каррирование через лямбды — как было.
# Отличие: каждый этап завязывает ОДИН параметр и отдаёт его в кортеже
# вместе со следующей функцией: (bound_value, next_fn).
filter_by = lambda key: (
    key,                                          # key завязан здесь
    lambda value: (
        value,                                    # value завязан здесь
        lambda items: [
            item for item in items
            if key in item and item[key] == value
        ],
    ),
)


# Именованная функция, где происходит привязка одного аргумента.
# partial фиксирует "category", а кортеж отдаёт зафиксированное значение наружу.
def bind_first(fn, arg):
    """Завязать один аргумент в функции и выдать его в кортеже."""
    return (arg, partial(fn, arg))


# Уровень 2. Завязываем "category" — получаем ("category", <partial>).
filter_by_category = bind_first(
    lambda key, value, items: filter_by(key)[1](value)[1](items),
    "category",
)


# Уровень 3. Предикат — тот же паттерн: threshold завязан, отдан в кортеже.
greater_than = lambda threshold: (
    threshold,
    lambda x: x > threshold,
)


# ---------- Проверка ----------
items = [
    {"name": "apple",  "category": "fruit"},
    {"name": "carrot", "category": "vegetable"},
    {"name": "banana", "category": "fruit"},
]

# Уровень 1: распаковываем кортежи — видно, что параметр «выдан» наружу
key, by_value = filter_by("category")     # ("category", <fn>)
value, by_items = by_value("fruit")       # ("fruit",    <fn>)
print("Фрукты через каррирование:", by_items(items))

# Уровень 2: partial + кортеж
bound_key, fbc = filter_by_category       # ("category", <partial>)
print("Фрукты через partial:", partial(fbc, "fruit")(items))

# Уровень 3: предикат через кортеж
threshold, check = greater_than(5)        # (5, <fn>)
numbers = [1, 6, 8, 2, 9]
print("Числа > 5:", list(filter(check, numbers)))
