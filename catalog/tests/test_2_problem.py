"""문제 2 회원가 재현 테스트: 고치기 전에는 실패하고 고친 뒤 통과해야 한다."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        self.bread = make_category("식빵·하드빵", "bread")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    # 경우: 골드, 4,350원 2개 → 장바구니 단가 = 상세 회원가 3,910원, 장바구니 합계 = 주문 금액 7,820원
    def test_c1_cart_price_matches_detail(self):
        # Given
        make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-campagne")
        # When
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then
        self.assertEqual((seen["cart_unit"], seen["detail"]), ("3,910원", "3,910원"))
        self.assertEqual((seen["cart_total"], seen["order_total"]), ("7,820원", "7,820원"))

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    # 경우: 할인율 15%로 덮어씀, 골드 4,350원 2개 → 목록 · 상세 · 장바구니 · 주문 3,690원, 배너 「골드 회원 15% 할인」(5/5)
    def test_g1_all_screens_follow_setting(self):
        # Given
        make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-campagne")
        # When
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then
        report = follow_report(seen)
        self.assertTrue(all(ok for ok, _ in report.values()), describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    # 경우: 앱 코드의 .py · .html 검사 → 설정 참조 1곳, 하드코딩 0곳
    def test_g2_setting_read_once_without_literals(self):
        # Given: 저장소의 앱 코드
        # When
        found = source_report()
        # Then
        self.assertEqual((len(found["setting_reads"]), len(found["literals"])), (1, 0), found)
