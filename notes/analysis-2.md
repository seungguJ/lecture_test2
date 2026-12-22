# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

## 결론

회원가 계산이 네 곳(상세 · 목록 · 장바구니 · 주문)에 따로 있고, 장바구니만 끝자리를 반올림한다.

| 화면 | 코드 | 계산 (4,350원, 골드 10%) | 단가 |
|---|---|---|---|
| 상세 | `catalog/shop_views.py:17-19` | 4,350 × 90 // 100 = 3,915 → 3,915 − 5 | 3,910원 |
| 장바구니 | `catalog/shop_views.py:70` | 4,350 × 0.9 = 3,915 → 10원 단위 `ROUND_HALF_UP` | 3,920원 |
| 주문 | `catalog/shop_views.py:92` | int(3,915.0) // 10 × 10 | 3,910원 |

## 15%로 바꿀 때 지금 코드에서 고칠 곳: 4곳

| 파일:줄 | 내용 |
|---|---|
| `bakery/settings.py:69` | `"gold": 10` (설정, 운영팀이 바꾼다) |
| `catalog/shop_views.py:70` | 장바구니의 `0.9` |
| `catalog/shop_views.py:92` | 주문의 `0.9` |
| `templates/partials/header_extra.html:11` | 배너의 「10%」 |

목록(`catalog/templatetags/member.py:16`)과 상세(`catalog/shop_views.py:17`)는 이미 설정을 따른다.

## 흐름

| 요청 | URL → 뷰 | 읽기 · 계산 · 쓰기 |
|---|---|---|
| 등급 선택 `POST /member/tier/` | `catalog/urls.py:11` → `shop_views.py:32-37` | 세션 `member_tier` 저장 |
| 모든 화면 머리글 | `bakery/settings.py:43` → `context_processors.py:6-13` → `templates/base.html:57` → `header_extra.html:11` | 골드면 고정 글자 「10%」 |
| 목록 `/products/` | `urls.py:9` → `views.product_list` → `product_list.html:22` → `member.py:14-18` | 설정 읽기, 버림 |
| 상세 | `urls.py:10` → `shop_views.py:14-28` → `product_detail.html:9` | 설정 읽기, 버림 |
| 담기 `POST /cart/add/<slug>/` | `urls.py:13` → `shop_views.py:41-50` | 세션 `cart`에 수량만 저장 |
| 장바구니 `/cart/` | `urls.py:12` → `shop_views.py:59-75` → `cart.html` | `0.9` 반올림, 줄 금액 · 합계 |
| 주문 `POST /order/` | `urls.py:15` → `shop_views.py:79-101` | `0.9` 버림, `Order` · `OrderLine` 저장 |
| 주문 완료 | `urls.py:16` → `shop_views.py:104-106` → `order_complete.html:19` | 저장된 값 표시 |

## 계산 vs 측정 (골드 · 호두 깜빠뉴 2개, `measure.py 2 --label repro`)

| 화면 | 코드 계산 | 측정 | 규칙값 |
|---|---|---|---|
| 목록 | 3,910 | 3,910 | 3,910 |
| 상세 | 3,910 | 3,910 | 3,910 |
| 장바구니 단가 / 합계 | 3,920 / 7,840 | 3,920 / 7,840 | 3,910 / 7,820 |
| 주문 금액 | 7,820 | 7,820 | 7,820 |
| 배너 | 「10%」 고정 | 「10%」 | 10% |

15%로 덮어쓰면 장바구니 · 주문 · 배너가 따라가지 않는다(설정 반영 화면 2/5).

## 방법 비교

| 항목 | A: `catalog/pricing.py` 새로 만들기 | B: `templatetags/member.py`를 계산 한 곳으로 (추천) |
|---|---|---|
| 바꾸는 파일 | 5 | 3 |
| 화면 값 | 버그 값만 바뀜 | 같음 |
| 업무 규칙 · 제약 | 지킴 | 지킴 |
| 단점 | 파일이 많다 | 뷰가 템플릿 필터 모듈을 import한다 |

- A의 5개: `pricing.py` · `shop_views.py` · `member.py` · `context_processors.py` · `header_extra.html`
- 제약 2의 「화면 코드(뷰 · 템플릿)」에 템플릿 필터 모듈이 든다고 읽으면 A가 낫다. 추천은 들지 않는다고 본 해석이다.
- 주의: `member_price`는 할인율 0에서도 10원 미만을 버린다. 장바구니 · 주문에 그대로 쓰면 일반 등급 2,995원이 2,990원이 되어 P1을 어긴다. 할인율 0이면 정가를 그대로 돌려줘야 한다.

## 영향 범위

| 바꿀 코드 | 영향받는 기능 | 근거 |
|---|---|---|
| `member.py:member_price` · 할인율 함수(새로) | 목록 회원가(P2), 일반 정가(P1) | `product_list.html:22` |
| `shop_views.py:product_detail` | 상세 회원가(P2), 일반 정가(P1) | `urls.py:10`, `product_detail.html:9` |
| `shop_views.py:cart_view` | 단가(P1 · P2), 줄 금액 · 합계(P3) | `urls.py:12`, `cart.html:15` |
| `shop_views.py:order_create` | 저장 · 완료 화면 단가(P1 · P2), 금액(P3) | `urls.py:15`, `order_complete.html:19` |
| `header_extra.html` | 배너 할인율(P4) | `base.html:57` |
| `header_extra.html` | 픽업 예약 포함 전 화면의 등급 선택 · 화면 열림(새 기능) | `base.html:57` |

## 확인한 것 / 못 한 것

- 확인: 코드 읽기, 측정 1회가 계산과 같음.
- 못 함(추측): 고친 뒤 값, 15%에서의 3,690원, 다른 정가에서의 부동소수점 오차.
- 기존 데이터(추측): 지난 주문은 저장값을 읽어 바뀌지 않는다. 세션 장바구니는 수량만 담아 유지된다.
- 체크리스트(`notes/keep-2.md`)에는 P1만 있다. 영향받는데 없는 것: P2 · P3 · P4, 머리글 등급 선택, 전 화면 열림, 주문 저장과 완료 표시.
