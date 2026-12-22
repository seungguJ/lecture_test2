**1. 결론: 코드 리뷰에서 필수 수정 없음. 다만 테스트 통과 여부는 「확인 못 함」입니다.**

`check.py`는 측정 기록을 새로 씁니다. 이 리뷰는 읽기 전용이고 도중에 plan mode도 켜져서 실행하지 않았습니다. 호출한 쪽에서 `.\.venv\Scripts\python.exe harness\check.py 2 --label after`와 `harness\check.py all`을 돌려 확인해야 합니다. `notes/review-2.md`도 만들지 않았으니 호출한 쪽에서 저장해 주세요.

비교 태그는 `baseline-2`입니다. `baseline-2..HEAD`에 커밋이 없고 `fixed-M` 태그도 없습니다.

**2. 확인 결과**

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일 | 승인한 3개 파일만 바뀜, 새 파일 없음 | `git status`, `git ls-files --others --exclude-standard`: `catalog/shop_views.py`, `catalog/templatetags/member.py`, `templates/partials/header_extra.html` |
| 범위 | 테스트, 제공 도구, 검증 도구, seed, diagnostics, 업무 문서, 검증 기준 | 그대로 | `git diff --stat baseline-2 -- harness docs catalog/tests reservations/tests catalog/seeding.py reservations/seeding.py bakery` 결과가 비어 있음 |
| 기능 | 일반 등급에는 정가 (P1) | 코드상 유지. 테스트 확인 못 함 | `member.py:24-25`에서 할인율 0이면 정가를 그대로 돌려줌. 2,995원도 유지 |
| 기능 | 골드 회원가, 10원 미만 버림 (P2) | 코드상 유지. 테스트 확인 못 함 | `member.py:26-27`, 호출하는 곳은 `shop_views.py:17,63,82`와 `product_list.html:22` |
| 기능 | 줄 금액과 합계 (P3) | 코드상 유지. 테스트 확인 못 함 | `shop_views.py:64-65,83-85` |
| 기능 | 배너 할인율 (P4) | 코드상 유지. 테스트 확인 못 함 | `header_extra.html:11` |
| 기능 | 머리글 등급 선택과 화면 열림 (P5) | 코드상 유지. 테스트 확인 못 함 | 등급 선택 폼 `header_extra.html:2-10`은 바뀌지 않음 |
| 기능 | 주문 저장, 장바구니 비움, 완료 화면 (P6) | 코드상 유지. 테스트 확인 못 함 | 단가 계산만 바뀜(`shop_views.py:82`). `:86-93`은 그대로 |
| 완료 조건 | 모든 화면의 골드 금액이 P1~P4와 같음 | 저장된 측정으로는 골드 10%에서 충족. 일반 등급은 코드로만 확인 | `harness/results/2/measure-after.json`: 목록·상세·장바구니·주문 단가 3,910원, 합계 7,820원, 배너 10% |
| 완료 조건 | 설정 한 곳만 바꾸면 다섯 화면이 따라감 | 저장된 측정으로 충족 | 같은 파일: 15%에서 3,690원과 「15%」 배너 (5/5), 설정 참조 1곳(`member.py:17`), 하드코딩 0곳 |

**3. 검사 출력의 요약 줄**

이번 리뷰에서 돌린 검사가 없어 `[회귀 테스트]`, `[재현 테스트]`, `[범위]` 줄은 없습니다.

대신 2026-12-22 17:19:03에 저장된 측정 기록을 읽었습니다. 수정 파일 3개의 마지막 변경(17:18:56)보다 뒤에 만든 기록입니다.

| 측정 항목 | 고치기 전 | 고친 뒤 |
|---|---|---|
| 장바구니 단가 | 3920 | 3910 |
| 설정 반영 화면 (5개 중) | 2 | 5 |
| 설정 참조 | 2 | 1 |
| 하드코딩 | 3 | 0 |
| 15%로 바꿀 곳 | 4 | 1 |

**4. 지적**

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `templates/partials/header_extra.html:11` | 골드 할인율을 0으로 설정하면 「골드 회원 0% 할인」 배너가 보입니다. P4에는 어긋나지 않습니다 | 0%를 운영할 계획이 생기면 그때 배너를 숨길지 정하면 됩니다 |
| 참고 | `catalog/tests/test_2_problem.py:30-38` | 15% 재현 테스트는 단가와 배너만 보고 줄 금액과 합계는 보지 않습니다. 현재 코드는 같은 단가에 수량을 곱하므로 문제없습니다 | 지금은 고치지 않습니다(베이스라인 뒤 테스트 고정) |

관련 파일은 모두 `C:\Users\Jung\Desktop\삼성\Agentic_Coding_Lecture\lab\module\app\` 아래에 있습니다.
- `catalog\shop_views.py`
- `catalog\templatetags\member.py`
- `templates\partials\header_extra.html`
- `harness\results\2\measure-after.json`

---

## 호출한 쪽에서 돌린 검사 (리뷰 결과와 별도)

리뷰가 「확인 못 함」으로 남긴 테스트 결과입니다. 리뷰 전에, 같은 코드에서 돌린 출력의 요약 줄입니다.

```text
[영향 범위] 바꿀 코드 6곳 → 영향을 받는 기능 9개 · 그중 테스트가 없는 기능 0개
[회귀 테스트] 6개 중 6개 통과
[재현 테스트] 3개 중 3개 통과
[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과
[범위] 통과 — baseline-2 뒤 수정 파일 3개 중 3개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로
[완료 확인] 공통 테스트 통과
  문제 1  회귀 9개 중 9개 · 재현 1개 중 1개
  문제 2  회귀 6개 중 6개 · 재현 3개 중 3개 · 그 밖 3개 중 3개
  문제 3  회귀 8개 중 8개 · 재현 2개 중 0개 · 그 밖 3개 중 3개
```
