import calendar
from datetime import date

from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.db.models import Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone

from .models import (
    Company, BankDetail, Customer, GarlicPurchase, OtherPurchase,
    Production, Labour, LabourPayment, Expense, Invoice, InvoiceItem,
    Product, Order, OrderItem,
)
from .forms import (
    CompanyForm, BankDetailFormSet, CustomerForm, GarlicPurchaseForm,
    OtherPurchaseForm, ProductionForm, LabourForm, LabourPaymentForm,
    ExpenseForm, InvoiceForm, InvoiceItemFormSet, MonthYearForm,
    ProductForm, CustomerRegisterForm, CheckoutForm, OrderRejectForm,
)
from .utils import amount_in_words_inr, Cart


# ---------------------------------------------------------------------------
# Public marketing site
# ---------------------------------------------------------------------------
def home(request):
    company = Company.objects.first()
    bank = company.banks.first() if company else None
    products = Product.objects.filter(is_active=True)[:8]
    cart = Cart(request)
    return render(request, "core/home.html", {
        "company": company, "bank": bank, "products": products, "cart_count": len(cart),
    })


# ---------------------------------------------------------------------------
# Public shop — cart
# ---------------------------------------------------------------------------
def shop(request):
    products = Product.objects.filter(is_active=True)
    cart = Cart(request)
    return render(request, "core/shop.html", {"products": products, "cart_count": len(cart)})


def cart_view(request):
    cart = Cart(request)
    return render(request, "core/cart.html", {"cart": cart, "cart_count": len(cart)})


def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    if request.method == "POST":
        try:
            qty = float(request.POST.get("quantity", product.min_order_qty))
        except (TypeError, ValueError):
            qty = float(product.min_order_qty)
        if qty <= 0:
            qty = float(product.min_order_qty)
        cart = Cart(request)
        cart.add(product, qty)
        messages.success(request, f"{product.name} added to your cart.")
    return redirect(request.POST.get("next") or "shop")


def cart_update(request, pk):
    if request.method == "POST":
        cart = Cart(request)
        try:
            qty = float(request.POST.get("quantity", 0))
        except (TypeError, ValueError):
            qty = 0
        cart.set_quantity(pk, qty)
        messages.success(request, "Cart updated.")
    return redirect("cart_view")


def cart_remove(request, pk):
    cart = Cart(request)
    cart.remove(pk)
    messages.success(request, "Item removed from cart.")
    return redirect("cart_view")


# ---------------------------------------------------------------------------
# Customer registration / login (website customers)
# ---------------------------------------------------------------------------
def customer_register(request):
    if request.user.is_authenticated:
        return redirect("my_orders")
    form = CustomerRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        user = User.objects.create_user(
            username=data["username"], password=data["password1"],
            email=data["email"], first_name=data["name"].split(" ")[0],
        )
        Customer.objects.create(
            user=user, name=data["name"], phone=data["phone"],
            email=data["email"], address=data["address"],
        )
        login(request, user)
        messages.success(request, f"Welcome, {data['name']}! Your account has been created.")
        return redirect("shop")
    return render(request, "core/customer_register.html", {"form": form})


def customer_login(request):
    if request.user.is_authenticated and not request.user.is_staff:
        return redirect("my_orders")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        if user.is_staff:
            return redirect("dashboard")
        return redirect("my_orders")
    return render(request, "core/customer_login.html", {"form": form})


def customer_logout(request):
    logout(request)
    return redirect("home")


# ---------------------------------------------------------------------------
# Checkout / customer orders
# ---------------------------------------------------------------------------
@login_required(login_url="customer_login")
def checkout(request):
    cart = Cart(request)
    if len(cart) == 0:
        messages.error(request, "Your cart is empty.")
        return redirect("shop")

    customer, _ = Customer.objects.get_or_create(
        user=request.user,
        defaults={
            "name": request.user.get_full_name() or request.user.username,
            "email": request.user.email,
        },
    )
    initial = {
        "shipping_name": customer.name,
        "shipping_phone": customer.phone,
        "shipping_address": customer.address,
        "payment_method": "cod",
    }
    form = CheckoutForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        order = Order.objects.create(
            customer=customer,
            shipping_name=data["shipping_name"],
            shipping_phone=data["shipping_phone"],
            shipping_address=data["shipping_address"],
            payment_method=data["payment_method"],
            notes=data["notes"],
        )
        for item in cart:
            OrderItem.objects.create(
                order=order, product=item["product"],
                quantity=item["quantity"], price=item["product"].price,
            )
        cart.clear()
        messages.success(request, f"Order {order.order_no} placed successfully! It is pending admin approval.")
        return redirect("order_success", pk=order.pk)
    return render(request, "core/checkout.html", {"form": form, "cart": cart})


@login_required(login_url="customer_login")
def order_success(request, pk):
    order = get_object_or_404(Order, pk=pk, customer__user=request.user)
    return render(request, "core/order_success.html", {"order": order})


@login_required(login_url="customer_login")
def my_orders(request):
    customer = Customer.objects.filter(user=request.user).first()
    orders = Order.objects.filter(customer=customer).prefetch_related("items") if customer else []
    return render(request, "core/my_orders.html", {"orders": orders})


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect("dashboard")
    return render(request, "core/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("login")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_month_summary(year, month):
    """Compute the complete monthly business summary."""
    invoices = Invoice.objects.filter(date__year=year, date__month=month)
    total_sales = sum((inv.total_amount for inv in invoices), 0)
    total_received = invoices.aggregate(t=Sum("received_amount"))["t"] or 0
    total_pending = total_sales - total_received

    garlic_purchases = GarlicPurchase.objects.filter(date__year=year, date__month=month)
    garlic_total_kg = garlic_purchases.aggregate(t=Sum("kg"))["t"] or 0
    garlic_total_amount = sum((p.total_amount for p in garlic_purchases), 0)

    other_purchases = OtherPurchase.objects.filter(date__year=year, date__month=month)
    other_purchase_amount = other_purchases.aggregate(t=Sum("amount"))["t"] or 0

    productions = Production.objects.filter(date__year=year, date__month=month)
    total_garlic_purchased_prod = productions.aggregate(t=Sum("garlic_purchased_kg"))["t"] or 0
    total_finished = productions.aggregate(t=Sum("finished_garlic_kg"))["t"] or 0
    total_waste = sum((p.waste_kg for p in productions), 0)
    waste_percent = round((total_waste / total_garlic_purchased_prod) * 100, 2) if total_garlic_purchased_prod else 0

    expenses = Expense.objects.filter(date__year=year, date__month=month)
    expense_by_category = {}
    for code, label in Expense.CATEGORY_CHOICES:
        amt = expenses.filter(category=code).aggregate(t=Sum("amount"))["t"] or 0
        expense_by_category[code] = {"label": label, "amount": amt}
    total_operational_expenses = expenses.aggregate(t=Sum("amount"))["t"] or 0

    labour_salary_paid = LabourPayment.objects.filter(date__year=year, date__month=month).aggregate(
        t=Sum("amount"))["t"] or 0

    total_expenses = total_operational_expenses + garlic_total_amount + other_purchase_amount + labour_salary_paid
    net_profit = total_sales - total_expenses

    return {
        "year": year,
        "month": month,
        "month_name": calendar.month_name[month],
        "total_sales": total_sales,
        "total_received": total_received,
        "total_pending": total_pending,
        "garlic_total_kg": garlic_total_kg,
        "garlic_total_amount": garlic_total_amount,
        "other_purchase_amount": other_purchase_amount,
        "total_garlic_purchased_prod": total_garlic_purchased_prod,
        "total_finished": total_finished,
        "total_waste": total_waste,
        "waste_percent": waste_percent,
        "expense_by_category": expense_by_category,
        "total_operational_expenses": total_operational_expenses,
        "labour_salary_paid": labour_salary_paid,
        "total_expenses": total_expenses,
        "net_profit": net_profit,
        "invoice_count": invoices.count(),
    }


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
def _last_n_months(year, month, n=6):
    """Return a list of (year, month) tuples ending at (year, month)."""
    months = []
    y, m = year, month
    for _ in range(n):
        months.append((y, m))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    return list(reversed(months))


@login_required
def dashboard(request):
    today = timezone.now().date()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))
    summary = get_month_summary(year, month)

    recent_invoices = Invoice.objects.select_related("customer").order_by("-date", "-id")[:6]

    pending_orders_count = Order.objects.filter(status="pending").count()
    online_orders_this_month = Order.objects.filter(created_at__year=year, created_at__month=month)
    online_orders_amount = sum((o.total_amount for o in online_orders_this_month), 0)
    recent_orders = Order.objects.select_related("customer").prefetch_related("items")[:6]

    # Trend chart: sales vs expenses for the last 6 months up to the selected month
    trend_labels, trend_sales, trend_expenses, trend_profit = [], [], [], []
    for y, m in _last_n_months(year, month, 6):
        s = get_month_summary(y, m)
        trend_labels.append(f"{calendar.month_abbr[m]} {y}")
        trend_sales.append(float(s["total_sales"]))
        trend_expenses.append(float(s["total_expenses"]))
        trend_profit.append(float(s["net_profit"]))

    # Expense breakdown (non-zero categories) for the selected month, for a pie chart
    expense_labels = [d["label"] for d in summary["expense_by_category"].values() if d["amount"]]
    expense_values = [float(d["amount"]) for d in summary["expense_by_category"].values() if d["amount"]]
    if summary["labour_salary_paid"]:
        expense_labels.append("Labour Salary")
        expense_values.append(float(summary["labour_salary_paid"]))

    context = {
        "summary": summary,
        "recent_invoices": recent_invoices,
        "form": MonthYearForm(initial={"year": year, "month": month}),
        "years": range(today.year - 3, today.year + 2),
        "trend_labels": trend_labels,
        "trend_sales": trend_sales,
        "trend_expenses": trend_expenses,
        "trend_profit": trend_profit,
        "expense_labels": expense_labels,
        "expense_values": expense_values,
        "pending_orders_count": pending_orders_count,
        "online_orders_amount": online_orders_amount,
        "online_orders_count": online_orders_this_month.count(),
        "recent_orders": recent_orders,
    }
    return render(request, "core/dashboard.html", context)


# ---------------------------------------------------------------------------
# Generic CRUD helper (function based, kept explicit & simple)
# ---------------------------------------------------------------------------
def _crud_list(request, model, template, extra_context=None):
    objects = model.objects.all()
    ctx = {"objects": objects}
    if extra_context:
        ctx.update(extra_context)
    return render(request, template, ctx)


# ----- Customers -----
@login_required
def customer_list(request):
    return _crud_list(request, Customer, "core/customer_list.html")


@login_required
def customer_form(request, pk=None):
    instance = get_object_or_404(Customer, pk=pk) if pk else None
    form = CustomerForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Customer saved successfully.")
        return redirect("customer_list")
    return render(request, "core/simple_form.html", {"form": form, "title": "Customer"})


@login_required
def customer_delete(request, pk):
    obj = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Customer deleted.")
        return redirect("customer_list")
    return render(request, "core/confirm_delete.html", {"object": obj})


# ----- Garlic Purchase -----
@login_required
def garlic_purchase_list(request):
    objs = GarlicPurchase.objects.all()
    total_kg = objs.aggregate(t=Sum("kg"))["t"] or 0
    total_amt = sum((o.total_amount for o in objs), 0)
    return render(request, "core/garlic_purchase_list.html",
                  {"objects": objs, "total_kg": total_kg, "total_amt": total_amt})


@login_required
def garlic_purchase_form(request, pk=None):
    instance = get_object_or_404(GarlicPurchase, pk=pk) if pk else None
    form = GarlicPurchaseForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Garlic purchase saved.")
        return redirect("garlic_purchase_list")
    return render(request, "core/simple_form.html", {"form": form, "title": "Garlic Purchase"})


@login_required
def garlic_purchase_delete(request, pk):
    obj = get_object_or_404(GarlicPurchase, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Deleted.")
        return redirect("garlic_purchase_list")
    return render(request, "core/confirm_delete.html", {"object": obj})


# ----- Other Purchase -----
@login_required
def other_purchase_list(request):
    objs = OtherPurchase.objects.all()
    total = objs.aggregate(t=Sum("amount"))["t"] or 0
    return render(request, "core/other_purchase_list.html", {"objects": objs, "total": total})


@login_required
def other_purchase_form(request, pk=None):
    instance = get_object_or_404(OtherPurchase, pk=pk) if pk else None
    form = OtherPurchaseForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Purchase saved.")
        return redirect("other_purchase_list")
    return render(request, "core/simple_form.html", {"form": form, "title": "Other Purchase"})


@login_required
def other_purchase_delete(request, pk):
    obj = get_object_or_404(OtherPurchase, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Deleted.")
        return redirect("other_purchase_list")
    return render(request, "core/confirm_delete.html", {"object": obj})


# ----- Production -----
@login_required
def production_list(request):
    objs = Production.objects.all()
    return render(request, "core/production_list.html", {"objects": objs})


@login_required
def production_form(request, pk=None):
    instance = get_object_or_404(Production, pk=pk) if pk else None
    form = ProductionForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Production entry saved.")
        return redirect("production_list")
    return render(request, "core/simple_form.html", {"form": form, "title": "Production Entry"})


@login_required
def production_delete(request, pk):
    obj = get_object_or_404(Production, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Deleted.")
        return redirect("production_list")
    return render(request, "core/confirm_delete.html", {"object": obj})


# ----- Labour -----
@login_required
def labour_list(request):
    objs = Labour.objects.all()
    today = timezone.now().date()
    rows = [{
        "labour": l,
        "paid": l.paid_in_month(today.year, today.month),
        "remaining": l.remaining_in_month(today.year, today.month),
    } for l in objs]
    return render(request, "core/labour_list.html", {"rows": rows})


@login_required
def labour_form(request, pk=None):
    instance = get_object_or_404(Labour, pk=pk) if pk else None
    form = LabourForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Labour record saved.")
        return redirect("labour_list")
    return render(request, "core/simple_form.html", {"form": form, "title": "Labour"})


@login_required
def labour_delete(request, pk):
    obj = get_object_or_404(Labour, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Deleted.")
        return redirect("labour_list")
    return render(request, "core/confirm_delete.html", {"object": obj})


@login_required
def labour_payment_list(request):
    objs = LabourPayment.objects.select_related("labour").all()
    return render(request, "core/labour_payment_list.html", {"objects": objs})


@login_required
def labour_payment_form(request, pk=None):
    instance = get_object_or_404(LabourPayment, pk=pk) if pk else None
    form = LabourPaymentForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Payment recorded.")
        return redirect("labour_payment_list")
    return render(request, "core/simple_form.html", {"form": form, "title": "Labour Payment"})


@login_required
def labour_payment_delete(request, pk):
    obj = get_object_or_404(LabourPayment, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Deleted.")
        return redirect("labour_payment_list")
    return render(request, "core/confirm_delete.html", {"object": obj})


# ----- Expenses -----
@login_required
def expense_list(request):
    objs = Expense.objects.all()
    total = objs.aggregate(t=Sum("amount"))["t"] or 0
    return render(request, "core/expense_list.html", {"objects": objs, "total": total})


@login_required
def expense_form(request, pk=None):
    instance = get_object_or_404(Expense, pk=pk) if pk else None
    form = ExpenseForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Expense saved.")
        return redirect("expense_list")
    return render(request, "core/simple_form.html", {"form": form, "title": "Expense"})


@login_required
def expense_delete(request, pk):
    obj = get_object_or_404(Expense, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Deleted.")
        return redirect("expense_list")
    return render(request, "core/confirm_delete.html", {"object": obj})


# ----- Invoices -----
@login_required
def invoice_list(request):
    objs = Invoice.objects.select_related("customer").all()
    return render(request, "core/invoice_list.html", {"objects": objs})


@login_required
def invoice_form(request, pk=None):
    instance = get_object_or_404(Invoice, pk=pk) if pk else None
    form = InvoiceForm(request.POST or None, instance=instance)
    formset = InvoiceItemFormSet(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        invoice = form.save(commit=False)
        invoice.save()
        formset.instance = invoice
        formset.save()
        invoice.refresh_status()
        invoice.save()
        messages.success(request, f"Invoice {invoice.invoice_no} saved.")
        return redirect("invoice_detail", pk=invoice.pk)
    return render(request, "core/invoice_form.html", {"form": form, "formset": formset, "title": "Invoice"})


@login_required
def invoice_detail(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    return render(request, "core/invoice_detail.html", {"invoice": invoice})


@login_required
def invoice_print(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    company = Company.objects.first()
    bank = company.banks.first() if company else None
    context = {
        "invoice": invoice,
        "company": company,
        "bank": bank,
        "amount_in_words": amount_in_words_inr(invoice.total_amount),
    }
    return render(request, "core/invoice_print.html", context)


@login_required
def invoice_delete(request, pk):
    obj = get_object_or_404(Invoice, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Invoice deleted.")
        return redirect("invoice_list")
    return render(request, "core/confirm_delete.html", {"object": obj})


# ----- Company / Bank Settings -----
@login_required
def company_settings(request):
    company, _ = Company.objects.get_or_create(pk=1)
    form = CompanyForm(request.POST or None, request.FILES or None, instance=company)
    formset = BankDetailFormSet(request.POST or None, instance=company)
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        form.save()
        formset.save()
        messages.success(request, "Company details updated.")
        return redirect("company_settings")
    return render(request, "core/company_settings.html", {"form": form, "formset": formset})


# ----- Reports -----
@login_required
def monthly_report(request):
    today = timezone.now().date()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))
    summary = get_month_summary(year, month)
    invoices = Invoice.objects.filter(date__year=year, date__month=month).select_related("customer")
    garlic_purchases = GarlicPurchase.objects.filter(date__year=year, date__month=month)
    expenses = Expense.objects.filter(date__year=year, date__month=month)
    context = {
        "summary": summary,
        "invoices": invoices,
        "garlic_purchases": garlic_purchases,
        "expenses": expenses,
        "form": MonthYearForm(initial={"year": year, "month": month}),
        "years": range(today.year - 3, today.year + 2),
    }
    return render(request, "core/monthly_report.html", context)


# ---------------------------------------------------------------------------
# Admin — Website Products
# ---------------------------------------------------------------------------
@login_required
def product_list(request):
    objs = Product.objects.all()
    return render(request, "core/product_list.html", {"objects": objs})


@login_required
def product_form(request, pk=None):
    instance = get_object_or_404(Product, pk=pk) if pk else None
    form = ProductForm(request.POST or None, request.FILES or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Product saved successfully.")
        return redirect("product_list")
    return render(request, "core/simple_form.html", {"form": form, "title": "Product"})


@login_required
def product_delete(request, pk):
    obj = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Product deleted.")
        return redirect("product_list")
    return render(request, "core/confirm_delete.html", {"object": obj})


# ---------------------------------------------------------------------------
# Admin — Online Orders (approval workflow)
# ---------------------------------------------------------------------------
@login_required
def order_list(request):
    status = request.GET.get("status", "")
    objs = Order.objects.select_related("customer").prefetch_related("items")
    if status:
        objs = objs.filter(status=status)
    pending_count = Order.objects.filter(status="pending").count()
    return render(request, "core/order_list.html", {
        "objects": objs, "status": status, "pending_count": pending_count,
        "status_choices": Order.STATUS_CHOICES,
    })


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related("customer").prefetch_related("items__product"), pk=pk)
    reject_form = OrderRejectForm()
    return render(request, "core/order_detail.html", {"order": order, "reject_form": reject_form})


@login_required
def order_approve(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        order.status = "approved"
        order.approved_at = timezone.now()
        order.save()
        messages.success(request, f"Order {order.order_no} approved.")
    return redirect("order_detail", pk=pk)


@login_required
def order_reject(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        form = OrderRejectForm(request.POST)
        order.status = "rejected"
        if form.is_valid():
            order.admin_remark = form.cleaned_data["admin_remark"]
        order.save()
        messages.success(request, f"Order {order.order_no} rejected.")
    return redirect("order_detail", pk=pk)


@login_required
def order_mark_delivered(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        order.status = "delivered"
        order.payment_status = "paid" if order.payment_method != "cod" else order.payment_status
        order.save()
        messages.success(request, f"Order {order.order_no} marked as delivered.")
    return redirect("order_detail", pk=pk)


@login_required
def order_mark_paid(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        order.payment_status = "paid"
        order.save()
        messages.success(request, f"Order {order.order_no} marked as paid.")
    return redirect("order_detail", pk=pk)
