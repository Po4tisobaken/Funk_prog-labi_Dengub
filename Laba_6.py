from dataclasses import dataclass  # Создаёт контейнер и сравнение по значению.
from functools import partial  # Связывает аргумент, не вызывая функцию.
from typing import Callable, Generic, Optional, TypeVar


# Уровень 1. map извлекает сумму из каждого заказа.
# Чистая: создаёт новый список, не меняя исходные заказы.
def get_order_totals(orders: list[dict]) -> list[float]:
    # Встроенный map ленивый, но list сразу вычисляет все его элементы.
    return list(map(lambda order: order["total"], orders))


# Уровень 2. Контейнер со значением или None, если значения нет.
T = TypeVar("T")  # Тип значения до преобразования.
U = TypeVar("U")  # Тип значения после преобразования.


@dataclass(frozen=True)  # Поле value нельзя переназначить.
class OptionalBox(Generic[T]):
    value: Optional[T]  # Значение типа T либо None.

    # Callable[[T], U] — функция, принимающая T и возвращающая U.
    # Чистый map при чистой func: возвращает новую коробку без изменения старой.
    # Сам метод выполняется сразу; отложенный вызов создаём через bind_first ниже.
    def map(self, func: Callable[[T], U]) -> "OptionalBox[U]":
        if self.value is None:  # Проверяем отсутствие, а не ложность значения.
            return OptionalBox(None)
        return OptionalBox(func(self.value))


# Уровень 3. Возвращаем найденный заказ или None.
# Чистая: зависит только от аргументов, исходные данные не меняются.
def find_order_by_id(orders: list[dict], order_id: int) -> Optional[dict]:
    # next берёт первый результат filter; None — если совпадений нет.
    found = next(filter(lambda order: order["id"] == order_id, orders), None)
    # map копирует найденный заказ; для None функция копирования не вызывается.
    return OptionalBox(found).map(lambda order: order.copy()).value


# Явно связываем один аргумент: (связанный аргумент, следующее действие).
# Чистая: только создаёт кортеж и partial, не запускает fn.
# fn — исходная функция, arg — её первый аргумент.
def bind_first(fn, arg):
    # В кортеже: [0] — аргумент, [1] — функция с уже связанным аргументом.
    return arg, partial(fn, arg)


# Проверка работы. Вывод находится за пределами чистых функций.
# Заказы имеют поля id, total и status указанного в задании вида.
orders = [
    {"id": 1, "total": 1200.0, "status": "new"},
    {"id": 2, "total": 850.0, "status": "paid"},
    {"id": 3, "total": 2600.0, "status": "cancelled"},
]

# Шаг 1. Связывание: bound_orders хранит список, calculate_totals — действие.
# Сам расчёт ещё не начался: calculate_totals ждёт вызова без аргументов.
bound_orders, calculate_totals = bind_first(get_order_totals, orders)
print("Суммы заказов:")
print(calculate_totals())  # Шаг 2. Запуск действия и получение результата.

# Отложенный поиск. Сначала связываем список; by_id пока ждёт номер заказа.
search_orders, by_id = bind_first(find_order_by_id, orders)
# Теперь связываем id: existing_id = 2, find_existing — действие без аргументов.
existing_id, find_existing = bind_first(by_id, 2)
# Отдельное действие для id=99. Ни один поиск пока не выполнялся.
missing_id, find_missing = bind_first(by_id, 99)

print(f"\nЗаказ с id={existing_id}:")
print(find_existing())  # Здесь запускается поиск.

print(f"\nЗаказ с id={missing_id}:")
print(find_missing())  # Запуск второго поиска: результат None.

print("\nСумма отсутствующего заказа:")
# Здесь поиск выполняется снова; missing_order — уже готовая коробка с None.
missing_order = OptionalBox(find_missing())
# Отложенный map: bound_func — преобразование, read_total — действие его запуска.
# Связываем функцию чтения total, но сам метод map ещё не вызываем.
bound_func, read_total = bind_first(missing_order.map, lambda order: order["total"])
print(read_total().value)  # Запуск map; .value извлекает None из новой коробки.


# Уровень 4. Законы функтора проверяем для значения и для None.
identity = lambda value: value  # Возвращает значение без изменений.
f = lambda value: value + 10  # Первое преобразование в законе композиции.
g = lambda value: value * 2  # Второе преобразование, выполняемое после f.

for box in (OptionalBox(100), OptionalBox(None)):
    # Тождество: map(identity) даёт коробку с тем же содержимым.
    identity_ok = box.map(identity) == box

    # Композиция: два map равны одному map с последовательным вызовом f и g.
    composition_ok = box.map(f).map(g) == box.map(lambda value: g(f(value)))

    assert identity_ok  # При нарушении закона проверка остановится.
    assert composition_ok
    print(f"\n{box}: тождество — {identity_ok}, композиция — {composition_ok}")

# Дополнительно проверяем пустой ввод и значение 0, которое не является None.
assert get_order_totals([]) == []
assert find_order_by_id([], 1) is None
assert find_order_by_id(orders, 99) is None
assert OptionalBox(0).map(f) == OptionalBox(10)
bound_number, increment = bind_first(lambda value: value + 1, 0)
assert bound_number == 0 and increment() == 1


# Рефлексия:
# Функтор позволяет преобразовать содержимое, сохраняя контейнер OptionalBox.
# Законы проверяются через ==: важны значения, а не совпадение объектов в памяти.
# map не вызывает func для None, поэтому отсутствие заказа безопасно передаётся дальше.
# Для чистоты func должна быть чистой и определённой на значениях коробки.
# Для закона композиции рассматриваем функции, не возвращающие None:
# здесь None означает отсутствие значения, а не обычное содержимое коробки.
# frozen=True защищает поле value, но не замораживает вложенные списки и словари.
# bind_first сохраняет аргумент и действие; вызов действия запускает вычисление.
# Кортеж сам ничего не откладывает — запуск откладывается благодаря partial.
