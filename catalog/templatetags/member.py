"""회원가와 할인율을 계산하는 한 곳. 템플릿에서는 필터로, 뷰에서는 함수로 쓴다.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
    {{ member_tier|member_rate }}%
"""

from django import template
from django.conf import settings

register = template.Library()


@register.filter
def member_rate(tier):
    """회원 등급의 할인율(%)."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다. 할인이 없으면 정가 그대로다."""
    rate = member_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림
