from django.contrib import admin
from .models import (
    Company, BankDetail, Customer, GarlicPurchase, OtherPurchase,
    Production, Labour, LabourPayment, Expense, Invoice, InvoiceItem,
    Product, Order, OrderItem,
)


class BankDetailInline(admin.TabularInline):
    model = BankDetail
    extra = 1


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "gst_no", "city")
    inlines = [BankDetailInline]


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "gst_no")
    search_fields = ("name", "phone", "gst_no")


@admin.register(GarlicPurchase)
class GarlicPurchaseAdmin(admin.ModelAdmin):
    list_display = ("date", "supplier_name", "kg", "rate_per_kg", "total_amount")
    list_filter = ("date",)


@admin.register(OtherPurchase)
class OtherPurchaseAdmin(admin.ModelAdmin):
    list_display = ("date", "item_name", "category", "amount")
    list_filter = ("category", "date")


@admin.register(Production)
class ProductionAdmin(admin.ModelAdmin):
    list_display = ("date", "garlic_purchased_kg", "finished_garlic_kg", "waste_kg", "waste_percent")


@admin.register(Labour)
class LabourAdmin(admin.ModelAdmin):
    list_display = ("name", "designation", "monthly_salary", "active")
    list_filter = ("active",)


@admin.register(LabourPayment)
class LabourPaymentAdmin(admin.ModelAdmin):
    list_display = ("labour", "date", "amount")
    list_filter = ("date",)


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("date", "category", "amount", "notes")
    list_filter = ("category", "date")


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_no", "customer", "date", "total_amount", "received_amount", "pending_amount", "status")
    list_filter = ("status", "date")
    search_fields = ("invoice_no", "customer__name")
    inlines = [InvoiceItemInline]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "unit", "stock_kg", "is_active")
    list_filter = ("is_active", "unit")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_no", "customer", "status", "payment_method", "payment_status", "total_amount", "created_at")
    list_filter = ("status", "payment_method", "payment_status")
    search_fields = ("order_no", "customer__name", "shipping_phone")
    inlines = [OrderItemInline]
