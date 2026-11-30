from functools import partial


# Уровень 1. Каррирование, возвращающее ГЕНЕРАТОР.
# Генератор — это и есть отложенное действие: тело цикла
# не выполняется, пока по нему не начнут итерироваться.
def filter_by(key):
    def by_value(value):
        def by_items(items):
            for item in items:
                if key in item and item[key] == value:
                    yield item          # <-- отложенное действие
        return by_items
    return by_value


# Уровень 2. partial фиксирует ключ, вызов отложен до появления value/items.
filter_by_category = partial(
    lambda key, value, items: filter_by(key)(value)(items),
    "category",
)


# Уровень 3. Предикат, который сам по себе — отложенное сравнение.
greater_than = lambda threshold: lambda x: x > threshold


# ---------- Демонстрация: работа НЕ выполняется при создании ----------
items = [
    {"name": "apple",  "category": "fruit"},
    {"name": "carrot", "category": "vegetable"},
    {"name": "banana", "category": "fruit"},
]


# 1. Создаём отложенное действие — ничего не считается
deferred_fruits = filter_by("category")("fruit")(items)

print("Тип отложенного действия:", type(deferred_fruits).__name__)  # generator
print("До итерации список items ещё не читался")


# 2. Только теперь форсируем — вот здесь выполняется работа
print("Фрукты:", list(deferred_fruits))


# 3. То же через partial: сначала фиксируем value, потом уже items
deferred_by_partial = partial(filter_by_category, "fruit")(items)
print("Через partial:", list(deferred_by_partial))


# 4. Ленивый filter: итератор создан, но прохода нет
numbers = [1, 6, 8, 2, 9]
lazy_numbers = filter(greater_than(5), numbers)   # ни одного сравнения
print("Тип filter:", type(lazy_numbers).__name__)  # filter
print("Числа > 5:", list(lazy_numbers))           # только здесь пошёл проход
