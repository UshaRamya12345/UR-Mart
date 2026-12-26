
from django.db import models
from products.models import Product


class Cart(models.Model):
    session_id = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.session_id


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return self.product.name

    def total_price(self):
        return self.product.price * self.quantity
