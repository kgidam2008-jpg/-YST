from services.sync import preview_subscriptions, apply_subscriptions

p = preview_subscriptions()

bad = dict(p["expected_state"])
bad["channels"] = list(bad["channels"]) + [{"test": "mismatch"}]

try:
    apply_subscriptions(p["snapshot"], bad)
    print("오류: 차단되지 않음")
except ValueError as e:
    print("정상 차단 확인")
    print(e)
