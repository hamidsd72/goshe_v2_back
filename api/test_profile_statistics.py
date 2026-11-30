"""Run with --settings=api.dashboard_test_settings; SQLite in memory only."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory

from api.models import Author, Comment, Message
from api.views import ProfileCountViewSet
from call.models import CallLog


class ProfileStatisticsTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.consultant = users.objects.create_user(id=101, username='stats-consultant')
        # A different account deliberately collides with the Author record ID.
        self.other = users.objects.create_user(id=7, username='stats-other')
        self.customer = users.objects.create_user(id=202, username='stats-customer')
        self.author = Author.objects.create(id=7, userId=self.consultant)
        self.factory = APIRequestFactory()

    def statistics(self):
        request = self.factory.post('/countcomment/', {'authorId': self.consultant.id}, format='json')
        response = ProfileCountViewSet.as_view()(request)
        self.assertEqual(response.status_code, 200)
        return response.data

    def message(self, **changes):
        return Message.objects.create(**{
            'userId': self.customer, 'sendTo': self.consultant, 'content': 'Test message', **changes,
        })

    def test_incoming_messages_count_even_without_any_comments(self):
        self.message(status=True)
        self.message(status=False)
        self.assertEqual(self.statistics(), {'stars': 0, 'count': 2, 'calls': 0})

    def test_comments_only_affect_stars_and_messages_supply_the_count(self):
        Comment.objects.create(userId=self.customer, authorId=self.consultant, stars=3)
        Comment.objects.create(userId=self.customer, authorId=self.consultant, stars=4)
        for _ in range(5):
            self.message()
        self.assertEqual(self.statistics(), {'stars': 4, 'count': 5, 'calls': 0})

    def test_comments_alone_do_not_count_as_messages(self):
        Comment.objects.create(userId=self.customer, authorId=self.consultant, stars=5)
        self.assertEqual(self.statistics(), {'stars': 5, 'count': 0, 'calls': 0})

    def test_outgoing_and_other_consultants_messages_are_excluded(self):
        self.message()
        self.message(userId=self.consultant, sendTo=self.customer)
        self.message(sendTo=self.other)
        self.assertEqual(self.statistics()['count'], 1)

    def test_account_id_selects_the_correct_consultant_despite_author_id_collision(self):
        self.assertNotEqual(self.author.id, self.consultant.id)
        self.message()
        for _ in range(4):
            self.message(sendTo=self.other)
        CallLog.objects.create(userId=self.customer, authorId=self.consultant)
        CallLog.objects.create(userId=self.customer, authorId=self.other)
        CallLog.objects.create(userId=self.customer, authorId=self.other)
        self.assertEqual(self.statistics(), {'stars': 0, 'count': 1, 'calls': 1})

    def test_call_count_remains_all_call_records_for_the_selected_consultant(self):
        for state in ['pending', 'failed', 'completed']:
            CallLog.objects.create(userId=self.customer, authorId=self.consultant, type=state)
        self.assertEqual(self.statistics(), {'stars': 0, 'count': 0, 'calls': 3})

    def test_empty_statistics_remain_zero_and_do_not_require_authentication(self):
        self.assertEqual(self.statistics(), {'stars': 0, 'count': 0, 'calls': 0})
