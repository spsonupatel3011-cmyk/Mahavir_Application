"""Small helpers used by the invoice templates."""

from decimal import Decimal


def sidebar_counts(request):
    """Context processor: pending online-order count for the staff sidebar badge."""
    if not (request.user.is_authenticated and request.user.is_staff):
        return {}
    from .models import Order
    return {"sidebar_pending_orders": Order.objects.filter(status="pending").count()}


# ---------------------------------------------------------------------------
# Session cart for the public shop
# ---------------------------------------------------------------------------
CART_SESSION_KEY = "shop_cart"


class Cart:
    """A tiny session-backed shopping cart: {product_id(str): qty(str)}."""

    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(CART_SESSION_KEY)
        if cart is None:
            cart = {}
            self.session[CART_SESSION_KEY] = cart
        self.cart = cart

    def add(self, product, quantity):
        pid = str(product.id)
        quantity = Decimal(str(quantity))
        current = Decimal(self.cart.get(pid, "0"))
        self.cart[pid] = str(current + quantity)
        self.save()

    def set_quantity(self, product_id, quantity):
        pid = str(product_id)
        quantity = Decimal(str(quantity))
        if quantity <= 0:
            self.cart.pop(pid, None)
        else:
            self.cart[pid] = str(quantity)
        self.save()

    def remove(self, product_id):
        self.cart.pop(str(product_id), None)
        self.save()

    def clear(self):
        self.session[CART_SESSION_KEY] = {}
        self.save()

    def save(self):
        self.session[CART_SESSION_KEY] = self.cart
        self.session.modified = True

    def __len__(self):
        return len(self.cart)

    def __iter__(self):
        from .models import Product
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)
        products_by_id = {str(p.id): p for p in products}
        for pid, qty in self.cart.items():
            product = products_by_id.get(pid)
            if not product:
                continue
            quantity = Decimal(qty)
            yield {
                "product": product,
                "quantity": quantity,
                "amount": product.price * quantity,
            }

    def get_total(self):
        return sum((item["amount"] for item in self), Decimal("0"))

_ONES = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen",
]
_TENS = [
    "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety",
]


def _two_digits(n):
    if n < 20:
        return _ONES[n]
    tens, ones = divmod(n, 10)
    return (_TENS[tens] + (" " + _ONES[ones] if ones else "")).strip()


def _three_digits(n):
    hundred, rest = divmod(n, 100)
    parts = []
    if hundred:
        parts.append(_ONES[hundred] + " Hundred")
    if rest:
        parts.append(_two_digits(rest))
    return " ".join(parts)


def number_to_indian_words(number):
    """Convert an integer to words using the Indian numbering system
    (Crore / Lakh / Thousand)."""
    number = int(number)
    if number == 0:
        return "Zero"
    if number < 0:
        return "Minus " + number_to_indian_words(-number)

    crore, number = divmod(number, 10000000)
    lakh, number = divmod(number, 100000)
    thousand, number = divmod(number, 1000)
    hundred = number

    parts = []
    if crore:
        parts.append(_three_digits(crore) + " Crore")
    if lakh:
        parts.append(_three_digits(lakh) + " Lakh")
    if thousand:
        parts.append(_three_digits(thousand) + " Thousand")
    if hundred:
        parts.append(_three_digits(hundred))
    return " ".join(parts)


def amount_in_words_inr(amount):
    """Render a decimal rupee amount as 'INR X Only' the way Indian tax
    invoices print it, including paise if present."""
    amount = round(float(amount or 0), 2)
    rupees = int(amount)
    paise = round((amount - rupees) * 100)
    words = "INR " + number_to_indian_words(rupees) + " Rupees"
    if paise:
        words += " and " + number_to_indian_words(paise) + " Paise"
    words += " Only"
    return words
