# 기능 매핑표

기능 ID ↔ 코드 ↔ 테스트를 잇는 표다. 만들고 고치는 기준은 `CLAUDE.md` 「이름 규칙」의 「기능 · 테스트 ID」이고, `catalog/tests/ids.py`가 테스트 주석과 어긋나는지 검사한다.

「테스트(ID → 이름)」 칸의 한 항목은 `테스트 ID → 함수 이름 (경우 → 정답)`이다. 항목이 여럿이면 `<br>`로 나눈다. 괄호 안은 그 테스트의 「경우」 줄과 글자가 같다. 테스트를 만들기 전에는 비워 둔다.

## 문제 1 — 상품 목록

| 기능 ID | 기능 | 번호 | ★ | 화면 | 코드 | 테스트(ID → 이름) |
|---|---|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | R1 | ★ | 목록 | `catalog/views.py:product_list` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products (판매 중 5개 + 판매 중지 1개 → 목록 · 케이크 선택 모두 5줄, 판매 중지 상품 없음) |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | R2 | ★ | 목록 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_order_by_category_then_name (식빵 「우유 식빵」, 케이크 「호두 롤」 · 「녹차 롤」 순으로 등록 → 녹차 롤, 호두 롤, 우유 식빵) |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | R3 | ★ | 목록 | `catalog/models.py:Product.ingredient_names` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_all_shown (재료 3개(호두 · 버터 · 달걀) → 「달걀, 버터, 호두」)<br>T-CATALOG-003-FUNC-002 → test_r3_fourth_ingredient_is_folded (재료 4개(호두 · 설탕 · 버터 · 달걀) → 「달걀, 버터, 설탕 외 1개」)<br>T-CATALOG-003-FUNC-003 → test_r3_sorted_by_name_not_insert_order (이름순과 다르게 넣은 재료 5개 / 3개 → 「달걀, 밀가루, 버터 외 2개」 / 「달걀, 설탕, 호두」) |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | R4 | ★ | 목록 | `catalog/models.py:Product.stock_total` | T-CATALOG-004-FUNC-001 → test_r4_only_open_stores_are_summed (영업 3 · 4 + 휴업 10 / 휴업만 5 → 「7개」 / 「품절」)<br>T-CATALOG-004-FUNC-002 → test_r4_zero_is_soldout_and_one_is_shown (영업 매장 재고 0개 / 1개 → 「품절」 / 「1개」) |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | R5 | ★ | 목록 | `catalog/models.py:Product.rating_summary` | T-CATALOG-005-FUNC-001 → test_r5_average_without_hidden_rounds_half_up (보이는 4 · 4 · 5 · 4점 + 숨김 1점 / 4점 19개 + 5점 6개 → 「4.3 (4)」 / 「4.2 (25)」)<br>T-CATALOG-005-FUNC-002 → test_r5_no_visible_review (리뷰 0개 / 숨김 리뷰만 / 5점 1개 → 「리뷰 없음」 / 「리뷰 없음」 / 「5.0 (1)」) |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | R6 | ★ | 목록 → 상세 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail (slug cake-001 · cake-002 → /products/cake-001/ · /products/cake-002/ 링크, 상세에 상품명) |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | R7 | ★ | 목록 | `catalog/views.py:product_list` | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request (재고 3 + 4 → 본점 8 · 5점 리뷰 추가 → 리뷰 숨김 → 「7개 · 리뷰 없음」 → 「12개 · 5.0 (1)」 → 「리뷰 없음」) |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | R8 | ★ | 상세 | `catalog/models.py:Product.rating_summary` · `templates/catalog/product_detail.html` | T-CATALOG-008-FUNC-001 → test_r8_detail_rating_matches_list (R5의 다섯 상품 상세 → 「4.3 (4)」 · 「4.2 (25)」 · 「리뷰 없음」 · 「리뷰 없음」 · 「5.0 (1)」) |
| F-CATALOG-009 | 종류를 고르면 그 종류의 상품만 보인다 | R9 | ★ | 목록 | `catalog/views.py:product_list` | T-CATALOG-009-FUNC-001 → test_r9_category_filter (케이크 2개 + 식빵 1개, 케이크 / 식빵 선택 → 케이크 2줄 / 식빵 1줄, 종류 칸은 고른 종류) |
| F-CATALOG-010 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | G1 | ★ | 목록 | `catalog/views.py:product_list` | T-CATALOG-010-REG-001 → test_g1_query_count_does_not_grow (상품 5개 → 25개로 늘림 → 쿼리 수가 같고(증가 0) 8개 이하) |

## 문제 2 — 골드 회원 금액

| 기능 ID | 기능 | 번호 | ★ | 화면 | 코드 | 테스트(ID → 이름) |
|---|---|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | P1 | ★ | 목록 · 상세 · 장바구니 · 주문 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `cart_view` · `order_create` | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price_on_every_screen (정가 4,350원 2개, 일반 → 단가 4,350원 · 금액 8,700원 · 배너 없음 / 같은 상품, 골드 → 목록 · 상세 · 주문 단가 3,910원)<br>T-PRICING-001-FUNC-002 → test_p1_basic_keeps_last_digits (정가 2,995원 2개, 일반 → 끝자리를 버리지 않고 단가 2,995원 · 금액 5,990원) |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | P2 | ★ | 목록 · 상세 · 장바구니 · 주문 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `cart_view` · `order_create` | T-PRICING-002-FUNC-001 → test_p2_gold_price_on_list_and_detail (골드, 정가 4,350원의 목록 · 상세 → 3,910원 / 골드, 정가 5,000원 → 4,500원 / 골드, 정가 2,990원 → 2,690원)<br>T-PRICING-002-FUNC-002 → test_p2_gold_price_on_cart_and_order (골드, 정가 5,000원의 장바구니 · 주문 단가 → 4,500원 / 골드, 정가 2,990원의 장바구니 · 주문 단가 → 2,690원)<br>T-PRICING-002-FUNC-003 → test_p2_gold_order_drops_last_digits (골드, 정가 4,350원 1개 주문 → 주문 단가 3,910원) |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | P3 | ★ | 장바구니 · 주문 | `catalog/shop_views.py:cart_view` · `order_create` | T-PRICING-003-FUNC-001 → test_p3_line_amounts_and_total (골드, 5,000원 1개 → 줄 금액 4,500원 / 2,990원 3개 → 줄 금액 8,070원 / 두 줄을 함께 담음 → 합계 · 주문 금액 12,570원) |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | P4 | ★ | 머리글 | `templates/partials/header_extra.html` | T-PRICING-004-FUNC-001 → test_p4_banner_matches_applied_rate (골드, 정가 5,000원 → 상세 4,500원, 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약 · 예약 완료 배너 「골드 회원 10% 할인」)<br>T-PRICING-004-FUNC-002 → test_p4_no_banner_for_basic (일반 등급의 홈 · 목록 · 상세 · 장바구니 → 배너 없음) |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | C1 | ★ | 장바구니 | `catalog/shop_views.py:cart_view` | T-PRICING-005-REG-001 → test_c1_cart_price_matches_detail (골드, 4,350원 2개 → 장바구니 단가 = 상세 회원가 3,910원, 장바구니 합계 = 주문 금액 7,820원) |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | G1 | ★ | 목록 · 상세 · 장바구니 · 주문 · 머리글 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:cart_view` · `order_create` · `templates/partials/header_extra.html` | T-PRICING-006-REG-001 → test_g1_all_screens_follow_setting (할인율 15%로 덮어씀, 골드 4,350원 2개 → 목록 · 상세 · 장바구니 · 주문 3,690원, 배너 「골드 회원 15% 할인」(5/5)) |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | G2 | ★ | 코드 | `catalog/templatetags/member.py` · `catalog/shop_views.py` · `templates/partials/header_extra.html` | T-PRICING-007-REG-001 → test_g2_setting_read_once_without_literals (앱 코드의 .py · .html 검사 → 설정 참조 1곳, 하드코딩 0곳) |
| F-PRICING-009 | 주문하면 그때의 단가와 금액이 저장되고 장바구니가 비며, 주문 완료 화면은 저장된 값을 보인다 | P6 | ★ | 주문 · 주문 완료 | `catalog/shop_views.py:order_create` · `order_complete` | T-PRICING-009-FUNC-001 → test_p6_order_is_saved_and_cart_emptied (골드, 4,350원 2개 주문 → 주문 1건(골드, 7,820원) · 줄 1건(3,910원 × 2) 저장, 장바구니 0개)<br>T-PRICING-009-FUNC-002 → test_p6_complete_page_shows_saved_values (골드 4,350원 2개 주문 뒤 정가를 6,000원으로, 등급을 일반으로 바꿈 → 완료 화면은 3,910원 · 7,820원 그대로)<br>T-PRICING-009-FUNC-003 → test_p6_empty_cart_makes_no_order (빈 장바구니로 주문 → 저장된 주문 0건) |

## 문제 3 — 픽업 예약

| 기능 ID | 기능 | 번호 | ★ | 화면 | 코드 | 테스트(ID → 이름) |
|---|---|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | OK | ★ | 픽업 예약 | `reservations/views.py:reservation_new` | T-PICKUP-001-FUNC-001 → test_ok_saves_one_reservation_and_one_notification (12-02(수) 11:00 2개 / 이어서 11개 → 예약 완료, 예약 · 알림 1건 / 「한 번에 1~10개까지 예약할 수 있습니다.」, 1건 그대로) |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | RP2 | ★ | 픽업 예약 | `reservations/views.py:reservation_new` | T-PICKUP-002-FUNC-001 → test_rp2_last_pickup_is_30_minutes_before_close (19:30 / 19:31 → 예약 완료 / 「픽업 시각은 08:00~19:30 사이여야 합니다.」)<br>T-PICKUP-002-FUNC-002 → test_rp2_opening_time_is_included (08:00 / 07:59 → 예약 완료 / 「픽업 시각은 08:00~19:30 사이여야 합니다.」) |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | RP3 | ★ | 픽업 예약 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → test_rp3_two_hours_from_now (12-01 16:00 / 15:59 → 예약 완료 / 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」) |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | RP4 |  | 픽업 예약 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → test_rp4_seventh_day_is_the_last (12-08(화) 11:00 / 12-09(수) 11:00 → 예약 완료 / 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」)<br>T-PICKUP-004-FUNC-002 → test_rp4_past_date_is_rejected (12-01(화) 16:00 / 11-30(월) 16:00 → 예약 완료 / 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」) |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | RP5 |  | 픽업 예약 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → test_rp5_one_to_ten (1개 / 10개 / 0개 / 11개 → 예약 완료 / 예약 완료 / 「한 번에 1~10개까지 예약할 수 있습니다.」 / 같은 안내) |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | RP6 | ★ | 픽업 예약 | `reservations/views.py:reservation_new` | T-PICKUP-006-FUNC-001 → test_rp6_limit_at_same_time (11:00에 10개 뒤 3개 / 이어서 2개 / 이어서 1개 → 남은 수량 2개로 거절 / 예약 완료(합계 12) / 남은 수량 0개로 거절)<br>T-PICKUP-006-FUNC-002 → test_rp6_other_store_product_day_not_counted (다른 매장 · 다른 상품(12-02 11:00) · 다른 날(12-03 11:00)에 10개씩 있을 때 본점 호두 깜빠뉴 12-02 11:00 10개 → 예약 완료)<br>T-PICKUP-006-FUNC-003 → test_rp6_default_limit_is_twenty (한도를 정하지 않은 상품(기본 20개), 11:00에 10개 뒤 10개 / 이어서 1개 → 예약 완료 / 남은 수량 0개로 거절) |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | PRIO | ★ | 픽업 예약 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_first_broken_rule_only (12-09 11:00 11개 / 12-09 07:00 1개 / 12-01 07:00 1개 / 12-01 15:00 1개 → 수량 안내 / 날짜 안내 / 영업시간 안내 / 2시간 안내 하나만) |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | C1 | ★ | 픽업 예약 | `reservations/views.py:reservation_new` | T-PICKUP-008-REG-001 → test_c1_monday_rejected_sunday_accepted (본점(월요일 휴무) 12-07(월) 11:00 2개 / 12-06(일) 11:00 2개 → 「선택한 날(월요일)은 본점 휴무일입니다.」 · 저장 0건 / 예약 완료)<br>T-PICKUP-008-REG-002 → test_c1_follows_each_store_setting (수원점(수요일 휴무) 12-02(수) 11:00 / 12-02(수) 07:00 / 12-03(목) 11:00 → 수원점 수요일 휴무 안내 / 같은 안내 / 예약 완료) |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | C2 | ★ | 픽업 예약 | `reservations/views.py:reservation_new` | T-PICKUP-009-REG-001 → test_c2_sums_other_times_of_the_day (12-02 11:00에 10개가 있을 때 12:00에 3개 / 12:00에 2개 → 「남은 수량 2개」 안내로 거절 / 예약 완료)<br>T-PICKUP-009-REG-002 → test_c2_counts_later_times_and_uses_seoul_date (12-02 19:00에 10개가 있을 때 같은 날 08:00에 3개 → 「남은 수량 2개」 안내로 거절) |
| F-PICKUP-010 | 예약 현황 표는 예약 수량을 픽업 날짜 · 매장 · 상품별로 더해 보여 준다 | ST1 | ★ | 픽업 예약 | `reservations/status.py:daily_status` | T-PICKUP-010-FUNC-001 → test_st1_sums_by_date_store_product (12-02 08:00 5개 + 12:00 7개 / 거절된 예약 11개 → 12-02(수) 본점 호두 깜빠뉴 합계 12개 · 한도 12개 · 정상 한 줄 / 합계 그대로)<br>T-PICKUP-010-FUNC-002 → test_st1_marks_over_limit (저장된 합계 12-02에 13개 / 12-03에 12개 (한도 12) → 「한도 초과」 / 「정상」) |

## 공통

| 기능 ID | 기능 | 번호 | ★ | 화면 | 코드 | 테스트(ID → 이름) |
|---|---|---|---|---|---|---|
| F-COMMON-001 | 화면이 열린다 | 번호 없음 |  | 홈 · 목록 · 상세 | `catalog/views.py:home` · `product_list` · `catalog/shop_views.py:product_detail` | T-COMMON-001-FUNC-001 → test_pages_open (케이크 상품 1개, 홈 · 목록 · 케이크 선택 · 상세 → 모두 200) |
| F-COMMON-002 | 모든 화면 머리글에서 회원 등급을 고를 수 있고, 고른 등급이 유지된 채 화면이 열린다 | P5 | ★ | 머리글(전 화면) | `templates/partials/header_extra.html` · `catalog/shop_views.py:set_tier` | T-COMMON-002-FUNC-001 → test_p5_tier_select_on_every_screen (골드 선택 → 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약 · 예약 완료가 열리고 골드가 선택됨 / 다시 일반 선택 → 일반이 선택됨) |
