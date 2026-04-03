from __future__ import annotations
import asyncio, contextlib
from app.jobs.bot_loop import main as bot_loop_main
from app.jobs.refresh_cache import refresh_cache_once
from app.services.settle_service import settle_finished_predictions

REFRESH_EVERY_SECONDS = 30 * 60

async def refresh_cache_forever() -> None:
    while True:
        try:
            print("[worker] refreshing cache...")
            await refresh_cache_once()
            print("[worker] cache refresh done")
        except Exception as e:
            print("[worker] cache refresh error:", e)
        try:
            updated = settle_finished_predictions()
            print(f"[worker] settled predictions: {updated}")
        except Exception as e:
            print("[worker] settle error:", e)
        await asyncio.sleep(REFRESH_EVERY_SECONDS)

async def main() -> None:
    try:
        print("[worker] initial cache warmup...")
        await refresh_cache_once()
        print("[worker] initial cache warmup done")
    except Exception as e:
        print("[worker] initial warmup error:", e)
    try:
        updated = settle_finished_predictions()
        print(f"[worker] initial settled predictions: {updated}")
    except Exception as e:
        print("[worker] initial settle error:", e)
    refresh_task = asyncio.create_task(refresh_cache_forever())
    try:
        await bot_loop_main()
    finally:
        refresh_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await refresh_task

if __name__ == "__main__":
    asyncio.run(main())
