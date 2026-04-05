import asyncio

from app.services.signal_service import get_top_signals


async def main():
    print("🚀 Hybrid worker started...\n")

    signals = await get_top_signals()

    if not signals:
        print("❌ Нет сигналов")
        return

    for i, s in enumerate(signals, 1):
        print(f"{i}) {s['match']}")
        print(f"Signal: {s['prediction']}")
        print(f"Odds: {s['odds']}")
        print(f"Model: {s['model_probability']}%")
        print(f"Market: {s['market_probability']}%")
        print(f"Edge: {s['edge_percent']}%")
        print(f"Confidence: {s['confidence']}%")
        print(f"Category: {s['category']}")
        print(f"Reason: {s['reason']}\n")


if __name__ == "__main__":
    asyncio.run(main())