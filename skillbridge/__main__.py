import argparse
import webbrowser
from .server import make_server


def main():
    cli = argparse.ArgumentParser(description="Run SkillBridge on this computer.")
    cli.add_argument("--port", type=int, default=8765)
    cli.add_argument("--open", action="store_true", help="Open the local dashboard")
    args = cli.parse_args()
    try:
        server = make_server(args.port)
    except OSError:
        if not args.open:
            raise
        server = make_server(0)
    with server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"SkillBridge is running at {url}\nPress Ctrl+C to stop.", flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
