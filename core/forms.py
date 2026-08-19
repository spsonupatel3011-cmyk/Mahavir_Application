from django import forms
from django.contrib.auth.models import User
from django.forms import inlineformset_factory
from .models import (
    Company, BankDetail, Customer, GarlicPurchase, OtherPurchase,
    Production, Labour, LabourPayment, Expense, Invoice, InvoiceItem,
    Product, Order,
)

BASE_WIDGET_CLASS = "form-control"


class DateInput(forms.DateInput):
    input_type = "date"


class BaseModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, (forms.CheckboxInput,)):
                widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault("class", "form-select")
            else:
                widget.attrs.setdefault("class", BASE_WIDGET_CLASS)


class CompanyForm(BaseModelForm):
    class Meta:
        model = Company
        fields = "__all__"


class BankDetailForm(BaseModelForm):
    class Meta:
        model = BankDetail
        exclude = ("company",)


BankDetailFormSet = inlineformset_factory(
    Company, BankDetail, form=BankDetailForm, extra=1, can_delete=True
)


class CustomerForm(BaseModelForm):
    class Meta:
        model = Customer
        fields = ["name", "phone", "email", "address", "gst_no"]


class GarlicPurchaseForm(BaseModelForm):
    class Meta:
        model = GarlicPurchase
        fields = ["date", "supplier_name", "kg", "rate_per_kg", "notes"]
        widgets = {"date": DateInput()}


class OtherPurchaseForm(BaseModelForm):
    class Meta:
        model = OtherPurchase
        fields = ["date", "category", "item_name", "quantity", "amount", "notes"]
        widgets = {"date": DateInput()}


class ProductionForm(BaseModelForm):
    class Meta:
        model = Production
        fields = ["date", "garlic_purchased_kg", "finished_garlic_kg", "notes"]
        widgets = {"date": DateInput()}


class LabourForm(BaseModelForm):
    class Meta:
        model = Labour
        fields = ["name", "phone", "designation", "monthly_salary", "joining_date", "active"]
        widgets = {"joining_date": DateInput()}


class LabourPaymentForm(BaseModelForm):
    class Meta:
        model = LabourPayment
        fields = ["labour", "date", "amount", "notes"]
        widgets = {"date": DateInput()}


class ExpenseForm(BaseModelForm):
    class Meta:
        model = Expense
        fields = ["date", "category", "amount", "notes"]
        widgets = {"date": DateInput()}


class InvoiceForm(BaseModelForm):
    class Meta:
        model = Invoice
        fields = [
            "customer", "date", "due_date", "gst_percent", "received_amount", "notes",
            "ship_to_same_as_buyer", "ship_to_name", "ship_to_address",
        ]
        widgets = {"date": DateInput(), "due_date": DateInput()}


class InvoiceItemForm(BaseModelForm):
    class Meta:
        model = InvoiceItem
        fields = ["description", "hsn_code", "kg", "rate_per_kg"]


InvoiceItemFormSet = inlineformset_factory(
    Invoice, InvoiceItem, form=InvoiceItemForm, extra=1, can_delete=True, min_num=1, validate_min=True
)


class ProductForm(BaseModelForm):
    class Meta:
        model = Product
        fields = [
            "name", "short_description", "description", "image",
            "price", "unit", "min_order_qty", "stock_kg", "is_active",
        ]


# ---------------------------------------------------------------------------
# Public website — customer registration, login, checkout
# ---------------------------------------------------------------------------
class CustomerRegisterForm(forms.Form):
    name = forms.CharField(max_length=200, widget=forms.TextInput(attrs={"class": BASE_WIDGET_CLASS, "placeholder": "Your full name"}))
    phone = forms.CharField(max_length=20, widget=forms.TextInput(attrs={"class": BASE_WIDGET_CLASS, "placeholder": "Mobile number"}))
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={"class": BASE_WIDGET_CLASS, "placeholder": "Email (optional)"}))
    address = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": BASE_WIDGET_CLASS, "rows": 2, "placeholder": "Delivery address (optional)"}))
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": BASE_WIDGET_CLASS, "placeholder": "Choose a username"}))
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput(attrs={"class": BASE_WIDGET_CLASS}))
    password2 = forms.CharField(label="Confirm Password", widget=forms.PasswordInput(attrs={"class": BASE_WIDGET_CLASS}))

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords do not match.")
        if p1 and len(p1) < 6:
            self.add_error("password1", "Password must be at least 6 characters.")
        return cleaned


class CheckoutForm(forms.Form):
    shipping_name = forms.CharField(max_length=200, label="Full Name", widget=forms.TextInput(attrs={"class": BASE_WIDGET_CLASS}))
    shipping_phone = forms.CharField(max_length=20, label="Mobile Number", widget=forms.TextInput(attrs={"class": BASE_WIDGET_CLASS}))
    shipping_address = forms.CharField(label="Delivery Address", widget=forms.Textarea(attrs={"class": BASE_WIDGET_CLASS, "rows": 3}))
    payment_method = forms.ChoiceField(choices=Order.PAYMENT_METHOD_CHOICES, widget=forms.RadioSelect)
    notes = forms.CharField(required=False, label="Order Notes (optional)", widget=forms.Textarea(attrs={"class": BASE_WIDGET_CLASS, "rows": 2}))


class OrderRejectForm(forms.Form):
    admin_remark = forms.CharField(
        required=False, label="Reason (optional)",
        widget=forms.TextInput(attrs={"class": BASE_WIDGET_CLASS, "placeholder": "Reason for rejection"}),
    )


class MonthYearForm(forms.Form):
    MONTH_CHOICES = [(i, name) for i, name in enumerate(
        ["January", "February", "March", "April", "May", "June",
         "July", "August", "September", "October", "November", "December"], start=1)]
    month = forms.ChoiceField(choices=MONTH_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))
    year = forms.IntegerField(widget=forms.NumberInput(attrs={"class": "form-control"}))
