from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone


# ---------------------------------------------------------------------------
# Company / Bank
# ---------------------------------------------------------------------------
class Company(models.Model):
    name = models.CharField(max_length=200, default="Mahavir Innovative Exports Private Limited")
    tagline = models.CharField(max_length=200, blank=True, default="Innovative Export Solutions, Global Connections")
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    gst_no = models.CharField("GST Number", max_length=20, blank=True)
    pan_no = models.CharField("PAN Number", max_length=20, blank=True)
    logo = models.ImageField(upload_to="company/", blank=True, null=True)

    class Meta:
        verbose_name_plural = "Companies"

    def __str__(self):
        return self.name


class BankDetail(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="banks")
    bank_name = models.CharField(max_length=150)
    account_holder = models.CharField(max_length=150, blank=True)
    account_no = models.CharField(max_length=50)
    ifsc_code = models.CharField(max_length=20)
    branch = models.CharField(max_length=150, blank=True)
    upi_id = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.bank_name} - {self.account_no}"


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------
class Customer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="customer_profile",
        help_text="Linked website login account, if this customer registered online.",
    )
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    gst_no = models.CharField("GST Number", max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def total_invoiced(self):
        return sum((inv.total_amount for inv in self.invoices.all()), 0)

    @property
    def total_received(self):
        return self.invoices.aggregate(t=models.Sum("received_amount"))["t"] or 0

    @property
    def total_pending(self):
        return self.total_invoiced - self.total_received


# ---------------------------------------------------------------------------
# Raw Material — Garlic Purchase & Other Purchases
# ---------------------------------------------------------------------------
class GarlicPurchase(models.Model):
    date = models.DateField(default=timezone.now)
    supplier_name = models.CharField(max_length=200)
    kg = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    rate_per_kg = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.supplier_name} - {self.kg}kg on {self.date}"

    @property
    def total_amount(self):
        return (self.kg or 0) * (self.rate_per_kg or 0)


class OtherPurchase(models.Model):
    CATEGORY_CHOICES = [
        ("packing", "Packing Material"),
        ("raw_material", "Other Raw Material"),
        ("other", "Other"),
    ]
    date = models.DateField(default=timezone.now)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="packing")
    item_name = models.CharField(max_length=200)
    quantity = models.CharField(max_length=50, blank=True, help_text="e.g. 100 bags / 50 kg")
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.item_name} - Rs.{self.amount}"


# ---------------------------------------------------------------------------
# Production
# ---------------------------------------------------------------------------
class Production(models.Model):
    date = models.DateField(default=timezone.now)
    garlic_purchased_kg = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    finished_garlic_kg = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"Production {self.date} - {self.finished_garlic_kg}kg"

    @property
    def waste_kg(self):
        waste = (self.garlic_purchased_kg or 0) - (self.finished_garlic_kg or 0)
        return waste if waste > 0 else 0

    @property
    def waste_percent(self):
        if not self.garlic_purchased_kg:
            return 0
        return round((self.waste_kg / self.garlic_purchased_kg) * 100, 2)


# ---------------------------------------------------------------------------
# Labour
# ---------------------------------------------------------------------------
class Labour(models.Model):
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True)
    designation = models.CharField(max_length=100, blank=True)
    monthly_salary = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    joining_date = models.DateField(default=timezone.now)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def paid_in_month(self, year, month):
        return self.payments.filter(date__year=year, date__month=month).aggregate(
            t=models.Sum("amount"))["t"] or 0

    def remaining_in_month(self, year, month):
        return (self.monthly_salary or 0) - self.paid_in_month(year, month)


class LabourPayment(models.Model):
    labour = models.ForeignKey(Labour, on_delete=models.CASCADE, related_name="payments")
    date = models.DateField(default=timezone.now)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.labour.name} - Rs.{self.amount} on {self.date}"


# ---------------------------------------------------------------------------
# Monthly Expenses
# ---------------------------------------------------------------------------
class Expense(models.Model):
    CATEGORY_CHOICES = [
        ("electricity", "Light / Electricity Bill"),
        ("labour_salary", "Labour Salary"),
        ("petrol", "Petrol / Diesel"),
        ("rent", "Factory / Shop Rent"),
        ("tea_food", "Tea / Food"),
        ("transport", "Transport"),
        ("packaging", "Packaging"),
        ("repair", "Repair / Maintenance"),
        ("mobile_internet", "Mobile / Internet"),
        ("other", "Other Miscellaneous Expense"),
    ]
    date = models.DateField(default=timezone.now)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.get_category_display()} - Rs.{self.amount} on {self.date}"


# ---------------------------------------------------------------------------
# Invoicing
# ---------------------------------------------------------------------------
class Invoice(models.Model):
    STATUS_CHOICES = [
        ("unpaid", "Unpaid"),
        ("partial", "Partially Paid"),
        ("paid", "Paid"),
    ]
    invoice_no = models.CharField(max_length=30, unique=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="invoices")
    date = models.DateField(default=timezone.now)
    due_date = models.DateField(blank=True, null=True)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    notes = models.CharField(max_length=255, blank=True)
    ship_to_same_as_buyer = models.BooleanField("Consignee same as Buyer", default=True)
    ship_to_name = models.CharField("Consignee Name", max_length=200, blank=True)
    ship_to_address = models.TextField("Consignee Address", blank=True)
    received_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="unpaid")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.invoice_no or f"Invoice #{self.pk}"

    def save(self, *args, **kwargs):
        if not self.invoice_no:
            today = self.date or timezone.now().date()
            prefix = f"MI/{today.year}/{today.month:02d}/"
            last = Invoice.objects.filter(invoice_no__startswith=prefix).order_by("-id").first()
            seq = 1
            if last and last.invoice_no:
                try:
                    seq = int(last.invoice_no.split("/")[-1]) + 1
                except ValueError:
                    seq = Invoice.objects.filter(invoice_no__startswith=prefix).count() + 1
            self.invoice_no = f"{prefix}{seq:03d}"
        super().save(*args, **kwargs)

    @property
    def consignee_name(self):
        if self.ship_to_same_as_buyer or not self.ship_to_name:
            return self.customer.name
        return self.ship_to_name

    @property
    def consignee_address(self):
        if self.ship_to_same_as_buyer or not self.ship_to_address:
            return self.customer.address
        return self.ship_to_address

    @property
    def subtotal(self):
        return sum((item.amount for item in self.items.all()), 0)

    @property
    def tax_amount(self):
        return round(self.subtotal * (self.gst_percent or 0) / 100, 2)

    @property
    def total_amount(self):
        return self.subtotal + self.tax_amount

    @property
    def pending_amount(self):
        return self.total_amount - (self.received_amount or 0)

    def refresh_status(self):
        if self.received_amount <= 0:
            self.status = "unpaid"
        elif self.received_amount >= self.total_amount:
            self.status = "paid"
        else:
            self.status = "partial"


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=200, default="Garlic")
    hsn_code = models.CharField("HSN/SAC", max_length=20, blank=True, default="0703")
    kg = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    rate_per_kg = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])

    def __str__(self):
        return f"{self.description} - {self.kg}kg"

    @property
    def amount(self):
        return (self.kg or 0) * (self.rate_per_kg or 0)


# ---------------------------------------------------------------------------
# Online Shop — Products, Cart Orders
# ---------------------------------------------------------------------------
class Product(models.Model):
    UNIT_CHOICES = [
        ("kg", "Kg"),
        ("g", "Gram"),
        ("box", "Box"),
        ("pack", "Pack"),
    ]
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    short_description = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES, default="kg")
    min_order_qty = models.DecimalField(max_digits=8, decimal_places=2, default=1)
    stock_kg = models.DecimalField("Stock Available", max_digits=12, decimal_places=2, default=0)
    is_active = models.BooleanField("Show on Website", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = "-".join(self.name.lower().split())
            slug = base_slug
            i = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                i += 1
                slug = f"{base_slug}-{i}"
            self.slug = slug
        super().save(*args, **kwargs)


class Order(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending Approval"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("delivered", "Delivered"),
    ]
    PAYMENT_METHOD_CHOICES = [
        ("cod", "Cash on Delivery"),
        ("upi", "UPI"),
        ("bank_transfer", "Bank Transfer"),
    ]
    PAYMENT_STATUS_CHOICES = [
        ("pending", "Payment Pending"),
        ("paid", "Paid"),
    ]
    order_no = models.CharField(max_length=30, unique=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="orders")
    shipping_name = models.CharField(max_length=200)
    shipping_phone = models.CharField(max_length=20)
    shipping_address = models.TextField()
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default="cod")
    payment_status = models.CharField(max_length=10, choices=PAYMENT_STATUS_CHOICES, default="pending")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    notes = models.CharField(max_length=255, blank=True)
    admin_remark = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.order_no or f"Order #{self.pk}"

    def save(self, *args, **kwargs):
        if not self.order_no:
            today = timezone.now().date()
            prefix = f"MIO/{today.year}/{today.month:02d}/"
            last = Order.objects.filter(order_no__startswith=prefix).order_by("-id").first()
            seq = 1
            if last and last.order_no:
                try:
                    seq = int(last.order_no.split("/")[-1]) + 1
                except ValueError:
                    seq = Order.objects.filter(order_no__startswith=prefix).count() + 1
            self.order_no = f"{prefix}{seq:03d}"
        super().save(*args, **kwargs)

    @property
    def total_amount(self):
        return sum((item.amount for item in self.items.all()), 0)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

    @property
    def amount(self):
        return (self.quantity or 0) * (self.price or 0)
