# 문제 1 상품 목록 — 원인 분석 (코드는 고치지 않았다)

결론: 목록 표가 상품 한 줄마다 DB를 5번 다시 읽는다(N+1). 쿼리 수 = 상품 수 × 5 + 2(종류 필터가 있으면 3). 추천은 뷰에서 미리 읽어 오고(`prefetch_related` · `select_related`), 모델 속성이 그 값을 쓰게 하는 방법이다(파일 2개).

## 1. 왜 느린가 — 요청 주소에서 코드를 따라간 순서

```
/products/ → catalog/urls.py:9 → catalog.views.product_list (views.py:27)
          → templates/catalog/product_list.html (표 반복 17~31줄)
          → catalog/models.py Product 속성 3개 (51~72줄)
```

| 단계 | 코드 | 쿼리 |
|---|---|---|
| 뷰 | `views.py:29` `Product.objects.filter(is_active=True).order_by(...)` — `select_related` · `prefetch_related` 없음. 템플릿 `products\|length`(5줄)에서 한 번에 읽는다 | 1 |
| 뷰 | `views.py:37` `category_nav()` — 종류별 판매 중 상품 수를 한 번에 센다 | 1 |
| 뷰 | `views.py:33` 종류를 골랐을 때만 `get_object_or_404(Category)` | (+1) |
| 표 한 줄 | `product_list.html:20` `product.category.name` — 종류를 상품마다 따로 읽는다 | 1 |
| 표 한 줄 | `:23` `product.ingredient_names` → `models.py:54` `self.ingredients.order_by("name")` | 1 |
| 표 한 줄 | `:24` `product.stock_total` → `models.py:62` `self.stocks.filter(store__is_open=True).aggregate(...)` | 1 |
| 표 한 줄 | `:27` `product.rating_summary`를 **두 번** 부른다(`muted` 클래스 판단 + 글자 출력). → `models.py:68` `self.reviews.filter(...).aggregate(...)`가 두 번 | 2 |

- 상품 1개당 1 + 1 + 1 + 2 = **5개**. 고정은 상품 목록 1 + 종류 필터 1 = **2개**(종류를 고르면 +1).
- `order_by` · `filter` · `aggregate`는 새 쿼리를 만들기 때문에, `prefetch_related`를 써도 지금 속성 코드는 미리 읽은 값을 쓰지 못한다. 그래서 뷰만 고쳐서는 안 되고 모델 속성도 바꿔야 한다.
- 세션은 `signed_cookies`(`bakery/settings.py:31`)라 세션 쿼리가 없다. 회원 등급 context processor(`context_processors.py`)도 쿼리가 없다.

### 읽은 대로 계산한 쿼리 수 vs 잰 숫자 (`harness/results/1/measure-repro.json`)

| 화면 | 상품 수 | 계산 | 계산값 | 잰 값 |
|---|---|---|---|---|
| 케이크 | 20 | 20×5 + 2 + 1(종류 조회) | 103 | 103 ✔ |
| 식빵·하드빵 | 120 | 120×5 + 2 + 1 | 603 | 603 ✔ |
| 전체 | 600 | 600×5 + 2 | 3,002 | 3,002 ✔ |

세 값이 모두 맞는다. 쿼리 수가 상품 수에 비례하므로 시간도 상품 수에 비례해 늘어난다(47.6ms → 292.8ms → 1,447.6ms).

## 2. 어떻게 고칠 것인가 — 두 방법 비교

| | 방법 A: 뷰에서 DB로 미리 계산(annotate) | 방법 B: 뷰에서 미리 읽기(prefetch) + 모델 속성이 그 값을 사용 (추천) |
|---|---|---|
| 내용 | `annotate`로 재고 합·별점 합·리뷰 수를 상품 쿼리에 붙이고 템플릿이 그 값을 쓴다. 재료는 어차피 prefetch가 필요하다 | `select_related("category")` + `prefetch_related("ingredients", "stocks__store", "reviews")`. 속성은 `.all()`로 받아 파이썬에서 거르고 센다 |
| 바꾸는 파일 | `views.py` · `models.py`(재료 속성) · `templates/catalog/product_list.html` = 3개 | `views.py` · `models.py` = **2개** |
| 쿼리 수 | 고정(약 4~5개) | 고정(전체 6개, 종류 선택 시 7개) |
| 화면 값 | R5 반올림(4.25 → 4.3, `ROUND_HALF_UP`)과 R3 「외 N개」 서식을 뷰나 템플릿에 한 번 더 써야 해서, 규칙이 두 곳에 흩어진다 | R3 · R4 · R5 계산이 `models.py` 속성 한 곳에 그대로 남는다 |
| 템플릿 | 값 이름이 바뀌어 고쳐야 한다 | 그대로(`rating_summary`를 두 번 불러도 이제 쿼리가 아니다) |
| 단점 | 상세 화면 `rating_summary`와 목록의 계산이 이중이 된다 | 리뷰 전체를 메모리로 읽는다(상품 600개의 리뷰 행 수만큼). 숨김 리뷰도 읽어 와서 파이썬에서 거른다 |

**추천: 방법 B.** 파일이 2개로 적고, 규칙 계산이 한 곳에 남아 화면 값이 그대로다. 제약도 지킨다: 페이지를 나누지 않고(제약 1), 결과를 저장해 두지 않는다 — 요청마다 새로 읽으므로 R7도 유지된다(제약 2).

방법 B에서 지킬 점(수정 단계에서 확인):
- 휴업 매장 재고는 파이썬에서 `store.is_open`으로 걸러야 한다(R4). `stocks__store`를 같이 미리 읽어야 매장마다 쿼리가 생기지 않는다.
- 재료는 `.all()`이 정렬을 보장하지 않으므로 속성 안에서 이름순으로 직접 정렬한다(R3). 이름순 정렬은 SQLite 이진 비교와 파이썬 문자열 비교가 같은 순서다 — 추측이므로 한글 재료로 테스트에서 확인한다.
- 숨김 리뷰(`is_hidden=True`)는 평균과 리뷰 수에서 뺀다(R5). 반올림은 지금처럼 `ROUND_HALF_UP`.
- 상세 화면은 미리 읽지 않으므로 속성은 미리 읽은 값이 없어도 같은 값을 내야 한다.

## 3. 영향 범위

| 바꿀 코드 | 함께 영향받는 화면 · 기능 | 근거 |
|---|---|---|
| `catalog/views.py:product_list` | 상품 목록 전체 · 종류별 목록의 모든 칸 | `urls.py:9` |
| `catalog/models.py:Product.ingredient_names` | 상품 목록의 주요 재료(R3) | `product_list.html:23` (다른 사용처 없음 — 전체 검색) |
| `catalog/models.py:Product.stock_total` | 상품 목록의 재고(R4) | `product_list.html:24` (다른 사용처 없음) |
| `catalog/models.py:Product.rating_summary` | 상품 목록의 별점(R5) **과 상품 상세의 리뷰 제목 옆 별점** | `product_list.html:27` · `product_detail.html:21` |

- 상품 상세는 `shop_views.py:product_detail`이 `Product`를 따로 읽고(`get_object_or_404`) 재료 · 재고 · 리뷰 목록도 따로 쿼리로 만든다(24~26줄). 그 세 목록은 바뀌지 않는다. 다만 `rating_summary`는 모델 속성을 같이 쓰므로, 속성을 바꾸면 **상세의 별점도 영향을 받는다** — 지킬 기능에 상세 별점을 더해야 한다.
- 목록의 회원가 칸(`member_price`)은 요청 2의 일이다. 이번에는 건드리지 않는다.
- 하네스 쪽 근거: `harness/problems/p1_product_list.py:18`의 `APP_CODE`가 `views.py` · `models.py` · `product_list.html` 세 파일이다. 방법 B는 이 안의 2개만 바꾼다.

### 지킬 기능 후보

`notes/keep-1.md`에는 아직 예시 한 줄(재고 「품절」)뿐이다. 이번 수정으로 영향받는 기능은 모두 ★ 후보다.

| 후보 | 관련 규칙 | 비고 |
|---|---|---|
| ★ 영업 매장만 더한 재고 · 0이면 품절 | R4 | 휴업 매장 재고가 섞이는 경우 |
| ★ 숨김 리뷰를 뺀 평균 별점 · 리뷰 수 · 리뷰 없음 | R5 | 4.25 → 4.3 반올림 경계 포함 |
| ★ 주요 재료 3개까지 · 가나다순 · 「외 N개」 | R3 | 3개와 4개 경계 |
| ★ 상품 상세의 별점 | R5 | `keep-1.md`에 없던 기능. 새로 더해야 한다 |
| 판매 중지 상품 제외 / 종류 순서 · 상품명순 / 상품명 링크 / 변경 후 바로 반영 | R1 · R2 · R6 · R7 | 뷰 쿼리를 바꾸므로 같이 지킨다. R7은 prefetch가 요청을 넘어 남지 않는지 확인 |

## 4. 확인한 것과 못 한 것

- 확인: 코드를 따라가며 계산한 쿼리 수가 측정값 세 개와 일치한다.
- 확인 안 함(추측): 방법 B 적용 후 쿼리 수(6~7개 예상)와 화면 값이 그대로인지는 아직 코드를 고치지 않아 재지 못했다. 수정 단계에서 `check.py 1 --label after`로 확인한다.
