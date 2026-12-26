
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg, Count
from django.db.models.functions import Lower

from .models import Product, Category, Wishlist, Review
from cart.models import Cart, CartItem


PRODUCT_SORT_OPTIONS = (
    ('newest', 'Newest First'),
    ('price_asc', 'Price: Low to High'),
    ('price_desc', 'Price: High to Low'),
    ('name_asc', 'Name: A to Z'),
)

PRODUCT_SORT_ORDERS = {
    'newest': ('-created_at', '-pk'),
    'price_asc': ('price', '-created_at', '-pk'),
    'price_desc': ('-price', '-created_at', '-pk'),
    'name_asc': (Lower('name'), '-created_at', '-pk'),
}

MAX_PRODUCT_PRICE = Decimal('99999999.99')


def _parse_price_filter(raw_value, label):
    if not raw_value:
        return None, None

    try:
        price = Decimal(raw_value)
    except InvalidOperation:
        return None, f'Enter a valid {label.lower()}.'

    if not price.is_finite():
        return None, f'Enter a valid {label.lower()}.'

    if price < 0:
        return None, f'{label} cannot be negative.'

    if price > MAX_PRODUCT_PRICE:
        return None, f'{label} is above the maximum supported product price.'

    if price != price.quantize(Decimal('0.01')):
        return None, f'{label} can have at most 2 decimal places.'

    return price, None


def _get_product_listing_context(request):
    categories = list(Category.objects.all().order_by('name'))
    products = Product.objects.select_related('category').all()

    search_query = request.GET.get('search', '').strip()
    selected_category = request.GET.get('category', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    sort_by = request.GET.get('sort_by', 'newest').strip() or 'newest'
    filter_errors = []

    if search_query:
        products = products.alias(
            _lower_name=Lower('name')
        ).filter(
            _lower_name__contains=search_query.lower()
        )

    if selected_category:
        try:
            category_id = int(selected_category)
        except ValueError:
            filter_errors.append('Select a valid product category.')
        else:
            category_ids = {category.pk for category in categories}
            if category_id in category_ids:
                selected_category = str(category_id)
                products = products.filter(category_id=category_id)
            else:
                filter_errors.append('Select a valid product category.')

    parsed_min_price, min_price_error = _parse_price_filter(
        min_price,
        'Minimum price'
    )
    parsed_max_price, max_price_error = _parse_price_filter(
        max_price,
        'Maximum price'
    )
    price_errors = [
        error for error in (min_price_error, max_price_error) if error
    ]

    if (
        not price_errors
        and parsed_min_price is not None
        and parsed_max_price is not None
        and parsed_min_price > parsed_max_price
    ):
        price_errors.append(
            'Minimum price cannot be greater than maximum price.'
        )

    filter_errors.extend(price_errors)
    if not price_errors:
        if parsed_min_price is not None:
            products = products.filter(price__gte=parsed_min_price)
        if parsed_max_price is not None:
            products = products.filter(price__lte=parsed_max_price)

    if sort_by not in PRODUCT_SORT_ORDERS:
        filter_errors.append('Select a valid product sorting option.')
        sort_by = 'newest'

    products = products.order_by(*PRODUCT_SORT_ORDERS[sort_by])

    wishlist_product_ids = []
    if request.user.is_authenticated:
        wishlist_product_ids = list(
            Wishlist.objects.filter(
                user=request.user
            ).values_list('product_id', flat=True)
        )

    return {
        'categories': categories,
        'products': products,
        'search_query': search_query,
        'selected_category': selected_category,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by,
        'sort_options': PRODUCT_SORT_OPTIONS,
        'filter_errors': filter_errors,
        'wishlist_product_ids': wishlist_product_ids,
    }


# 1. HOME PAGE

def home(request):
    return render(
        request,
        'home.html',
        _get_product_listing_context(request)
    )


# 2. ADD PRODUCT

def add_product(request):
    categories = Category.objects.all()

    if request.method == "POST":
        category_id = request.POST.get('category')
        name = request.POST.get('name')
        description = request.POST.get('description')
        price = request.POST.get('price')
        stock = request.POST.get('stock')
        image = request.FILES.get('image')

        category = get_object_or_404(Category, id=category_id)

        Product.objects.create(
            category=category,
            name=name,
            description=description,
            price=price,
            stock=stock,
            image=image
        )

        messages.success(request, "Product added successfully!")
        return redirect('home')

    return render(request, 'add_product.html', {
        'categories': categories
    })


# 3. PRODUCT LIST

def product_list(request):
    return render(
        request,
        'product_list.html',
        _get_product_listing_context(request)
    )


# 4. PRODUCT DETAIL WITH REVIEWS

def product_detail(request, product_id):
    product = get_object_or_404(
        Product.objects.select_related('category'),
        id=product_id
    )

    reviews = Review.objects.filter(
        product=product
    ).select_related('user').order_by('-created_at')

    review_stats = reviews.aggregate(
        average_rating=Avg('rating'),
        review_count=Count('id')
    )

    is_in_wishlist = False
    user_review = None

    if request.user.is_authenticated:
        is_in_wishlist = Wishlist.objects.filter(
            user=request.user,
            product=product
        ).exists()

        user_review = Review.objects.filter(
            user=request.user,
            product=product
        ).first()

    context = {
        'product': product,
        'reviews': reviews,
        'average_rating': round(review_stats['average_rating'] or 0, 1),
        'review_count': review_stats['review_count'],
        'is_in_wishlist': is_in_wishlist,
        'user_review': user_review,
    }

    return render(request, 'product_detail.html', context)


# 5. ADD TO WISHLIST

@login_required(login_url='login')
def add_to_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    wishlist_item, created = Wishlist.objects.get_or_create(
        user=request.user,
        product=product
    )

    if created:
        messages.success(request, "Product added to your wishlist!")
    else:
        messages.info(request, "Product is already in your wishlist!")

    return redirect(request.META.get('HTTP_REFERER', 'home'))


# 6. VIEW WISHLIST

@login_required(login_url='login')
def view_wishlist(request):
    wishlist_items = Wishlist.objects.filter(
        user=request.user
    ).select_related(
        'product', 'product__category'
    ).order_by('-added_at')

    return render(request, 'wishlist.html', {
        'wishlist_items': wishlist_items
    })


# 7. REMOVE FROM WISHLIST

@login_required(login_url='login')
def remove_from_wishlist(request, wishlist_id):
    wishlist_item = get_object_or_404(
        Wishlist,
        id=wishlist_id,
        user=request.user
    )

    wishlist_item.delete()

    messages.success(request, "Product removed from wishlist!")

    return redirect('view_wishlist')


# 8. MOVE WISHLIST PRODUCT TO CART

@login_required(login_url='login')
def wishlist_to_cart(request, wishlist_id):
    wishlist_item = get_object_or_404(
        Wishlist,
        id=wishlist_id,
        user=request.user
    )

    product = wishlist_item.product

    if product.stock <= 0:
        messages.error(request, "This product is out of stock!")
        return redirect('view_wishlist')

    if not request.session.session_key:
        request.session.create()

    cart, created = Cart.objects.get_or_create(
        session_id=request.session.session_key
    )

    cart_item = CartItem.objects.filter(
        cart=cart,
        product=product
    ).first()

    if cart_item:
        if cart_item.quantity + 1 > product.stock:
            messages.error(request, "Maximum available stock reached!")
            return redirect('view_wishlist')

        cart_item.quantity += 1
        cart_item.save()

    else:
        CartItem.objects.create(
            cart=cart,
            product=product,
            quantity=1
        )

    wishlist_item.delete()

    messages.success(
        request,
        "Product moved to your cart successfully!"
    )

    return redirect('view_cart')


# 9. ADD OR UPDATE PRODUCT REVIEW

@login_required(login_url='login')
def add_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if request.method != 'POST':
        return redirect('product_detail', product_id=product.id)

    rating = request.POST.get('rating', '').strip()
    comment = request.POST.get('comment', '').strip()

    if not rating.isdigit() or int(rating) not in range(1, 6):
        messages.error(
            request,
            "Please select a rating between 1 and 5."
        )
        return redirect('product_detail', product_id=product.id)

    if not comment:
        messages.error(
            request,
            "Please write your review."
        )
        return redirect('product_detail', product_id=product.id)

    review, created = Review.objects.update_or_create(
        user=request.user,
        product=product,
        defaults={
            'rating': int(rating),
            'comment': comment
        }
    )

    if created:
        messages.success(
            request,
            "Your review was submitted successfully!"
        )
    else:
        messages.success(
            request,
            "Your review was updated successfully!"
        )

    return redirect('product_detail', product_id=product.id)
def delete_product(request, id):
    product = get_object_or_404(Product, id=id)

    if request.method == 'POST':
        product.delete()
        messages.success(request, "Product deleted successfully!")
        return redirect('product_list')

    return render(request, 'products/delete_product.html', {
        'product': product
    })