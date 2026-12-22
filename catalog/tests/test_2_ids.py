"""문제 2의 ID 검사: check.py 2가 [그 밖의 테스트] 줄로 보여 준다. 판정은 ids.py가 한다."""

from django.test import SimpleTestCase

from catalog.tests import ids


class Problem2IdTest(SimpleTestCase):
    def test_every_test_has_id_comments(self):
        tests, errors = ids.problem_tests(2)
        self.assertTrue(tests)
        self.assertEqual(errors, [])

    def test_comments_match_feature_map(self):
        self.assertEqual(ids.problem_map_errors(2), [])

    def test_every_feature_has_a_test(self):
        self.assertEqual(ids.problem_features_without_tests(2), [])
