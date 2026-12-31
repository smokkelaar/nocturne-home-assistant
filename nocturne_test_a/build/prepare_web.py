"""Guarded build-time preparation of the pinned upstream web image."""
from pathlib import Path
import sys


def prepare_web(root):
    root = Path(root)
    workspace = root / 'pnpm-workspace.yaml'
    server = root / 'packages/app/server.js'
    workspace_text = workspace.read_text(encoding='utf-8')
    server_text = server.read_text(encoding='utf-8')
    if workspace_text.count('enableGlobalVirtualStore: true') != 1:
        raise ValueError(f'Unexpected upstream signature in {workspace.name}')
    legacy = 'server.listen(PORT, () => {'
    current = 'server.listen(PORT, HOST, () => {'
    host_setting = 'const HOST = process.env.HOST || undefined;'
    if server_text.count(legacy) == 1 and current not in server_text:
        server_text = server_text.replace(legacy, "server.listen(PORT, '127.0.0.1', () => {")
    elif server_text.count(current) == 1 and server_text.count(host_setting) == 1 and legacy not in server_text:
        # Current Nocturne honours the loopback HOST supplied by service_environments.
        pass
    else:
        raise ValueError(f'Unexpected upstream signature in {server.name}')
    prepared = [(workspace, workspace_text.replace('enableGlobalVirtualStore: true',
                                                  'enableGlobalVirtualStore: false')),
                (server, server_text)]
    for path, content in prepared:
        path.write_text(content, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    prepare_web(sys.argv[1])
