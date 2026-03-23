"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include
from . import views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('apps.medicines.urls')),
    path('api/auth/', include('apps.users.urls')),
    path('api/cart/', include('apps.cart.urls')),
    path('api/orders/', include('apps.orders.urls')),
    path('', views.home),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),

    path('products/', views.products, name='products'),

    path('product/<int:id>/', views.product_detail, name='product_detail'),

    path('add-to-cart/<int:id>/', views.add_to_cart),

    path('cart/', views.cart),

    path('checkout/', views.checkout),

    path('payment/', views.payment),

    path('profile/', views.profile),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-products/', views.admin_products, name='admin_products'),
    path('admin-products/add/', views.add_product, name='add_product'),
    path('admin-orders/', views.admin_orders, name='admin_orders'),

    path('personal-info/', views.personal_info),

    path('appointment/', views.appointment),

    path('medical-id/', views.medical_id),

    path('order-history/', views.order_history),

    path('remove-from-cart/<int:id>/', views.remove_from_cart),

    path('increase/<int:id>/', views.increase_quantity),

    path('decrease/<int:id>/', views.decrease_quantity),

    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),

    # path('checkout/', views.checkout),

    # path('order-history/', views.order_history),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)