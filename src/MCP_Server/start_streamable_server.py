from MCP_Server.tool_server2 import server

if __name__ == '__main__':
    server.run(
        transport='streamable-http',
        host='127.0.0.1',
        port=7070,
        log_level='debug',
        path='/streamable'
    )
