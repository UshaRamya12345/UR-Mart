
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction

from cart.models import Cart
from .models import Order, OrderItem


# Checkout Page
@login_required(login_url='login')
def checkout(request):

    # Get customer's cart
    cart = Cart.objects.filter(
        session_id=request.session.session_key
    ).first()

    if not cart or not cart.items.exists():
        messages.error(request, "Your cart is empty!")
        return redirect('view_cart')

    cart_items = cart.items.select_related(
        'product',
        'product__category'
    )

    # Calculate total amount
    total = sum(
        item.product.price * item.quantity
        for item in cart_items
    )

    # Process checkout form
    if request.method == "POST":

        full_name = request.POST.get(
            'full_name', ''
        ).strip()

        phone = request.POST.get(
            'phone', ''
        ).strip()

        address = request.POST.get(
            'address', ''
        ).strip()

        city = request.POST.get(
            'city', ''
        ).strip()

        state = request.POST.get(
            'state', ''
        ).strip()

        pincode = request.POST.get(
            'pincode', ''
        ).strip()

        # Validate empty fields
        if not all([
            full_name,
            phone,
            address,
            city,
            state,
            pincode
        ]):
            messages.error(
                request,
                "Please fill in all fields!"
            )
            return redirect('checkout')

        # Validate name
        if len(full_name) < 3:
            messages.error(
                request,
                "Please enter a valid full name!"
            )
            return redirect('checkout')

        # Validate phone number
        if not phone.isdigit() or len(phone) != 10:
            messages.error(
                request,
                "Enter a valid 10-digit phone number!"
            )
            return redirect('checkout')

        # Validate pincode
        if not pincode.isdigit() or len(pincode) != 6:
            messages.error(
                request,
                "Enter a valid 6-digit pincode!"
            )
            return redirect('checkout')

        # Create order safely
        try:

            with transaction.atomic():

                # Lock and check products
                for item in cart_items:

                    product = item.product.__class__.objects.select_for_update().get(
                        id=item.product.id
                    )

                    if product.stock < item.quantity:
                        raise ValueError(
                            f"Insufficient stock for {product.name}. "
                            f"Available stock: {product.stock}"
                        )

                # Create order
                order = Order.objects.create(
                    user=request.user,
                    full_name=full_name,
                    phone=phone,
                    address=address,
                    city=city,
                    state=state,
                    pincode=pincode,
                    total_amount=total,
                    payment_method="Cash on Delivery"
                )

                # Create order items and update stock
                for item in cart_items:

                    product = item.product.__class__.objects.select_for_update().get(
                        id=item.product.id
                    )

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        price=product.price,
                        quantity=item.quantity
                    )

                    product.stock -= item.quantity
                    product.save(update_fields=['stock'])

                # Clear cart after successful order
                cart.items.all().delete()

            messages.success(
                request,
                "Your order has been placed successfully!"
            )

            return redirect(
                'order_success',
                order_id=order.id
            )

        except ValueError as error:

            messages.error(request, str(error))
            return redirect('view_cart')

    return render(request, 'checkout.html', {
        'cart_items': cart_items,
        'total': total
    })


# Order Success Page
@login_required(login_url='login')
def order_success(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(request, 'order_success.html', {
        'order': order
    })


# My Orders Page
@login_required(login_url='login')
def my_orders(request):

    orders = Order.objects.filter(
        user=request.user
    ).prefetch_related('items').order_by('-created_at')

    return render(request, 'my_orders.html', {
        'orders': orders
    })
