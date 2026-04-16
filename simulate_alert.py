import httpx
import argparse
import asyncio
import sys

async def main():
    parser = argparse.ArgumentParser(description="Simulate a market volatility alert.")
    parser.add_argument("--code", type=str, default="HPG", help="Stock code (e.g. HPG, FPT)")
    parser.add_argument("--status", type=str, default="crash", help="Market status (e.g. crash, boom)")
    parser.add_argument("--msg", type=str, default=None, help="Custom alert message")
    
    args = parser.parse_args()
    
    url = "http://localhost:7999/api/simulation/alert"
    
    if not args.msg:
        if args.status == "crash":
            msg = f"AI ALERT: {args.code} is dropping sharply! High volatility detected."
        elif args.status == "boom":
            msg = f"AI OPPORTUNITY: {args.code} is breaking out! Bullish trend detected."
        else:
            msg = f"AI Update: Market activity detected for {args.code}."
    else:
        msg = args.msg

    data = {
        "stock_code": args.code,
        "status": args.status,
        "message": msg
    }
    
    print(f"--- SIMULATING ALERT ---")
    print(f"STOCK: {args.code}")
    print(f"TYPE:  {args.status}")
    print(f"MSG:   {msg}")
    print(f"-------------------------")
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=data, timeout=10.0)
            if response.status_code == 200:
                print("✅ Alert triggered successfully! Check your Bank UI.")
            else:
                print(f"❌ Failed to trigger alert. Status: {response.status_code}")
                print(response.text)
    except Exception as e:
        print(f"❌ Error connecting to server: {e}")

if __name__ == "__main__":
    asyncio.run(main())
