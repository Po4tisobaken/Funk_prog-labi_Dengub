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
    # map копирует найденный заказ; для None функция копирования не вызывается.
    return OptionalBox(
        next(filter(lambda order: order["id"] == order_id, orders), None)
    ).map(lambda order: order.copy()).value


# Явно связываем один аргумент: (связанный аргумент, следующее действие).
# Чистая: только создаёт кортеж и partial, не запускает fn.
# fn — исходная функция, arg — её первый аргумент.
def bind_first(fn, arg):
    # В кортеже: [0] — аргумент, [1] — функция с уже связанным аргументом.
    return arg, partial(fn, arg)


# Уровень 4. Преобразования first и second связаны параметрами функции.
# Чистая при чистых преобразованиях: возвращает результаты двух законов.
def check_functor_laws(box, first, second) -> tuple[bool, bool]:
    return (
        box.map(lambda value: value) == box,  # Тождество.
        box.map(first).map(second) == box.map(
            lambda value: second(first(value))  # Композиция.
        ),
    )


# Проверка работы. Вывод находится за пределами чистых функций.
# Данные сразу связываем с действием; отдельной переменной orders нет.
calculate_totals = bind_first(get_order_totals, [
    {"id": 1, "total": 1200.0, "status": "new"},
    {"id": 2, "total": 850.0, "status": "paid"},
    {"id": 3, "total": 2600.0, "status": "cancelled"},
])

# calculate_totals[0] — связанный список, [1] — отложенный расчёт.
print("Суммы заказов:")
print(calculate_totals[1]())  # Запуск расчёта без промежуточной переменной.

# Сначала связываем список, затем id; промежуточную функцию не сохраняем.
find_existing = bind_first(bind_first(find_order_by_id, calculate_totals[0])[1], 2)
find_missing = bind_first(bind_first(find_order_by_id, calculate_totals[0])[1], 99)

# В каждом кортеже [0] — связанный id, [1] — действие поиска.
print(f"\nЗаказ с id={find_existing[0]}:")
print(find_existing[1]())

print(f"\nЗаказ с id={find_missing[0]}:")
print(find_missing[1]())

print("\nСумма отсутствующего заказа:")
# Поиск выполняется при создании коробки; map остаётся отложенным.
read_total = bind_first(
    OptionalBox(find_missing[1]()).map,
    lambda order: order["total"],
)
print(read_total[1]().value)  # [0] — преобразование, [1] — запуск map.


# Для законов передаём функции прямо в параметры, без глобальных f и g.
print("\nЗаконы для значения (тождество, композиция):", check_functor_laws(
    OptionalBox(100), lambda value: value + 10, lambda value: value * 2
))
print("Законы для None (тождество, композиция):", check_functor_laws(
    OptionalBox(None), lambda value: value + 10, lambda value: value * 2
))

assert check_functor_laws(
    OptionalBox(100), lambda value: value + 10, lambda value: value * 2
) == (True, True)
assert check_functor_laws(
    OptionalBox(None), lambda value: value + 10, lambda value: value * 2
) == (True, True)

# Дополнительно проверяем пустой ввод и значение 0, которое не является None.
assert get_order_totals([]) == []
assert find_order_by_id([], 1) is None
assert find_missing[1]() is None
assert OptionalBox(0).map(lambda value: value + 10) == OptionalBox(10)
assert bind_first(lambda value: value + 1, 0)[1]() == 1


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
