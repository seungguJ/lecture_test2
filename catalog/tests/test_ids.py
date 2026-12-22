"""ids.py의 자체 테스트: 어긋남을 잡는 경우와 통과하는 경우."""

from django.test import SimpleTestCase

from catalog.tests import ids

SOURCE = """class T:
    # 기능: 재고 합계 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    # 경우: 영업 3 + 4 → 「7개」
    def test_r4_sum(self):
        pass
"""
MAP = ("| F-CATALOG-004 | 재고 합계 | R4 | ★ | 목록 | `catalog/models.py` | "
       "T-CATALOG-004-FUNC-001 → test_r4_sum (영업 3 + 4 → 「7개」) |\n")


class IdCheckTest(SimpleTestCase):
    def assert_caught(self, message, source=SOURCE, map_text=MAP):
        errors = ids.check({"catalog/tests/test_x.py": source}, map_text)
        self.assertTrue(any(message in error for error in errors), errors)

    def test_matching_comment_and_map_pass(self):
        self.assertEqual(ids.check({"catalog/tests/test_x.py": SOURCE}, MAP), [])

    def test_word_numbers_pass(self):
        for word in ("ok", "prio"):
            source = SOURCE.replace("test_r4_sum", f"test_{word}_sum").replace("(R4)", f"({word.upper()})")
            map_text = MAP.replace("test_r4_sum", f"test_{word}_sum").replace("| R4 |", f"| {word.upper()} |")
            self.assertEqual(ids.check({"catalog/tests/test_x.py": source}, map_text), [], word)

    def test_feature_without_tests_passes(self):
        row = "| F-PICKUP-001 | 예약 | OK |  | 픽업 예약 | `reservations/views.py` |  |\n"
        self.assertEqual(ids.check({"catalog/tests/test_x.py": SOURCE}, MAP + row), [])

    def test_missing_case_line(self):
        self.assert_caught("「# 경우:", source=SOURCE.replace("    # 경우: 영업 3 + 4 → 「7개」\n", ""))

    def test_case_without_answer(self):
        self.assert_caught("「# 경우:", source=SOURCE.replace("# 경우: 영업 3 + 4 → 「7개」", "# 경우: 영업 3 + 4"))

    def test_missing_feature_line(self):
        self.assert_caught("「# 기능:", source=SOURCE.replace("# 기능:", "# 메모:"))

    def test_test_id_missing_from_map(self):
        self.assert_caught("매핑에 없다", map_text="")

    def test_map_entry_without_test(self):
        self.assert_caught("주석에 단 테스트가 없다", source="")

    def test_function_name_differs(self):
        self.assert_caught("함수 이름이(가) 매핑과 다르다", source=SOURCE.replace("test_r4_sum", "test_r4_total"))

    def test_case_differs(self):
        self.assert_caught("경우이(가) 매핑과 다르다", map_text=MAP.replace("3 + 4", "3 + 5"))

    def test_feature_id_differs(self):
        self.assert_caught("기능 ID이(가) 매핑과 다르다", map_text=MAP.replace("| F-CATALOG-004 |", "| F-CATALOG-005 |"))

    def test_test_id_belongs_to_other_feature(self):
        self.assert_caught("테스트 ID가 아니다", source=SOURCE.replace("· F-CATALOG-004", "· F-CATALOG-005"))

    def test_number_differs_from_function_name(self):
        self.assert_caught("함수 이름의 번호", source=SOURCE.replace("(R4)", "(R5)"))

    def test_duplicate_test_id(self):
        self.assert_caught("다른 테스트도 쓴다", source=SOURCE + SOURCE.replace("class T:", "class U:"))

    def test_map_entry_without_parentheses(self):
        self.assert_caught("꼴이 아니다", map_text=MAP.replace(" (영업 3 + 4 → 「7개」)", ""))


class RepositoryIdTest(SimpleTestCase):
    def test_repository_tests_match_feature_map(self):
        self.assertEqual(ids.check_repository(), [])
