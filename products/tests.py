from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone

from cart.models import CartItem

from .models import Category, Product, Review, Wishlist


class ProductDetailTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name='Home Appliances')
        cls.product = Product.objects.create(
            category=cls.category,
            name='Robot Vacuum',
            description='A smart vacuum for daily floor cleaning.',
            price='19999.00',
            stock=5,
            image='products/robot-vacuum.jpg',
        )
        cls.other_product = Product.objects.create(
            category=cls.category,
            name='Air Purifier',
            description='A separate product with its own details.',
            price='8999.00',
            stock=0,
        )
        cls.customer = User.objects.create_user(
            username='reviewer',
            password='test-password'
        )

    def test_detail_page_uses_requested_product_and_database_reviews(self):
        Review.objects.create(
            user=self.customer,
            product=self.product,
            rating=5,
            comment='Works very well.'
        )
        second_customer = User.objects.create_user(
            username='another-reviewer',
            password='test-password'
        )
        Review.objects.create(
            user=second_customer,
            product=self.product,
            rating=4,
            comment='Good cleaning performance.'
        )
        self.client.force_login(self.customer)

        response = self.client.get(
            reverse('product_detail', args=[self.product.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['product'], self.product)
        self.assertEqual(response.context['average_rating'], 4.5)
        self.assertEqual(response.context['review_count'], 2)
        self.assertContains(response, 'Robot Vacuum')
        self.assertContains(response, 'Home Appliances')
        self.assertContains(response, 'A smart vacuum for daily floor cleaning.')
        self.assertContains(response, '19999.00')
        self.assertContains(response, 'In Stock: 5')
        self.assertContains(response, 'Works very well.')
        self.assertContains(response, reverse('add_to_cart', args=[self.product.pk]))
        self.assertContains(response, reverse('add_to_wishlist', args=[self.product.pk]))
        self.assertNotContains(response, 'Air Purifier')

    def test_out_of_stock_product_can_still_be_added_to_wishlist(self):
        self.client.force_login(self.customer)

        response = self.client.get(
            reverse('product_detail', args=[self.other_product.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            reverse('add_to_wishlist', args=[self.other_product.pk])
        )
        self.assertContains(response, 'Currently Out of Stock')

    def test_product_cards_link_to_each_products_detail_page(self):
        detail_url = reverse('product_detail', args=[self.product.pk])

        for page_name in ('home', 'product_list'):
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, detail_url)
                if page_name == 'home':
                    self.assertContains(
                        response,
                        f'aria-label="View details for {self.product.name}"'
                    )
                    self.assertNotContains(
                        response,
                        f'href="{self.product.image.url}"'
                    )
                else:
                    self.assertContains(
                        response,
                        f'href="{self.product.image.url}"'
                    )
                    self.assertContains(response, 'target="_blank"')
                self.assertContains(response, 'Product Details')

    def test_unknown_product_returns_404(self):
        response = self.client.get(
            reverse('product_detail', args=[self.product.pk + 1000])
        )

        self.assertEqual(response.status_code, 404)

    def test_detail_add_to_cart_uses_selected_product_and_quantity(self):
        response = self.client.post(
            reverse('add_to_cart', args=[self.product.pk]),
            {'quantity': 2}
        )

        self.assertEqual(response.status_code, 302)
        cart_item = CartItem.objects.get(product=self.product)
        self.assertEqual(cart_item.quantity, 2)

    def test_add_to_wishlist_returns_to_detail_and_shows_feedback(self):
        self.client.force_login(self.customer)
        detail_url = reverse('product_detail', args=[self.product.pk])

        response = self.client.get(
            reverse('add_to_wishlist', args=[self.product.pk]),
            HTTP_REFERER=detail_url,
            follow=True
        )

        self.assertTrue(
            Wishlist.objects.filter(
                user=self.customer,
                product=self.product
            ).exists()
        )
        self.assertEqual(response.request['PATH_INFO'], detail_url)
        self.assertContains(response, 'Product added to your wishlist!')


class ProductSearchFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.home_category = Category.objects.create(name='Home Appliances')
        cls.electronics_category = Category.objects.create(name='Electronics')

        cls.robot = Product.objects.create(
            category=cls.home_category,
            name='Robot Vacuum',
            description='Robot vacuum cleaner.',
            price='19999.00',
            stock=5,
        )
        cls.air_purifier = Product.objects.create(
            category=cls.home_category,
            name='Air Purifier',
            description='Air purifier.',
            price='8999.00',
            stock=4,
        )
        cls.laptop = Product.objects.create(
            category=cls.electronics_category,
            name='Laptop',
            description='Portable computer.',
            price='49999.00',
            stock=3,
        )
        cls.desk_fan = Product.objects.create(
            category=cls.electronics_category,
            name='Desk Fan',
            description='Compact desk fan.',
            price='2999.00',
            stock=8,
        )

        now = timezone.now()
        Product.objects.filter(pk=cls.robot.pk).update(
            created_at=now - timezone.timedelta(days=3)
        )
        Product.objects.filter(pk=cls.air_purifier.pk).update(
            created_at=now - timezone.timedelta(days=2)
        )
        Product.objects.filter(pk=cls.desk_fan.pk).update(
            created_at=now - timezone.timedelta(days=1)
        )
        Product.objects.filter(pk=cls.laptop.pk).update(created_at=now)

    def get_product_names(self, response):
        return list(response.context['products'].values_list('name', flat=True))

    def test_case_insensitive_search_works_on_home_and_product_list(self):
        for page_name in ('home', 'product_list'):
            with self.subTest(page=page_name):
                response = self.client.get(
                    reverse(page_name),
                    {'search': 'vAcUuM'}
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.get_product_names(response), ['Robot Vacuum'])
                self.assertContains(
                    response,
                    reverse('product_detail', args=[self.robot.pk])
                )

    def test_combined_search_category_price_and_sort_filters(self):
        params = {
            'search': 'air',
            'category': str(self.home_category.pk),
            'min_price': '8000.000',
            'max_price': '10000.000',
            'sort_by': 'price_desc',
        }

        for page_name in ('home', 'product_list'):
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name), params)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.get_product_names(response), ['Air Purifier'])
                self.assertEqual(response.context['search_query'], 'air')
                self.assertEqual(
                    response.context['selected_category'],
                    str(self.home_category.pk)
                )
                self.assertEqual(response.context['min_price'], '8000.000')
                self.assertEqual(response.context['max_price'], '10000.000')
                self.assertEqual(response.context['sort_by'], 'price_desc')

    def test_category_filter_and_all_categories_option(self):
        response = self.client.get(
            reverse('product_list'),
            {'category': str(self.home_category.pk)}
        )
        self.assertEqual(
            set(self.get_product_names(response)),
            {'Robot Vacuum', 'Air Purifier'}
        )

        all_categories = self.client.get(reverse('product_list'))
        self.assertEqual(len(self.get_product_names(all_categories)), 4)
        self.assertContains(all_categories, 'All Categories')

    def test_all_sorting_options_return_expected_order(self):
        cases = (
            ('newest', ['Laptop', 'Desk Fan', 'Air Purifier', 'Robot Vacuum']),
            ('price_asc', ['Desk Fan', 'Air Purifier', 'Robot Vacuum', 'Laptop']),
            ('price_desc', ['Laptop', 'Robot Vacuum', 'Air Purifier', 'Desk Fan']),
            ('name_asc', ['Air Purifier', 'Desk Fan', 'Laptop', 'Robot Vacuum']),
        )

        for sort_by, expected_names in cases:
            with self.subTest(sort_by=sort_by):
                response = self.client.get(
                    reverse('product_list'),
                    {'sort_by': sort_by}
                )
                self.assertEqual(self.get_product_names(response), expected_names)

    def test_invalid_price_ranges_are_reported_without_applying_partial_range(self):
        invalid_ranges = (
            ({'min_price': '-1'}, 'Minimum price cannot be negative.'),
            ({'max_price': 'not-a-price'}, 'Enter a valid maximum price.'),
            (
                {'min_price': '20000', 'max_price': '1000'},
                'Minimum price cannot be greater than maximum price.'
            ),
            (
                {'min_price': '1.001'},
                'Minimum price can have at most 2 decimal places.'
            ),
        )

        for params, error in invalid_ranges:
            with self.subTest(params=params):
                response = self.client.get(reverse('home'), params)

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, error)
                self.assertEqual(len(self.get_product_names(response)), 4)
                for name, value in params.items():
                    self.assertEqual(response.context[name], value)

    def test_empty_search_results_show_friendly_message(self):
        for page_name in ('home', 'product_list'):
            with self.subTest(page=page_name):
                response = self.client.get(
                    reverse(page_name),
                    {'search': 'no matching product'}
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.get_product_names(response), [])
                self.assertContains(response, 'No Products Found')

    def test_clear_filters_link_resets_every_selected_value(self):
        filters = {
            'search': 'vacuum',
            'category': str(self.home_category.pk),
            'min_price': '1000',
            'max_price': '30000',
            'sort_by': 'price_desc',
        }

        for page_name in ('home', 'product_list'):
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name), filters)
                self.assertContains(
                    response,
                    f'href="{reverse(page_name)}"'
                )
                self.assertContains(response, 'Clear Filters')

                cleared = self.client.get(reverse(page_name))
                self.assertEqual(cleared.context['search_query'], '')
                self.assertEqual(cleared.context['selected_category'], '')
                self.assertEqual(cleared.context['min_price'], '')
                self.assertEqual(cleared.context['max_price'], '')
                self.assertEqual(cleared.context['sort_by'], 'newest')

    def test_invalid_category_and_sort_values_are_reported(self):
        response = self.client.get(
            reverse('product_list'),
            {'category': 'invalid', 'sort_by': 'random'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Select a valid product category.')
        self.assertContains(response, 'Select a valid product sorting option.')
        self.assertEqual(response.context['sort_by'], 'newest')
