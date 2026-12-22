"""문제 2 회원가 회귀 테스트: 고치기 전후 모두 통과해야 한다(harness/CONTRACT-2.md 「지킬 기능」).

금액은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. subTest 한 행은 notes/keep-2.md 정답 데이터셋 한 줄이다.
골드 장바구니에서 4,350원처럼 지금 틀리게 나오는 칸은 여기서 보지 않고 재현 테스트(test_2_problem.py의 C1)가 맡는다.
"""

import re

from django.test import TestCase

from catalog.models import Order, OrderLine
from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier
from reservations.tests.flow import frozen_now, make_pickup_store

AMOUNTS = ["list", "detail", "cart_unit", "cart_line", "cart_total", "order_unit", "order_total"]
TIER_OPTION = re.compile(r'<option value="(?:basic|gold)"\s+selected>([^<]+)</option>')


class Base(TestCase):
    def setUp(self):
        self.bread = make_category("식빵·하드빵", "bread", display_order=1)


class BasicPriceTest(Base):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    # 경우: 정가 4,350원 2개, 일반 → 단가 4,350원 · 금액 8,700원 · 배너 없음 / 같은 상품, 골드 → 목록 · 상세 · 주문 단가 3,910원
    def test_p1_basic_sees_list_price_on_every_screen(self):
        rows = [
            ("basic", AMOUNTS + ["banner"],
             ["4,350원", "4,350원", "4,350원", "8,700원", "8,700원", "4,350원", "8,700원", ""]),
            ("gold", ["list", "detail", "order_unit"], ["3,910원", "3,910원", "3,910원"]),
        ]
        # Given
        make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-campagne")
        for tier, screens, expected in rows:
            with self.subTest(tier=tier):
                # When
                seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier=tier)
                # Then
                self.assertEqual([seen[key] for key in screens], expected)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-002
    # 경우: 정가 2,995원 2개, 일반 → 끝자리를 버리지 않고 단가 2,995원 · 금액 5,990원
    def test_p1_basic_keeps_last_digits(self):
        with self.subTest(price=2995):
            # Given
            make_product("끝자리 빵", self.bread, price=2995, slug="odd-bread")
            # When
            seen = screen_prices(self.client, "odd-bread", quantity=2, tier="basic")
            # Then
            self.assertEqual([seen[key] for key in AMOUNTS],
                             ["2,995원", "2,995원", "2,995원", "5,990원", "5,990원", "2,995원", "5,990원"])


class GoldPriceTest(Base):
    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    # 경우: 골드, 정가 4,350원의 목록 · 상세 → 3,910원 / 골드, 정가 5,000원 → 4,500원 / 골드, 정가 2,990원 → 2,690원
    def test_p2_gold_price_on_list_and_detail(self):
        for price, expected in [(4350, "3,910원"), (5000, "4,500원"), (2990, "2,690원")]:
            with self.subTest(price=price):
                # Given
                make_product(f"빵 {price}", self.bread, price=price, slug=f"bread-{price}")
                # When
                seen = screen_prices(self.client, f"bread-{price}", tier="gold")
                # Then
                self.assertEqual((seen["list"], seen["detail"]), (expected, expected))

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-002
    # 경우: 골드, 정가 5,000원의 장바구니 · 주문 단가 → 4,500원 / 골드, 정가 2,990원의 장바구니 · 주문 단가 → 2,690원
    def test_p2_gold_price_on_cart_and_order(self):
        for price, expected in [(5000, "4,500원"), (2990, "2,690원")]:
            with self.subTest(price=price):
                # Given
                make_product(f"빵 {price}", self.bread, price=price, slug=f"bread-{price}")
                # When
                seen = screen_prices(self.client, f"bread-{price}", tier="gold")
                # Then
                self.assertEqual((seen["cart_unit"], seen["order_unit"]), (expected, expected))

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-003
    # 경우: 골드, 정가 4,350원 1개 주문 → 주문 단가 3,910원
    def test_p2_gold_order_drops_last_digits(self):
        with self.subTest(price=4350):
            # Given
            make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-campagne")
            # When
            seen = screen_prices(self.client, "walnut-campagne", quantity=1, tier="gold")
            # Then
            self.assertEqual(seen["order_unit"], "3,910원")


class LineTotalTest(Base):
    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    # 경우: 골드, 5,000원 1개 → 줄 금액 4,500원 / 2,990원 3개 → 줄 금액 8,070원 / 두 줄을 함께 담음 → 합계 · 주문 금액 12,570원
    def test_p3_line_amounts_and_total(self):
        # Given
        make_product("둥근 빵", self.bread, price=5000, slug="round-bread")
        make_product("우유 빵", self.bread, price=2990, slug="milk-bread")
        set_tier(self.client, "gold")
        self.client.post("/cart/add/round-bread/", {"quantity": 1})
        self.client.post("/cart/add/milk-bread/", {"quantity": 3})
        # When
        cart = self.client.get("/cart/").content.decode("utf-8")
        done =self.client.post("/order/", follow=True).content.decode("utf-8")
        # Then
        cart_lines = {row["slug"]: row["line_total"] for row in _rows(cart, "data-line")}
        done_lines = {row["slug"]: row["line_total"] for row in _rows(done, "data-line")}
        for slug, expected in [("round-bread", "4,500원"), ("milk-bread", "8,070원")]:
            with self.subTest(line=slug):
                self.assertEqual((cart_lines[slug], done_lines[slug]), (expected, expected))
        with self.subTest(line="합계"):
            self.assertEqual((_text(cart, "cart-total"), _text(done, "order-total")), ("12,570원", "12,570원"))


class BannerTest(Base):
    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    # 경우: 골드, 정가 5,000원 → 상세 4,500원, 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약 · 예약 완료 배너 「골드 회원 10% 할인」
    def test_p4_banner_matches_applied_rate(self):
        with self.subTest(tier="gold"):
            # Given
            make_product("둥근 빵", self.bread, price=5000, slug="round-bread")
            store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
            set_tier(self.client, "gold")
            self.client.post("/cart/add/round-bread/", {"quantity": 1})
            # When
            screens = {url: self.client.get(url).content.decode("utf-8") for url in
                       ["/", "/products/", "/products/round-bread/", "/cart/", "/reservations/new/"]}
            screens["주문 완료"] = self.client.post("/order/", follow=True).content.decode("utf-8")
            with frozen_now("2026-12-01 14:00"):
                screens["예약 완료"] = self.client.post("/reservations/new/", {
                    "store": store.pk, "product": "round-bread", "quantity": 1,
                    "pickup_date": "2026-12-02", "pickup_time": "11:00",
                }).content.decode("utf-8")
            # Then
            self.assertIn("예약 완료: 확인 번호", screens["예약 완료"])
            self.assertEqual(_text(screens["/products/round-bread/"], "member-price"), "4,500원")
            self.assertEqual({name: _text(html, "member-banner") for name, html in screens.items()},
                             dict.fromkeys(screens, "골드 회원 10% 할인"))

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-002
    # 경우: 일반 등급의 홈 · 목록 · 상세 · 장바구니 → 배너 없음
    def test_p4_no_banner_for_basic(self):
        with self.subTest(tier="basic"):
            # Given
            make_product("둥근 빵", self.bread, price=5000, slug="round-bread")
            set_tier(self.client, "basic")
            # When
            screens = {url: self.client.get(url).content.decode("utf-8")
                       for url in ["/", "/products/", "/products/round-bread/", "/cart/"]}
            # Then
            self.assertEqual({url: _text(html, "member-banner") for url, html in screens.items()},
                             dict.fromkeys(screens, ""))


class TierSelectTest(Base):
    # 기능: 모든 화면 머리글에서 회원 등급을 고를 수 있고, 고른 등급이 유지된 채 화면이 열린다 (P5) · F-COMMON-002 · T-COMMON-002-FUNC-001
    # 경우: 골드 선택 → 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약 · 예약 완료가 열리고 골드가 선택됨 / 다시 일반 선택 → 일반이 선택됨
    def test_p5_tier_select_on_every_screen(self):
        # Given
        make_product("둥근 빵", self.bread, price=5000, slug="round-bread")
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        with self.subTest(tier="gold"):
            # When
            set_tier(self.client, "gold")
            self.client.post("/cart/add/round-bread/", {"quantity": 1})
            screens = {url: self.client.get(url).content.decode("utf-8") for url in
                       ["/","/products/", "/products/round-bread/", "/cart/", "/reservations/new/"]}
            screens["주문 완료"] = self.client.post("/order/", follow=True).content.decode("utf-8")
            with frozen_now("2026-12-01 14:00"):
                screens["예약 완료"] = self.client.post("/reservations/new/", {
                    "store": store.pk, "product": "round-bread", "quantity": 1,
                    "pickup_date": "2026-12-02", "pickup_time": "11:00",
                }).content.decode("utf-8")
            # Then
            self.assertIn("예약 완료: 확인 번호", screens["예약 완료"])
            self.assertEqual({name: TIER_OPTION.findall(html) for name, html in screens.items()},
                             dict.fromkeys(screens, ["골드"]))
        with self.subTest(tier="basic"):
            # When
            set_tier(self.client, "basic")
            home = self.client.get("/").content.decode("utf-8")
            # Then
            self.assertEqual(TIER_OPTION.findall(home), ["일반"])


class OrderRecordTest(Base):
    # 기능: 주문하면 그때의 단가와 금액이 저장되고 장바구니가 비며, 주문 완료 화면은 저장된 값을 보인다 (P6) · F-PRICING-009 · T-PRICING-009-FUNC-001
    # 경우: 골드, 4,350원 2개 주문 → 주문 1건(골드, 7,820원) · 줄 1건(3,910원 × 2) 저장, 장바구니 0개
    def test_p6_order_is_saved_and_cart_emptied(self):
        with self.subTest(quantity=2):
            # Given
            make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-campagne")
            # When
            screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
            cart = self.client.get("/cart/").content.decode("utf-8")
            # Then
            self.assertEqual(list(Order.objects.values_list("tier", "total")), [("gold", 7820)])
            self.assertEqual(list(OrderLine.objects.values_list("quantity", "unit_price", "line_total")),
                             [(2, 3910, 7820)])
            self.assertIn("장바구니가 비어 있습니다.", cart)
            self.assertIn("장바구니 (0)", cart)

    # 기능: 주문하면 그때의 단가와 금액이 저장되고 장바구니가 비며, 주문 완료 화면은 저장된 값을 보인다 (P6) · F-PRICING-009 · T-PRICING-009-FUNC-002
    # 경우: 골드 4,350원 2개 주문 뒤 정가를 6,000원으로, 등급을 일반으로 바꿈 → 완료 화면은 3,910원 · 7,820원 그대로
    def test_p6_complete_page_shows_saved_values(self):
        with self.subTest(new_price=6000):
            # Given
            product = make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-campagne")
            screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
            product.price = 6000
            product.save()
            set_tier(self.client, "basic")
            # When
            done = self.client.get(f"/order/{Order.objects.get().pk}/").content.decode("utf-8")
            # Then
            row = _rows(done, "data-line")[0]
            self.assertEqual((row["unit_price"], row["line_total"], _text(done, "order-total")),
                             ("3,910원", "7,820원", "7,820원"))

    # 기능: 주문하면 그때의 단가와 금액이 저장되고 장바구니가 비며, 주문 완료 화면은 저장된 값을 보인다 (P6) · F-PRICING-009 · T-PRICING-009-FUNC-003
    # 경우: 빈 장바구니로 주문 → 저장된 주문 0건
    def test_p6_empty_cart_makes_no_order(self):
        with self.subTest(cart="빈 장바구니"):
            # Given: 아무것도 담지 않은 장바구니
            # When
            self.client.post("/order/")
            # Then
            self.assertEqual(Order.objects.count(), 0)
