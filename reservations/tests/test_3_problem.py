"""문제 3 픽업 예약 재현 테스트: 고치기 전에는 실패하고 고친 뒤 통과해야 한다. 지금 시각은 2026-12-01(화) 14:00으로 고정한다."""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
WALNUT = "walnut-campagne"
DONE = "예약 완료"  # 화면 글자에서 「: 확인 번호 …」 앞부분
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class Base(TestCase):
    def setUp(self):
        clock = frozen_now(NOW)
        clock.__enter__()
        self.addCleanup(clock.__exit__, None, None, None)
        self.walnut = make_product("호두 깜빠뉴", make_category("식빵", "bread"), slug=WALNUT)
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)


class ClosedWeekdayTest(Base):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    # 경우: 본점(월요일 휴무) 12-07(월) 11:00 2개 / 12-06(일) 11:00 2개 → 「선택한 날(월요일)은 본점 휴무일입니다.」 · 저장 0건 / 예약 완료
    def test_c1_monday_rejected_sunday_accepted(self):
        for date, expected, saved in [  # Given
            ("2026-12-07", "선택한 날(월요일)은 본점 휴무일입니다.", 0),
            ("2026-12-06", DONE, 1),
        ]:
            with self.subTest(date=date):
                result = reserve(self.client, self.store, WALNUT, 2, date, "11:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-002
    # 경우: 수원점(수요일 휴무) 12-02(수) 11:00 / 12-02(수) 07:00 / 12-03(목) 11:00 → 수원점 수요일 휴무 안내 / 같은 안내 / 예약 완료
    def test_c1_follows_each_store_setting(self):
        suwon = make_pickup_store("수원점", opens=8, closes=20, closed_weekday=2)  # Given
        closed = "선택한 날(수요일)은 수원점 휴무일입니다."
        for date, time, expected, saved in [
            ("2026-12-02", "11:00", closed, 0),
            ("2026-12-02", "07:00", closed, 0),
            ("2026-12-03", "11:00", DONE, 1),
        ]:
            with self.subTest(date=date, time=time):
                result = reserve(self.client, suwon, WALNUT, 2, date, time)  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})


class DailyLimitTest(Base):
    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    # 경우: 12-02 11:00에 10개가 있을 때 12:00에 3개 / 12:00에 2개 → 「남은 수량 2개」 안내로 거절 / 예약 완료
    def test_c2_sums_other_times_of_the_day(self):
        reserve(self.client, self.store, WALNUT, 10, "2026-12-02", "11:00")  # Given: 한도 12에 10개
        for quantity, expected, saved in [(3, MSG_OVER, 1), (2, DONE, 2)]:
            with self.subTest(quantity=quantity):
                result = reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", "12:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-002
    # 경우: 12-02 19:00에 10개가 있을 때 같은 날 08:00에 3개 → 「남은 수량 2개」 안내로 거절
    def test_c2_counts_later_times_and_uses_seoul_date(self):
        reserve(self.client, self.store, WALNUT, 10, "2026-12-02", "19:00")  # Given: 한도 12에 10개
        for quantity, expected, saved in [(3, MSG_OVER, 1)]:
            with self.subTest(quantity=quantity):
                result = reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", "08:00")  # When
                self.assertEqual(result["message"].split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})
