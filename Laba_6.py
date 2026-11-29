from dataclasses import dataclass  # Создаёт контейнер и сравнение по значению.
from typing import Callable, Generic, Optional, TypeVar


# Уровень 1. map извлекает сумму из каждого заказа.
# Чистая: создаёт новый список, не меняя исходные заказы.
def get_order_totals(orders: list[dict]) -> list[float]:
    return list(map(lambda order: order["total"], orders))


# Уровень 2. Контейнер со значением или None, если значения нет.
T = TypeVar("T")  # Тип значения до преобразования.
U = TypeVar("U")  # Тип значения после преобразования.


@dataclass(frozen=True)  # Поле value нельзя переназначить.
class OptionalBox(Generic[T]):
    value: Optional[T]  # Значение типа T либо None.

    # Callable[[T], U] — функция, принимающая T и возвращающая U.
    # Чистый map при чистой func: возвращает новую коробку без изменения старой.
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


# Проверка работы. Вывод находится за пределами чистых функций.
# Заказы имеют поля id, total и status указанного в задании вида.
orders = [
    {"id": 1, "total": 1200.0, "status": "new"},
    {"id": 2, "total": 850.0, "status": "paid"},
    {"id": 3, "total": 2600.0, "status": "cancelled"},
]

print("Суммы заказов:")
print(get_order_totals(orders))

print("\nЗаказ с id=2:")
print(find_order_by_id(orders, 2))

print("\nЗаказ с id=99:")
print(find_order_by_id(orders, 99))

print("\nСумма отсутствующего заказа:")
missing_order = OptionalBox(find_order_by_id(orders, 99))
print(missing_order.map(lambda order: order["total"]).value)


# Уровень 4. Законы функтора проверяем для значения и для None.
identity = lambda value: value  # Возвращает значение без изменений.
f = lambda value: value + 10
g = lambda value: value * 2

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


# Рефлексия:
# Функтор позволяет преобразовать содержимое, сохраняя контейнер OptionalBox.
# Законы проверяются через ==: важны значения, а не совпадение объектов в памяти.
# map не вызывает func для None, поэтому отсутствие заказа безопасно передаётся дальше.
# Для чистоты func должна быть чистой и определённой на значениях коробки.
# Для закона композиции рассматриваем функции, не возвращающие None:
# здесь None означает отсутствие значения, а не обычное содержимое коробки.
# frozen=True защищает поле value, но не замораживает вложенные списки и словари.
