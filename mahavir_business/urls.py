from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from core.views import (
    home, shop, cart_view, cart_add, cart_update, cart_remove,
    customer_register, customer_login, customer_logout,
    checkout, order_success, my_orders,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),

    # Public shop
    path('shop/', shop, name='shop'),
    path('cart/', cart_view, name='cart_view'),
    path('cart/add/<int:pk>/', cart_add, name='cart_add'),
    path('cart/update/<int:pk>/', cart_update, name='cart_update'),
    path('cart/remove/<int:pk>/', cart_remove, name='cart_remove'),
    path('checkout/', checkout, name='checkout'),
    path('order/<int:pk>/success/', order_success, name='order_success'),
    path('my-orders/', my_orders, name='my_orders'),

    # Customer auth
    path('register/', customer_register, name='customer_register'),
    path('account-login/', customer_login, name='customer_login'),
    path('account-logout/', customer_logout, name='customer_logout'),

    path('app/', include('core.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
