"""The example MCP servers. Each module has build(data_dir, cfg) -> MCPServer.

They stand in for the shared DevOps tools a platform team publishes:
sast (code scan findings), dast (web scan alerts), nexus (artifact repository)
and kb (DevOps knowledge base). All read sample files, so they run offline.
"""
