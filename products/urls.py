
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('add/', views.add_product, name='add_product'),
    path('list/', views.product_list, name='product_list'),
    path('product/<int:product_id>/',views.product_detail, name='product_detail'),
    # Wishlist URLs

    path(
        'wishlist/add/<int:product_id>/',
        views.add_to_wishlist,
        name='add_to_wishlist'
    ),

    path(
        'wishlist/',
        views.view_wishlist,
        name='view_wishlist'
    ),

    path(
        'wishlist/remove/<int:wishlist_id>/',
        views.remove_from_wishlist,
        name='remove_from_wishlist'
    ),

    path(
        'wishlist/move-to-cart/<int:wishlist_id>/',
        views.wishlist_to_cart,
        name='wishlist_to_cart'
    ),
    path(
    'review/<int:product_id>/',
    views.add_review,
    name='add_review'
    ),
    path('delete/<int:id>/', views.delete_product, name='delete_product'),
]

