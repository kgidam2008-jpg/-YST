from services.youtube_auth import get_subscriptions
channels = get_subscriptions()
print(f"\n구독 채널 수: {len(channels)}")
for channel in channels[:10]:
    print(
        channel["title"],
        channel["channel_id"]
    )