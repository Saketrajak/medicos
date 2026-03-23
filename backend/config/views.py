from django.shortcuts import render, redirect
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.http import HttpResponse
from django.db.models import Q
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from apps.orders.models import Order, OrderItem
from apps.medicines.models import Medicine, Category
from apps.users.models import User


def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            if user.is_superuser or user.role == 'admin':
                return redirect('/admin-dashboard/')
            return redirect('/')
        else:
            messages.error(request, "Invalid username or password.")
            
    return render(request, "login.html")


def signup_view(request):
    if request.method == "POST":
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
        else:
            user = User.objects.create_user(
                username=username, 
                email=email, 
                password=password,
                first_name=first_name,
                last_name=last_name
            )
            login(request, user)
            return redirect('/')
            
    return render(request, "signup.html")


def home(request):
    categories = Category.objects.all()
    query = request.GET.get('q')
    all_medicines = Medicine.objects.all().order_by('-created_at')

    if query:
        all_medicines = all_medicines.filter(name__icontains=query)

    paginator = Paginator(all_medicines, 12)  # Show 12 medicines per page
    page_number = request.GET.get('page')
    
    try:
        medicines = paginator.page(page_number)
    except PageNotAnInteger:
        medicines = paginator.page(1)
    except EmptyPage:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return HttpResponse('')  # Return empty for infinite scroll
        medicines = paginator.page(paginator.num_pages)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return render(request, "includes/medicine_card.html", {
            "medicines": medicines,
            "cart": request.session.get('cart', {})
        })

    return render(request, "home.html", {
        "categories": categories,
        "medicines": medicines,
        "query": query,
        "cart": request.session.get('cart', {})
    })


def products(request):
    query = request.GET.get('q')
    category_id = request.GET.get('category')
    
    medicines = Medicine.objects.all().order_by('-created_at')

    if query:
        medicines = medicines.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query)
        )
    
    if category_id:
        medicines = medicines.filter(category_id=category_id)

    return render(request, "products.html", {
        "medicines": medicines,
        "query": query,
        "category_id": category_id,
        "cart": request.session.get('cart', {})
    })


def product_detail(request, id):
    medicine = Medicine.objects.get(id=id)
    related_medicines = Medicine.objects.filter(category=medicine.category).exclude(id=id)[:6]

    return render(request, "product_detail.html", {
        "medicine": medicine,
        "related_medicines": related_medicines,
        "cart": request.session.get('cart', {})
    })


def cart(request):
    cart_session = request.session.get('cart', {})
    medicines = []
    total = 0
    to_remove = []

    for id, quantity in cart_session.items():
        try:
            medicine = Medicine.objects.get(id=id)
            medicine.quantity = quantity
            medicine.total_price = medicine.discount_price * quantity
            total += medicine.total_price
            medicines.append(medicine)
        except Medicine.DoesNotExist:
            to_remove.append(id)

    # Cleanup session if missing medicines were found
    if to_remove:
        for id in to_remove:
            del cart_session[id]
        request.session['cart'] = cart_session

    return render(request, "cart.html", {
        "medicines": medicines,
        "total": total,
        "cart": cart_session
    })


def checkout(request):
    cart_session = request.session.get('cart', {})
    medicines = []
    total = 0
    to_remove = []

    for id, quantity in cart_session.items():
        try:
            medicine = Medicine.objects.get(id=id)
            medicine.quantity = quantity
            medicine.total_price = medicine.discount_price * quantity
            total += medicine.total_price
            medicines.append(medicine)
        except Medicine.DoesNotExist:
            to_remove.append(id)

    # Cleanup session if missing medicines were found
    if to_remove:
        for id in to_remove:
            del cart_session[id]
        request.session['cart'] = cart_session

    if request.method == "POST":

        order = Order.objects.create(
            user=request.user,
            total_price=total
        )

        for medicine in medicines:

            OrderItem.objects.create(
                order=order,
                medicine=medicine,
                quantity=medicine.quantity,
                price=medicine.discount_price
            )

        request.session['cart'] = {}

        return redirect('/order-history/')

    return render(request, "checkout.html", {
        "medicines": medicines,
        "total": total
    })


def payment(request):
    return render(request, "payment.html")


from django.db.models import Sum

@login_required
def admin_dashboard(request):
    if not (request.user.is_superuser or request.user.role == 'admin'):
        return redirect('/')
    
    total_orders = Order.objects.count()
    total_products = Medicine.objects.count()
    total_users = User.objects.count()
    total_revenue = Order.objects.aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    recent_orders = Order.objects.all().order_by('-created_at')[:5]
    
    return render(request, "admin/dashboard.html", {
        "total_orders": total_orders,
        "total_products": total_products,
        "total_users": total_users,
        "total_revenue": total_revenue,
        "recent_orders": recent_orders
    })

@login_required
def admin_products(request):
    if not (request.user.is_superuser or request.user.role == 'admin'):
        return redirect('/')
    
    medicines = Medicine.objects.all().order_by('-created_at')
    return render(request, "admin/products.html", {"medicines": medicines})


@login_required
def add_product(request):
    if not (request.user.is_superuser or request.user.role == 'admin'):
        return redirect('/')
    
    categories = Category.objects.all()
    
    if request.method == "POST":
        name = request.POST.get('name')
        description = request.POST.get('description')
        category_id = request.POST.get('category')
        real_price = request.POST.get('real_price')
        discount_price = request.POST.get('discount_price')
        stock = request.POST.get('stock')
        image = request.FILES.get('image')
        
        category = Category.objects.get(id=category_id)
        
        Medicine.objects.create(
            name=name,
            description=description,
            category=category,
            real_price=real_price,
            discount_price=discount_price,
            stock=stock,
            image=image
        )
        
        messages.success(request, f"Product '{name}' added successfully!")
        return redirect('/admin-products/')
        
    return render(request, "admin/add_product.html", {"categories": categories})

@login_required
def admin_orders(request):
    if not (request.user.is_superuser or request.user.role == 'admin'):
        return redirect('/')
    
    orders = Order.objects.all().order_by('-created_at')
    return render(request, "admin/orders.html", {"orders": orders})


@login_required
def profile(request):
    return render(request, "profile.html")


@login_required
def personal_info(request):
    if request.method == "POST":
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        
        user = request.user
        
        # Split full name back into first and last name if possible
        if full_name:
            names = full_name.split(' ', 1)
            user.first_name = names[0]
            if len(names) > 1:
                user.last_name = names[1]
        
        user.email = email
        user.phone = phone
        user.address = address
        user.save()
        
        messages.success(request, "Your personal information has been updated successfully!")
        return redirect('/profile/')
        
    return render(request, "personal_info.html")


def appointment(request):
    return render(request, "appointment.html")


def medical_id(request):
    return render(request, "medical_id.html")


def order_history(request):
    query = request.GET.get('history_q')
    
    if request.user.is_authenticated:
        orders = Order.objects.filter(user=request.user).order_by('-created_at')
    else:
        orders = Order.objects.none()

    if query and orders.exists():
        orders = orders.filter(
            Q(items__medicine__name__icontains=query) |
            Q(created_at__icontains=query)
        ).distinct()

    return render(request, "order_history.html", {"orders": orders})

from django.http import HttpResponse, JsonResponse

def get_cart_total_price(request):
    cart = request.session.get('cart', {})
    total = 0
    for id, quantity in cart.items():
        try:
            medicine = Medicine.objects.get(id=id)
            total += medicine.discount_price * quantity
        except Medicine.DoesNotExist:
            continue
    return total

def add_to_cart(request, id):
    cart = request.session.get('cart', {})
    id_str = str(id)

    if id_str in cart:
        cart[id_str] += 1
    else:
        cart[id_str] = 1

    request.session['cart'] = cart
    
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'success', 
            'quantity': cart[id_str], 
            'cart_total': len(cart),
            'cart_price': float(get_cart_total_price(request))
        })

    return redirect('/cart/')

def remove_from_cart(request, id):
    cart = request.session.get('cart', {})
    id_str = str(id)

    if id_str in cart:
        del cart[id_str]

    request.session['cart'] = cart
    return redirect('/cart/')


def increase_quantity(request, id):
    cart = request.session.get('cart', {})
    id_str = str(id)

    if id_str in cart:
        cart[id_str] += 1

    request.session['cart'] = cart
    
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'success', 
            'quantity': cart[id_str], 
            'cart_total': len(cart),
            'cart_price': float(get_cart_total_price(request))
        })

    return redirect('/cart/')

def decrease_quantity(request, id):
    cart = request.session.get('cart', {})
    id_str = str(id)

    if id_str in cart:
        cart[id_str] -= 1
        if cart[id_str] <= 0:
            del cart[id_str]
            quantity = 0
        else:
            quantity = cart[id_str]

    request.session['cart'] = cart
    
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'success', 
            'quantity': quantity, 
            'cart_total': len(cart),
            'cart_price': float(get_cart_total_price(request))
        })

    return redirect('/cart/')