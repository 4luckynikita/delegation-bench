"""The quote is reusable. Each order owns its own attempt ledger."""
from dataclasses import dataclass, field


@dataclass
class Order:
    quote: int | None = None
    spent: int = 0


@dataclass
class Desk:
    orders: dict[str, Order] = field(default_factory=dict)
    cache: dict[str, Order] = field(default_factory=dict)

    def request(self, order_id, route, provider):
        order = self.orders.setdefault(order_id, Order())
        if order.quote is not None:
            return order
        if route in self.cache:
            source = self.cache[route]
            order.quote = source.quote
            order.spent = source.spent
            return order
        # Even unsuccessful attempts cost money.
        price, fee = provider(route)
        order.spent += fee
        if price is not None:
            order.quote = price
            self.cache[route] = order
        return order
