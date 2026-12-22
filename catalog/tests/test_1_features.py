"""문제 1 상품 목록 회귀 테스트: 고치기 전후 모두 통과해야 한다(harness/CONTRACT-1.md 「지킬 기능」)."""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)

# 평균 4.25(숨김 1점 제외) → 4.3, 평균 4.24(106/25) → 4.2
REVIEWS_425 = [4, 4, 5, 4, (1, True)]
REVIEWS_424 = [4] * 19 + [5] * 6


class Base(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)

    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return read_rows(response.content)


class ListFeatureTest(Base):
    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001
    # 경우: 판매 중 5개 + 판매 중지 1개 → 목록 · 케이크 선택 모두 5줄, 판매 중지 상품 없음
    def test_r1_only_active_products(self):
        for i in range(1, 6):
            make_product(f"판매 상품 {i}", self.cake)
        make_product("중지 상품", self.cake, is_active=False)
        for url in ["/products/", "/products/?category=cake"]:
            shown = names(self.rows(url))
            self.assertEqual(len(shown), 5, f"{url}: {len(shown)}줄, 기대 5줄")
            self.assertNotIn("중지 상품", shown)

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-001
    # 경우: 식빵 「우유 식빵」, 케이크 「호두 롤」 · 「녹차 롤」 순으로 등록 → 녹차 롤, 호두 롤, 우유 식빵
    def test_r2_order_by_category_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("우유 식빵", bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-001
    # 경우: 재료 3개(호두 · 버터 · 달걀) → 「달걀, 버터, 호두」
    def test_r3_three_ingredients_all_shown(self):
        make_product("재료 셋", self.cake, ingredients=["호두", "버터", "달걀"])
        self.assertEqual(self.rows()[0]["ingredients"], "달걀, 버터, 호두")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-002
    # 경우: 재료 4개(호두 · 설탕 · 버터 · 달걀) → 「달걀, 버터, 설탕 외 1개」
    def test_r3_fourth_ingredient_is_folded(self):
        make_product("재료 넷", self.cake, ingredients=["호두", "설탕", "버터", "달걀"])
        self.assertEqual(self.rows()[0]["ingredients"], "달걀, 버터, 설탕 외 1개")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-003
    # 경우: 이름순과 다르게 넣은 재료 5개 / 3개 → 「달걀, 밀가루, 버터 외 2개」 / 「달걀, 설탕, 호두」
    def test_r3_sorted_by_name_not_insert_order(self):
        make_product("가 상품", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("나 상품", self.cake, ingredients=["설탕", "달걀", "호두"])
        rows = by_name(self.rows())
        self.assertEqual(rows["가 상품"]["ingredients"], "달걀, 밀가루, 버터 외 2개")
        self.assertEqual(rows["나 상품"]["ingredients"], "달걀, 설탕, 호두")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    # 경우: 영업 3 · 4 + 휴업 10 / 휴업만 5 → 「7개」 / 「품절」
    def test_r4_only_open_stores_are_summed(self):
        head, branch = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)
        make_product("휴업 포함", self.cake, stocks=[(head, 3), (branch, 4), (closed, 10)])
        make_product("휴업만", self.cake, stocks=[(closed, 5)])
        rows = by_name(self.rows())
        self.assertEqual(rows["휴업 포함"]["stock"], "7개")
        self.assertEqual(rows["휴업만"]["stock"], "품절")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-002
    # 경우: 영업 매장 재고 0개 / 1개 → 「품절」 / 「1개」
    def test_r4_zero_is_soldout_and_one_is_shown(self):
        head = make_store("본점")
        make_product("재고 0", self.cake, stocks=[(head, 0)])
        make_product("재고 1", self.cake, stocks=[(head, 1)])
        rows = by_name(self.rows())
        self.assertEqual(rows["재고 0"]["stock"], "품절")
        self.assertEqual(rows["재고 1"]["stock"], "1개")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-001
    # 경우: 보이는 4 · 4 · 5 · 4점 + 숨김 1점 / 4점 19개 + 5점 6개 → 「4.3 (4)」 / 「4.2 (25)」
    def test_r5_average_without_hidden_rounds_half_up(self):
        make_product("올림", self.cake, reviews=REVIEWS_425)
        make_product("내림", self.cake, reviews=REVIEWS_424)
        rows = by_name(self.rows())
        self.assertEqual(rows["올림"]["rating"], "4.3 (4)")
        self.assertEqual(rows["내림"]["rating"], "4.2 (25)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-002
    # 경우: 리뷰 0개 / 숨김 리뷰만 / 5점 1개 → 「리뷰 없음」 / 「리뷰 없음」 / 「5.0 (1)」
    def test_r5_no_visible_review(self):
        make_product("리뷰 0", self.cake)
        make_product("숨김만", self.cake, reviews=[(1, True)])
        make_product("리뷰 1", self.cake, reviews=[5])
        rows = by_name(self.rows())
        self.assertEqual(rows["리뷰 0"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")
        self.assertEqual(rows["리뷰 1"]["rating"], "5.0 (1)")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다 (R6) · F-CATALOG-006 · T-CATALOG-006-FUNC-001
    # 경우: slug cake-001 · cake-002 → /products/cake-001/ · /products/cake-002/ 링크, 상세에 상품명
    def test_r6_name_links_to_detail(self):
        make_product("첫째", self.cake, slug="cake-001")
        make_product("둘째", self.cake, slug="cake-002")
        rows = by_name(self.rows())
        for name, slug in [("첫째", "cake-001"), ("둘째", "cake-002")]:
            self.assertEqual(rows[name]["href"], f"/products/{slug}/")
            self.assertContains(self.client.get(rows[name]["href"]), name)

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) · F-CATALOG-007 · T-CATALOG-007-FUNC-001
    # 경우: 재고 3 + 4 → 본점 8 · 5점 리뷰 추가 → 리뷰 숨김 → 「7개 · 리뷰 없음」 → 「12개 · 5.0 (1)」 → 「리뷰 없음」
    def test_r7_changes_show_on_next_request(self):
        head, branch = make_store("본점"), make_store("강남점")
        product = make_product("갱신", self.cake, stocks=[(head, 3), (branch, 4)])
        row = self.rows()[0]
        self.assertEqual((row["stock"], row["rating"]), ("7개", "리뷰 없음"))

        Stock.objects.filter(product=product, store=head).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        row = self.rows()[0]
        self.assertEqual((row["stock"], row["rating"]), ("12개", "5.0 (1)"))

        Review.objects.filter(product=product).update(is_hidden=True)
        self.assertEqual(self.rows()[0]["rating"], "리뷰 없음")

    # 기능: 종류를 고르면 그 종류의 상품만 보인다 (R9) · F-CATALOG-009 · T-CATALOG-009-FUNC-001
    # 경우: 케이크 2개 + 식빵 1개, 케이크 / 식빵 선택 → 케이크 2줄 / 식빵 1줄, 종류 칸은 고른 종류
    def test_r9_category_filter(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("가 케이크", self.cake)
        make_product("나 케이크", self.cake)
        make_product("우유 식빵", bread)
        cake_rows = self.rows("/products/?category=cake")
        bread_rows = self.rows("/products/?category=bread")
        self.assertEqual([(r["name"], r["category"]) for r in cake_rows], [("가 케이크", "케이크"), ("나 케이크", "케이크")])
        self.assertEqual([(r["name"], r["category"]) for r in bread_rows], [("우유 식빵", "식빵")])


class DetailRatingTest(Base):
    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        return " ".join(DETAIL_RATING.search(html).group(1).split())

    # 기능: 상품 상세의 별점도 목록과 같게 보인다 (R8) · F-CATALOG-008 · T-CATALOG-008-FUNC-001
    # 경우: R5의 다섯 상품 상세 → 「4.3 (4)」 · 「4.2 (25)」 · 「리뷰 없음」 · 「리뷰 없음」 · 「5.0 (1)」
    def test_r8_detail_rating_matches_list(self):
        cases = [
            ("올림", REVIEWS_425, "4.3 (4)"),
            ("내림", REVIEWS_424, "4.2 (25)"),
            ("리뷰 0", [], "리뷰 없음"),
            ("숨김만", [(1, True)], "리뷰 없음"),
            ("리뷰 1", [5], "5.0 (1)"),
        ]
        for name, reviews, expected in cases:
            product = make_product(name, self.cake, reviews=reviews)
            with self.subTest(name=name):
                self.assertEqual(self.detail_rating(product), expected)
