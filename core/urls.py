from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # Customers
    path("customers/", views.customer_list, name="customer_list"),
    path("customers/add/", views.customer_form, name="customer_add"),
    path("customers/<int:pk>/edit/", views.customer_form, name="customer_edit"),
    path("customers/<int:pk>/delete/", views.customer_delete, name="customer_delete"),

    # Garlic Purchase
    path("garlic-purchase/", views.garlic_purchase_list, name="garlic_purchase_list"),
    path("garlic-purchase/add/", views.garlic_purchase_form, name="garlic_purchase_add"),
    path("garlic-purchase/<int:pk>/edit/", views.garlic_purchase_form, name="garlic_purchase_edit"),
    path("garlic-purchase/<int:pk>/delete/", views.garlic_purchase_delete, name="garlic_purchase_delete"),

    # Other Purchase
    path("other-purchase/", views.other_purchase_list, name="other_purchase_list"),
    path("other-purchase/add/", views.other_purchase_form, name="other_purchase_add"),
    path("other-purchase/<int:pk>/edit/", views.other_purchase_form, name="other_purchase_edit"),
    path("other-purchase/<int:pk>/delete/", views.other_purchase_delete, name="other_purchase_delete"),

    # Production
    path("production/", views.production_list, name="production_list"),
    path("production/add/", views.production_form, name="production_add"),
    path("production/<int:pk>/edit/", views.production_form, name="production_edit"),
    path("production/<int:pk>/delete/", views.production_delete, name="production_delete"),

    # Labour
    path("labour/", views.labour_list, name="labour_list"),
    path("labour/add/", views.labour_form, name="labour_add"),
    path("labour/<int:pk>/edit/", views.labour_form, name="labour_edit"),
    path("labour/<int:pk>/delete/", views.labour_delete, name="labour_delete"),
    path("labour-payments/", views.labour_payment_list, name="labour_payment_list"),
    path("labour-payments/add/", views.labour_payment_form, name="labour_payment_add"),
    path("labour-payments/<int:pk>/edit/", views.labour_payment_form, name="labour_payment_edit"),
    path("labour-payments/<int:pk>/delete/", views.labour_payment_delete, name="labour_payment_delete"),

    # Expenses
    path("expenses/", views.expense_list, name="expense_list"),
    path("expenses/add/", views.expense_form, name="expense_add"),
    path("expenses/<int:pk>/edit/", views.expense_form, name="expense_edit"),
    path("expenses/<int:pk>/delete/", views.expense_delete, name="expense_delete"),

    # Invoices
    path("invoices/", views.invoice_list, name="invoice_list"),
    path("invoices/add/", views.invoice_form, name="invoice_add"),
    path("invoices/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("invoices/<int:pk>/edit/", views.invoice_form, name="invoice_edit"),
    path("invoices/<int:pk>/print/", views.invoice_print, name="invoice_print"),
    path("invoices/<int:pk>/delete/", views.invoice_delete, name="invoice_delete"),

    # Company settings
    path("settings/company/", views.company_settings, name="company_settings"),

    # Products (website shop)
    path("products/", views.product_list, name="product_list"),
    path("products/add/", views.product_form, name="product_add"),
    path("products/<int:pk>/edit/", views.product_form, name="product_edit"),
    path("products/<int:pk>/delete/", views.product_delete, name="product_delete"),

    # Online Orders (approval)
    path("orders/", views.order_list, name="order_list"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("orders/<int:pk>/approve/", views.order_approve, name="order_approve"),
    path("orders/<int:pk>/reject/", views.order_reject, name="order_reject"),
    path("orders/<int:pk>/delivered/", views.order_mark_delivered, name="order_mark_delivered"),
    path("orders/<int:pk>/mark-paid/", views.order_mark_paid, name="order_mark_paid"),

    # Reports
    path("reports/monthly/", views.monthly_report, name="monthly_report"),
]
