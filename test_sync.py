from services.sync import sync_subscriptions
print("YST 구독 동기화를 시작합니다.")
try:
    result = sync_subscriptions()
    print("\n동기화 완료")
    print(f"최초 동기화 여부: {result['first_sync']}")
    print(f"Google 구독 채널: {result['total']:,}개")
    print(f"신규 등록: {result['added']:,}개")
    print(f"신규 구독: {result['subscribed']:,}개")
    print(f"구독 취소: {result['unsubscribed']:,}개")

except Exception as e:
    print(f"\n동기화 실패: {e}")