"""Forward localhost:11434 on the study Mac to the Ollama server on the second machine, byte for byte.

Used for the amendment 3 runs on the second machine: the frozen code runs unchanged on the Mac (so prompts are built
there) and every request and response passes through unchanged. Run it only while the Mac's own Ollama is stopped.
Usage: python3 -I amendment3/forward_ollama.py <remote_ip> [remote_port]
"""
import asyncio
import sys

REMOTE = sys.argv[1]
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 11434


async def pipe(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    finally:
        writer.close()


async def handle(cr, cw):
    try:
        rr, rw = await asyncio.open_connection(REMOTE, PORT)
    except OSError:
        cw.close()
        return
    await asyncio.gather(pipe(cr, rw), pipe(rr, cw), return_exceptions=True)


async def main():
    server = await asyncio.start_server(handle, "127.0.0.1", 11434)
    print(f"forwarding 127.0.0.1:11434 -> {REMOTE}:{PORT}", flush=True)
    async with server:
        await server.serve_forever()

asyncio.run(main())
