"""Prepare the pinned upstream web image without exposing its listener."""
from pathlib import Path
import sys


def prepare_web(root):
    root = Path(root)
    workspace = root / 'pnpm-workspace.yaml'
    server = root / 'packages/app/server.js'
    old_store = 'enableGlobalVirtualStore: true'
    old_listener = 'server.listen(PORT, () => {'
    host_listener = 'server.listen(PORT, HOST, () => {'
    host_declaration = 'const HOST = process.env.HOST || undefined;'
    workspace_source = workspace.read_text(encoding='utf-8')
    server_source = server.read_text(encoding='utf-8')

    # Validate both before modifying either. New web images support HOST
    # natively; the supervisor sets it to the same loopback as the legacy patch.
    if workspace_source.count(old_store) != 1:
        raise ValueError(f'Unexpected upstream signature in {workspace.name}')
    if (server_source.count(old_listener) == 1 and host_listener not in server_source
            and host_declaration not in server_source):
        prepared = server_source.replace(
            old_listener, "server.listen(PORT, '127.0.0.1', () => {")
    elif (old_listener not in server_source and server_source.count(host_listener) == 1
          and server_source.count(host_declaration) == 1):
        prepared = server_source
    else:
        raise ValueError(f'Unexpected upstream signature in {server.name}')

    workspace.write_text(workspace_source.replace(
        old_store, 'enableGlobalVirtualStore: false'), encoding='utf-8', newline='\n')
    if prepared != server_source:
        server.write_text(prepared, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    prepare_web(sys.argv[1])
