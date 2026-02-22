# Backend WebSocket proxy for AssemblyAI v3 streaming
# Requirements: pip install websockets aiohttp
import asyncio
import os
import websockets
import aiohttp

ASSEMBLYAI_API_KEY = os.getenv("ASSEMBLYAI_KEY") or "c9a0571b41134375b4d95d6e5f4d6599"
ASSEMBLYAI_WS_URL = "wss://streaming.assemblyai.com/v3/ws?sample_rate=16000&format_turns=true"

# This is the port your React frontend will connect to
# This is the port your React frontend will connect to
PROXY_HOST = "localhost"
PROXY_PORT = 8765

async def relay(websocket):
    # Handle different websockets versions
    if hasattr(websocket, 'request') and hasattr(websocket.request, 'path'):
        path = websocket.request.path
    elif hasattr(websocket, 'path'):
        path = websocket.path
    else:
        path = ""
        print(f"DEBUG: websocket attributes: {dir(websocket)}", flush=True)

    # Parse sample_rate from query string (e.g. ?sample_rate=48000)
    query = path.split("?")[-1] if "?" in path else ""
    params = dict(x.split("=") for x in query.split("&") if "=" in x)
    sample_rate = params.get("sample_rate", "16000")
    
    print(f"Proxy: New connection. API Key prefix: {ASSEMBLYAI_API_KEY[:5]}... Sample Rate: {sample_rate}", flush=True)

    aai_url = f"wss://streaming.assemblyai.com/v3/ws?sample_rate={sample_rate}&format_turns=true"

    try:
        # Connect to AssemblyAI
        async with websockets.connect(
            aai_url,
            additional_headers={"Authorization": ASSEMBLYAI_API_KEY},
            max_size=2**24  # Increase if needed
        ) as aai_ws:
            print(f"Proxy: Connected to AssemblyAI ({sample_rate}Hz). Relaying...", flush=True)

            async def from_browser():
                try:
                    async for message in websocket:
                        # await aai_ws.send(message)
                        # Debug: only print length of binary messages
                        if isinstance(message, bytes):
                             # print(f"Browser->AAI: Sending {len(message)} bytes", flush=True)
                             pass
                        await aai_ws.send(message)
                except Exception as e:
                    print(f"Browser->AAI relay error: {e}", flush=True)
                    await aai_ws.close()

            async def from_assemblyai():
                try:
                    async for message in aai_ws:
                        print(f"AAI->Browser: {message[:100]}...", flush=True)
                        await websocket.send(message)
                except Exception as e:
                    print(f"AAI->Browser relay error: {e}", flush=True)
                    await websocket.close()

            print("Proxy: Loops started", flush=True)
            await asyncio.gather(from_browser(), from_assemblyai())
    except Exception as e:
        print(f"Proxy Error: Failed to connect to AssemblyAI: {e}", flush=True)
        await websocket.close(code=1011, reason=f"Proxy Error: {str(e)}")

if __name__ == "__main__":
    print(f"Starting WebSocket proxy on ws://{PROXY_HOST}:{PROXY_PORT}")
    async def main():
        async with websockets.serve(relay, PROXY_HOST, PROXY_PORT, max_size=2**24):
            await asyncio.Future()  # run forever
    asyncio.run(main())
