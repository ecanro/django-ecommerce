from django.test import TestCase, Client
from django.urls import reverse
from core.models import Order
from django.contrib.auth import get_user_model

User = get_user_model()

class ReviewTests(TestCase):
    """
    These tests document the current bugs in the system.
    They are written to assert the EXPECTED (fixed) behavior.
    Currently, some of these tests will FAIL.
    """
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='password')

    def test_checkout_view_requires_login(self):
        # EXPECTED: Redirect to login
        # CURRENT: 500 Error
        response = self.client.get(reverse('core:checkout'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_checkout_view_no_order_redirect(self):
        # EXPECTED: Redirect to home or order-summary with message
        # CURRENT: Infinite redirect loop
        self.client.login(username='testuser', password='password')
        response = self.client.get(reverse('core:checkout'), follow=True)
        # Should not have a huge redirect chain
        self.assertLess(len(response.redirect_chain), 3)
        self.assertNotEqual(response.status_code, 500)

    def test_request_refund_ownership_check(self):
        # Create an order for user1
        user1 = User.objects.create_user(username='user1', password='password')
        order = Order.objects.create(user=user1, ref_code='abc', ordered_date='2026-01-01 00:00')

        # user2 tries to request a refund for user1's order
        self.client.login(username='testuser', password='password')
        response = self.client.post(reverse('core:request-refund'), {
            'ref_code': 'abc',
            'message': 'Give me money',
            'email': 'hacker@example.com'
        })
        order.refresh_from_db()
        # EXPECTED: order.refund_requested should remain False
        # CURRENT: order.refund_requested becomes True
        self.assertFalse(order.refund_requested)
