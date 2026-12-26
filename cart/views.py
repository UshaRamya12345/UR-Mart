
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages

from .models import Cart, CartItem
from products.models import Product


# Get or Create Cart
def get_cart(request):

    if not request.session.session_key:
        request.session.create()

    session_id = request.session.session_key

    cart, created = Cart.objects.get_or_create(
        session_id=session_id
    )

    return cart


# Add Product to Cart
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = get_cart(request)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 1

    if quantity < 1:
        quantity = 1

    if product.stock < quantity:
        messages.error(
            request,
            f"Only {product.stock} items are available in stock."
        )
        return redirect('product_detail', product_id=product.id)

    cart_item = CartItem.objects.filter(
        cart=cart,
        product=product
    ).first()

    if cart_item:
        new_quantity = cart_item.quantity + quantity

        if new_quantity > product.stock:
            messages.error(
                request,
                f"Only {product.stock - cart_item.quantity} more items can be added."
            )
            return redirect('view_cart')

        cart_item.quantity = new_quantity
        cart_item.save()

    else:
        CartItem.objects.create(
            cart=cart,
            product=product,
            quantity=quantity
        )

    messages.success(request, "Product added successfully!")

    return redirect('view_cart')


# Display Cart
def view_cart(request):

    cart = get_cart(request)

    cart_items = cart.items.all()

    total = sum(
        item.total_price()
        for item in cart_items
    )

    return render(request, 'cart.html', {
        'cart_items': cart_items,
        'total': total
    })


# Increase Product Quantity
def increase_quantity(request, item_id):

    cart = get_cart(request)

    cart_item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=cart
    )

    if cart_item.quantity < cart_item.product.stock:

        cart_item.quantity += 1
        cart_item.save()

    else:
        messages.error(request, "Maximum available stock reached!")

    return redirect('view_cart')


# Decrease Product Quantity
def decrease_quantity(request, item_id):

    cart = get_cart(request)

    cart_item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=cart
    )

    if cart_item.quantity > 1:

        cart_item.quantity -= 1
        cart_item.save()

    return redirect('view_cart')


# Remove Product from Cart
def remove_from_cart(request, item_id):

    cart = get_cart(request)

    cart_item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=cart
    )

    cart_item.delete()

    messages.success(request, "Product removed from cart!")

    return redirect('view_cart')
