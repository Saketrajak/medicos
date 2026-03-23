from django import template

register = template.Library()

@register.filter
def get_cart_quantity(cart, medicine_id):
    if not cart:
        return 0
    return cart.get(str(medicine_id), 0)

@register.filter
def get_cart_total_price(cart):
    if not cart:
        return 0
    from apps.medicines.models import Medicine
    total = 0
    for medicine_id, quantity in cart.items():
        try:
            medicine = Medicine.objects.get(id=medicine_id)
            total += medicine.discount_price * quantity
        except Medicine.DoesNotExist:
            continue
    return total

@register.filter
def get_cart_points(cart):
    total = get_cart_total_price(cart)
    return int(total / 10)
