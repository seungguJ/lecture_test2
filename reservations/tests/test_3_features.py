"""문제 3 픽업 예약 회귀 테스트: 고치기 전후 모두 통과해야 한다(harness/CONTRACT-3.md 「지킬 기능」).

픽업 날짜는 화~토요일로 잡는다(월 · 일요일은 재현 테스트가 맡는다). 지금 시각은 2026-12-01(화) 14:00으로 고정한다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pages import read_rows
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
WALNUT = "walnut-campagne"
DONE = "예약 완료"  # 화면 글자에서 「: 확인 번호 …」 앞부분
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."
MSG_OVER_0 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 0개)."


class Base(TestCase):
    def setUp(self):
        clock = frozen_now(NOW)
        clock.__enter__()
        self.addCleanup(clock.__exit__, None, None, None)
        self.bread = make_category("식빵", "bread")
        self.walnut = make_product("호두 깜빠뉴", self.bread, slug=WALNUT)
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)


class AcceptTest(Base):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    # 경우: 12-02(수) 11:00 2개 / 이어서 11개 → 예약 완료, 예약 · 알림 1건 / 「한 번에 1~10개까지 예약할 수 있습니다.」, 1건 그대로
    def test_ok_saves_one_reservation_and_one_notification(self):
        for quantity, expected, saved in [(2, DONE, 1), (11, MSG_QUANTITY, 1)]:  # Given
            with self.subTest(quantity=quantity):
                result = reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", "11:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})


class RuleTest(Base):
    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    # 경우: 19:30 / 19:31 → 예약 완료 / 「픽업 시각은 08:00~19:30 사이여야 합니다.」
    def test_rp2_last_pickup_is_30_minutes_before_close(self):
        for time, expected, saved in [("19:30", DONE, 1), ("19:31", MSG_HOURS, 1)]:  # Given
            with self.subTest(time=time):
                result = reserve(self.client, self.store, WALNUT, 1, "2026-12-02", time)  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-002
    # 경우: 08:00 / 07:59 → 예약 완료 / 「픽업 시각은 08:00~19:30 사이여야 합니다.」
    def test_rp2_opening_time_is_included(self):
        for time, expected, saved in [("08:00", DONE, 1), ("07:59", MSG_HOURS, 1)]:  # Given
            with self.subTest(time=time):
                result = reserve(self.client, self.store, WALNUT, 1, "2026-12-02", time)  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    # 경우: 12-01 16:00 / 15:59 → 예약 완료 / 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」
    def test_rp3_two_hours_from_now(self):
        for time, expected, saved in [("16:00", DONE, 1), ("15:59", MSG_LEAD, 1)]:  # Given
            with self.subTest(time=time):
                result = reserve(self.client, self.store, WALNUT, 1, "2026-12-01", time)  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    # 경우: 12-08(화) 11:00 / 12-09(수) 11:00 → 예약 완료 / 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」
    def test_rp4_seventh_day_is_the_last(self):
        for date, expected, saved in [("2026-12-08", DONE, 1), ("2026-12-09", MSG_DAYS, 1)]:  # Given
            with self.subTest(date=date):
                result = reserve(self.client, self.store, WALNUT, 1, date, "11:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-002
    # 경우: 12-01(화) 16:00 / 11-30(월) 16:00 → 예약 완료 / 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」
    def test_rp4_past_date_is_rejected(self):
        # Given: 지난 날짜(월요일)는 날짜 범위(RP4)가 휴무(RP1)보다 먼저라 휴무 판단에 닿지 않는다
        for date, expected, saved in [("2026-12-01", DONE, 1), ("2026-11-30", MSG_DAYS, 1)]:
            with self.subTest(date=date):
                result = reserve(self.client, self.store, WALNUT, 1, date, "16:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    # 경우: 1개 / 10개 / 0개 / 11개 → 예약 완료 / 예약 완료 / 「한 번에 1~10개까지 예약할 수 있습니다.」 / 같은 안내
    def test_rp5_one_to_ten(self):
        for quantity, date, expected, saved in [  # Given
            (1, "2026-12-02", DONE, 1),
            (10, "2026-12-03", DONE, 2),
            (0, "2026-12-04", MSG_QUANTITY, 2),
            (11, "2026-12-04", MSG_QUANTITY, 2),
        ]:
            with self.subTest(quantity=quantity):
                result = reserve(self.client, self.store, WALNUT, quantity, date, "11:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})


class CapacityTest(Base):
    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    # 경우: 11:00에 10개 뒤 3개 / 이어서 2개 / 이어서 1개 → 남은 수량 2개로 거절 / 예약 완료(합계 12) / 남은 수량 0개로 거절
    def test_rp6_limit_at_same_time(self):
        reserve(self.client, self.store, WALNUT, 10, "2026-12-02", "11:00")  # Given: 한도 12에 10개
        for quantity, expected, saved in [(3, MSG_OVER_2, 1), (2, DONE, 2), (1, MSG_OVER_0, 2)]:
            with self.subTest(quantity=quantity):
                result = reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", "11:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-002
    # 경우: 다른 매장 · 다른 상품(12-02 11:00) · 다른 날(12-03 11:00)에 10개씩 있을 때 본점 호두 깜빠뉴 12-02 11:00 10개 → 예약 완료
    def test_rp6_other_store_product_day_not_counted(self):
        other_store = make_pickup_store("수원점", closed_weekday=0)  # Given
        make_product("우유 식빵", self.bread, slug="milk-bread")
        reserve(self.client, other_store, WALNUT, 10, "2026-12-02", "11:00")
        reserve(self.client, self.store, "milk-bread", 10, "2026-12-02", "11:00")
        reserve(self.client, self.store, WALNUT, 10, "2026-12-03", "11:00")
        for quantity, expected, saved in [(10, DONE, 4)]:
            with self.subTest(quantity=quantity):
                result = reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", "11:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-003
    # 경우: 한도를 정하지 않은 상품(기본 20개), 11:00에 10개 뒤 10개 / 이어서 1개 → 예약 완료 / 남은 수량 0개로 거절
    def test_rp6_default_limit_is_twenty(self):
        make_product("우유 식빵", self.bread, slug="milk-bread")  # Given
        reserve(self.client, self.store, "milk-bread", 10, "2026-12-02", "11:00")
        for quantity, expected, saved in [(10, DONE, 2), (1, MSG_OVER_0, 2)]:
            with self.subTest(quantity=quantity):
                result = reserve(self.client, self.store, "milk-bread", quantity, "2026-12-02", "11:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})


class PriorityTest(Base):
    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    # 경우: 12-09 11:00 11개 / 12-09 07:00 1개 / 12-01 07:00 1개 / 12-01 15:00 1개 → 수량 안내 / 날짜 안내 / 영업시간 안내 / 2시간 안내 하나만
    def test_prio_first_broken_rule_only(self):
        # Given: 12-01 15:00에 12개(한도)가 저장돼 있다. 지금 14:00에는 화면으로 넣을 수 없어 저장 데이터로 둔다
        Reservation.objects.create(store=self.store, product=self.walnut, quantity=12,
                                   pickup_at=at("2026-12-01 15:00"), created_at=at(NOW))
        for date, time, quantity, expected in [
            ("2026-12-09", "11:00", 11, MSG_QUANTITY),
            ("2026-12-09", "07:00", 1, MSG_DAYS),
            ("2026-12-01", "07:00", 1, MSG_HOURS),
            ("2026-12-01", "15:00", 1, MSG_LEAD),
        ]:
            with self.subTest(date=date, time=time, quantity=quantity):
                result = reserve(self.client, self.store, WALNUT, quantity, date, time)  # When
                self.assertEqual(result["message"], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 0})


class StatusTableTest(Base):
    # 기능: 예약 현황 표는 예약 수량을 픽업 날짜 · 매장 · 상품별로 더해 보여 준다 (ST1) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    # 경우: 12-02 08:00 5개 + 12:00 7개 / 거절된 예약 11개 → 12-02(수) 본점 호두 깜빠뉴 합계 12개 · 한도 12개 · 정상 한 줄 / 합계 그대로
    def test_st1_sums_by_date_store_product(self):
        for orders in [[(5, "08:00"), (7, "12:00")], [(11, "12:00")]]:  # Given
            with self.subTest(orders=orders):
                for quantity, time in orders:
                    reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", time)  # When
                html = self.client.get("/reservations/new/").content.decode("utf-8")
                rows = [row for row in read_rows(html.replace("<tr>", "<tr data-product=''>")) if "date" in row]
                self.assertEqual(  # Then
                    [(r["date"], r["store"].split(" (")[0], r["product"], r["total"], r["limit"], r["state"]) for r in rows],
                    [("12-02(수)", "본점", "호두 깜빠뉴", "12개", "12개", "정상")])

    # 기능: 예약 현황 표는 예약 수량을 픽업 날짜 · 매장 · 상품별로 더해 보여 준다 (ST1) · F-PICKUP-010 · T-PICKUP-010-FUNC-002
    # 경우: 저장된 합계 12-02에 13개 / 12-03에 12개 (한도 12) → 「한도 초과」 / 「정상」
    def test_st1_marks_over_limit(self):
        for pickup, quantity, label, state in [  # Given
            ("2026-12-02 11:00", 13, "12-02(수)", "한도 초과"),
            ("2026-12-03 11:00", 12, "12-03(목)", "정상"),
        ]:
            with self.subTest(quantity=quantity):
                Reservation.objects.create(store=self.store, product=self.walnut, quantity=quantity,
                                           pickup_at=at(pickup), created_at=at(NOW))
                html = self.client.get("/reservations/new/").content.decode("utf-8")  # When
                rows = read_rows(html.replace("<tr>", "<tr data-product=''>"))
                row = next(r for r in rows if r.get("date") == label)
                self.assertEqual((row["total"], row["state"]), (f"{quantity}개", state))  # Then
